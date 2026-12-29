#!/bin/sh
# F16XL_8 (Kuoyi 2026-12-29 "翼端飛彈往後退三單位 / GBU-31 32 尾翼改回綠色 / 注意所有炸彈外掛的單面顯示與穿透"): build_xl7.sh
# with the tip missile 3 back (fwd -32 -> -35, f16xl_stores XL_TIPF) and BOMBFIX=1 (f16_stores: Mk-82/83/84 fins drawn
# from both sides, JDAM X tail fins green).   usage: sh build_xl8.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); RD=$H/../../../remove_dead/tools
XL_TIPX=50 sh $H/build_xl.sh $T/x2.SH $T/x2.PIC >/dev/null   # the build Kuoyi edited (F16XL_2)
SH_MAX=99999 STORES=f16xl_stores.py sh $H/build_xl.sh $T/x6.SH $2 >/dev/null
python3 $H/f16xl_replay.py $T/x2.SH $H/src/F16XL_kuoyi1.SH $T/x6.SH $T/k.SH
python3 $H/f16xl_k1_fix.py $T/k.SH $T/k3.SH 41,-13,1
SH_MAX=99999 python3 $H/f16xl_split.py $T/k3.SH $T/k4.SH | tail -2
python3 $H/f16xl_lept.py $T/k4.SH $T/k5.SH 19,34,1 19,34,2 upper
python3 $H/f16xl_lept.py $T/k5.SH $T/k6.SH 19,34,1 19,34,0 lower
python3 $H/f16xl_rootfix.py $T/k6.SH $T/k7.SH
python3 $H/f16xl_compact.py $T/k7.SH $1 | tail -2
python3 $RD/verify.py $T/k7.SH $1 | tail -1
test $(stat -c %s $1) -le 65024 || { echo 'over 65,024 B'; exit 1; }
rm -rf $T
md5sum $1 $2; ls -l $1
