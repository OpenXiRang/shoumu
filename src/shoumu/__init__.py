"""ShouMu (寿木) multi-backend SoC SDK with bidirectional IR and open Custom registry."""
from . import backends as _backends  # noqa: F401
from .async_hal import EmbassyRsBackend, LinuxDrvBackend, ShouMuBackend, ZephyrDrvBackend
from .bundle import render_bundle, render_datasheet, render_ld
from .deser import from_cmsis_svd, from_json, from_regmap_yaml, from_xirang_ctx
from .ir import DeviceModel, FieldModel, IrqModel, MemRegionModel, RegModel, SocModel
from .registry import (
    DEFAULT_RUST_BACKEND,
    REGISTRY,
    Backend,
    BackendRegistry,
    FunctionBackend,
    backend,
    get_backend,
    list_backends,
    register_backend,
)
from .sim_stub import emit_qemu_dev, emit_renode_cs, emit_verilator_dpi
from .probe import LoopbackTransport, ProbeTransport, RegField, SymbolicProbe, open_transport
from .tests_gen import render_tests

__version__ = "0.6.0"

__all__ = [
    "Backend",
    "BackendRegistry",
    "DEFAULT_RUST_BACKEND",
    "DeviceModel",
    "EmbassyRsBackend",
    "FieldModel",
    "FunctionBackend",
    "IrqModel",
    "LinuxDrvBackend",
    "MemRegionModel",
    "REGISTRY",
    "RegModel",
    "ShouMuBackend",
    "SocModel",
    "ZephyrDrvBackend",
    "backend",
    "emit_qemu_dev",
    "emit_renode_cs",
    "emit_verilator_dpi",
    "from_cmsis_svd",
    "from_json",
    "from_regmap_yaml",
    "from_xirang_ctx",
    "get_backend",
    "list_backends",
    "register_backend",
    "render_bundle",
    "render_datasheet",
    "render_ld",
    "LoopbackTransport",
    "ProbeTransport",
    "RegField",
    "SymbolicProbe",
    "__version__",
    "open_transport",
    "render_tests",
]
