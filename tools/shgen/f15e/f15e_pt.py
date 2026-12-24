#!/usr/bin/env python3
"""F15E.PT for F15E_1: the stock F15E2.PT (F-15E "New": GBU-31 / GBU-12 / F500 / AIM-9 / AIM-120) with the station
positions of the F-15 shape (Kuoyi's F15.PT gun, f15e_stores.py stations) and the official names.
usage: f15e_pt.py PT/F15E2.PT OUT.PT
       f15e_pt.py PT/F15I.PT OUT.PT    (F-15I: same station indexes, positions only, names kept)"""
import sys
POS = {3: (14, 5, 21), 4: (0, -14, 0), 5: (19, -15, 18), 6: (29, -7, 12), 7: (25, -2, 19), 8: (36, -2, 12)}
t = open(sys.argv[1], 'rb').read().decode('latin1').replace('\r\n', '\n')
i, j = t.find(':hards'), t.find(':env')
parts = t[i:j].split(';-------- ')
for n, h in enumerate(parts[1:], 1):
    L = h.split('\n'); hp = int(L[0].split()[1])
    if hp in POS:
        for k, v in zip((2, 3, 4), POS[hp]):
            assert L[k].strip().startswith('word'), L[k]; L[k] = '    word %d' % v
    parts[n] = '\n'.join(L)
t = t[:i] + ';-------- '.join(parts) + t[j:]
for a, b in (('string "F-15E Strike Eagle (New)"', 'string "F-15E Strike Eagle"'), ('string "F15E2.PT"', 'string "F15E.PT"')):
    if 'F15E2.PT' in sys.argv[1]: assert a in t
    t = t.replace(a, b)
open(sys.argv[2], 'wb').write(t.replace('\n', '\r\n').encode('latin1'))
print(sys.argv[2])
