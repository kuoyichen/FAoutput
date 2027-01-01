#!/bin/sh
# F16CCV (Kuoyi 2026-12-29 "做F-16 CCV，從 F16.SH 改 取消進氣口下方兩個夾艙的SH空間，在進氣口下方加兩片小翼，要能隨動飛機操作
# ... PT機動性要增強"): F16_36 chain (build34.sh, stores thin-face split) with NOPOD=1 (no intake pods / pod pylons)
# -> f16_canard.py (two moving canards under the intake) -> f16ccv.py (CCV livery, own _F16CCV.PIC) ; PT = f16ccv_pt.cjs.
# PT = F16X.PT since F16CCV_3 (replaces the JKP's AFTI F16X.PT, same names).
# usage: sh build_ccv.sh OUT.SH OUT.PIC OUT.PT [preview.png]      (CCV_PIC = base picture, default repo PIC/_F16.PIC)
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; T=$(mktemp -d)
NOPOD=1 sh $H/build34.sh $T/np.SH >/dev/null
python3 $H/f16_canard.py $T/np.SH $T/c.SH
python3 $H/f16ccv.py $T/c.SH ${CCV_PIC:-$R/PIC/_F16.PIC} $1 $2 $4
node $H/f16ccv_pt.cjs $R/PT/F16C.PT $3 >/dev/null
python3 $R/tools/pt_envfix.py check $3
rm -rf $T
md5sum $1 $2 $3; ls -l $1 $2 $3
