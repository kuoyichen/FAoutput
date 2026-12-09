#!/usr/bin/env python3
"""SHOK.NT：翔鶴（Shokaku 1942）NPC 檔，從 ESSE.NT（$c8331 _CARRIERProc、攔截索）改：外形 shok.SH、名稱 Shokaku。
武器照實艦：8 座 12.7 cm 連裝高角砲（KS19.JT 代用，和 ESSE 一樣），25 mm 三連裝機銃（M1939 / 20MM_4 代用）。
規則（Kuoyi 2026-12-09）：只有一個主武器 $8（hp0），其餘武器全部 $a；感測器不動。掛點數維持 15（OBJ 大小字不用改）。
座標 world = vu*4（x 右舷, up, fwd）。視角（nt_eye）放在艦島頂。
用法：python3 shok_nt.py ESSE.NT SHOK.NT"""
import sys, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nt_eye import set_eye
P, S = 49140, 16380            # 左舷、右舷方向
H = [  # (flags, x, up, fwd, slewH, slewP, limH, limP, JT, qty, 註解)
    ('$8', 164, 118, -544, S, 0, 16380, 16380, 'KS19.JT', 32767, '12.7cm 連裝 右舷後 1（主武器）'),
    ('$a', 164, 118, -402, S, 0, 16380, 16380, 'KS19.JT', 32767, '12.7cm 連裝 右舷後 2'),
    ('$a', 152, 118, 586, S, 0, 16380, 16380, 'KS19.JT', 32767, '12.7cm 連裝 右舷前 1'),
    ('$a', 152, 118, 759, S, 0, 16380, 16380, 'KS19.JT', 32767, '12.7cm 連裝 右舷前 2'),
    ('$a', -160, 118, -719, P, 0, 16380, 16380, 'KS19.JT', 32767, '12.7cm 連裝 左舷後 1'),
    ('$a', -160, 118, -576, P, 0, 16380, 16380, 'KS19.JT', 32767, '12.7cm 連裝 左舷後 2'),
    ('$a', -152, 118, 560, P, 0, 16380, 16380, 'KS19.JT', 32767, '12.7cm 連裝 左舷前 1'),
    ('$a', -152, 118, 760, P, 0, 16380, 16380, 'KS19.JT', 32767, '12.7cm 連裝 左舷前 2'),
    ('$a', -168, 128, -419, P, 0, 16380, 16380, 'M1939.JT', 32767, '25mm 三連裝 左舷'),
    ('$a', -168, 128, 180, P, 0, 16380, 16380, '20MM_4.JT', 32767, '25mm 三連裝 左舷前'),
    ('$a', 150, 128, -960, S, 0, 16380, 16380, 'M1939.JT', 32767, '25mm 三連裝 右舷後'),
    ('$a', 176, 128, 208, S, 0, 16380, 16380, '20MM_4.JT', 32767, '25mm 三連裝 右舷（艦島後）'),
    ('$a', 0, 104, 1192, 0, 0, 21840, 16380, 'M1939.JT', 32767, '25mm 三連裝 艦艏'),
    ('$8', 0, 0, 0, 0, 0, 0, 0, 'VIS360OL.SEE', 1, '目視'),
    ('$8', 0, 0, 0, 0, 0, 0, 0, 'TU160R.SEE', 1, '雷達（21 號電探代用）'),
]
src = open(sys.argv[1], 'rb').read().decode('latin-1')
s = src.replace('\r\n', '\n')
assert s.count('string "essex.SH"') == 1 and '    byte 15\n\tptr hards' in s
s = s.replace('string "essex.SH"', 'string "shok.SH"').replace('string "ESSE.NT"', 'string "SHOK.NT"')
s = s.replace('string "Essex Class CV"', 'string "Shokaku Class CV"').replace('string "Essex"', 'string "Shokaku"')
a = s.index(':hards\n'); b = s.index(':ot_names')
hp = [':hards']
for k, (fl, x, up, fw, sh, sp, lh, lp, jt, q, note) in enumerate(H):
    hp += [f';-------- hardpoint {k}', f'    word {fl}', f'    word {x}', f'    word {up}', f'    word {fw}', f'    word {sh}',
           f'    word {sp}', f'    word {lh}', f'    word {lp}', f'\tptr defaultTypeName{k}', '    byte 0', f'    word {q}', '    byte 0']
s = s[:a] + '\n'.join(hp) + '\n' + s[b:]
for k, h in enumerate(H):
    s, n = re.subn(rf'(:defaultTypeName{k}\n\tstring ")[^"]*(")', rf'\g<1>{h[8]}\g<2>', s)
    assert n == 1, k
t = set_eye(s.replace('\n', '\r\n'), 160, 268, 368)
open(sys.argv[2], 'wb').write(t.encode('latin-1'))
for k, h in enumerate(H): print(k, h[0], h[8], h[10])
