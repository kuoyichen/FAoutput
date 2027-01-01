#!/bin/sh
# F101A_6 = Kuoyi edit3 (F101A_kuoyi_edit3.SH = F101A_5 + nose points 140/159/160; used as is) + black engine rings in the PIC.
# usage: sh build6.sh OUT.PIC   (needs the F101A_3 PIC: sh ../v3/build3.sh x.SH F3.PIC first, then F3PIC=F3.PIC)
set -e
H=$(cd "$(dirname "$0")" && pwd); A=$H/../../a7; W=${W:-/tmp/f101/w9}; mkdir -p $W
node $A/fexp.cjs $H/F101A_kuoyi_edit3.SH $W/fe3.json
python3 $H/engine_ring.py $W/fe3.json ${F3PIC:?set F3PIC to the F101A_3 PIC} $1
