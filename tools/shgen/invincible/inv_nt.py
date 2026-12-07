#!/usr/bin/env python3
"""INVN.NT：只換外形為 invinc.SH，並把近迫武器/機砲掛點移到新船身上（world 單位 = vu*4，x/up/fwd）。
用法：python3 inv_nt.py 原INVN.NT 輸出.NT"""
import sys, re
t = open(sys.argv[1], 'rb').read().decode('latin-1')
t = t.replace('string "invn.SH"', 'string "invinc.SH"')
# hardpoint 0..4 的 x/up/fwd（第 2..4 個 word）
POS = {0: (0, 165, 972),        # 守門員：艏樓
       1: (144, 158, -984),     # 守門員：艉部右舷
       2: (112, 212, -512),     # 守門員：艦島後端
       3: (-176, 150, -200),    # 20 mm：左舷舷側
       4: (176, 150, 520)}      # 20 mm：右舷艦島前
def fix(m):
    k = int(m.group(1)); body = m.group(2)
    if k not in POS: return m.group(0)
    ws = list(re.finditer(r'(    word )(-?\$?[0-9a-fA-F]+)', body))
    x, up, fw = POS[k]
    for w, v in zip(ws[1:4], (x, up, fw)):
        body = body[:w.start(2)] + str(v) + body[w.end(2):] if False else body
    parts = body.split('\r\n')
    idx = [i for i, l in enumerate(parts) if l.startswith('    word ')]
    for i, v in zip(idx[1:4], (x, up, fw)): parts[i] = '    word %d' % v
    return m.group(0)[:m.start(2) - m.start(0)] + '\r\n'.join(parts)
t = re.sub(r';-------- hardpoint (\d+)(.*?)(?=;-------- hardpoint|:ot_names)', fix, t, flags=re.S)
open(sys.argv[2], 'wb').write(t.encode('latin-1'))
