#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
O=$(realpath -m "${1:-build/verify}")
rm -rf "$O"; mkdir -p "$O"
verilator --binary --assert -Wall -Wno-DECLFILENAME -Wno-UNUSEDSIGNAL -Mdir "$O/obj" --top-module wb_bridge_tb rtl/wb_xirang_bridge.sv rtl/litex_csr_bank.sv htest/wb_bridge_tb.sv
"$O/obj/Vwb_bridge_tb" | tee "$O/verify.log"
grep -q '^PASS litex:' "$O/verify.log"
