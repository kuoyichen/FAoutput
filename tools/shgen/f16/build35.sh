#!/bin/sh
# F16_35 / F16D_6 (Kuoyi 2026-12-29 10:44 "F16 flap OK 套用到 D ... 中隊徽大小參考我給你的 F16.SH 套用到 D"):
# F16_35 = his hand-edited badge on F16_34 (reproduced byte for byte, 4cda8f7a); F16D_6 = F16D_5 + flaps + same badge.
# usage: sh build35.sh F16.SH F16D.SH _F16.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d)
sh $H/build34.sh $1 >/dev/null
BOMBFIX=1 sh $H/build_f16d.sh $T/d.SH $3 >/dev/null
python3 $H/f16_badge.py $T/d.SH $2 >/dev/null
rm -rf $T
md5sum $1 $2 $3
