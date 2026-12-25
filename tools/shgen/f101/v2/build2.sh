#!/bin/sh
# F101A_2 = Kuoyi's hand edit (F101A_kuoyi_edit1.SH = master shape) + fixes.  usage: sh build2.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); A=$H/../../a7; R=$H/../../../..; W=${W:-/tmp/f101/w2}; mkdir -p $W
node $A/vexp.cjs $H/F101A_kuoyi_edit1.SH $W/ve.json
python3 $H/ptfix.py $H/F101A_kuoyi_edit1.SH $W/ve.json $H/fix2.json $W/b1.SH       # 4 twisted faces planar, belly 155/162 z -6, speed brakes -2
node $H/../renorm.cjs $W/b1.SH $W/b2.SH | tail -1
node $A/fexp.cjs $W/b2.SH $W/fb2.json
python3 $H/f101_paint2.py $W/b2.SH $W/fb2.json $R/PIC/_BUC.PIC $W/p.PIC $W/b3.SH  # polished aluminium (P-51/P-47 bands)
python3 $H/swatch.py $W/b3.SH $W/fb2.json $W/p.PIC $W/b4.SH $2                    # facet-flat chrome + straight black
python3 $H/../c4set.py $W/b4.SH e25 0 -8 58
python3 $H/../c4set.py $W/b4.SH 1313 -30 -2 -6
python3 $H/../c4set.py $W/b4.SH 25ce 30 -2 -6
python3 $H/f101_gear.py $W/b4.SH $W/b5.SH                                         # 3D gear, spinning wheels
python3 $H/f2box.py $W/b5.SH $1 -18 37
