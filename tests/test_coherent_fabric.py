"""Tests for multi-protocol coherent Diplomacy negotiation and BSV fabric synthesis."""
from __future__ import annotations

from xirang_solve.coherent_fabric import emit_fabric_bsv, negotiate_coherent_fabric
from xirang_solve.diplomacy_fp import BusSpec, synthesize_adapter


def test_acelite_to_coh_and_qos_adapter():
    dma = BusSpec(aw=32, dw=64, id_w=4, max_burst=16, clk_id="io_clk", protocol="acelite", coherent=False, qos_w=4)
    hub = BusSpec(aw=40, dw=128, id_w=6, max_burst=8, clk_id="core_clk", protocol="coh", coherent=True, qos_w=4, atomic_cap="amocas")
    plan = synthesize_adapter("eth->hub", dma, hub)
    assert "mkBusAsyncBridge(io_clk->core_clk)" in plan.insert
    assert "mkWidthConv(64,128)" in plan.insert
    assert "mkBurstSplit(" in " ".join(plan.insert)
    assert "mkAceLiteToCohBridge" in plan.insert
    assert "mkQosArbiter(w=4)" in plan.insert


def test_negotiate_coherent_fabric_and_emit_bsv():
    c0 = BusSpec(aw=40, dw=64, id_w=4, max_burst=8, clk_id="core_clk", protocol="coh", coherent=True, qos_w=4, atomic_cap="amocas")
    c1 = BusSpec(aw=40, dw=64, id_w=4, max_burst=8, clk_id="core_clk", protocol="coh", coherent=True, qos_w=4, atomic_cap="amo")
    dma = BusSpec(aw=40, dw=128, id_w=4, max_burst=16, clk_id="io_clk", protocol="acelite", coherent=False, qos_w=4)
    l2 = BusSpec(aw=40, dw=128, id_w=4, max_burst=8, clk_id="core_clk", protocol="coh", coherent=True, qos_w=4, atomic_cap="amocas")
    dram = BusSpec(aw=40, dw=128, id_w=6, max_burst=8, clk_id="ddr_clk", protocol="axi4", coherent=False, qos_w=4)
    apb = BusSpec(aw=32, dw=32, id_w=0, max_burst=1, clk_id="pclk", protocol="apb4", coherent=False)

    plan = negotiate_coherent_fabric([c0, c1], [dma], l2, [apb], [dram])
    assert plan.hub_masters == 3
    assert plan.atomic_cap == "amocas"
    assert plan.qos_enabled is True
    assert plan.hub_spec.id_w == 6

    bsv = emit_fabric_bsv("FlagshipFabric", plan, sets=32, ways=4)
    assert "package FlagshipFabric;" in bsv
    assert "mkCohL2Hub" in bsv
    assert "mkAceLiteToCohBridge" in bsv
    assert "swmrOk" in bsv
