#!/bin/sh
# F16_5: Kuoyi's tweak of F16_4 (src/F16_kuoyi2.SH, md5 7cb2cf75) + gear doors half as tall (f16k_door.py), renormal.
# usage: sh build5.sh OUT.SH
set -e
H=$(cd "$(dirname "$0")" && pwd); F15=$H/../f15; T=$(mktemp -d); K=$H/src/F16_kuoyi2.SH
node $F15/vexp.cjs $K $T/v.json; node $F15/fexp.cjs $K $T/fk.json
python3 $H/f16k_door.py $T/v.json $T/map.json
node $F15/apply.cjs $K $T/map.json $T/a.SH >/dev/null
node $F15/fexp.cjs $T/a.SH $T/fa.json
python3 $H/f16k_door.py --uv $T/a.SH $T/fk.json $T/fa.json $T/b.SH
node $F15/renorm_all.cjs $T/b.SH $1 | tail -1
md5sum $1; ls -l $1
