#!/usr/bin/env python3
"""ESSE.NT：shape 改 essex.SH，掛點換成 1943 年 USS Essex 的防空火砲（只有砲，沒有飛彈），位置對準 ESSEX.SH。
座標（世界單位 = SH 頂點 ×4）：x 右舷、up 水線以上、fwd 前。
v6（2026-12-08）：v5 全部掛點都是 $a（副武器），Essex 不再開砲；改成和原廠 FLETCH.NT 一樣：5" 砲 KS19 = $8 主武器，40mm/20mm = $a。
用法：python3 essex_nt.py 原ESSE.NT 輸出.NT"""
import sys, re
H = [  # (flags, x, up, fwd, slewH, slewP, limH, limP, JT, qty, 註解)
    ('$8', 132, 196, 358, 0, 0, 21840, 16380, 'KS19.JT', 32767, '5"/38 雙聯裝 1（艦島前方）'),
    ('$8', 132, 196, 252, 0, 0, 21840, 16380, 'KS19.JT', 32767, '5"/38 雙聯裝 2（艦島前方）'),
    ('$8', 132, 196, -240, 32760, 0, 21840, 16380, 'KS19.JT', 32767, '5"/38 雙聯裝 3（艦島後方）'),
    ('$8', 132, 196, -324, 32760, 0, 21840, 16380, 'KS19.JT', 32767, '5"/38 雙聯裝 4（艦島後方）'),
    ('$8', -164, 152, 710, 49140, 0, 16380, 16380, 'KS19.JT', 32767, '5"/38 單裝 ×2（左舷前方走廊）'),
    ('$8', -164, 152, -1040, 49140, 0, 16380, 16380, 'KS19.JT', 32767, '5"/38 單裝 ×2（左舷後方走廊）'),
    ('$a', 0, 176, 1300, 0, 0, 21840, 16380, 'M1939.JT', 32767, '40mm 四聯裝（艦艏）'),
    ('$a', 140, 330, 130, 0, 0, 32760, 16380, 'M1939.JT', 32767, '40mm 四聯裝（艦島前上方）'),
    ('$a', 136, 300, -116, 32760, 0, 32760, 16380, 'M1939.JT', 32767, '40mm 四聯裝（艦島後上方）'),
    ('$a', -195, 156, -500, 49140, 0, 16380, 16380, 'M1939.JT', 32767, '40mm 四聯裝 ×3（左舷砲座）'),
    ('$a', 186, 156, -650, 16380, 0, 16380, 16380, 'M1939.JT', 32767, '40mm 四聯裝 ×2（右舷砲座 + 艦艉）'),
    ('$a', 156, 160, 900, 16380, 0, 16380, 16380, '20MM_4.JT', 32767, '20mm Oerlikon（右舷走廊）'),
    ('$a', -160, 160, -1100, 49140, 0, 16380, 16380, '20MM_4.JT', 32767, '20mm Oerlikon（左舷走廊）'),
    ('$8', 0, 0, 0, 0, 0, 0, 0, 'VIS360OL.SEE', 1, '目視'),
    ('$8', 0, 0, 0, 0, 0, 0, 0, 'TU160R.SEE', 1, '雷達'),
]
src = open(sys.argv[1], 'rb').read().decode('latin-1')
nl = '\r\n' if '\r\n' in src else '\n'
s = src.replace(nl, '\n')
assert s.count('string "esse.SH"') == 1 and '    byte 15\n\tptr hards' in s
s = s.replace('string "esse.SH"', 'string "essex.SH"')
a = s.index(':hards\n'); b = s.index(':ot_names')
hp = [':hards']
for k, (fl, x, up, fw, sh, sp, lh, lp, jt, q, note) in enumerate(H):
    hp += [f';-------- hardpoint {k}', f'    word {fl}', f'    word {x}', f'    word {up}', f'    word {fw}', f'    word {sh}',
           f'    word {sp}', f'    word {lh}', f'    word {lp}', f'\tptr defaultTypeName{k}', '    byte 0', f'    word {q}', '    byte 0']
s = s[:a] + '\n'.join(hp) + '\n' + s[b:]
for k, h in enumerate(H):
    s, n = re.subn(rf'(:defaultTypeName{k}\n\tstring ")[^"]*(")', rf'\g<1>{h[8]}\g<2>', s)
    assert n == 1, k
open(sys.argv[2], 'wb').write(s.replace('\n', nl).encode('latin-1'))
for k, h in enumerate(H): print(k, h[8], h[10])
