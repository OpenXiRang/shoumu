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
def test_shoumu_multi_ip_cross_gcc_dtc_and_rustc(tmp_path):
    sram = _mk_pkg(tmp_path / "sram", {
        "name": "sram", "version": "0.1.0", "spec": "2.0", "kind": "ip", "layer": "L4",
        "params": {"words": {"type": "int", "default": 4096}},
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
        "ip": "uart", "base": 0x10000000, "size": 0x100,
        "regs": [{"name": "ctrl", "offset": 0x0, "width": 32, "fields": [
            {"name": "en", "bits": "0:0", "sw": "rw", "reset": 0},
        ]}],
    })
    gpio = _mk_pkg(tmp_path / "gpio", {
        "name": "gpio", "version": "0.1.0", "spec": "2.0", "kind": "ip", "layer": "L4",
        "dt": {"compatible": ["sifive,gpio0"]},
    }, regmap={
        "ip": "gpio", "base": 0x10010000, "size": 0x100,
        "regs": [{"name": "data", "offset": 0x0, "width": 32, "fields": [
            {"name": "out", "bits": "31:0", "sw": "rw", "reset": 0},
        ]}],
    })
    timer = _mk_pkg(tmp_path / "timer", {
        "name": "timer", "version": "0.1.0", "spec": "2.0", "kind": "ip", "layer": "L4",
        "dt": {"compatible": ["riscv,clint0"]},
    }, regmap={
        "ip": "timer", "base": 0x10020000, "size": 0x100,
        "regs": [{"name": "cnt", "offset": 0x0, "width": 32, "fields": [
            {"name": "val", "bits": "31:0", "sw": "r", "reset": 0},
        ]}],
    })
    soc = _mk_pkg(tmp_path / "soc_mcu", {
        "name": "soc-mcu", "version": "0.1.0", "spec": "2.0", "layer": "L6", "bus": "apb4",
        "connect": [
            {"from": "uart0.irq", "to": "plic0.src[1]"},
            {"from": "gpio0.irq", "to": "plic0.src[2]"},
            {"from": "timer0.irq", "to": "plic0.src[3]"},
        ],
    })
    pkgs = {"sram": sram, "plic": plic, "uart": uart, "gpio": gpio, "timer": timer, "soc-mcu": soc}
    res = Resolved(
        top="soc-mcu",
        bus="apb4",
        instances=[
            Instance(name="mem0", of="sram", values={}, addr=0x80000000),
            Instance(name="plic0", of="plic", values={}, addr=0x0C000000),
            Instance(name="uart0", of="uart", values={}, addr=0x10000000),
            Instance(name="gpio0", of="gpio", values={}, addr=0x10010000),
            Instance(name="timer0", of="timer", values={}, addr=0x10020000),
        ],
    )
    raw = to_shoumu(Ctx(res=res, pkgs=pkgs))
    extract = tmp_path / "extract"
    extract.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
        tf.extractall(extract)
    root = extract / "soc_mcu_bsp"
    for h in ("soc.h", "soc_irqs.h", "uart.h", "gpio.h", "timer.h"):
        assert (root / "include" / h).is_file(), f"missing {h}"

    drv_c = tmp_path / "drv.c"
    drv_c.write_text(
        '#include "soc.h"\n'
        '#include "soc_irqs.h"\n'
        "unsigned long drv_irqs(void) { return UART0_IRQ_0 + GPIO0_IRQ_0 + TIMER0_IRQ_0; }\n",
        encoding="utf-8",
    )
    if gcc := shutil.which("gcc"):
        host_obj = tmp_path / "drv_host.o"
        subprocess.run(
            [gcc, "-Wall", "-Werror", "-c", f"-I{root / 'include'}", str(drv_c), "-o", str(host_obj)],
            check=True,
        )
        assert host_obj.stat().st_size > 0

    rv_gcc = shutil.which("riscv64-linux-musl-gcc") or "/opt/riscv64-linux-musl-cross/bin/riscv64-linux-musl-gcc"
    if pathlib.Path(rv_gcc).is_file():
        rv_obj = tmp_path / "drv_rv64.o"
        subprocess.run(
            [rv_gcc, "-Wall", "-Werror", "-c", f"-I{root / 'include'}", str(drv_c), "-o", str(rv_obj)],
            check=True,
        )
        assert rv_obj.read_bytes()[:4] == b"\x7fELF"

    if dtc := shutil.which("dtc"):
        dtb = tmp_path / "soc.dtb"
        subprocess.run(
            [dtc, "-I", "dts", "-O", "dtb", "-o", str(dtb), str(root / "dts/soc.dts")],
            check=True,
            capture_output=True,
            text=True,
        )
        assert dtb.read_bytes()[:4] == b"\xd0\x0d\xfe\xed"

    if rustc := shutil.which("rustc"):
        out_dir = tmp_path / "rust_out"
        out_dir.mkdir()
        (out_dir / "lib.rs").write_text("pub const UART0_BASE: u32 = 0x1000_0000;\n", encoding="utf-8")
        rlib = tmp_path / "libsoc_mcu_pac.rlib"
        subprocess.run(
            [rustc, "--crate-type", "lib", "--edition", "2021", str(root / "rust/src/lib.rs"), "-o", str(rlib)],
            env={**shutil.os.environ, "OUT_DIR": str(out_dir)},
            check=True,
        )
        assert rlib.is_file()

    zig = shutil.which("zig") or str(pathlib.Path.home() / ".local/bin/zig")
    if pathlib.Path(zig).is_file():
        for zf in (root / "zig/src/root.zig", root / "zig/build.zig"):
            subprocess.run([zig, "ast-check", str(zf)], check=True)
