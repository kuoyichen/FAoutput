#!/bin/sh
# F16_1: stock F16.SH -> F-16A line drawing (morph.py), gear C4s under the drawing's wheels, renormal, .reloc padding trimmed
set -e
H=$(cd "$(dirname "$0")" && pwd); F15=$H/../f15; IN=$1; OUT=$2; T=$(mktemp -d)
node $F15/vexp.cjs $IN $T/v.json
python3 $H/morph.py $T/v.json $T/map.json
node $F15/apply.cjs $IN $T/map.json $T/a.SH >/dev/null
# nose gear group +7 (strut 0x47fb, door 0x484b, 0x4899), main gear +4 (doors 0x427f/0x46a9, legs 0x475e/0x47ab)
for o in 47fb:40 484b:44 4899:27 427f:10 46a9:11 475e:-5 47ab:-5; do python3 $F15/c4fwd.py $T/a.SH ${o%%:*} ${o##*:} >/dev/null; done
node $F15/renorm_all.cjs $T/a.SH $T/b.SH | tail -1
python3 -c "import sys; sys.path.insert(0,'$H/..'); from f18_gear import shrink_reloc; open('$OUT','wb').write(shrink_reloc(open('$T/b.SH','rb').read()))"
md5sum $OUT; ls -l $OUT
