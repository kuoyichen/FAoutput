#!/bin/sh
# F-15A (Kuoyi 2026-12-24): F15.SH / _F15.PIC / F15.PT copied as F15A, texture name _f15a.PIC, PT names F-15A / F-15A Eagle /
# F15A.PT / f15a.SH, same hardpoint positions, period stores only: hp5 AIM-7E x4, hp7/hp9 AIM-9B, hp8 AIM-7E, hp6 F500 tanks
# usage: sh build_f15a.sh F15.SH _F15.PIC F15.PT OUTDIR
set -e
python3 -c "import sys; d=open(sys.argv[1],'rb').read(); n=d.count(b'_f15.PIC\0'); assert n==3,n; open(sys.argv[2],'wb').write(d.replace(b'_f15.PIC\0',b'_f15a.PIC'))" $1 $4/F15A.SH
cp $2 $4/_F15A.PIC
python3 - $3 $4/F15A.PT <<'PY'
import sys
s = open(sys.argv[1], newline='').read()
for a, b in (('"F-15C"', '"F-15A"'), ('"F-15C Eagle"', '"F-15A Eagle"'), ('"F15.PT"', '"F15A.PT"'), ('"f15.SH"', '"f15a.SH"')):
    assert s.count('string ' + a) == 1, a; s = s.replace('string ' + a, 'string ' + b)
L = s.split('\n')
for n, jt in ((5, 'AIM7E.JT'), (7, 'AIM9B.JT'), (8, 'AIM7E.JT'), (9, 'AIM9B.JT')):
    i = next(k for k, l in enumerate(L) if l.strip() == ':defaultTypeName%d' % n)
    a, _, c = L[i + 1].split('"'); L[i + 1] = a + '"' + jt + '"' + c
open(sys.argv[2], 'w', newline='').write('\n'.join(L))
PY
md5sum $4/F15A.SH $4/_F15A.PIC $4/F15A.PT
