"""XR-TECH-003 four-way port parity checker across RTL (.v), Liberty (.lib), LEF (.lef), SPICE (.sp)."""
from __future__ import annotations

import re


def parse_verilog_ports(text: str) -> set[str]:
    m = re.search(r"\bmodule\s+\w+\s*\((.*?)\)\s*;", text, re.S)
    if not m:
        return set()
    ports: set[str] = set()
    for tok in m.group(1).split(","):
        tok = tok.strip()
        if not tok:
            continue
        name = re.split(r"\s+", tok)[-1].strip()
        if name:
            ports.add(name)
    return ports


def parse_liberty_pins(text: str) -> set[str]:
    return set(re.findall(r'\b(?:pg_pin|pin)\s*\(\s*"?([A-Za-z_][A-Za-z0-9_]*)"?\s*\)', text))


def parse_lef_pins(text: str) -> set[str]:
    return set(re.findall(r"^\s*PIN\s+([A-Za-z_][A-Za-z0-9_]*)\s*$", text, re.M))


def parse_spice_ports(text: str) -> set[str]:
    m = re.search(r"^\s*\.subckt\s+\S+\s+(.+)$", text, re.I | re.M)
    if not m:
        return set()
    return {t.strip() for t in m.group(1).split() if t.strip()}


def check_macro_parity(
    rtl_v: str,
    lib_txt: str,
    lef_txt: str,
    spice_txt: str,
    pg_pins: set[str] | None = None,
) -> list[str]:
    """Verify XR-TECH-003 4-way port parity (adding VDD/VSS pg_pins for physical/SPICE views)."""
    pg = pg_pins or {"VDD", "VSS"}
    v_ports = parse_verilog_ports(rtl_v)
    expected_phys = v_ports | pg
    l_ports = parse_liberty_pins(lib_txt)
    f_ports = parse_lef_pins(lef_txt)
    s_ports = parse_spice_ports(spice_txt)
    errs: list[str] = []
    for view, got in (("liberty", l_ports), ("lef", f_ports), ("spice", s_ports)):
        if got != expected_phys:
            miss = sorted(expected_phys - got)
            extra = sorted(got - expected_phys)
            errs.append(f"XR-TECH-003 {view} mismatch: missing={miss} extra={extra}")
    return errs
