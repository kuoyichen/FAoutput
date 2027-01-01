#!/bin/sh
# AT3A_3: AT3A_2 paint + geometry / draw-order fixes.  usage: sh build3.sh OUT.SH OUT.PIC
#  1 wing-root top + stab trailing-edge root points moved onto the fuselage surface (zorder/movev.cjs)
#  2 planar paint from the 6-view (at3_paint.py, as AT3A_2)
#  3 face normals + F6 vertex normals recomputed against the Hawk base SH/BAHA.SH (zorder/renorm_from_base.cjs)
#  4 tail draw order (zorder/tail.py, tail2.py), 5 refitted draw-order planes (zorder/planes.json, found by zorder/opt.py)
set -e
H=$(cd "$(dirname "$0")" && pwd); Z=$H/zorder; W=${W:-/tmp/at3/w3}; mkdir -p $W
MOVES='8,12,-4>12,11,-4;8,1,-4>11,1,-4;8,-10,-4>10,-10,-4;7,-10,-4>10,-10,-5;7,16,-5>10,13,-5;-9,12,-4>-12,11,-4;-8,1,-4>-11,1,-4;-7,-10,-4>-10,-10,-5;-8,16,-5>-10,14,-5;1,-50,9>1,-47,9;-1,-50,9>-1,-47,9'
node $Z/movev.cjs $H/src/AT3A_kuoyi.SH $W/s1.SH "$MOVES" > $W/movev.log
node $H/../a7/fexp.cjs $W/s1.SH $W/f.json
python3 $H/at3_paint.py $W/s1.SH $W/f.json $H/src/_AT3A_kuoyi.PIC $H/src/AT3A_6view.png $W/s2.SH $2
node $Z/renorm_from_base.cjs $H/../../../SH/BAHA.SH $W/s2.SH $W/s3.SH
python3 $Z/tail.py $W/s3.SH $W/s4.SH
python3 $Z/tail2.py $W/s4.SH $W/s5.SH
python3 $Z/planes.py apply $W/s5.SH $Z/planes.json $1
