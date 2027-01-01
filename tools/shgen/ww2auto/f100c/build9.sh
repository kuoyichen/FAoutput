#!/bin/sh
# F100C_9 = F100C_8 + FA's own insignia decals on the wings (f100_stores.py DECALS: slot 3 left top, slot 4 right
# bottom) and the painted wing star / USAF letters erased from Kuoyi's PIC (wing_marks_off.py); fuselage star kept.
# (build8.sh now gives the same SH: f100_stores.py draws the decals too.)  usage: sh build9.sh OUT.SH OUT.PT OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); W=${W:-/tmp/f100/w9b}; mkdir -p $W
W=$W sh $H/build8.sh $1 $2
python3 $H/wing_marks_off.py $H/_F100C_kuoyi.PIC $3
