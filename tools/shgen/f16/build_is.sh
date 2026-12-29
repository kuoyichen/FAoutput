#!/bin/sh
# F16IS (Kuoyi 2026-12-29): Israeli F-16I Sufa desert camo on the two-seat spine + CFT F16I (f16is.py, same-length SH
# edit + own _F16IS.PIC); PT = the F16I PT renamed.  Reference: src/is_tex/F16IS_ref.png (his 3-view).
# usage: sh build_is.sh F16I.SH _F16.PIC F16I.PT OUT.SH OUT.PIC OUT.PT [preview.png]
set -e
H=$(cd "$(dirname "$0")" && pwd)
python3 $H/f16is.py $1 $2 $H/src/is_tex/F16IS_ref.png $4 $5 $7
python3 - $3 $6 <<'PY'
import sys
b = open(sys.argv[1], 'rb').read()
for a, c in ((b'string "F-16I"', b'string "F-16IS"'), (b'string "F-16I Sufa"', b'string "F-16I Sufa Desert"'),
             (b'string "F16I.PT"', b'string "F16IS.PT"'), (b'string "f16i.SH"', b'string "f16is.SH"')):
    assert b.count(a) == 1, a; b = b.replace(a, c)
open(sys.argv[2], 'wb').write(b)
PY
md5sum $4 $5 $6; ls -l $4 $5 $6
