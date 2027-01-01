#!/bin/sh
# F100C_8 = F100C_7 (Kuoyi's edit2 + bigger flame) with the ww2auto store slots switched off and the stores of
# Kuoyi's PT drawn with pylons (f100_stores.py: tanks hp3, AIM-9B hp4, MK-84 / MK-82 hp5), PT = his F100C.PT with
# hp5 = MK84.JT x2 (max weight 4,200 lb by the PT Editor auto-weight rule).  PIC = his _F100C.PIC (unchanged here).
# usage: sh build8.sh OUT.SH OUT.PT
set -e
H=$(cd "$(dirname "$0")" && pwd); W=${W:-/tmp/f100/w8b}; mkdir -p $W
W=$W sh $H/build7.sh $W/v7.SH
python3 $H/f100_nostores.py $W/v7.SH $W/ns.SH
python3 $H/f100_stores.py $W/ns.SH $1 | tail -2
python3 - $H/F100C_kuoyi.PT $2 <<'PY'
import sys
s = open(sys.argv[1], 'rb').read()
for a, b in ((b'\tptr defaultTypeName5\r\n    byte 13\r\n', b'\tptr defaultTypeName5\r\n    byte 42\r\n'),
             (b':defaultTypeName5\r\n\tstring "MK82.JT"', b':defaultTypeName5\r\n\tstring "MK84.JT"')):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
open(sys.argv[2], 'wb').write(s)
PY
