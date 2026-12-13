"""ShouMu（寿木）SDK 同源导出端到端校验与 C 语法编译测试。"""
import io
import json
import pathlib
import shutil
import subprocess
import tarfile
import xml.etree.ElementTree as ET

from xirang_core.manifest import Pkg
from xirang_core.model import Instance, Resolved
from xirang_out.bsp import to_shoumu
from xirang_out.target import Ctx
import yaml


def _mk_pkg(d: pathlib.Path, ip: dict, regmap: dict | None = None) -> Pkg:
    d.mkdir(parents=True, exist_ok=True)
    (d / "ip.yaml").write_text(yaml.safe_dump(ip, sort_keys=False), encoding="utf-8")
    if regmap is not None:
        (d / "regmap.yaml").write_text(yaml.safe_dump(regmap, sort_keys=False), encoding="utf-8")
    return Pkg(d)


def test_shoumu_bundle_end_to_end_and_gcc_compile(tmp_path):
    sram = _mk_pkg(tmp_path / "sram", {
        "name": "sram", "version": "0.1.0", "spec": "2.0", "kind": "ip", "layer": "L4",
        "params": {"words": {"type": "int", "default": 1024}},
        "dt": {"node": "memory"},
    })
    plic = _mk_pkg(tmp_path / "plic", {
        "name": "plic", "version": "0.1.0", "spec": "2.0", "kind": "ip", "layer": "L4",
        "dt": {"compatible": ["riscv,plic0"]},
    })
    uart = _mk_pkg(tmp_path / "uart", {
        "name": "uart", "version": "0.1.0", "spec": "2.0", "kind": "ip", "layer": "L4",
        "dt": {"node": "serial", "compatible": ["ns16550a"]},
    }, regmap={
        "ip": "uart",
        "base": 0x10000000,
        "size": 0x100,
        "regs": [
            {"name": "ctrl", "offset": 0x0, "width": 32, "fields": [
                {"name": "en", "bits": "0:0", "sw": "rw", "reset": 0},
                {"name": "tx_empty", "bits": "1:1", "sw": "r", "reset": 1},
            ]},
        ],
    })
    soc = _mk_pkg(tmp_path / "soc_demo", {
        "name": "soc-demo", "version": "0.1.0", "spec": "2.0", "layer": "L6", "bus": "apb4",
        "connect": [{"from": "uart0.irq", "to": "plic0.src[3]"}],
    })
    pkgs = {"sram": sram, "plic": plic, "uart": uart, "soc-demo": soc}
    res = Resolved(
        top="soc-demo",
        bus="apb4",
        instances=[
            Instance(name="mem0", of="sram", values={}, addr=0x80000000),
            Instance(name="plic0", of="plic", values={}, addr=0x0C000000),
            Instance(name="uart0", of="uart", values={}, addr=0x10000000),
        ],
    )
    ctx = Ctx(res=res, pkgs=pkgs)
    raw = to_shoumu(ctx)

    extract = tmp_path / "extracted"
    extract.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
        tf.extractall(extract)

    root = extract / "soc_demo_bsp"
    for rel in (
        "manifest.json", "include/soc.h", "include/soc_irqs.h",
        "dts/soc.dts", "svd/soc.svd", "ld/soc.ld",
        "rust/Cargo.toml", "rust/build.rs", "rust/src/lib.rs",
        "zig/build.zig", "zig/src/root.zig", "linux/soc_defconfig",
    ):
        assert (root / rel).is_file(), f"missing {rel}"

    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["sdk"] == "shoumu"
    assert manifest["langs"] == ["c", "rust", "zig", "dts"]

    svd_root = ET.fromstring((root / "svd/soc.svd").read_text(encoding="utf-8"))
    periphs = svd_root.findall("./peripherals/peripheral")
    assert any(p.findtext("name") == "UART0" for p in periphs)

    irqs_h = (root / "include/soc_irqs.h").read_text(encoding="utf-8")
    assert "UART0_IRQ_0 3U" in irqs_h
    assert "CONFIG_SERIAL_8250=y" in (root / "linux/soc_defconfig").read_text(encoding="utf-8")
    assert "uart0_base" in (root / "zig/src/root.zig").read_text(encoding="utf-8")

    if gcc := shutil.which("gcc"):
        smoke = tmp_path / "smoke.c"
        smoke.write_text(
            '#include "soc.h"\n#include "soc_irqs.h"\n'
            "int main(void) { return (int)(UART0_IRQ_0 - 3U); }\n",
            encoding="utf-8",
        )
        subprocess.run(
            [gcc, "-Wall", "-Werror", "-fsyntax-only", f"-I{root / 'include'}", str(smoke)],
            check=True,
        )
