#!/bin/sh
# F101A shape: BUC.SH -> F-101A line drawing.  usage: sh build.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); S=$H; A=$H/../a7; W=${W:-/tmp/f101/w}; mkdir -p $W; R=$H/../../..
node $A/vexp.cjs $R/SH/BUC.SH $W/v.json
python3 $S/morph_f101.py $W/v.json $W/map.json
node $A/apply.cjs $R/SH/BUC.SH $W/map.json $W/a1.SH >/dev/null
python3 $S/c4set.py $W/a1.SH e25 0 -10 56
python3 $S/c4set.py $W/a1.SH 1313 -15 -4 -5
python3 $S/c4set.py $W/a1.SH 25ce 16 -4 -5
node $A/fexp.cjs $R/SH/BUC.SH $W/f0.json; node $A/fexp.cjs $W/a1.SH $W/f1.json
python3 $S/final_f101.py $W/a1.SH $W/a2.SH $W/f0.json $W/f1.json $R/SH/BUC.SH
node $S/renorm.cjs $W/a2.SH $W/a3.SH | tail -1
node $A/fexp.cjs $W/a3.SH $W/f3.json
python3 $S/f101_paint.py $W/a3.SH $W/f3.json $R/PIC/_BUC.PIC $2 $W/a4.SH
python3 $S/skipprobe.py $W/a4.SH $W/f3.json $1
node $A/fexp.cjs $1 $W/fn.json
python3 $S/ovl.py $W/ovl.png $W/fn.json
