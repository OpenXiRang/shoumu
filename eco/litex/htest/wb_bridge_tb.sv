`timescale 1ns/1ps
module wb_bridge_tb;
  logic clk = 0, rst_n = 0;
  always #5 clk <= ~clk;

  // Config A: 32/32/32
  logic wb_cyc = 0, wb_stb = 0, wb_we = 0, wb_ack, wb_err;
  logic [3:0] wb_sel = 4'hF, xr_req_wstrb;
  logic [31:0] wb_adr = 0, wb_dat_w = 0, wb_dat_r;
  logic xr_req_valid, xr_req_ready = 1, xr_req_write, xr_rsp_valid = 0, xr_rsp_err = 0;
  logic [31:0] xr_req_addr, xr_req_wdata, xr_rsp_rdata = 0;
  logic [31:0] csr [0:15];

  wb_xirang_bridge #(.AW(32), .DW(32), .CSR_DW(32)) dut_a (.*);

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      xr_rsp_valid <= 0; xr_rsp_rdata <= 0; xr_rsp_err <= 0;
      for (int i = 0; i < 16; i++) csr[i] <= 32'd0;
    end else begin
      xr_rsp_valid <= 0; xr_rsp_err <= 0;
      if (xr_req_valid && xr_req_ready) begin
        if (xr_req_addr[7:0] == 8'h3C) begin
          xr_rsp_err <= 1'b1; xr_rsp_rdata <= 32'd0;
        end else begin
          if (xr_req_write) begin
            for (int b = 0; b < 4; b++)
              if (xr_req_wstrb[b]) csr[xr_req_addr[5:2]][b*8 +: 8] <= xr_req_wdata[b*8 +: 8];
          end
          xr_rsp_rdata <= csr[xr_req_addr[5:2]];
        end
        xr_rsp_valid <= 1;
      end
    end
  end

  // Config B: 16/64/32
  logic b_cyc = 0, b_stb = 0, b_we = 0, b_ack, b_err;
  logic [7:0] b_sel = 8'hFF, xr_b_strb;
  logic [15:0] b_adr = 0, xr_b_adr;
  logic [63:0] b_dw = 0, b_dr, xr_b_wd, xr_b_rd = 0;
  logic xr_b_req, xr_b_wr, xr_b_rv = 0;
  logic [63:0] csr_b [0:15];

  wb_xirang_bridge #(.AW(16), .DW(64), .CSR_DW(32)) dut_b (
    .clk(clk), .rst_n(rst_n), .wb_cyc(b_cyc), .wb_stb(b_stb), .wb_we(b_we), .wb_sel(b_sel),
    .wb_adr(b_adr), .wb_dat_w(b_dw), .wb_dat_r(b_dr), .wb_ack(b_ack), .wb_err(b_err),
    .xr_req_valid(xr_b_req), .xr_req_ready(1'b1), .xr_req_write(xr_b_wr),
    .xr_req_addr(xr_b_adr), .xr_req_wdata(xr_b_wd), .xr_req_wstrb(xr_b_strb),
    .xr_rsp_valid(xr_b_rv), .xr_rsp_rdata(xr_b_rd), .xr_rsp_err(1'b0)
  );
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      xr_b_rv <= 0; xr_b_rd <= 0;
      for (int i = 0; i < 16; i++) csr_b[i] <= 64'd0;
    end else begin
      xr_b_rv <= 0;
      if (xr_b_req) begin
        if (xr_b_wr) csr_b[xr_b_adr[5:2]] <= xr_b_wd;
        xr_b_rd <= csr_b[xr_b_adr[5:2]];
        xr_b_rv <= 1;
      end
    end
  end

  // litex_csr_bank test
  logic c_we = 0;
  logic [3:0] c_adr = 0;
  logic [31:0] c_dw = 0, c_dr;
  litex_csr_bank #(.AW(4), .CSR_DW(32), .N_REGS(16)) u_bank (
    .clk(clk), .rst_n(rst_n), .csr_we(c_we), .csr_adr(c_adr), .csr_dat_w(c_dw), .csr_dat_r(c_dr)
  );

  initial begin
    @(negedge clk); rst_n = 1;
    @(negedge clk); wb_cyc = 1; wb_stb = 1; wb_we = 1; wb_sel = 4'hF; wb_adr = 32'h08; wb_dat_w = 32'h2026_1208;
    while (!wb_ack) @(posedge clk);
    @(negedge clk); wb_cyc = 0; wb_stb = 0; wb_we = 0;
    @(negedge clk); wb_cyc = 1; wb_stb = 1; wb_we = 0; wb_adr = 32'h08;
    while (!wb_ack) @(posedge clk);
    if (wb_dat_r !== 32'h2026_1208) $finish(1);
    @(negedge clk); wb_cyc = 0; wb_stb = 0;

    // 64-bit DW with 32-bit CSR masking
    @(negedge clk); b_cyc = 1; b_stb = 1; b_we = 1; b_adr = 16'h04; b_dw = 64'hAAAA_BBBB_1122_3344;
    while (!b_ack) @(posedge clk);
    @(negedge clk); b_cyc = 0; b_stb = 0; b_we = 0;
    @(negedge clk); b_cyc = 1; b_stb = 1; b_we = 0; b_adr = 16'h04;
    while (!b_ack) @(posedge clk);
    if (b_dr !== 64'h0000_0000_1122_3344) $finish(1);
    @(negedge clk); b_cyc = 0; b_stb = 0;

    // CSR bank check
    @(negedge clk); c_we = 1; c_adr = 4'd3; c_dw = 32'hA5A5_5A5A;
    @(posedge clk); @(negedge clk); c_we = 0; #1;
    if (c_dr !== 32'hA5A5_5A5A) $finish(1);

    $display("PASS litex: Wishbone-32/64 <-> XiRang bridge and CSR bank verified");
    $finish(0);
  end
endmodule
