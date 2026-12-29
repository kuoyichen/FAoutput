#!/bin/sh
# F16_13 = F16_8 shape + stores (f16_stores.py, Kuoyi's F16C.PT) + 3D gear + animated afterburner + moving surfaces
# (order as on the F-15: stores first, then flame / gear / surfaces, whose offsets are all before the store block)
# F16_17: + f16_brake_closed.py (closed speed brakes back inside the nozzle chain: no far-side slivers across the nozzle)
# F16_25: + f16_gear_store_order.py (centre store drawn between far and near main gear)
# usage: sh build13.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; T=$(mktemp -d)
sh $H/build8.sh $T/f8.SH >/dev/null
python3 $H/f16_brake_closed.py $T/f8.SH $T/f8b.SH >/dev/null
python3 $H/f16_stores.py $T/f8b.SH $T/st.SH >/dev/null
python3 $H/f16_gear_store_order.py $T/st.SH $T/st2.SH >/dev/null
python3 $H/f16_gear.py $T/st2.SH $H/src/_F16_base.PIC $T/g.SH $T/g.PIC
python3 $H/f16_flame.py $T/g.SH $T/g.PIC $T/fl.SH $T/fl.PIC
python3 $H/f16_lau_pic.py $T/fl.PIC $2 >/dev/null
python3 $H/f16_ctl.py $T/fl.SH $1
md5sum $1 $2; ls -l $1
