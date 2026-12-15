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
from xirang_out.chip import devices
from xirang_out.dts import _irq_map
from xirang_out.shoumu import (
    DEFAULT_RUST_BACKEND,
    from_cmsis_svd,
    from_json,
    from_regmap_yaml,
    from_xirang_ctx,
    get_backend,
    list_backends,
    render_bundle,
    render_datasheet,
    render_ld,
    render_tests,
)
from xirang_out.target import Ctx
from xirang_core.resolve import resolve
from xirang_out import kconf
from xirang_ws import find, manifest as wsman


def _ver() -> str:
    try:
        return pkg_version("xirang")
    except PackageNotFoundError:
        return "0.4.0"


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


def _cmd_backends(_args: argparse.Namespace) -> int:
    for b in list_backends():
        tag = " [default rust]" if b.name == DEFAULT_RUST_BACKEND else ""
        print(f"{b.name:18s} {b.language:6s} {b.ext:8s} {b.desc}{tag}")
    return 0


def _cmd_info(args: argparse.Namespace) -> int:
    ctx = _resolve_ctx(args)
    plic, _ = _irq_map(ctx)
    print(f"SoC: {ctx.res.top} (bus={ctx.res.bus}, irq={plic or 'none'})")
    for d in devices(ctx):
        addr_s = f"{d.addr:#010x}" if d.addr is not None else "-"
        print(f"  {d.name:16s} {d.of:10s} {addr_s} size={d.size:#x}")
    return 0


def _write_text_or_stdout(text: str, out: pathlib.Path | None) -> None:
    if out is None:
        sys.stdout.write(text)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
        print(out)


def _cmd_export(args: argparse.Namespace) -> int:
    ctx = _resolve_ctx(args)
    if getattr(args, "all", False):
        soc = from_xirang_ctx(ctx)
        out_dir = pathlib.Path(args.out or f"{ctx.res.top}_shoumu")
        out_dir.mkdir(parents=True, exist_ok=True)
        slug = soc.name.replace("-", "_")
        for b in list_backends():
            dst = out_dir / f"{slug}_{b.name.replace('-', '_')}{b.ext}"
            dst.write_text(b.render(soc), encoding="utf-8", newline="\n")
            if getattr(args, "with_tests", False):
                paired = render_tests(soc, b.name, dst.name)
                if paired is not None:
                    tsuf, tbody = paired
                    (out_dir / f"{dst.stem}{tsuf}").write_text(tbody, encoding="utf-8", newline="\n")
        print(out_dir)
        return 0

    bname = getattr(args, "backend", None)
    if bname:
        soc = from_xirang_ctx(ctx)
        b = get_backend(bname)
        out_p = pathlib.Path(args.out) if args.out else None
        _write_text_or_stdout(b.render(soc), out_p)
        if getattr(args, "with_tests", False) and out_p is not None:
            paired = render_tests(soc, b.name, out_p.name)
            if paired is not None:
                tsuf, tbody = paired
                _write_text_or_stdout(tbody, out_p.with_name(f"{out_p.stem}{tsuf}"))
        return 0

    fmt = args.format
    if fmt in ("shoumu", "bundle"):
        data = render_bundle(ctx)
        out = pathlib.Path(args.out) if args.out else pathlib.Path(f"{ctx.res.top}.tar.gz")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        print(out)
        return 0
    if fmt == "ld":
        _write_text_or_stdout(render_ld(ctx), pathlib.Path(args.out) if args.out else None)
        return 0
    if fmt == "datasheet":
        _write_text_or_stdout(render_datasheet(ctx), pathlib.Path(args.out) if args.out else None)
        return 0
    soc = from_xirang_ctx(ctx)
    b = get_backend(fmt)
    out_p = pathlib.Path(args.out) if args.out else None
    _write_text_or_stdout(b.render(soc), out_p)
    if getattr(args, "with_tests", False) and out_p is not None:
        paired = render_tests(soc, b.name, out_p.name)
        if paired is not None:
            tsuf, tbody = paired
            _write_text_or_stdout(tbody, out_p.with_name(f"{out_p.stem}{tsuf}"))
    return 0


def _cmd_convert(args: argparse.Namespace) -> int:
    raw = pathlib.Path(args.input).read_text(encoding="utf-8")
    src = args.src_format
    if src == "auto":
        suf = pathlib.Path(args.input).suffix.lower()
        src = {".svd": "svd", ".xml": "svd", ".json": "json"}.get(suf, "yaml")
    if src == "svd":
        soc = from_cmsis_svd(raw)
    elif src == "json":
        soc = from_json(raw)
    else:
        soc = from_regmap_yaml(raw, name=pathlib.Path(args.input).stem)
    b = get_backend(args.backend)
    out_p = pathlib.Path(args.out) if args.out else None
    _write_text_or_stdout(b.render(soc), out_p)
    if getattr(args, "with_tests", False) and out_p is not None:
        paired = render_tests(soc, b.name, out_p.name)
        if paired is not None:
            tsuf, tbody = paired
            _write_text_or_stdout(tbody, out_p.with_name(f"{out_p.stem}{tsuf}"))
    return 0


def _cmd_unpack(args: argparse.Namespace) -> int:
    ctx = _resolve_ctx(args)
    raw = render_bundle(ctx)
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

    p_bk = sub.add_parser("backends", help="List registered ShouMu code generation backends")
    p_bk.set_defaults(fn=_cmd_backends)

    p_info = sub.add_parser("info", help="Show flattened SoC address map and IRQ controller")
    _add_common(p_info)
    p_info.set_defaults(fn=_cmd_info)

    p_exp = sub.add_parser("export", help="Export ShouMu SDK, legacy target format, or backend output")
    _add_common(p_exp)
    p_exp.add_argument("-f", "--format", default="shoumu",
                       help="Export format (shoumu/dts/svd/h/ld/datasheet)")
    p_exp.add_argument("-b", "--backend", help="ShouMu backend (e.g. tock-registers, svd2rust, c-struct, zig-mmio)")
    p_exp.add_argument("--all", action="store_true", help="Export every registered ShouMu backend to --out directory")
    p_exp.add_argument("--with-tests", action="store_true", help="Co-emit paired unit/formal verification files")
    p_exp.add_argument("-o", "--out", help="Output file or directory path")
    p_exp.set_defaults(fn=_cmd_export)

    p_conv = sub.add_parser("convert", help="Convert SVD/JSON-IR/YAML regmap to any ShouMu backend")
    p_conv.add_argument("input", help="Input .svd, .json, or .yaml file")
    p_conv.add_argument("--from", dest="src_format", default="auto", choices=("auto", "svd", "json", "yaml"),
                        help="Input format (default: auto by extension)")
    p_conv.add_argument("-b", "--backend", default=DEFAULT_RUST_BACKEND,
                        help=f"Target ShouMu backend (default: {DEFAULT_RUST_BACKEND})")
    p_conv.add_argument("--with-tests", action="store_true", help="Co-emit paired unit/formal verification file")
    p_conv.add_argument("-o", "--out", help="Output file path")
    p_conv.set_defaults(fn=_cmd_convert)

    p_unp = sub.add_parser("unpack", help="Export and unpack ShouMu SDK bundle to directory")
    _add_common(p_unp)
    p_unp.add_argument("-o", "--out", default=".", help="Destination directory")
    p_unp.set_defaults(fn=_cmd_unpack)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
