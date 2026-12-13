`timescale 1ns/1ps
module floonoc_wide_router #(
  parameter int FLIT_W = 256,
  parameter int XY_W   = 4,
  parameter int X_ID   = 1,
  parameter int Y_ID   = 1
)(
  input  logic              clk,
  input  logic              rst_n,
  input  logic              wide_valid,
  input  logic [XY_W-1:0]   dst_x,
  input  logic [XY_W-1:0]   dst_y,
  input  logic [FLIT_W-1:0] wide_data,
  output logic              local_valid,
  output logic              hop_valid,
  output logic [FLIT_W-1:0] out_data
);
  localparam logic [XY_W-1:0] MY_X = X_ID[XY_W-1:0];
  localparam logic [XY_W-1:0] MY_Y = Y_ID[XY_W-1:0];

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      local_valid <= 1'b0;
      hop_valid   <= 1'b0;
      out_data    <= '0;
    end else begin
      local_valid <= wide_valid && (dst_x == MY_X) && (dst_y == MY_Y);
      hop_valid   <= wide_valid && ((dst_x != MY_X) || (dst_y != MY_Y));
      if (wide_valid) out_data <= wide_data;
    end
  end
endmodule
