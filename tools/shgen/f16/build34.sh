#!/bin/sh
# F16_34 (Kuoyi 2026-12-29 "要修改放襟翼 還有機尾中隊徽調整後太小，調大 拉到垂尾的中間 先改 F16.SH"): F16_33 (BOMBFIX=1)
# + flaps (f16_ctl FLAP_DEG via f8_ctl: flaps down = both flaperons TE down, roll on top) + bigger fin badge (f16_badge.py).
# usage: sh build34.sh OUT.SH       (PIC = the shared _F16.PIC 1c2dfd23 of build33 / build_f16d)
set -e
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d)
BOMBFIX=1 sh $H/build30.sh $T/c.SH $T/c.PIC >/dev/null
python3 $H/f16_badge.py $T/c.SH $1
rm -rf $T
md5sum $1; ls -l $1
