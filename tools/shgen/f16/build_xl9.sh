#!/bin/sh
# F16XL_9 (Kuoyi 2026-12-29): build_xl8.sh (tip missile fwd -35, BOMBFIX) + the high-G wingtip vapour lines start at the
# tip trailing edge (f16xl_vapor.py) + the shared F-16C/D _F16.PIC with the C canopy glare ("把C 型的座艙反光也應用到 XL").
# His loadout is in pt/var/F16XL.PT (f16_var_pt.cjs).   usage: sh build_xl9.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); RD=$H/../../../remove_dead/tools
XL_TIPX=50 sh $H/build_xl.sh $T/x2.SH $T/x2.PIC >/dev/null   # the build Kuoyi edited (F16XL_2)
SH_MAX=99999 STORES=f16xl_stores.py sh $H/build_xl.sh $T/x6.SH $T/x6.PIC >/dev/null
python3 $H/f16xl_replay.py $T/x2.SH $H/src/F16XL_kuoyi1.SH $T/x6.SH $T/k.SH
python3 $H/f16xl_k1_fix.py $T/k.SH $T/k3.SH 41,-13,1
SH_MAX=99999 python3 $H/f16xl_split.py $T/k3.SH $T/k4.SH | tail -2
python3 $H/f16xl_lept.py $T/k4.SH $T/k5.SH 19,34,1 19,34,2 upper
python3 $H/f16xl_lept.py $T/k5.SH $T/k6.SH 19,34,1 19,34,0 lower
python3 $H/f16xl_rootfix.py $T/k6.SH $T/k7.SH
python3 $H/f16xl_compact.py $T/k7.SH $T/k8.SH | tail -2
python3 $RD/verify.py $T/k7.SH $T/k8.SH | tail -1
python3 $H/f16xl_vapor.py $T/k8.SH $1
sh $H/build_f16d.sh $T/d.SH $2 >/dev/null   # PIC = the shared _F16.PIC of F16.SH / F16D.SH (C canopy glare; XL uses no texel that differs)
test $(stat -c %s $1) -le 65024 || { echo 'over 65,024 B'; exit 1; }
rm -rf $T
md5sum $1 $2; ls -l $1
