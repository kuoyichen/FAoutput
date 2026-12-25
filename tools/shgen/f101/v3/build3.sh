#!/bin/sh
# F101A_3 = F101A_2 geometry/gear with the F101A_1 grey skin back + animated afterburner at the real nozzles.
# usage: sh build3.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); V2=$H/../v2; A=$H/../../a7; R=$H/../../../..; W=${W:-/tmp/f101/w3}; mkdir -p $W
node $A/vexp.cjs $V2/F101A_kuoyi_edit1.SH $W/ve.json
python3 $V2/ptfix.py $V2/F101A_kuoyi_edit1.SH $W/ve.json $V2/fix2.json $W/b1.SH
node $H/../renorm.cjs $W/b1.SH $W/b2.SH | tail -1
node $A/fexp.cjs $W/b2.SH $W/fb2.json
python3 $H/f101_grey.py $W/b2.SH $W/fb2.json $R/PIC/_BUC.PIC $W/g.PIC $W/g4.SH          # grey skin, straight black
python3 $H/../c4set.py $W/g4.SH e25 0 -8 58
python3 $H/../c4set.py $W/g4.SH 1313 -30 -2 -6
python3 $H/../c4set.py $W/g4.SH 25ce 30 -2 -6
python3 $V2/f101_gear.py $W/g4.SH $W/g5.SH                                             # 3D gear
python3 $V2/f2box.py $W/g5.SH $W/g6.SH -18 37
node $A/fexp.cjs $W/g6.SH $W/fg6.json
python3 $H/f101_flame.py $W/g6.SH $W/g.PIC $1 $2 $W/fg6.json --grow 3000              # animated afterburner
