"""OpenXiRang 外部生态桥接目录（Chipyard / LiteX / OpenTitan / PULP）结构与仿真验证。"""
import pathlib
import shutil
import subprocess

import pytest
import yaml


ROOT = pathlib.Path(__file__).resolve().parents[1]
HAS_IVERILOG = shutil.which("iverilog") is not None and shutil.which("vvp") is not None


def test_eco_bridge_catalogs_and_manifests():
    ecos = ("chipyard", "litex", "opentitan", "pulp")
    for name in ecos:
        edir = ROOT / "eco" / name
        assert (edir / "ip.yaml").is_file(), f"missing {name}/ip.yaml"
        assert (edir / "catalog.yaml").is_file(), f"missing {name}/catalog.yaml"
        ip = yaml.safe_load((edir / "ip.yaml").read_text(encoding="utf-8"))
        assert ip.get("name") == name
        cat = yaml.safe_load((edir / "catalog.yaml").read_text(encoding="utf-8"))
        assert isinstance(cat, dict) and len(cat) >= 1
        rtl_dir = edir / "rtl"
        assert rtl_dir.is_dir() and any(rtl_dir.iterdir()), f"missing rtl in eco/{name}"


def _run_sv_sim(tmp_path: pathlib.Path, rtl_files: list[pathlib.Path], tb_code: str) -> str:
    tb = tmp_path / "tb.sv"
    tb.write_text(tb_code, encoding="utf-8")
    vvp_bin = tmp_path / "sim.vvp"
    subprocess.run(
        ["iverilog", "-g2012", "-o", str(vvp_bin), *(str(f) for f in rtl_files), str(tb)],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    )
    proc = subprocess.run(["vvp", str(vvp_bin)], check=True, capture_output=True, text=True, timeout=15)
    return proc.stdout


@pytest.mark.skipif(not HAS_IVERILOG, reason="iverilog/vvp not installed")
def test_eco_chipyard_rtl_sim(tmp_path):
    rtl = [
        ROOT / "eco/chipyard/rtl/tl_xirang_bridge.sv",
        ROOT / "eco/chipyard/rtl/constellation_noc_adapter.sv",
    ]
    tb = """`timescale 1ns/1ps
module tb;
  logic clk = 0; always #5 clk = ~clk;
  logic rst_n = 0;
  logic tl_a_valid = 0, tl_a_ready, tl_a_corrupt = 0;
  logic [2:0] tl_a_opcode = 0, tl_a_param = 0;
  logic [1:0] tl_a_size = 2;
  logic [3:0] tl_a_source = 4'h5, tl_a_mask = 4'hF;
  logic [31:0] tl_a_address = 0, tl_a_data = 0;
  logic tl_d_valid, tl_d_ready = 1, tl_d_sink, tl_d_denied, tl_d_corrupt;
  logic [2:0] tl_d_opcode; logic [1:0] tl_d_param, tl_d_size; logic [3:0] tl_d_source; logic [31:0] tl_d_data;
  logic xr_req_valid, xr_req_write, xr_rsp_valid = 0, xr_rsp_ready, xr_rsp_err = 0;
  logic [31:0] xr_req_addr, xr_req_wdata, xr_rsp_rdata = 0; logic [3:0] xr_req_wstrb;
  logic [31:0] mem_reg = 0;

  tl_xirang_bridge dut(
    .clk(clk), .rst_n(rst_n),
    .tl_a_valid(tl_a_valid), .tl_a_ready(tl_a_ready), .tl_a_opcode(tl_a_opcode),
    .tl_a_param(tl_a_param), .tl_a_size(tl_a_size), .tl_a_source(tl_a_source),
    .tl_a_address(tl_a_address), .tl_a_mask(tl_a_mask), .tl_a_data(tl_a_data),
    .tl_a_corrupt(tl_a_corrupt),
    .tl_d_valid(tl_d_valid), .tl_d_ready(tl_d_ready), .tl_d_opcode(tl_d_opcode),
    .tl_d_param(tl_d_param), .tl_d_size(tl_d_size), .tl_d_source(tl_d_source),
    .tl_d_sink(tl_d_sink), .tl_d_denied(tl_d_denied), .tl_d_data(tl_d_data),
    .tl_d_corrupt(tl_d_corrupt),
    .xr_req_valid(xr_req_valid), .xr_req_ready(1'b1), .xr_req_write(xr_req_write),
    .xr_req_addr(xr_req_addr), .xr_req_wdata(xr_req_wdata), .xr_req_wstrb(xr_req_wstrb),
    .xr_rsp_valid(xr_rsp_valid), .xr_rsp_ready(xr_rsp_ready),
    .xr_rsp_rdata(xr_rsp_rdata), .xr_rsp_err(xr_rsp_err)
  );

  logic in_valid = 0, out_local_valid, out_east_valid, out_west_valid, out_north_valid, out_south_valid;
  logic [3:0] in_dst_x = 0, in_dst_y = 0; logic [31:0] in_flit = 0, out_flit;
  constellation_noc_adapter #(.X_ID(1), .Y_ID(1)) noc(
    .clk(clk), .rst_n(rst_n), .in_valid(in_valid),
    .in_dst_x(in_dst_x), .in_dst_y(in_dst_y), .in_flit(in_flit),
    .out_local_valid(out_local_valid), .out_east_valid(out_east_valid),
    .out_west_valid(out_west_valid), .out_north_valid(out_north_valid),
    .out_south_valid(out_south_valid), .out_flit(out_flit)
  );

  always @(posedge clk) begin
    xr_rsp_valid <= 1'b0;
    if (xr_req_valid) begin
      if (xr_req_write) mem_reg <= xr_req_wdata;
      else xr_rsp_rdata <= mem_reg;
      xr_rsp_valid <= 1'b1;
    end
  end

  initial begin
    #50000 $fatal(1, "CHIPYARD_TIMEOUT");
  end

  initial begin
    repeat (2) @(posedge clk); rst_n = 1;
    @(negedge clk);
    tl_a_valid = 1; tl_a_opcode = 0; tl_a_address = 32'h10; tl_a_data = 32'hCAFE_BEEF;
    @(posedge clk); #1;
    @(negedge clk); tl_a_valid = 0;
    wait(tl_d_valid);
    if (tl_d_denied !== 1'b0 || tl_d_source !== 4'h5) $fatal(1, "TL put failed");
    @(posedge clk);
    @(negedge clk);
    tl_a_valid = 1; tl_a_opcode = 4; tl_a_source = 4'h9;
    @(posedge clk); #1;
    @(negedge clk); tl_a_valid = 0;
    wait(tl_d_valid);
    if (tl_d_data !== 32'hCAFE_BEEF || tl_d_source !== 4'h9) $fatal(1, "TL get mismatch: %h", tl_d_data);
    @(negedge clk); in_valid = 1; in_dst_x = 4'd2; in_dst_y = 4'd1; in_flit = 32'h1234_5678;
    @(posedge clk); #1;
    if (!out_east_valid || out_flit !== 32'h1234_5678) $fatal(1, "NoC east route failed");
    @(negedge clk); in_dst_x = 4'd1; in_dst_y = 4'd1;
    @(posedge clk); #1;
    if (!out_local_valid) $fatal(1, "NoC local route failed");
    $display("CHIPYARD_OK"); $finish;
  end
endmodule
"""
    out = _run_sv_sim(tmp_path, rtl, tb)
    assert "CHIPYARD_OK" in out


@pytest.mark.skipif(not HAS_IVERILOG, reason="iverilog/vvp not installed")
def test_eco_litex_rtl_sim(tmp_path):
    rtl = [
        ROOT / "eco/litex/rtl/wb_xirang_bridge.sv",
        ROOT / "eco/litex/rtl/litex_csr_bank.sv",
    ]
    tb = """`timescale 1ns/1ps
module tb;
  logic clk = 0; always #5 clk = ~clk;
  logic rst_n = 0;
  logic wb_cyc = 0, wb_stb = 0, wb_we = 0, wb_ack, wb_err;
  logic [3:0] wb_sel = 4'hF;
  logic [31:0] wb_adr = 0, wb_dat_w = 0, wb_dat_r;
  logic xr_req_valid, xr_req_write, xr_rsp_valid = 0, xr_rsp_err = 0;
  logic [31:0] xr_req_addr, xr_req_wdata, xr_rsp_rdata = 0; logic [3:0] xr_req_wstrb;

  wb_xirang_bridge dut(
    .clk(clk), .rst_n(rst_n),
    .wb_cyc(wb_cyc), .wb_stb(wb_stb), .wb_we(wb_we), .wb_sel(wb_sel),
    .wb_adr(wb_adr), .wb_dat_w(wb_dat_w), .wb_dat_r(wb_dat_r),
    .wb_ack(wb_ack), .wb_err(wb_err),
    .xr_req_valid(xr_req_valid), .xr_req_ready(1'b1), .xr_req_write(xr_req_write),
    .xr_req_addr(xr_req_addr), .xr_req_wdata(xr_req_wdata), .xr_req_wstrb(xr_req_wstrb),
    .xr_rsp_valid(xr_rsp_valid), .xr_rsp_rdata(xr_rsp_rdata), .xr_rsp_err(xr_rsp_err)
  );
  logic csr_we; logic [3:0] csr_adr; logic [31:0] csr_dat_w, csr_dat_r;
  litex_csr_bank csr(.clk(clk), .rst_n(rst_n), .csr_we(csr_we), .csr_adr(csr_adr), .csr_dat_w(csr_dat_w), .csr_dat_r(csr_dat_r));
  assign csr_we = xr_req_valid && xr_req_write;
  assign csr_adr = xr_req_addr[5:2];
  assign csr_dat_w = xr_req_wdata;
  always @(posedge clk) begin
    xr_rsp_valid <= xr_req_valid;
    xr_rsp_rdata <= csr_dat_r;
  end

  initial begin
    #50000 $fatal(1, "LITEX_TIMEOUT");
  end

  initial begin
    repeat (2) @(posedge clk); rst_n = 1;
    @(negedge clk); wb_cyc = 1; wb_stb = 1; wb_we = 1; wb_adr = 32'h0C; wb_dat_w = 32'hDEAD_C0DE;
    wait(wb_ack); @(posedge clk);
    @(negedge clk); wb_cyc = 0; wb_stb = 0; wb_we = 0;
    @(posedge clk);
    @(negedge clk); wb_cyc = 1; wb_stb = 1; wb_we = 0; wb_adr = 32'h0C;
    wait(wb_ack); #1;
    if (wb_dat_r !== 32'hDEAD_C0DE || wb_err) $fatal(1, "LiteX WB read mismatch: %h", wb_dat_r);
    $display("LITEX_OK"); $finish;
  end
endmodule
"""
    out = _run_sv_sim(tmp_path, rtl, tb)
    assert "LITEX_OK" in out


@pytest.mark.skipif(not HAS_IVERILOG, reason="iverilog/vvp not installed")
def test_eco_opentitan_rtl_sim(tmp_path):
    rtl = [ROOT / "eco/opentitan/rtl/ot_tlul_comportable_bridge.sv"]
    tb = """`timescale 1ns/1ps
module tb;
  logic clk = 0; always #5 clk = ~clk;
  logic rst_n = 0;
  logic tl_a_valid = 0, tl_a_ready, tl_a_intg_chk = 0;
  logic [2:0] tl_a_opcode = 0;
  logic [31:0] tl_a_addr = 0, tl_a_data = 0;
  logic [3:0] tl_a_strb = 4'hF;
  logic tl_d_valid, tl_d_error; logic [31:0] tl_d_data;
  logic [1:0] alert_tx_p, alert_tx_n, alert_ack = 2'b00;
  ot_tlul_comportable_bridge dut(
    .clk(clk), .rst_n(rst_n),
    .tl_a_valid(tl_a_valid), .tl_a_ready(tl_a_ready), .tl_a_opcode(tl_a_opcode),
    .tl_a_addr(tl_a_addr), .tl_a_data(tl_a_data), .tl_a_strb(tl_a_strb),
    .tl_a_intg_chk(tl_a_intg_chk),
    .tl_d_valid(tl_d_valid), .tl_d_data(tl_d_data), .tl_d_error(tl_d_error),
    .alert_tx_p(alert_tx_p), .alert_tx_n(alert_tx_n), .alert_ack(alert_ack)
  );

  initial begin
    #50000 $fatal(1, "OPENTITAN_TIMEOUT");
  end

  initial begin
    repeat (2) @(posedge clk); rst_n = 1;
    @(negedge clk);
    tl_a_valid = 1; tl_a_opcode = 3'd0; tl_a_addr = 32'h04; tl_a_data = 32'hA5A5_5A5A;
    tl_a_intg_chk = (^tl_a_addr) ^ (^tl_a_data) ^ (^tl_a_opcode);
    @(posedge clk); #1;
    if (!tl_d_valid || tl_d_error || alert_tx_p !== 2'b00 || alert_tx_n !== 2'b11) $fatal(1, "OT write failed");
    @(negedge clk);
    tl_a_opcode = 3'd4; tl_a_addr = 32'h04; tl_a_data = 32'h0;
    tl_a_intg_chk = (^tl_a_addr) ^ (^tl_a_data) ^ (^tl_a_opcode);
    @(posedge clk); #1;
    if (!tl_d_valid || tl_d_error || tl_d_data !== 32'hA5A5_5A5A) $fatal(1, "OT read mismatch: %h", tl_d_data);
    @(negedge clk);
    tl_a_intg_chk = ~((^tl_a_addr) ^ (^tl_a_data) ^ (^tl_a_opcode));
    @(posedge clk); #1;
    if (!tl_d_error || alert_tx_p !== 2'b11 || alert_tx_n !== 2'b00) $fatal(1, "OT alert fault check failed");
    $display("OPENTITAN_OK"); $finish;
  end
endmodule
"""
    out = _run_sv_sim(tmp_path, rtl, tb)
    assert "OPENTITAN_OK" in out


@pytest.mark.skipif(not HAS_IVERILOG, reason="iverilog/vvp not installed")
def test_eco_pulp_rtl_sim(tmp_path):
    rtl = [
        ROOT / "eco/pulp/rtl/obi_regbus_bridge.sv",
        ROOT / "eco/pulp/rtl/floonoc_wide_router.sv",
    ]
    tb = """`timescale 1ns/1ps
module tb;
  logic clk = 0; always #5 clk = ~clk;
  logic rst_n = 0;
  logic obi_req = 0, obi_gnt, obi_we = 0, obi_rvalid, obi_err;
  logic [3:0] obi_be = 4'hF, obi_aid = 4'h3, obi_rid;
  logic [31:0] obi_addr = 0, obi_wdata = 0, obi_rdata;
  logic rb_valid, rb_ready = 1, rb_write, rb_error = 0;
  logic [31:0] rb_addr, rb_wdata, rb_rdata; logic [3:0] rb_wstrb;
  obi_regbus_bridge dut(
    .clk(clk), .rst_n(rst_n),
    .obi_req(obi_req), .obi_gnt(obi_gnt), .obi_we(obi_we), .obi_be(obi_be),
    .obi_addr(obi_addr), .obi_wdata(obi_wdata), .obi_aid(obi_aid),
    .obi_rvalid(obi_rvalid), .obi_rdata(obi_rdata), .obi_rid(obi_rid), .obi_err(obi_err),
    .rb_valid(rb_valid), .rb_ready(rb_ready), .rb_write(rb_write),
    .rb_addr(rb_addr), .rb_wdata(rb_wdata), .rb_wstrb(rb_wstrb),
    .rb_rdata(rb_rdata), .rb_error(rb_error)
  );

  logic wide_valid = 0, local_valid, hop_valid;
  logic [3:0] dst_x = 0, dst_y = 0; logic [255:0] wide_data = 0, out_data;
  floonoc_wide_router #(.X_ID(1), .Y_ID(1)) noc(
    .clk(clk), .rst_n(rst_n), .wide_valid(wide_valid),
    .dst_x(dst_x), .dst_y(dst_y), .wide_data(wide_data),
    .local_valid(local_valid), .hop_valid(hop_valid), .out_data(out_data)
  );

  logic [31:0] reg_q = 0;
  assign rb_rdata = reg_q;
  always @(posedge clk) if (rb_valid && rb_ready && rb_write) reg_q <= rb_wdata;

  initial begin
    #50000 $fatal(1, "PULP_TIMEOUT");
  end

  initial begin
    repeat (2) @(posedge clk); rst_n = 1;
    @(negedge clk); obi_req = 1; obi_we = 1; obi_addr = 32'h20; obi_wdata = 32'h1357_2468; obi_aid = 4'h7;
    @(posedge clk); #1;
    if (!obi_rvalid || obi_rid !== 4'h7 || obi_err) $fatal(1, "OBI write failed");
    @(negedge clk); obi_we = 0; obi_aid = 4'hA;
    @(posedge clk); #1;
    if (!obi_rvalid || obi_rdata !== 32'h1357_2468 || obi_rid !== 4'hA) $fatal(1, "OBI read mismatch: %h", obi_rdata);
    @(negedge clk); obi_req = 0; wide_valid = 1; dst_x = 4'd1; dst_y = 4'd1; wide_data = 256'hCAFE;
    @(posedge clk); #1;
    if (!local_valid || hop_valid || out_data !== 256'hCAFE) $fatal(1, "FlooNoC local failed");
    @(negedge clk); dst_x = 4'd2;
    @(posedge clk); #1;
    if (local_valid || !hop_valid) $fatal(1, "FlooNoC hop failed");
    $display("PULP_OK"); $finish;
  end
endmodule
"""
    out = _run_sv_sim(tmp_path, rtl, tb)
    assert "PULP_OK" in out
