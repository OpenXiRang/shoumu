`timescale 1ns/1ps
module ot_bridge_tb;
  logic clk = 0, rst_n = 0;
  always #5 clk <= ~clk;

  // Config A: AW=32, DW=32, N_ALERTS=2
  logic a_val = 0, a_rdy, a_chk = 0, d_val, d_err;
  logic [2:0] a_op = 0;
  logic [31:0] a_adr = 0, a_dat = 0, d_dat;
  logic [3:0] a_strb = 4'hF;
  logic [1:0] ap_a, an_a, aack_a = 2'b00;

  ot_tlul_comportable_bridge #(.AW(32), .DW(32), .N_ALERTS(2)) dut_a (
    .clk(clk), .rst_n(rst_n),
    .tl_a_valid(a_val), .tl_a_ready(a_rdy), .tl_a_opcode(a_op),
    .tl_a_addr(a_adr), .tl_a_data(a_dat), .tl_a_strb(a_strb), .tl_a_intg_chk(a_chk),
    .tl_d_valid(d_val), .tl_d_data(d_dat), .tl_d_error(d_err),
    .alert_tx_p(ap_a), .alert_tx_n(an_a), .alert_ack(aack_a)
  );

  // Config B: AW=16, DW=32, N_ALERTS=4
  logic b_val = 0, b_rdy, b_chk = 0, b_dv, b_de;
  logic [2:0] b_op = 0;
  logic [15:0] b_adr = 0;
  logic [31:0] b_dat = 0, b_dd;
  logic [3:0] b_strb = 4'hF, ap_b, an_b, aack_b = 4'b0000;

  ot_tlul_comportable_bridge #(.AW(16), .DW(32), .N_ALERTS(4)) dut_b (
    .clk(clk), .rst_n(rst_n),
    .tl_a_valid(b_val), .tl_a_ready(b_rdy), .tl_a_opcode(b_op),
    .tl_a_addr(b_adr), .tl_a_data(b_dat), .tl_a_strb(b_strb), .tl_a_intg_chk(b_chk),
    .tl_d_valid(b_dv), .tl_d_data(b_dd), .tl_d_error(b_de),
    .alert_tx_p(ap_b), .alert_tx_n(an_b), .alert_ack(aack_b)
  );

  task automatic txn_a(input logic [2:0] op, input logic [31:0] a, input logic [31:0] d, input logic flip);
    @(negedge clk);
    a_val = 1; a_op = op; a_adr = a; a_dat = d;
    a_chk = (^a) ^ (^d) ^ (^op) ^ flip;
    @(posedge clk); @(negedge clk); a_val = 0;
    while (!d_val) @(posedge clk);
  endtask

  task automatic txn_b(input logic [2:0] op, input logic [15:0] a, input logic [31:0] d, input logic flip);
    @(negedge clk);
    b_val = 1; b_op = op; b_adr = a; b_dat = d;
    b_chk = (^a) ^ (^d) ^ (^op) ^ flip;
    @(posedge clk); @(negedge clk); b_val = 0;
    while (!b_dv) @(posedge clk);
  endtask

  initial begin
    @(negedge clk); rst_n = 1;
    // Differential invariant check
    if (ap_a !== ~an_a || ap_b !== ~an_b) $finish(1);

    txn_a(3'd0, 32'h04, 32'h1234_5678, 1'b0);
    if (d_err) $finish(1);
    txn_a(3'd4, 32'h04, 32'd0, 1'b0);
    if (d_dat !== 32'h1234_5678) $finish(1);
    // Lock REGWEN=0 and check fault alert
    txn_a(3'd0, 32'h00, 32'd0, 1'b0);
    txn_a(3'd0, 32'h04, 32'h9999_9999, 1'b0);
    if (!d_err || ap_a[0] !== 1'b1 || ap_a !== ~an_a) $finish(1);
    @(negedge clk); aack_a = 2'b11; @(posedge clk); @(negedge clk); aack_a = 2'b00;
    // Integrity error raises all N_ALERTS
    txn_a(3'd4, 32'h04, 32'd0, 1'b1);
    if (!d_err || ap_a !== 2'b11 || an_a !== 2'b00) $finish(1);

    // Config B check with 4 differential alerts
    txn_b(3'd4, 16'h04, 32'd0, 1'b1);
    if (!b_de || ap_b !== 4'hF || an_b !== 4'h0) $finish(1);

    $display("PASS opentitan: TL-UL internal integrity, regwen lock, and differential alert pairs verified");
    $finish(0);
  end
endmodule
