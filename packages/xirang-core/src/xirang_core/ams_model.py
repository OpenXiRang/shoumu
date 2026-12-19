"""Frozen AMS, clock/power domain, padring, and solved snapshot value objects."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class MacroViews:
    name: str
    rtl: str
    behav_rnm: str
    liberty: str
    lef: str
    gds: str
    spice: str

    def required_paths(self) -> tuple[str, ...]:
        return (self.rtl, self.behav_rnm, self.liberty, self.lef, self.gds, self.spice)


@dataclass(frozen=True, slots=True)
class ClockDomainIR:
    name: str
    freq_mhz: float
    parent: str | None = None
    divide_by: int = 1
    multiply_by: int = 1
    async_group: str = ""


@dataclass(frozen=True, slots=True)
class PowerDomainIR:
    name: str
    vdd_mv: int
    switchable: bool = False
    isolation_clamp: str = "0"
    retention: bool = False


@dataclass(frozen=True, slots=True)
class PadSlotIR:
    name: str
    side: str  # north | south | east | west
    direction: str  # input | output | bidir | power | ground | analog
    domain: str = "IO_VDD_3V3"
    drive_ma: int = 8
    diff_pair: str | None = None


@dataclass(frozen=True, slots=True)
class SolvedSnapshot:
    chip: str
    clocks: tuple[ClockDomainIR, ...] = ()
    powers: tuple[PowerDomainIR, ...] = ()
    pads: tuple[PadSlotIR, ...] = ()
    adapters: tuple[dict[str, object], ...] = ()
    reg_base_map: dict[str, int] = field(default_factory=dict)
