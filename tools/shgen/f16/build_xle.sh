#!/bin/sh
# F16XLE (Kuoyi 2026-12-29): F16XL livery black body / off-white nose (ATF.SH grey 147) / thin yellow edge lines.
# Same-length edit of build_xl9.sh's SH (f16xle.py) + own _F16XLE.PIC; PT = pt/var/F16XL.PT renamed.
# F16XLE_2: on build_xl10 (flaps + his badge), black lit (XLE_UNLIT=0). XL_BUILD=build_xl9.sh XLE_UNLIT=1 = F16XLE_1.
# usage: sh build_xle.sh OUT.SH OUT.PIC OUT.PT
set -e
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d)
sh $H/${XL_BUILD:-build_xl10.sh} $T/xl.SH $T/xl.PIC >/dev/null
python3 $H/f16xle.py $T/xl.SH $T/xl.PIC $1 $2
python3 - $H/pt/var/F16XL.PT $3 <<'PY'
import sys
b = open(sys.argv[1], 'rb').read()
for a, c in ((b'string "F-16XL"', b'string "F-16XLE"'), (b'string "F-16XL Cranked Arrow"', b'string "F-16XLE Cranked Arrow"'),
             (b'string "F16XL.PT"', b'string "F16XLE.PT"'), (b'string "f16xl.SH"', b'string "f16xle.SH"')):
    assert b.count(a) == 1, a; b = b.replace(a, c)
open(sys.argv[2], 'wb').write(b)
PY
rm -rf $T
md5sum $1 $2 $3; ls -l $1
