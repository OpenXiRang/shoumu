`timescale 1ns/1ps
module litex_csr_bank #(
  parameter int AW     = 4,
  parameter int CSR_DW = 32,
  parameter int N_REGS = 16
)(
  input  logic              clk,
  input  logic              rst_n,
  input  logic              csr_we,
  input  logic [AW-1:0]     csr_adr,
  input  logic [CSR_DW-1:0] csr_dat_w,
  output logic [CSR_DW-1:0] csr_dat_r
);
  logic [CSR_DW-1:0] bank [0:N_REGS-1];
  assign csr_dat_r = (int'(csr_adr) < N_REGS) ? bank[csr_adr] : '0;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) for (int i = 0; i < N_REGS; i++) bank[i] <= '0;
    else if (csr_we && (int'(csr_adr) < N_REGS)) bank[csr_adr] <= csr_dat_w;
  end
endmodule
