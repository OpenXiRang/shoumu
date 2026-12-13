#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
O=$(realpath -m "${1:-build/verify}")
rm -rf "$O"; mkdir -p "$O"
verilator --binary --assert -Wall -Wno-DECLFILENAME -Wno-UNUSEDSIGNAL -Mdir "$O/obj" --top-module obi_bridge_tb rtl/obi_regbus_bridge.sv rtl/floonoc_wide_router.sv htest/obi_bridge_tb.sv
"$O/obj/Vobi_bridge_tb" | tee "$O/verify.log"
grep -q '^PASS pulp:' "$O/verify.log"
