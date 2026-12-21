#!/bin/bash
# SHOK with drawn arresting wires: bash shok_wires.sh <N> -> /tmp/skw/out/SHOK.SH, SHOK_<N>.SH
set -e -o pipefail
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
N=${1:-3}; T=/tmp/skw; rm -rf $T; mkdir -p $T/b $T/out
(cd $H/../invincible && python3 -c "
import shok_build as K
K.AFT_WIRE_CUT = -60
K.main('$R/SH/WASP.SH', '$T/b/SHOK.SH')" | tail -1)
python3 $H/../ship_wake/wake_curve.py $T/b/SHOK.SH $T/wk $N > $T/wake.log
cp $T/wk/_WAKE.PIC $T/out/
python3 $H/ship_wires.py $T/wk/SHOK.SH $T/out/SHOK.SH --x0 -28 --x1 27
cp $T/out/SHOK.SH $T/out/SHOK_$N.SH
(cd $R && node tools/test_sh_flow.cjs $T/out/SHOK.SH | tail -1 && python3 tools/shgen/sh_crashfix.py $T/out/SHOK.SH | head -1)
md5sum $T/out/SHOK.SH
