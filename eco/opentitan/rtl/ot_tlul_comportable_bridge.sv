`timescale 1ns/1ps
module ot_tlul_comportable_bridge #(
  parameter int AW       = 32,
  parameter int DW       = 32,
  parameter int N_ALERTS = 2
)(
  input  logic                clk,
  input  logic                rst_n,
  input  logic                tl_a_valid,
  output logic                tl_a_ready,
  input  logic [2:0]          tl_a_opcode,
  input  logic [AW-1:0]       tl_a_addr,
  input  logic [DW-1:0]       tl_a_data,
  input  logic [(DW/8)-1:0]   tl_a_strb,
  input  logic                tl_a_intg_chk,
  output logic                tl_d_valid,
  output logic [DW-1:0]       tl_d_data,
  output logic                tl_d_error,
  output logic [N_ALERTS-1:0] alert_tx_p,
  output logic [N_ALERTS-1:0] alert_tx_n,
  input  logic [N_ALERTS-1:0] alert_ack
);
  localparam logic [DW-1:0] FAULT_MAGIC = DW'(32'hDEAD_FA17);
  logic                regwen_q;
  logic [DW-1:0]       ctrl_q;
  logic [N_ALERTS-1:0] alert_q;

  wire logic intg_ok = ((^tl_a_addr) ^ (^tl_a_data) ^ (^tl_a_opcode) ^ tl_a_intg_chk) == 1'b0;

  assign tl_a_ready = 1'b1;
  assign alert_tx_p = alert_q;
  assign alert_tx_n = ~alert_q;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      regwen_q   <= 1'b1;
      ctrl_q     <= '0;
      alert_q    <= '0;
      tl_d_valid <= 1'b0;
      tl_d_data  <= '0;
      tl_d_error <= 1'b0;
    end else begin
      tl_d_valid <= 1'b0;
      tl_d_error <= 1'b0;
      alert_q    <= alert_q & ~alert_ack;
      if (tl_a_valid) begin
        tl_d_valid <= 1'b1;
        if (!intg_ok) begin
          tl_d_error <= 1'b1;
          alert_q    <= {N_ALERTS{1'b1}};
          tl_d_data  <= FAULT_MAGIC;
        end else if (tl_a_opcode == 3'd0) begin
          if (tl_a_addr[7:0] == 8'h00) begin
            regwen_q <= regwen_q & tl_a_data[0];
          end else if (tl_a_addr[7:0] == 8'h04) begin
            if (regwen_q) begin
              for (int b = 0; b < (DW/8); b++)
                if (tl_a_strb[b]) ctrl_q[b*8 +: 8] <= tl_a_data[b*8 +: 8];
            end else begin
              tl_d_error <= 1'b1;
              alert_q[0] <= 1'b1;
            end
          end
          tl_d_data <= '0;
        end else begin
          tl_d_data <= (tl_a_addr[7:0] == 8'h00) ? {{(DW-1){1'b0}}, regwen_q} : ctrl_q;
        end
      end
    end
  end
endmodule
