#!/bin/sh
# F101A_9 = F101A_8 with the intake mouths drawn in eye-side order (far intake black no longer shows through the body).
# usage: F6PIC=<F101A_6 PIC> sh build9.sh OUT.SH OUT.PIC OUT.PT
set -e
H=$(cd "$(dirname "$0")" && pwd); W=${W:-/tmp/f101/w13}; mkdir -p $W
W=$W sh $H/../v7/build7.sh $W/f7.SH $2
python3 $H/intake_order.py $W/f7.SH $W/f7i.SH
python3 $H/../v8/f101_stores.py $W/f7i.SH $1
W=$W/p8 sh $H/../v8/build8.sh $W/p8.SH $W/p8.PIC $3
