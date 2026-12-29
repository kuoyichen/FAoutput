#!/bin/sh
# F16TI (Kuoyi 2026-12-29 "製作做F-16虎紋塗裝, 拿我們最早改的 F16.SH 來換塗裝，名稱為 F16TI.SH"): tiger-stripe livery from
# ref/F16TI_3view.png + ref/F16TI_texture.png (fins). Same-length edit (f16ti.py) + own _F16TI.PIC; PT = PT/F16C.PT renamed.
# Base = F16_36 (MK-83 thin store faces split): TI_SH / TI_PIC (default repo SH/F16.SH + PIC/_F16.PIC).
# usage: sh build_ti.sh OUT.SH OUT.PIC OUT.PT [pic_preview.png]
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
python3 $H/f16ti.py ${TI_SH:-$R/SH/F16.SH} ${TI_PIC:-$R/PIC/_F16.PIC} $1 $2 $4
python3 - $R/PT/F16C.PT $3 <<'PY'
import sys
b = open(sys.argv[1], 'rb').read()
for a, c in ((b'string "F-16CJ"', b'string "F-16 Tiger"'), (b'string "F-16CJ Falcon Blk 50D"', b'string "F-16 Tiger Stripe"'),
             (b'string "F16C.PT"', b'string "F16TI.PT"'), (b'string "f16.SH"', b'string "f16ti.SH"')):
    assert b.count(a) == 1, a; b = b.replace(a, c)
open(sys.argv[2], 'wb').write(b)
PY
md5sum $1 $2 $3; ls -l $1 $2 $3
