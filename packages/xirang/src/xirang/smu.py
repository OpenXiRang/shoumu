"""ShouMu (寿木 / smu) multi-language SoC SDK CLI."""
from __future__ import annotations

import argparse
from importlib.metadata import PackageNotFoundError, version as pkg_version
import io
import pathlib
import sys
import tarfile

import yaml
from xirang_area.price import annotate
import xirang_out.export  # noqa: F401
from xirang_out.chip import devices
from xirang_out.dts import _irq_map
from xirang_out.target import Ctx, check, pick
from xirang_core.resolve import resolve
from xirang_out import kconf
from xirang_ws import find, manifest as wsman


def _ver() -> str:
    try:
        return pkg_version("xirang")
    except PackageNotFoundError:
        return "0.3.0"


def _resolve_ctx(args: argparse.Namespace) -> Ctx:
    search = find.roots(args.path)
    cli: dict[str, object] = {}
    for kv in getattr(args, "set", None) or []:
        k, _, v = kv.partition("=")
        cli[k] = yaml.safe_load(v)
    ws = wsman.find(search)
    res = resolve(args.top, search, cli=cli, ws=ws)
    pkgs = find.load_all(search)
    if getattr(args, "preset", None):
        kconf.apply_preset(res, pkgs, args.preset)
    annotate(res, pkgs, lenient=True)
    return Ctx(
        res=res,
        pkgs=pkgs,
        build=pathlib.Path("build").resolve(),
        out=pathlib.Path(args.out) if getattr(args, "out", None) else None,
    )


def _cmd_info(args: argparse.Namespace) -> int:
    ctx = _resolve_ctx(args)
    plic, _ = _irq_map(ctx)
    print(f"SoC: {ctx.res.top} (bus={ctx.res.bus}, irq={plic or 'none'})")
    for d in devices(ctx):
        addr_s = f"{d.addr:#010x}" if d.addr is not None else "-"
        print(f"  {d.name:16s} {d.of:10s} {addr_s} size={d.size:#x}")
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    ctx = _resolve_ctx(args)
    t = pick(args.format)
    check(t, ctx)
    data = t.render(ctx)
    out = pathlib.Path(args.out) if args.out else (
        pathlib.Path(f"{ctx.res.top}{t.ext}") if isinstance(data, bytes) else None
    )
    if out is None:
        sys.stdout.write(str(data))
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data if isinstance(data, bytes) else str(data).encode("utf-8"))
        print(out)
    return 0


def _cmd_unpack(args: argparse.Namespace) -> int:
    ctx = _resolve_ctx(args)
    t = pick("shoumu")
    check(t, ctx)
    raw = t.render(ctx)
    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
        tf.extractall(out_dir, filter="data")
    print(out_dir / f"{ctx.res.top.replace('-', '_')}_bsp")
    return 0


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("top", help="Top-level SoC package name")
    p.add_argument("-D", "-s", "--set", action="append", default=[], help="Override knob (key=val)")
    p.add_argument("--preset", help="Apply Kconfig preset")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="smu", description="ShouMu (寿木) multi-language SoC SDK CLI")
    ap.add_argument("--version", action="version", version=f"shoumu {_ver()} (xirang {_ver()})")
    ap.add_argument("-p", "--path", action="append", help="Package search root")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="Show flattened SoC address map and IRQ controller")
    _add_common(p_info)
    p_info.set_defaults(fn=_cmd_info)

    p_exp = sub.add_parser("export", help="Export ShouMu SDK or single target format")
    _add_common(p_exp)
    p_exp.add_argument("-f", "--format", default="shoumu",
                       help="Export format (shoumu/dts/svd/h/ld/datasheet)")
    p_exp.add_argument("-o", "--out", help="Output file path")
    p_exp.set_defaults(fn=_cmd_export)

    p_unp = sub.add_parser("unpack", help="Export and unpack ShouMu SDK bundle to directory")
    _add_common(p_unp)
    p_unp.add_argument("-o", "--out", default=".", help="Destination directory")
    p_unp.set_defaults(fn=_cmd_unpack)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
