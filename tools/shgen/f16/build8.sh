#!/bin/sh
# F16_8: Kuoyi's fin edit of F16_7 (src/F16_kuoyi3.SH, md5 2c1d1e25) + rudder deflected poses rebuilt (f16k_rudder.py), renormal.
# usage: sh build8.sh OUT.SH
set -e
H=$(cd "$(dirname "$0")" && pwd); F15=$H/../f15; T=$(mktemp -d); K=$H/src/F16_kuoyi3.SH
node $F15/vexp.cjs $K $T/v.json
python3 $H/f16k_rudder.py $T/v.json $T/map.json
node $F15/apply.cjs $K $T/map.json $T/a.SH >/dev/null
node $F15/fexp.cjs $T/a.SH $T/fa.json
python3 $H/f16k_rudder.py --uv $T/a.SH $T/fa.json $T/b.SH
node $F15/renorm_all.cjs $T/b.SH $1 | tail -1
md5sum $1; ls -l $1
