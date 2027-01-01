#!/bin/sh
# F16T (Kuoyi 2026-12-29): F-16 ROCAF "Apollo" (太陽神) tail livery on SH/F16.SH (F16_35) + own _F16T.PIC; PT from PT/F16C.PT.
# F16T_2: F16_SRC=F16_36.SH (MK-83 fuze split, PR #1313) until SH/F16.SH is updated.
# usage: sh build_f16t.sh OUT.SH OUT.PIC OUT.PT [canvas_preview.png]
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
python3 $H/f16t.py ${F16_SRC:-$R/SH/F16.SH} ${F16_PIC:-$R/PIC/_F16.PIC} $H/src/f16t_ref.png $1 $2 $4
python3 - $R/PT/F16C.PT $3 <<'PY'
import sys
b = open(sys.argv[1], 'rb').read()
for a, c in ((b'string "F-16CJ"\r', b'string "F-16V"\r'), (b'string "F-16CJ Falcon Blk 50D"', b'string "F-16V Viper ROCAF Apollo"'),
             (b'string "F16C.PT"', b'string "F16T.PT"'), (b'string "f16.SH"', b'string "f16t.SH"')):
    if b.count(a) != 1: a, c = a.rstrip(b'\r'), c.rstrip(b'\r')
    assert b.count(a) == 1, a; b = b.replace(a, c)
open(sys.argv[2], 'wb').write(b)
PY
md5sum $1 $2 $3
