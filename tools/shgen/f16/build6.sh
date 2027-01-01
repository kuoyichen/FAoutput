#!/bin/sh
# F16_6 = F16_5 (build5.sh) with the vertical fin and rudder back to stock (f16k_fin.py), renormal.  usage: sh build6.sh OUT.SH
set -e
H=$(cd "$(dirname "$0")" && pwd); F15=$H/../f15; T=$(mktemp -d)
sh $H/build5.sh $T/f5.SH >/dev/null
cp $H/../../../SH/F16.SH $T/stock.SH
node $F15/vexp.cjs $T/stock.SH $T/s.json; node $F15/vexp.cjs $T/f5.SH $T/v.json
python3 $H/f16k_fin.py $T/s.json $T/v.json $T/map.json
node $F15/apply.cjs $T/f5.SH $T/map.json $T/a.SH >/dev/null
node $F15/renorm_all.cjs $T/a.SH $1 | tail -1
md5sum $1; ls -l $1
