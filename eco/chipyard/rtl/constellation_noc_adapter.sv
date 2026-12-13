`timescale 1ns/1ps
module constellation_noc_adapter #(
  parameter int FLIT_W  = 32,
  parameter int COORD_W = 4,
  parameter int X_ID    = 1,
  parameter int Y_ID    = 1
)(
  input  logic               clk,
  input  logic               rst_n,
  input  logic               in_valid,
  input  logic [COORD_W-1:0] in_dst_x,
  input  logic [COORD_W-1:0] in_dst_y,
  input  logic [FLIT_W-1:0]  in_flit,
  output logic               out_local_valid,
  output logic               out_east_valid,
  output logic               out_west_valid,
  output logic               out_north_valid,
  output logic               out_south_valid,
  output logic [FLIT_W-1:0]  out_flit
);
  localparam logic [COORD_W-1:0] MY_X = X_ID[COORD_W-1:0];
  localparam logic [COORD_W-1:0] MY_Y = Y_ID[COORD_W-1:0];

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      out_local_valid <= 0; out_east_valid <= 0; out_west_valid <= 0;
      out_north_valid <= 0; out_south_valid <= 0; out_flit <= '0;
    end else begin
      out_local_valid <= 0; out_east_valid <= 0; out_west_valid <= 0;
      out_north_valid <= 0; out_south_valid <= 0;
      if (in_valid) begin
        out_flit <= in_flit;
        if (in_dst_x > MY_X) out_east_valid <= 1;
        else if (in_dst_x < MY_X) out_west_valid <= 1;
        else if (in_dst_y > MY_Y) out_south_valid <= 1;
        else if (in_dst_y < MY_Y) out_north_valid <= 1;
        else out_local_valid <= 1;
      end
    end
  end
endmodule
