#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
O=$(realpath -m "${1:-build/verify}")
rm -rf "$O"; mkdir -p "$O"
verilator --binary --assert -Wall -Wno-DECLFILENAME -Wno-UNUSEDSIGNAL -Mdir "$O/obj" --top-module ot_bridge_tb rtl/ot_tlul_comportable_bridge.sv htest/ot_bridge_tb.sv
"$O/obj/Vot_bridge_tb" | tee "$O/verify.log"
grep -q '^PASS opentitan:' "$O/verify.log"
