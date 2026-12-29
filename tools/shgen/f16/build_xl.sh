#!/bin/sh
# F-16XL (Kuoyi 2026-12-29) on the F16_28 pipeline: f16_xl.py vertex moves (fuselage plug, cranked-arrow wing, elevons)
# + byte patches after build8, then the build13 steps with XL=1 (stations under the new wing, no stabilators).
# The output PIC is the shared _F16.PIC (same as build_var.sh).   usage: sh build_xl.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; T=$(mktemp -d); F15=$H/../f15
export XL=1
sh $H/build8.sh $T/f8.SH >/dev/null
node $F15/vexp.cjs $T/f8.SH $T/v.json
python3 $H/f16_xl.py $T/v.json $T/m.json >/dev/null
node $F15/apply.cjs $T/f8.SH $T/m.json $T/a.SH >/dev/null
node $F15/renorm_all.cjs $T/a.SH $T/r.SH >/dev/null
python3 $H/f16_xl.py --patch $T/r.SH $T/v.SH $T/v.json $T/m.json >/dev/null
python3 $H/f16_brake_closed.py $T/v.SH $T/f8b.SH >/dev/null
python3 $H/${STORES:-f16_stores.py} $T/f8b.SH $T/st.SH >/dev/null
python3 $H/f16_gear_store_order.py $T/st.SH $T/st2.SH >/dev/null
python3 $H/f16_gear.py $T/st2.SH $H/src/_F16_base.PIC $T/g.SH $T/g.PIC
python3 $H/f16_flame.py $T/g.SH $T/g.PIC $T/fl.SH $T/fl.PIC
python3 $H/f16_lau_pic.py $T/fl.PIC $T/l.PIC >/dev/null
python3 $H/f16_ctl.py $T/fl.SH $T/c0.SH >/dev/null
python3 $H/f16_xl_le.py $T/c0.SH $T/c.SH >/dev/null     # wing leading edge points (Kuoyi: to curve it)
python3 $H/f16_twoseat.py $T/c.SH $T/l.PIC $1 $2 X
rm -rf $T
md5sum $1 $2; ls -l $1
