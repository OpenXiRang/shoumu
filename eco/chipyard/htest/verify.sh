#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
O=$(realpath -m "${1:-build/verify}")
rm -rf "$O"; mkdir -p "$O"
verilator --binary --assert -Wall -Wno-DECLFILENAME -Wno-UNUSEDSIGNAL -Mdir "$O/obj" --top-module tl_bridge_tb rtl/tl_xirang_bridge.sv rtl/constellation_noc_adapter.sv htest/tl_bridge_tb.sv
"$O/obj/Vtl_bridge_tb" | tee "$O/verify.log"
grep -q '^PASS chipyard:' "$O/verify.log"
