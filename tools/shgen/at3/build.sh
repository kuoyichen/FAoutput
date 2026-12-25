#!/bin/sh
# AT3A_1: planar re-texture of Kuoyi's hand-built AT3A.SH from his 6-view.  usage: sh build.sh OUT.SH OUT.PIC [debug.png]
set -e
H=$(cd "$(dirname "$0")" && pwd); W=${W:-/tmp/at3/w}; mkdir -p $W
node $H/../a7/fexp.cjs $H/src/AT3A_kuoyi.SH $W/f.json
python3 $H/at3_paint.py $H/src/AT3A_kuoyi.SH $W/f.json $H/src/_AT3A_kuoyi.PIC $H/src/AT3A_6view.png $1 $2 $3
