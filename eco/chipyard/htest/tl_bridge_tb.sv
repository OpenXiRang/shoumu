`timescale 1ns/1ps
module tl_bridge_tb;
  logic clk = 0, rst_n = 0;
  always #5 clk <= ~clk;

  // Config A: 32/32/SW4
  logic tl_a_valid = 0, tl_a_ready, tl_a_corrupt = 0;
  logic [2:0] tl_a_opcode = 0, tl_a_param = 0, tl_d_opcode;
  logic [1:0] tl_a_size = 2'd2, tl_d_param, tl_d_size;
  logic [3:0] tl_a_source = 0, tl_a_mask = 4'hF, tl_d_source, xr_req_wstrb;
  logic tl_d_valid, tl_d_ready = 1, tl_d_sink, tl_d_denied, tl_d_corrupt;
  logic [31:0] tl_a_address = 0, tl_a_data = 0, tl_d_data;
  logic xr_req_valid, xr_req_ready = 1, xr_req_write, xr_rsp_valid = 0, xr_rsp_ready, xr_rsp_err = 0;
  logic [31:0] xr_req_addr, xr_req_wdata, xr_rsp_rdata = 0;
  logic [31:0] reg_mem [0:15];

  tl_xirang_bridge #(.AW(32), .DW(32), .SW(4)) dut_a (.*);

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      xr_rsp_valid <= 0; xr_rsp_rdata <= 0; xr_rsp_err <= 0;
      for (int i = 0; i < 16; i++) reg_mem[i] <= 32'd0;
    end else begin
      xr_rsp_valid <= 0; xr_rsp_err <= 0;
      if (xr_req_valid && xr_req_ready) begin
        if (xr_req_write) begin
          for (int b = 0; b < 4; b++)
            if (xr_req_wstrb[b]) reg_mem[xr_req_addr[5:2]][b*8 +: 8] <= xr_req_wdata[b*8 +: 8];
        end
        xr_rsp_rdata <= reg_mem[xr_req_addr[5:2]];
        xr_rsp_valid <= 1;
      end
    end
  end

  // Config B: 32/64/SW2
  logic b_av = 0, b_ar, b_dv, b_sink, b_den, b_dcr;
  logic [2:0] b_aop = 0, b_dop;
  logic [1:0] b_asz = 2'd3, b_asrc = 0, b_dpar, b_dsz, b_dsrc;
  logic [7:0] b_msk = 8'hFF, xr_b_strb;
  logic [31:0] b_adr = 0, xr_b_adr;
  logic [63:0] b_adat = 0, b_ddat, xr_b_wd, xr_b_rd = 0;
  logic xr_b_req, xr_b_wr, xr_b_rv = 0, xr_b_rr;
  logic [63:0] mem_b [0:15];

  tl_xirang_bridge #(.AW(32), .DW(64), .SW(2)) dut_b (
    .clk(clk), .rst_n(rst_n),
    .tl_a_valid(b_av), .tl_a_ready(b_ar), .tl_a_opcode(b_aop), .tl_a_param(3'd0),
    .tl_a_size(b_asz), .tl_a_source(b_asrc), .tl_a_address(b_adr), .tl_a_mask(b_msk),
    .tl_a_data(b_adat), .tl_a_corrupt(1'b0),
    .tl_d_valid(b_dv), .tl_d_ready(1'b1), .tl_d_opcode(b_dop), .tl_d_param(b_dpar),
    .tl_d_size(b_dsz), .tl_d_source(b_dsrc), .tl_d_sink(b_sink),
    .tl_d_denied(b_den), .tl_d_data(b_ddat), .tl_d_corrupt(b_dcr),
    .xr_req_valid(xr_b_req), .xr_req_ready(1'b1), .xr_req_write(xr_b_wr),
    .xr_req_addr(xr_b_adr), .xr_req_wdata(xr_b_wd), .xr_req_wstrb(xr_b_strb),
    .xr_rsp_valid(xr_b_rv), .xr_rsp_ready(xr_b_rr), .xr_rsp_rdata(xr_b_rd), .xr_rsp_err(1'b0)
  );
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      xr_b_rv <= 0; xr_b_rd <= 0;
      for (int i = 0; i < 16; i++) mem_b[i] <= 64'd0;
    end else begin
      xr_b_rv <= 0;
      if (xr_b_req) begin
        if (xr_b_wr) mem_b[xr_b_adr[6:3]] <= xr_b_wd;
        xr_b_rd <= mem_b[xr_b_adr[6:3]];
        xr_b_rv <= 1;
      end
    end
  end

  // Constellation NoC parameterized check
  logic c_loc, c_e, c_w, c_n, c_s;
  logic [63:0] c_out;
  constellation_noc_adapter #(.FLIT_W(64), .COORD_W(4), .X_ID(1), .Y_ID(1)) u_noc (
    .clk(clk), .rst_n(rst_n), .in_valid(1'b1), .in_dst_x(4'd3), .in_dst_y(4'd1),
    .in_flit(64'hFACE_B00C_1234_5678),
    .out_local_valid(c_loc), .out_east_valid(c_e), .out_west_valid(c_w),
    .out_north_valid(c_n), .out_south_valid(c_s), .out_flit(c_out)
  );

  initial begin
    @(negedge clk); rst_n = 1;
    // 32-bit PutFullData + partial PutPartialData
    @(negedge clk); tl_a_valid = 1; tl_a_opcode = 3'd0; tl_a_source = 4'h7; tl_a_mask = 4'hF; tl_a_address = 32'h04; tl_a_data = 32'hCAFE_BEEF;
    @(posedge clk); @(negedge clk); tl_a_valid = 0;
    while (!tl_d_valid) @(posedge clk);
    if (tl_d_opcode !== 3'd0 || tl_d_source !== 4'h7 || tl_d_denied) $finish(1);

    // Corrupt Put rejected cleanly with denied
    @(negedge clk); tl_a_valid = 1; tl_a_opcode = 3'd0; tl_a_corrupt = 1; tl_a_source = 4'h5; tl_a_address = 32'h04; tl_a_data = 32'hBAD0_BAD0;
    @(posedge clk); @(negedge clk); tl_a_valid = 0; tl_a_corrupt = 0;
    while (!tl_d_valid) @(posedge clk);
    if (!tl_d_denied || tl_d_source !== 4'h5) $finish(1);

    // Get confirms original value intact
    @(negedge clk); tl_a_valid = 1; tl_a_opcode = 3'd4; tl_a_source = 4'h9; tl_a_address = 32'h04;
    @(posedge clk); @(negedge clk); tl_a_valid = 0;
    while (!tl_d_valid) @(posedge clk);
    if (tl_d_opcode !== 3'd1 || tl_d_data !== 32'hCAFE_BEEF || tl_d_source !== 4'h9) $finish(1);

    // 64-bit DW bridge check
    @(negedge clk); b_av = 1; b_aop = 3'd0; b_asrc = 2'h3; b_adr = 32'h08; b_adat = 64'h01234567_89ABCDEF;
    @(posedge clk); @(negedge clk); b_av = 0;
    while (!b_dv) @(posedge clk);
    @(negedge clk); b_av = 1; b_aop = 3'd4; b_asrc = 2'h2; b_adr = 32'h08;
    @(posedge clk); @(negedge clk); b_av = 0;
    while (!b_dv) @(posedge clk);
    if (b_ddat !== 64'h01234567_89ABCDEF || b_dsrc !== 2'h2) $finish(1);

    // Constellation NoC check
    if (!c_e || c_loc || c_out !== 64'hFACE_B00C_1234_5678) $finish(1);

    $display("PASS chipyard: TileLink-UL 32/64 <-> XiRang bridge and Constellation NoC verified");
    $finish(0);
  end
endmodule
