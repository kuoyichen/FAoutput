#!/bin/sh
# F16TB (Kuoyi 2026-12-29 "做F-16雷鳥塗裝, 拿我們最早改的 F16.SH 來換塗裝，名稱為 F16TB.SH"): USAF Thunderbirds livery.
# Same-length edit of the repo F16.SH (F16_35, 4cda8f7a) by f16tb.py + own _F16TB.PIC; PT = repo PT/F16C.PT renamed.
# usage: sh build_tb.sh OUT.SH OUT.PIC OUT.PT
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
# F16TB_2: base = F16_36 (stores split, MK-83 fuze crash fix): TB_SH=.../F16_36.SH TB_PIC=.../_F16.PIC of f16/sc7
python3 $H/f16tb.py ${TB_SH:-$R/SH/F16.SH} ${TB_PIC:-$R/PIC/_F16.PIC} $1 $2
python3 - $R/PT/F16C.PT $3 <<'PY'
import sys
b = open(sys.argv[1], 'rb').read()
for a, c in ((b'string "F-16CJ"', b'string "F-16C TB"'), (b'string "F-16CJ Falcon Blk 50D"', b'string "F-16C Thunderbirds Blk 52"'),
             (b'string "F16C.PT"', b'string "F16TB.PT"'), (b'string "f16.SH"', b'string "f16tb.SH"')):
    assert b.count(a) == 1, a; b = b.replace(a, c)
open(sys.argv[2], 'wb').write(b)
PY
md5sum $1 $2 $3; ls -l $1 $2 $3
