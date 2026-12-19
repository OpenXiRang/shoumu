"""External SPICE & LVS driver protocols (ngspice/Xyce, klayout/netgen)."""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True, slots=True)
class DriverSpec:
    name: str
    binary: str
    version_flag: str = "--version"


class SpiceRunner(Protocol):
    spec: DriverSpec

    def run(self, deck: Path, workdir: Path, timeout_s: int = 120) -> tuple[int, str]: ...


class LvsRunner(Protocol):
    spec: DriverSpec

    def verify(self, gds: Path, cdl: Path, top: str, report: Path) -> tuple[int, str]: ...


class NgspiceRunner:
    def __init__(self, binary: str = "ngspice") -> None:
        self.spec = DriverSpec(name="ngspice", binary=binary)

    def available(self) -> bool:
        return shutil.which(self.spec.binary) is not None

    def run(self, deck: Path, workdir: Path, timeout_s: int = 120) -> tuple[int, str]:
        if not self.available():
            return (127, "ngspice binary not found")
        proc = subprocess.run(
            [self.spec.binary, "-b", str(deck)],
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        return (proc.returncode, proc.stdout + proc.stderr)


class KlayoutLvsRunner:
    def __init__(self, deck_py: Path, runner_py: Path | None = None) -> None:
        self.spec = DriverSpec(name="klayout-lvs", binary="python3")
        self.deck_py = deck_py
        self.runner_py = runner_py or Path("/OpenROAD-flow-scripts/flow/util/klayout_lvs.py")

    def verify(self, gds: Path, cdl: Path, top: str, report: Path) -> tuple[int, str]:
        if not self.runner_py.exists():
            return (127, f"missing {self.runner_py}")
        proc = subprocess.run(
            [
                "python3", str(self.runner_py),
                "--deck", str(self.deck_py),
                "--in-gds", str(gds),
                "--cdl-file", str(cdl),
                "--top-cell", top,
                "--report-file", str(report),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        return (proc.returncode, proc.stdout + proc.stderr)
