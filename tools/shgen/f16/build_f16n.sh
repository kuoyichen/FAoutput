#!/bin/sh
# F16N (Kuoyi 2026-12-29 "做F-16美國海軍F-16N塗裝, 拿我們最早改的 F16.SH 來換塗裝，名稱為 F16N.SH"): US Navy F-16N
# aggressor three-tone camo from his texture sheet ref/F16N_ref.png on the current single-seat F16.SH (F16_35),
# same-length re-UV/recolour (f16n.py) + own _F16N.PIC; PT = PT/F16C.PT renamed (shape f16n.SH).
# N_SRC / N_PIC override the base (F16N_2 = F16_36 + its _F16.PIC, MK-83 thin-face split, PR #1313).
# usage: sh build_f16n.sh OUT.SH OUT.PIC OUT.PT [preview_dir]
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
python3 $H/f16n.py ${N_SRC:-$R/SH/F16.SH} ${N_PIC:-$R/PIC/_F16.PIC} $H/ref/F16N_ref.png $1 $2 $4
python3 - $R/PT/F16C.PT $3 <<'PY'
import sys
b = open(sys.argv[1], 'rb').read()
for a, c in ((b'string "F-16CJ"', b'string "F-16N"'), (b'string "F-16CJ Falcon Blk 50D"', b'string "F-16N Navy Aggressor"'),
             (b'string "F16C.PT"', b'string "F16N.PT"'), (b'string "f16.SH"', b'string "f16n.SH"')):
    assert b.count(a) == 1, a; b = b.replace(a, c)
open(sys.argv[2], 'wb').write(b)
PY
md5sum $1 $2 $3; ls -l $1 $2
