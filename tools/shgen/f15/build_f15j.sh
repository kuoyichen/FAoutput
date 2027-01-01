#!/bin/sh
# F-15CJ flame livery (Kuoyi 2026-12-25): F15J.PT ("F-15CJ Eagle") gets its own shape f15j.SH / _f15j.PIC
#   CAMO=J sh build.sh J.SH _J.PIC     (f15j_flame.py at the shape stage)
#   sh build_f15j.sh J.SH _J.PIC PT/F15J.PT OUTDIR
set -e
python3 -c "import sys; d=open(sys.argv[1],'rb').read(); n=d.count(b'_f15.PIC\0'); assert n==3,n; open(sys.argv[2],'wb').write(d.replace(b'_f15.PIC\0',b'_f15j.PIC'))" $1 $4/F15J.SH
cp $2 $4/_F15J.PIC
python3 - $3 $4/F15J.PT <<'PY'
import sys
s = open(sys.argv[1], newline='').read()
assert s.count('string "f15.SH"') == 1; s = s.replace('string "f15.SH"', 'string "f15j.SH"')
open(sys.argv[2], 'w', newline='').write(s)
PY
md5sum $4/F15J.SH $4/_F15J.PIC $4/F15J.PT
