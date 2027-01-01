#!/bin/sh
# F101A_5 = Kuoyi edit2 (../v4/F101A_kuoyi_edit2.SH) + intake patch with grey rim + afterburner draw order.
# PIC = F101A_3's (sh ../v3/build3.sh).  usage: sh build5.sh OUT.SH [--nogrow]
set -e
H=$(cd "$(dirname "$0")" && pwd); A=$H/../../a7; W=${W:-/tmp/f101/w5}; mkdir -p $W
node $A/fexp.cjs $H/../v4/F101A_kuoyi_edit2.SH $W/fe2.json
python3 $H/intake_rim.py $H/../v4/F101A_kuoyi_edit2.SH $W/fe2.json $W/r1.SH
python3 $H/flame_order.py $W/r1.SH $1 $2
