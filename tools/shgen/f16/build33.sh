#!/bin/sh
# F16_33 / F16D_5 (Kuoyi 2026-12-29 "把改過的武器顏色 翼面修正提供給 C D"): F16_31 / F16D_3 rebuilt with BOMBFIX=1
# (Mk-82/83/84 fins drawn from both sides, GBU-31/32 JDAM tail fins green; same as F16XL_8).
# usage: sh build33.sh F16.SH F16D.SH _F16.PIC   (the PIC is the shared one of build_f16d.sh)
set -e
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d)
BOMBFIX=1 sh $H/build30.sh $1 $T/c.PIC >/dev/null
BOMBFIX=1 sh $H/build_f16d.sh $2 $3 >/dev/null
rm -rf $T
md5sum $1 $2 $3
