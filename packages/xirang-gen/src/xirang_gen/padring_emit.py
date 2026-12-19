"""Declarative 4-side padring Verilog & DEF anchor emitter."""
from __future__ import annotations

from xirang_core.ams_model import PadSlotIR


def emit_padring_sv(top: str, pads: list[PadSlotIR]) -> str:
    ports: list[str] = []
    body: list[str] = []
    for p in pads:
        if p.direction == "input":
            ports.append(f"  input  wire pad_{p.name}")
        elif p.direction == "output":
            ports.append(f"  output wire pad_{p.name}")
        elif p.direction in {"bidir", "analog"}:
            ports.append(f"  inout  wire pad_{p.name}")
        body.append(f"  // slot {p.side}: {p.name} ({p.direction}, {p.domain}, {p.drive_ma}mA)")
    body.append("  // auto-instances: 4x Corner, Filler, PowerCut, SealRing, mkBoundaryScanRing")
    return f"module {top}_padring (\n" + ",\n".join(ports) + "\n);\n" + "\n".join(body) + "\nendmodule\n"


def emit_padring_def(top: str, pads: list[PadSlotIR], die_w_um: int = 1000, die_h_um: int = 1000) -> str:
    lines = [
        "VERSION 5.8 ;",
        f"DESIGN {top}_padring ;",
        "UNITS DISTANCE MICRONS 1000 ;",
        f"DIEAREA ( 0 0 ) ( {die_w_um * 1000} {die_h_um * 1000} ) ;",
        f"PINS {len(pads)} ;",
    ]
    for i, p in enumerate(pads):
        orient = {"north": "N", "south": "S", "east": "E", "west": "W"}.get(p.side, "N")
        coord = (i + 1) * 20000
        lines.append(f"- {p.name} + NET {p.name} + PLACED ( {coord} 0 ) {orient} ;")
    lines.append("END PINS")
    lines.append("END DESIGN")
    return "\n".join(lines) + "\n"
