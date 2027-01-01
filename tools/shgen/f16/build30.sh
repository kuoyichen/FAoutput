#!/bin/sh
# F16_30 (Kuoyi 2026-12-29): F16_29 SH unchanged + the F-14 canopy glare stripe on the one-seat canopy picture (f16_glare.py).
# usage: sh build30.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d)
sh $H/build29.sh $1 $T/f29.PIC >/dev/null
python3 $H/f16_glare.py $T/f29.PIC $2
rm -rf $T
md5sum $1 $2; ls -l $1
