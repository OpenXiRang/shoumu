`timescale 1ns/1ps
module obi_bridge_tb;
  logic clk = 0, rst_n = 0;
  always #5 clk <= ~clk;

  // Config A: 32/32/ID4
  logic obi_req = 0, obi_gnt, obi_we = 0, obi_rvalid, obi_err;
  logic [3:0] obi_be = 4'hF, obi_aid = 4'h3, obi_rid;
  logic [31:0] obi_addr = 0, obi_wdata = 0, obi_rdata;
  logic rb_valid, rb_ready = 1, rb_write, rb_error;
  logic [3:0] rb_wstrb;
  logic [31:0] rb_addr, rb_wdata, rb_rdata;
  logic [31:0] regs_a [0:15];

  obi_regbus_bridge #(.AW(32), .DW(32), .IDW(4)) dut_a (.*);
  assign rb_error = (rb_addr[7:0] == 8'h3C);
  assign rb_rdata = rb_error ? 32'd0 : regs_a[rb_addr[5:2]];

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) for (int i = 0; i < 16; i++) regs_a[i] <= 32'd0;
    else if (rb_valid && rb_ready && rb_write && !rb_error) begin
      for (int b = 0; b < 4; b++)
        if (rb_wstrb[b]) regs_a[rb_addr[5:2]][b*8 +: 8] <= rb_wdata[b*8 +: 8];
    end
  end

  // Config B: 16/64/ID2
  logic b_req = 0, b_gnt, b_we = 0, b_rvalid, b_err;
  logic [7:0] b_be = 8'hFF;
  logic [1:0] b_aid = 2'h2, b_rid;
  logic [15:0] b_addr = 0, rb_b_addr;
  logic [63:0] b_wdata = 0, b_rdata, rb_b_wdata, rb_b_rdata;
  logic rb_b_valid, rb_b_write;
  logic [7:0] rb_b_wstrb;
  logic [63:0] regs_b [0:15];

  obi_regbus_bridge #(.AW(16), .DW(64), .IDW(2)) dut_b (
    .clk(clk), .rst_n(rst_n),
    .obi_req(b_req), .obi_gnt(b_gnt), .obi_we(b_we), .obi_be(b_be),
    .obi_addr(b_addr), .obi_wdata(b_wdata), .obi_aid(b_aid),
    .obi_rvalid(b_rvalid), .obi_rdata(b_rdata), .obi_rid(b_rid), .obi_err(b_err),
    .rb_valid(rb_b_valid), .rb_ready(1'b1), .rb_write(rb_b_write),
    .rb_addr(rb_b_addr), .rb_wdata(rb_b_wdata), .rb_wstrb(rb_b_wstrb),
    .rb_rdata(rb_b_rdata), .rb_error(1'b0)
  );
  assign rb_b_rdata = regs_b[rb_b_addr[6:3]];
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) for (int i = 0; i < 16; i++) regs_b[i] <= 64'd0;
    else if (rb_b_valid && rb_b_write) begin
      for (int b = 0; b < 8; b++)
        if (rb_b_wstrb[b]) regs_b[rb_b_addr[6:3]][b*8 +: 8] <= rb_b_wdata[b*8 +: 8];
    end
  end

  // FlooNoC parameterized router test
  logic noc_v = 0, noc_loc, noc_hop;
  logic [3:0] noc_x = 0, noc_y = 0;
  logic [127:0] noc_in = 128'hCAFE_BABE_1234_5678, noc_out;
  floonoc_wide_router #(.FLIT_W(128), .XY_W(4), .X_ID(2), .Y_ID(3)) u_noc (
    .clk(clk), .rst_n(rst_n), .wide_valid(noc_v), .dst_x(noc_x), .dst_y(noc_y),
    .wide_data(noc_in), .local_valid(noc_loc), .hop_valid(noc_hop), .out_data(noc_out)
  );

  initial begin
    @(negedge clk); rst_n = 1;
    // 32-bit OBI byte-enable + err + ID
    @(negedge clk); obi_req = 1; obi_we = 1; obi_be = 4'hF; obi_addr = 32'h0C; obi_wdata = 32'h5019_AABB; obi_aid = 4'h9;
    @(posedge clk);
    @(negedge clk); obi_req = 0; obi_we = 0;
    while (!obi_rvalid) @(posedge clk);
    if (obi_rid !== 4'h9 || obi_err) $finish(1);
    @(negedge clk); obi_req = 1; obi_be = 4'hF; obi_addr = 32'h0C; obi_aid = 4'hA;
    @(posedge clk);
    @(negedge clk); obi_req = 0;
    while (!obi_rvalid) @(posedge clk);
    if (obi_rdata !== 32'h5019_AABB || obi_rid !== 4'hA) $finish(1);
    // err address
    @(negedge clk); obi_req = 1; obi_addr = 32'h3C;
    @(posedge clk); @(negedge clk); obi_req = 0;
    while (!obi_rvalid) @(posedge clk);
    if (!obi_err) $finish(1);

    // 64-bit OBI test
    @(negedge clk); b_req = 1; b_we = 1; b_be = 8'hFF; b_addr = 16'h08; b_wdata = 64'hDEADBEEF_11223344; b_aid = 2'h1;
    @(posedge clk); @(negedge clk); b_req = 0; b_we = 0;
    while (!b_rvalid) @(posedge clk);
    @(negedge clk); b_req = 1; b_addr = 16'h08; b_aid = 2'h3;
    @(posedge clk); @(negedge clk); b_req = 0;
    while (!b_rvalid) @(posedge clk);
    if (b_rdata !== 64'hDEADBEEF_11223344 || b_rid !== 2'h3) $finish(1);

    // FlooNoC router hop/local
    @(negedge clk); noc_v = 1; noc_x = 4'd2; noc_y = 4'd3;
    @(posedge clk); #1;
    if (!noc_loc || noc_hop || noc_out !== noc_in) $finish(1);
    @(negedge clk); noc_v = 0;

    $display("PASS pulp: OBI-32/64 <-> RegBus and FlooNoC router verified");
    $finish(0);
  end
endmodule
