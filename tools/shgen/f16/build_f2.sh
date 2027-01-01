#!/bin/sh
# MTF2 = Mitsubishi F-2A (JKP F31V.PT, shape mtf2.SH) rebuilt on the new F-16 (Kuoyi 2026-12-29 "還有日本 F-2 ，本來在 JKP
# 就有 直接修改蓋掉 ... 機鼻雷達照要改成白色，PT 掛四顆魚叉，用 F16.SH 換塗裝" + his 3-view ref/F2_3view.png and texture
# sheet ref/F2_texture.png). Same-length SH edit (f16f2.py) + own _MTF2.PIC; PT = PT/F16T.PT (livery layout, ROCAF
# Harpoon + Maverick) with Harpoon x2 on hp5 too (4 Harpoons), names F-2A, shape mtf2.SH, maxWt +1,000.
# Base = F16_36 (MK-83 thin store faces split): F2_SH / F2_PIC (default repo SH/F16.SH + PIC/_F16.PIC).
# usage: sh build_f2.sh OUT.SH OUT.PIC OUT.PT [pic_preview.png]
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
python3 $H/f16f2.py ${F2_SH:-$R/SH/F16.SH} ${F2_PIC:-$R/PIC/_F16.PIC} $1 $2 $4
python3 - $R/PT/F16T.PT $3 <<'PY'
import sys
b = open(sys.argv[1], 'rb').read()
for a, c in ((b'string "F-16V"', b'string "F-2A"'), (b'string "F-16V Viper ROCAF Apollo"', b'string "F-2A Viper Zero"'),
             (b'string "F16T.PT"', b'string "F31V.PT"'), (b'string "f16t.SH"', b'string "mtf2.SH"'),
             (b'string "AGM65G.JT"', b'string "AGM84A.JT"'),                          # hp5 Maverick -> Harpoon
             (b'\tptr defaultTypeName5\r\n    byte 16\r\n', b'\tptr defaultTypeName5\r\n    byte 26\r\n'),   # hp5 max 2,600 lb
             (b'    dword 44000\r\n', b'    dword 45000\r\n')):                       # maxWt
    assert b.count(a) == 1, a; b = b.replace(a, c)
open(sys.argv[2], 'wb').write(b)
PY
python3 $R/tools/pt_envfix.py check $3
md5sum $1 $2 $3; ls -l $1 $2 $3
