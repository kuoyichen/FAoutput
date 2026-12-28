#!/bin/sh
# F16_7 = F16_6 (build6.sh) + speed-brake draw order / narrower open panels (f16_brake_order.py), renormal.  usage: sh build7.sh OUT.SH
set -e
H=$(cd "$(dirname "$0")" && pwd); F15=$H/../f15; T=$(mktemp -d)
sh $H/build6.sh $T/f6.SH >/dev/null
python3 $H/f16_brake_order.py $T/f6.SH $T/a.SH
node $F15/renorm_all.cjs $T/a.SH $1 | tail -1
md5sum $1; ls -l $1
