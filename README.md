<div align="center">

# ShouMu · 寿木

**Speak Silicon · Emit Idiomatic Software**

Bidirectional SoC hardware-to-software intermediate representation, open `Custom` backend registry, 16 multi-language PAC/HAL/BSP backends, async OS drivers, virtual prototype stubs, and safe `W1C` symbolic probe for [OpenXiRang](https://github.com/OpenXiRang).

<p>
  <a href="https://openxirang.github.io/shoumu/">Homepage</a> ·
  <a href="https://openxirang.github.io/xirang/">XiRang</a> ·
  <a href="https://openxirang.github.io/">OpenXiRang</a> ·
  <a href="https://github.com/OpenXiRang/xrspec">xrspec v2.0</a>
</p>

</div>

---

## Capabilities

- **Bidirectional IR (`SocModel`)**: Deserialize `CMSIS-SVD`, `regmap.yaml`, `JSON-IR`, and resolved `XiRang` SoC contexts into a single immutable register/interrupt/memory graph.
- **16 Built-In Backends & Open `Custom` Registry (`@backend`)**:
  - **Rust**: `tock-registers` (default), `svd2rust`, `register`, `bounded_registers`, `bitflags`, `bytemuck`
  - **C / C++**: `c-macros`, `c-struct`, `cpp-constexpr`
  - **Zig**: `zig-mmio`, `microzig-regz`
  - **Firmware & BSP**: `svd`, `dts`, `zephyr-dts`, `u-boot`, `json-ir`
- **Async Drivers & Simulator Stubs (`smu gen`)**: `embassy-rs`, `linux-drv`, `zephyr-drv`, `qemu-dev`, `renode-cs`, `verilator-dpi`.
- **Co-Emitted Verification (`--with-tests`)**: Emit compile-time layout assertions, unit tests, and Kani formal proof harnesses alongside generated headers/PACs.
- **Safe Symbolic Probe (`smu probe`)**: Read/write/dump/BER/MBIST over loopback, OpenOCD, or UART while masking neighboring `w1c` interrupt status bits.

## Quick Start

```bash
uv sync --all-extras
uv run smu backends
uv run smu convert uart.svd -b tock-registers --with-tests -o uart.rs
uv run smu gen --target embassy-rs --name Uart --with-tests -o out/
uv run smu probe dump
```

## License

Triple-licensed under **MIT**, **Apache-2.0**, or **MulanPSL-2.0** at your option.
