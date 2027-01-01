#!/usr/bin/env python3
"""KAGA.NT：從原版 ELIZ.NT（$108331 VTOL 起飛、_CARRIERProc）改成護衛艦加賀：外形 kaga.SH、名稱 Kaga，
武器照實艦：2x Phalanx 1B（PHALANX.JT）+ 2x SeaRAM（FA 沒有 RAM，用 SEA_SPAR.JT 代替）+ 2 感測器。
掛點數 14 → 6，OBJ 大小字 498/366 每少一個掛點 -24/-17。座標 world = vu*4（x 右舷, up, fwd）。
用法：python3 kaga_nt.py 原ELIZ.NT 輸出.NT"""
import sys, re

# (旗標, x, up, fwd, 方向, 俯仰, 弧1, 弧2, JT/SEE, 數量)
HP = [(0xa, -184, 176, 1200, 49140, 0, 16380, 16380, 'PHALANX.JT', 1500),   # 左舷艏
      (0xa, 176, 176, -1200, 16380, 0, 16380, 16380, 'PHALANX.JT', 1500),   # 右舷艉
      (0x8, 184, 176, 1184, 0, 16380, 32760, 0, 'SEA_SPAR.JT', 11),     # SeaRAM 右舷艏
      (0x8, -176, 176, -1208, 0, 16380, 32760, 0, 'SEA_SPAR.JT', 11),   # SeaRAM 左舷艉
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
t = t.replace('string "Queen Elizabeth"', 'string "Kaga"').replace('string "Q. Elizabeth"', 'string "Kaga"').replace('string "Queen Elizabeth Class CVF"', 'string "Izumo Class DDH-184 Kaga"')
t = t.replace('string "ELIZ.NT"', 'string "KAGA.NT"').replace('string "cdeg.SH"', 'string "kaga.SH"')
assert 'kaga.SH' in t and 'KAGA.NT' in t and t.count('ptr defaultTypeName') == len(HP)
# 視角（Kuoyi 2026-12-07：移到艦橋上，往前、往後看都不被擋）：主桅頂上 (x 42.5, f -3, z ZD+75 vu)
sys.path.insert(0, __import__('os').path.dirname(__file__)); from nt_eye import set_eye
t = set_eye(t, 170, 460, -12)
open(sys.argv[2], 'wb').write(t.encode('latin-1'))
