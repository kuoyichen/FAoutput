#!/bin/sh
# F16_11 = F16_8 (build8.sh) + 3D gear (f16_gear.py) + animated afterburner (f16_flame.py) + moving surfaces (f16_ctl.py)
# usage: sh build11.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; T=$(mktemp -d)
sh $H/build8.sh $T/f8.SH >/dev/null
python3 $H/f16_gear.py $T/f8.SH $H/src/_F16_base.PIC $T/g.SH $T/g.PIC
python3 $H/f16_flame.py $T/g.SH $T/g.PIC $T/fl.SH $2
python3 $H/f16_ctl.py $T/fl.SH $1
md5sum $1 $2; ls -l $1
