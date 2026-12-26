#!/usr/bin/env python3
"""A-4 PT store stations for a4_stores.py (Kuoyi 2026-12-26): hp2 centreline, hp3/hp4 inboard L/R, hp5/hp6 outboard L/R.
Positions = store centre of the default store hanging from the drawn pylon (body top at up -11):
  hp2 (0, -14, -6), hp3/hp4 (-+17, -14, -11) (stock had -10 / -13), hp5/hp6 (-+26, -14, -13).
Wing stations may carry AIM-9 (flag bit 0x80 IR, A-4E lacked it); Snakeye racks (MK82HD = 3 bombs, drawn as one) -> MK82.
usage: python3 a4_pt_hards.py IN.PT OUT.PT"""
import re, sys
POS = {2: (0, -14, -6), 3: (-17, -14, -1), 4: (17, -14, -1), 5: (-26, -14, -3), 6: (26, -14, -3)}   # wing: Kuoyi 23:32 stores 10 fwd
t = open(sys.argv[1], encoding='latin1', newline='').read()
for hp, (x, u, f) in POS.items():
    pat = re.compile(r'(;-------- hardpoint %d(\r?\n)    word )(\$[0-9a-f]+)\r?\n    word -?\d+\r?\n    word -?\d+\r?\n    word -?\d+\r?\n' % hp)
    m = pat.search(t); assert m, hp
    fl = int(m.group(3)[1:], 16); nl = m.group(2)
    if hp != 2: fl |= 0x80
    t = t[:m.start()] + m.group(1) + ('$%x' + nl + '    word %d' + nl + '    word %d' + nl + '    word %d' + nl) % (fl, x, u, f) + t[m.end():]
t = t.replace('string "MK82HD.JT"', 'string "MK82.JT"')
open(sys.argv[2], 'w', encoding='latin1', newline='').write(t)
print(sys.argv[2])
