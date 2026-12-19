"""Context-managed silicon probe transports (OpenOCD TCL, UART rescue, loopback sim)."""
from __future__ import annotations

from types import TracebackType
from typing import Protocol


class ProbeTransport(Protocol):
    def __enter__(self) -> ProbeTransport: ...
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...
    def read32(self, addr: int) -> int: ...
    def write32(self, addr: int, value: int) -> None: ...


class LoopbackSimTransport:
    """Deterministic in-memory MMIO register transport for host testing and CI."""

    def __init__(self, initial: dict[int, int] | None = None) -> None:
        self._mem: dict[int, int] = {k & ~3: v & 0xFFFFFFFF for k, v in (initial or {}).items()}
        self._open = False

    def __enter__(self) -> LoopbackSimTransport:
        self._open = True
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._open = False

    def read32(self, addr: int) -> int:
        if not self._open:
            raise RuntimeError("transport is closed")
        return self._mem.get(addr & ~3, 0)

    def write32(self, addr: int, value: int) -> None:
        if not self._open:
            raise RuntimeError("transport is closed")
        self._mem[addr & ~3] = value & 0xFFFFFFFF
