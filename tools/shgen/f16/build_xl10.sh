#!/bin/sh
# F16XL_10 (Kuoyi 2026-12-29 "F16 flap OK 套用到 D 與 XL，中隊徽大小參考我給你的 F16.SH 套用到 D XL"): build_xl9 chain with
# XL_FLAP=1 (F16_34 flaps: flaps down = outer ailerons TE down 20 deg, f16_ctl + f16xl_split) + his fin badge
# (f16_badge_ref.py from src/F16_kuoyi4.SH). PIC = the shared _F16.PIC.   usage: sh build_xl10.sh OUT.SH OUT.PIC
set -e
# F16XL_11: no store-face split from f16_stores (no room); only the MK-83 fuze quad is fixed at the end (fuze_fix.py drop)
export STSPLIT_T=0
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); RD=$H/../../../remove_dead/tools
XL_FLAP=0 XL_TIPX=50 sh $H/build_xl.sh $T/x2.SH $T/x2.PIC >/dev/null   # the build Kuoyi edited (F16XL_2)
XL_FLAP=1 SH_MAX=99999 STORES=f16xl_stores.py sh $H/build_xl.sh $T/x6.SH $T/x6.PIC >/dev/null
python3 $H/f16xl_replay.py $T/x2.SH $H/src/F16XL_kuoyi1.SH $T/x6.SH $T/k.SH
python3 $H/f16xl_k1_fix.py $T/k.SH $T/k3.SH 41,-13,1
XL_FLAP=1 SH_MAX=99999 python3 $H/f16xl_split.py $T/k3.SH $T/k4.SH | tail -2
python3 $H/f16xl_lept.py $T/k4.SH $T/k5.SH 19,34,1 19,34,2 upper
python3 $H/f16xl_lept.py $T/k5.SH $T/k6.SH 19,34,1 19,34,0 lower
python3 $H/f16xl_rootfix.py $T/k6.SH $T/k7.SH
XL_FLAP=1 python3 $H/f16xl_compact.py $T/k7.SH $T/k8.SH | tail -2
python3 $RD/verify.py $T/k7.SH $T/k8.SH | tail -1
python3 $H/f16xl_vapor.py $T/k8.SH $T/k9.SH
python3 $H/f16_badge_ref.py $H/src/F16_kuoyi4.SH $T/k9.SH $T/k10.SH
(cd $H/.. && python3 fuze_fix.py $T/k10.SH $1 drop) | tail -1
sh $H/build_f16d.sh $T/d.SH $2 >/dev/null   # PIC = the shared _F16.PIC of F16.SH / F16D.SH (C canopy glare; XL uses no texel that differs)
test $(stat -c %s $1) -le 65024 || { echo 'over 65,024 B'; exit 1; }
rm -rf $T
md5sum $1 $2; ls -l $1
