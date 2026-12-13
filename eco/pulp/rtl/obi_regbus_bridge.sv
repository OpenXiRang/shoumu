`timescale 1ns/1ps
module obi_regbus_bridge #(
  parameter int AW  = 32,
  parameter int DW  = 32,
  parameter int IDW = 4
)(
  input  logic                clk,
  input  logic                rst_n,
  input  logic                obi_req,
  output logic                obi_gnt,
  input  logic                obi_we,
  input  logic [(DW/8)-1:0]   obi_be,
  input  logic [AW-1:0]       obi_addr,
  input  logic [DW-1:0]       obi_wdata,
  input  logic [IDW-1:0]      obi_aid,
  output logic                obi_rvalid,
  output logic [DW-1:0]       obi_rdata,
  output logic [IDW-1:0]      obi_rid,
  output logic                obi_err,
  // XiRang / PULP RegBus downstream
  output logic                rb_valid,
  input  logic                rb_ready,
  output logic                rb_write,
  output logic [AW-1:0]       rb_addr,
  output logic [DW-1:0]       rb_wdata,
  output logic [(DW/8)-1:0]   rb_wstrb,
  input  logic [DW-1:0]       rb_rdata,
  input  logic                rb_error
);
  logic                rvalid_q, err_q;
  logic [DW-1:0]       rdata_q;
  logic [IDW-1:0]      rid_q;

  assign obi_gnt    = obi_req && rb_ready;
  assign rb_valid   = obi_req;
  assign rb_write   = obi_we;
  assign rb_addr    = obi_addr;
  assign rb_wdata   = obi_wdata;
  assign rb_wstrb   = obi_be;
  assign obi_rvalid = rvalid_q;
  assign obi_rdata  = rdata_q;
  assign obi_rid    = rid_q;
  assign obi_err    = err_q;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      rvalid_q <= 1'b0;
      rdata_q  <= '0;
      rid_q    <= '0;
      err_q    <= 1'b0;
    end else begin
      rvalid_q <= obi_req && obi_gnt;
      if (obi_req && obi_gnt) begin
        rdata_q <= rb_rdata;
        rid_q   <= obi_aid;
        err_q   <= rb_error;
      end
    end
  end
endmodule
