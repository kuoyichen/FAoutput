#!/bin/sh
# A4_1 (2026-12-24): stock A4.SH points nudged to Kuoyi's A-4M line drawing (morph_a4.py), no new faces.
#   canopy/spine/pilot 1-1.7 lower, fin LE aft + fin 1 lower, stab 2 lower (z 7->5), narrower (tip 17) with LE root fwd,
#   rear belly 1-2 lower. Wing, nose, gear parts untouched. LOD1/LOD2 morphed by the same function.
#   final_a4.py: F2 bbox, 6C stab-plane tests 7->5, BSP planes refit; renorm_all.cjs: face normals.
# usage: sh build.sh OUT.SH   (needs node, python3 + capstone)
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; F=$H/../f15; T=$(mktemp -d)
node $F/vexp.cjs $R/SH/A4.SH $T/v.json
python3 $H/morph_a4.py $T/v.json $T/map.json
node $F/apply.cjs $R/SH/A4.SH $T/map.json $T/a1.SH >/dev/null
node $F/fexp.cjs $R/SH/A4.SH $T/f0.json; node $F/fexp.cjs $T/a1.SH $T/f1.json
python3 $H/final_a4.py $T/a1.SH $T/a2.SH $T/f0.json $T/f1.json $R/SH/A4.SH
node $F/renorm_all.cjs $T/a2.SH $1 | tail -1; md5sum $1
