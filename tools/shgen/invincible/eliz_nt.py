#!/usr/bin/env python3
"""ELIZ.NT：原版 ELIZ.NT（外形 cdeg.SH，8x 20mm + Sea Sparrow + MIS）→ 外形 eliz.SH，武器照實艦：
3x Phalanx 1B（PHALANX.JT）+ 4x DS30M Mk2 30 mm（FA 沒有 30 mm 單管，用 20MM_4.JT 代替，同 INVN/SHEFFIEL）+ 2 感測器。
掛點數 14 → 9，OBJ 大小字 498/366 每少一個掛點 -24/-17。座標 world = vu*4（x 右舷, up, fwd）。
用法：python3 eliz_nt.py 原ELIZ.NT 輸出.NT"""
2026-12-09：3 座 Phalanx 改成 0x8 主武器（全部副武器 $a 時 AI 不開火，見 tools/nt_check.py）。
import sys, re

# (旗標, x, up, fwd, 方向, 俯仰, 弧1, 弧2, JT/SEE, 數量)
HP = [(0x8, 320, 204, 780, 16380, 0, 16380, 16380, 'PHALANX.JT', 1500),     # 右舷艏（前艦島前）
      (0x8, -312, 204, 712, 49140, 0, 16380, 16380, 'PHALANX.JT', 1500),    # 左舷艏（滑跳甲板後）
      (0x8, 160, 144, -1432, 32760, 0, 16380, 16380, 'PHALANX.JT', 1500),   # 艉
      (0xa, -376, 196, 480, 49140, 0, 16380, 10920, '20MM_4.JT', 4000),     # 30 mm 左前
      (0xa, 368, 196, 320, 16380, 0, 16380, 10920, '20MM_4.JT', 4000),      # 30 mm 右前
      (0xa, -376, 196, -1200, 49140, 0, 16380, 10920, '20MM_4.JT', 4000),   # 30 mm 左後
      (0xa, 368, 196, -1160, 16380, 0, 16380, 10920, '20MM_4.JT', 4000),    # 30 mm 右後
      (0x8, 0, 0, 0, 0, 0, 0, 0, 'VIS360OL.SEE', 1),
      (0x8, 0, 0, 0, 0, 0, 0, 0, 'E2R.SEE', 1)]

t = open(sys.argv[1], 'rb').read().decode('latin-1')
NL = '\r\n'
n_old = int(re.search(r'    byte (\d+)\r\n\tptr hards', t).group(1))
dn = n_old - len(HP)
t = t.replace('    word 498\r\n    word 366\r\n', '    word %d\r\n    word %d\r\n' % (498 - 24 * dn, 366 - 17 * dn), 1)
t = t.replace('    byte %d\r\n\tptr hards' % n_old, '    byte %d\r\n\tptr hards' % len(HP), 1)
hards = ''
for k, (fl, x, up, fw, h, p, a1, a2, name, q) in enumerate(HP):
    hards += (f';-------- hardpoint {k}{NL}    word ${fl:x}{NL}' + ''.join(f'    word {v}{NL}' for v in (x, up, fw, h, p, a1, a2)) +
              f'\tptr defaultTypeName{k}{NL}    byte 0{NL}    word {q}{NL}    byte 0{NL}')
names = ''.join(f':defaultTypeName{k}{NL}\tstring "{hp[8]}"{NL}' for k, hp in enumerate(HP))
t = re.sub(r':hards\r\n.*?(?=:ot_names)', lambda m: ':hards' + NL + hards, t, flags=re.S)
t = re.sub(r':defaultTypeName0\r\n.*?(?=\tend)', lambda m: names, t, flags=re.S)
t = t.replace('string "cdeg.SH"', 'string "eliz.SH"')
assert 'eliz.SH' in t and t.count('ptr defaultTypeName') == len(HP)
# 視角（Kuoyi 2026-12-07：移到艦橋上，往前、往後看都不被擋）：前艦島 S1850M 雷達頂上 (x 67, f 138, z 127 vu)
sys.path.insert(0, __import__('os').path.dirname(__file__)); from nt_eye import set_eye
t = set_eye(t, 268, 508, 552)
open(sys.argv[2], 'wb').write(t.encode('latin-1'))
