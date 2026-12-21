#!/bin/bash
# KUZN with perspective deck texture (flag 0x854) + drawn angled arresting wires: bash kuzn_wires.sh <N> -> /tmp/kzw/out
set -e -o pipefail
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; I=$H/../invincible
N=${1:-3}; T=/tmp/kzw; rm -rf $T; mkdir -p $T/b $T/out
(cd $I && python3 -c "
import sys, numpy as np, kuzn_pic as P
P.PAINT_WIRES = False
P.P.write_pic('$R/PIC/_TICON.PIC', '$T/out/_KUZN.PIC', P.build_img())")
(cd $I && python3 -c "
import sys; sys.argv = ['x']
import kuzn_build as K, essex_build as E

K.main('$R/SH/WASP.SH', '$T/b/KUZN.SH')" | tail -1)
python3 $H/../ship_wake/wake_curve.py $T/b/KUZN.SH $T/wk $N > $T/wake.log
cp $T/wk/_WAKE.PIC $T/out/
# wires = the painted ones of kuzn_pic (perpendicular to the landing line, +-33 vu), 0x12 = aft-most
ENDS=$(cd $I && python3 -c "
import math, kuzn_geom as G
a = math.atan(G.LK); n = (-math.sin(a), math.cos(a))
print(';'.join('%.2f,%.2f,%.2f,%.2f' % (G.lc(f) - n[1]*33, f - n[0]*33, G.lc(f) + n[1]*33, f + n[0]*33) for f in G.WIRES))")
python3 $H/ship_wires.py $T/wk/KUZN.SH $T/out/KUZN.SH --ends "$ENDS"
cp $T/out/KUZN.SH $T/out/KUZN_$N.SH; cp $T/out/_KUZN.PIC $T/out/_KUZN_$N.PIC
(cd $R && node tools/test_sh_flow.cjs $T/out/KUZN.SH | tail -1 && python3 tools/shgen/sh_crashfix.py $T/out/KUZN.SH | head -1)
python3 $H/../ship_wake/trail_test.py $T/wk/KUZN.SH $T/out/_WAKE.PIC $T/trail.png $T/b/KUZN.SH 2>&1 | grep -E "^OK|FAIL" || true
md5sum $T/out/KUZN.SH $T/out/_KUZN.PIC
