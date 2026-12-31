#!/bin/sh
# M2K5_2 (Mirage 2000-5EI, ROCAF) from stock MR5.SH (Mirage 5).  usage: sh build.sh OUT.SH OUT.PIC
#  1 morph_m2k.py  points fitted to Kuoyi's colour 3-view (length 144, span 80, taller body, canopy, fin)
#  2 final_m2k.py  F2 bbox, CE wing tips, gear C4 pivots, 6C eye tests, BSP planes; renorm_all.cjs normals
#  3 strakes.py    two fixed intake strakes (static faces, new BSP units)
#  4 m2k_paint.py  planar re-texture from the 3-view (camo 148/78, radome 154, nozzle 156, 1-texel seams), E2 -> _m2k5.PIC
#  5 nose2.py     M2K5_2: nose tip -> ring 82 -> ring 76 -> ring 70 (smooth Gouraud radome, points for hand tuning)
#  6 sh_crashfix.py twisted / thin flat faces split (扭面錯誤修正)
# needs node, python3 + capstone keystone-engine unicorn opencv-python-headless pillow numpy
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; F=$H/../f15; T=$(mktemp -d)
node $F/vexp.cjs $R/SH/MR5.SH $T/v.json
python3 $H/morph_m2k.py $T/v.json $T/map.json
node $F/apply.cjs $R/SH/MR5.SH $T/map.json $T/a1.SH >/dev/null
node $F/fexp.cjs $R/SH/MR5.SH $T/f0.json; node $F/fexp.cjs $T/a1.SH $T/f1.json
python3 $H/final_m2k.py $T/a1.SH $T/a2.SH $T/f0.json $T/f1.json $R/SH/MR5.SH >/dev/null
node $F/renorm_all.cjs $T/a2.SH $T/a3.SH | tail -1
python3 $H/strakes.py $T/a3.SH $T/s1.SH
node $F/fexp.cjs $T/s1.SH $T/fs.json
python3 $H/m2k_paint.py $T/s1.SH $T/fs.json $R/PIC/_MR5.PIC $T/p1.SH $2 | tail -2
python3 $H/nose2.py $T/p1.SH $T/n1.SH | grep nose:
python3 $H/../sh_crashfix.py $T/n1.SH $1 | tail -1
md5sum $1 $2
