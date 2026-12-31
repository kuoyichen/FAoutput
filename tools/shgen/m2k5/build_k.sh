#!/bin/sh
# Mirage 2000-5 Taiwan on Kuoyi's hand-tuned MR5 (src/MR5_kuoyi.SH, never re-morphed):
#   strakes (M2K5_3) -> moving elevons/rudder (m2k_ctl) -> 3D gear + spinning wheels (m2k_gear, texture _m2k5.PIC)
# usage: build_k.sh OUT.SH OUT.PIC     (needs python3 + capstone keystone-engine unicorn numpy pillow)
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; T=$(mktemp -d)
python3 $H/k_strakes.py $H/src/MR5_kuoyi.SH $T/s1.SH | tail -1
python3 $H/m2k_ctl.py $T/s1.SH $T/c1.SH | tail -1
python3 $H/m2k_gear.py $T/c1.SH $R/PIC/_MR5.PIC $T/g1.SH $2
python3 $H/../sh_crashfix.py $T/g1.SH $1 | tail -1
[ -f $1 ] || cp $T/g1.SH $1
md5sum $1 $2
