#!/bin/sh
# Mirage 2000-5 Taiwan on Kuoyi's hand-tuned MR5 (src/MR5_kuoyi.SH, never re-morphed):
#   his shorter nose from src/M2K5_kuoyi7.SH + normals (m2k_nose7) -> strakes (M2K5_3) -> ROCAF skin (m2k_paint_k, 3-view mapped onto this planform) -> moving elevons/rudder (m2k_ctl) -> 3D gear + spinning wheels (m2k_gear, texture _m2k5.PIC)
#   -> animated afterburner (m2k_flame) -> stores + pylons (m2k_stores; OUT.PT from m2k_pt.py)
# usage: [M2KD=1] build_k.sh OUT.SH OUT.PIC [OUT.PT]   (M2KD=1: the two-seat M2K5D)    (needs node, python3 + opencv-python-headless capstone keystone-engine unicorn numpy pillow)
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; T=$(mktemp -d)
python3 $H/m2k_nose7.py $H/src/MR5_kuoyi.SH $H/src/M2K5_kuoyi10.SH $T/n7a.SH
python3 $H/../sh_renormal.py $H/src/MR5_kuoyi.SH $T/n7a.SH $T/n7.SH | tail -1
python3 $H/k_strakes.py $T/n7.SH $T/s1.SH | tail -1
node $H/../f15/fexp.cjs $T/s1.SH $T/fs.json
python3 $H/m2k_paint_k.py $T/s1.SH $T/fs.json $R/PIC/_MR5.PIC $T/p1.SH $T/p1.PIC | tail -1
python3 $H/m2k_ctl.py $T/p1.SH $T/c1.SH | tail -1
python3 $H/m2k_gear.py $T/c1.SH $T/p1.PIC $T/g1.SH $T/g1.PIC
python3 $H/m2k_flame.py $T/g1.SH $T/g1.PIC $T/f1.SH $T/f1.PIC
[ -z "$KEEP" ] || cp $T/f1.SH $KEEP
python3 $H/m2k_stores.py $T/f1.SH $T/w1.SH | tail -1
if [ -n "$M2KD" ]; then   # Mirage 2000-5DI two-seater: F/A-18 two-seat cockpit (m2k_twoseat.py), texture _m2k5d.PIC
  python3 $H/m2k_twoseat.py $T/w1.SH $T/f1.PIC $T/d1.SH $2 | tail -2; mv $T/d1.SH $T/w1.SH
else cp $T/f1.PIC $2; fi
rm -f $1
python3 $H/../sh_crashfix.py $T/w1.SH $1 | tail -1
[ -f $1 ] || cp $T/w1.SH $1
[ -z "$3" ] || python3 $H/m2k_pt.py $H/pt/M2K5_3.PT $3 ${M2KD:+D}
md5sum $1 $2
