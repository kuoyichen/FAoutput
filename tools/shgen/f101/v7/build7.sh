#!/bin/sh
# F101A_7 = F101A_6 (Kuoyi edit3 + engine-ring PIC) + USAF star-and-bar decals on both nose sides.
# usage: F6PIC=<F101A_6 PIC> sh build7.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); A=$H/../../a7; W=${W:-/tmp/f101/w11}; mkdir -p $W
node $A/fexp.cjs $H/../v6/F101A_kuoyi_edit3.SH $W/fe3.json
python3 $H/nose_star.py $H/../v6/F101A_kuoyi_edit3.SH $W/fe3.json ${F6PIC:?set F6PIC} $1 $2
