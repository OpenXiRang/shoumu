"""Standalone CLI tests for ShouMu (smu / shoumu) without requiring xirang."""
from __future__ import annotations

import pathlib

from shoumu import LoopbackTransport, RegField, SymbolicProbe
from shoumu.cli import main as smu_main


def test_smu_backends_and_probe_cli(capsys) -> None:
    assert smu_main(["backends"]) == 0
    out = capsys.readouterr().out
    assert "tock-registers" in out
    assert "cpp-constexpr" in out
    assert "zig-mmio" in out

    assert smu_main(["probe", "dump"]) == 0
    assert "uart0.ctrl = 0x" in capsys.readouterr().out

    assert smu_main(["probe", "read", "uart0.ctrl"]) == 0
    assert "uart0.ctrl = 0x" in capsys.readouterr().out

    assert smu_main(["probe", "write", "uart0.ctrl.en=0"]) == 0
    assert "0x00000000" in capsys.readouterr().out

    assert smu_main(["probe", "ber", "--bits", "100000"]) == 0
    assert "ber_upper_bound" in capsys.readouterr().out

    assert smu_main(["probe", "mbist"]) == 0
    assert "PASS" in capsys.readouterr().out


def test_smu_gen_targets(tmp_path: pathlib.Path) -> None:
    for target in ("embassy-rs", "linux-drv", "zephyr-drv", "qemu-dev", "renode-cs", "verilator-dpi"):
        out_dir = tmp_path / target
        assert smu_main(["gen", "--target", target, "--name", "DemoUart", "--with-tests", "-o", str(out_dir)]) == 0
        assert any(out_dir.iterdir())


def test_probe_safe_w1c_preserves_neighbor_irq() -> None:
    rmap = {
        "uart0.ctrl": (0x1000, {"en": RegField("en", 0, 1, "rw"), "irq": RegField("irq", 2, 1, "w1c")}),
    }
    with LoopbackTransport({0x1000: 0x5}) as tp:
        pr = SymbolicProbe(tp, rmap)
        nxt = pr.write_field("uart0.ctrl", "en", 0)
        assert nxt == 0x0
