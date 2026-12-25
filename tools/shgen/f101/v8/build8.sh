#!/bin/sh
# F101A_8 = F101A_7 + PT stores drawn against the belly, no pylons (2 x F350.GAS tanks, 1 x MK-82).
# usage: F6PIC=<F101A_6 PIC> sh build8.sh OUT.SH OUT.PIC OUT.PT
set -e
H=$(cd "$(dirname "$0")" && pwd); W=${W:-/tmp/f101/w12}; mkdir -p $W
W=$W sh $H/../v7/build7.sh $W/f7.SH $2
python3 $H/f101_stores.py $W/f7.SH $1
python3 - $H/../F101A.PT $3 <<'PY'
import sys
s = open(sys.argv[1], 'rb').read()
a = b"    word $705\r\n    word 10\r\n    word -10\r\n"
assert s.count(a) == 1
open(sys.argv[2], 'wb').write(s.replace(a, b"    word $705\r\n    word 10\r\n    word -9\r\n"))
PY
