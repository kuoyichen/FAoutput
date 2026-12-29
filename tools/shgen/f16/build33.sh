#!/bin/sh
# F16_33 (Kuoyi 2026-12-29; F16_32 = reverted pod move): F16_31 + flaps (f16_ctl FLAP_DEG: flaps down = both flaperons TE down, roll added on top)
# + bigger fin squadron badge in the middle of the fin (f16_badge.py). PIC = F16_31's (build30).
# usage: sh build32.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d)
sh $H/build30.sh $T/f30.SH $2 >/dev/null
python3 $H/f16_badge.py $T/f30.SH $1
rm -rf $T
md5sum $1 $2; ls -l $1
