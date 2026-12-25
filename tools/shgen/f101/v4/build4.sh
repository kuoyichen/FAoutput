#!/bin/sh
# F101A_4 = Kuoyi's edit of F101A_3 (F101A_kuoyi_edit2.SH: belly x ±9 at the intake, canopy top fwd 65) + intake hole patch.
# PIC = F101A_3's (sh ../v3/build3.sh).  usage: sh build4.sh OUT.SH
set -e
H=$(cd "$(dirname "$0")" && pwd); A=$H/../../a7; W=${W:-/tmp/f101/w5}; mkdir -p $W
node $A/fexp.cjs $H/F101A_kuoyi_edit2.SH $W/fe2.json
python3 $H/intake_patch.py $H/F101A_kuoyi_edit2.SH $W/fe2.json $1
