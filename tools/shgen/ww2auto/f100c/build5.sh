#!/bin/sh
# F100C_5 (F100C_4 + flame hook moved off the F2 box) = Kuoyi's hand edit (F100C_kuoyi_edit1.SH = master shape, canopy front point flush) + checks/fixes + F-8 style
# afterburner.  usage: sh build4.sh V3_PIC OUT.SH OUT.PIC [--nogrow]
set -e
H=$(cd "$(dirname "$0")" && pwd); S=$H/../..; R=$S/../..; W=${W:-/tmp/f100/w4}; mkdir -p $W
node $S/a7/vexp.cjs $H/F100C_kuoyi_edit1.SH $W/ve.json
python3 $S/f101/v2/ptfix.py $H/F100C_kuoyi_edit1.SH $W/ve.json $H/fix4.json $W/b1.SH   # twisted tail-ring face 0x3277: ring points x +-7 fwd -52 up -2 -> -1
node $S/f101/renorm.cjs $W/b1.SH $W/b2.SH | tail -1                                       # 3 stale face planes (edit) + the 2 moved points
python3 $H/../editcheck/zero_area_fix.py $W/b2.SH $W/b3.SH | tail -1                       # 4 faces collapsed by the flush canopy front
python3 $H/f100_flame.py $W/b3.SH $1 $R/PIC/_F8.PIC $2 $3 $4
