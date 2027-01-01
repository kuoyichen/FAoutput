#!/bin/bash
# ESSEX with drawn arresting wires: bash essex_wires.sh <N> -> /tmp/exw/out/ESSEX.SH, ESSEX_<N>.SH (+ _WAKE.PIC)
set -e -o pipefail
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
N=${1:-1}; T=/tmp/exw; rm -rf $T; mkdir -p $T/b
(cd $H/../invincible && python3 -c "
import sys, essex_build as E
E.AFT_WIRE_PAINT = False
E.main('$R/SH/WASP.SH', '$T/b/ESSEX.SH')" | tail -1)
python3 $H/../ship_wake/wake_curve.py $T/b/ESSEX.SH $T/wk $N > $T/wake.log
mkdir -p $T/out; cp $T/wk/_WAKE.PIC $T/out/
python3 $H/ship_wires.py $T/wk/ESSEX.SH $T/out/ESSEX.SH
cp $T/out/ESSEX.SH $T/out/ESSEX_$N.SH
(cd $R && node tools/test_sh_flow.cjs $T/out/ESSEX.SH | tail -1 && python3 tools/shgen/sh_crashfix.py $T/out/ESSEX.SH | head -1)
md5sum $T/out/ESSEX.SH
