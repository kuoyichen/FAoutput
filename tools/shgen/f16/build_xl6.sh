#!/bin/sh
# F16XL_6 (Kuoyi 2026-12-29 "我要讓 XL 能掛 A-6 那種六連裝 MK82"): build_xl.sh with f16xl_stores.py (MER / TER six- and
# three-pack Mk-82 racks on the inner / mid wing stations), then Kuoyi's own edits of F16XL_2 (src/F16XL_kuoyi1.SH)
# replayed onto it (f16xl_replay.py), then the F16XL_3..5 steps (crank point, elevon split, root LE thickness) and
# shcompact (dead bytes out: FA's 65,024-byte SH limit).   usage: sh build_xl6.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); RD=$H/../../../remove_dead/tools
XL_TIPX=50 sh $H/build_xl.sh $T/x2.SH $T/x2.PIC >/dev/null   # the build Kuoyi edited (F16XL_2)
XL_RACK=mer XL_TIPX=50 XL_TIPF=-32 BOMBFIX=0 SH_MAX=99999 STORES=f16xl_stores.py sh $H/build_xl.sh $T/x6.SH $2 >/dev/null
python3 $H/f16xl_replay.py $T/x2.SH $H/src/F16XL_kuoyi1.SH $T/x6.SH $T/k.SH
python3 $H/f16xl_k1_fix.py $T/k.SH $T/k3.SH 41,-13,1
SH_MAX=99999 python3 $H/f16xl_split.py $T/k3.SH $T/k4.SH | tail -2
python3 $H/f16xl_lept.py $T/k4.SH $T/k5.SH 19,34,1 19,34,2 upper
python3 $H/f16xl_compact.py $T/k5.SH $1 | tail -2
python3 $RD/verify.py $T/k5.SH $1 | tail -1
test $(stat -c %s $1) -le 65024 || { echo 'over 65,024 B'; exit 1; }
rm -rf $T
md5sum $1 $2; ls -l $1
