#!/bin/sh
# F-16 variants (Kuoyi 2026-12-29) on the F16_28 pipeline (build13.sh): FLAGS = D two-seat canopy + F18 two-seat cockpit,
# S dorsal avionics spine (needs D), C conformal fuel tanks.  F16D = DS, F16CC = C, F16DC = DC, F16I = DSC.
# The output PIC is the shared _F16.PIC (F16_28's + the F18 two-seat pictures in new top rows: one PIC for all F-16s).
# usage: sh build_var.sh FLAGS OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; T=$(mktemp -d); F15=$H/../f15; FL=$1
sh $H/build8.sh $T/f8.SH >/dev/null
node $F15/vexp.cjs $T/f8.SH $T/v.json
python3 $H/f16_var.py $T/v.json $T/m.json $FL >/dev/null
node $F15/apply.cjs $T/f8.SH $T/m.json $T/a.SH >/dev/null
node $F15/renorm_all.cjs $T/a.SH $T/v.SH >/dev/null
python3 $H/f16_brake_closed.py $T/v.SH $T/f8b.SH >/dev/null
python3 $H/f16_stores.py $T/f8b.SH $T/st.SH >/dev/null
python3 $H/f16_gear_store_order.py $T/st.SH $T/st2.SH >/dev/null
python3 $H/f16_gear.py $T/st2.SH $H/src/_F16_base.PIC $T/g.SH $T/g.PIC
python3 $H/f16_flame.py $T/g.SH $T/g.PIC $T/fl.SH $T/fl.PIC
python3 $H/f16_lau_pic.py $T/fl.PIC $T/l.PIC >/dev/null
python3 $H/f16_ctl.py $T/fl.SH $T/c.SH >/dev/null
python3 $H/f16_twoseat.py $T/c.SH $T/l.PIC $2 $3 $FL
md5sum $2 $3; ls -l $2
