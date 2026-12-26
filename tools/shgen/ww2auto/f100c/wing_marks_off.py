#!/usr/bin/env python3
"""F100C_9 (Kuoyi 2026-12-27 "移除主翼上的 USAF字樣與美國國徽，機身美國國徽保留"): erase the painted wing star-and-bar
(upper left / lower right) and USAF letters (upper right / lower left) from _F100C.PIC.  The four wing planar blocks
sit at rows 300..700, u >= 100; the only pixels there in the marking colours (159 black letters, 141 blue, 144 white,
177 red) are those markings (counts = what ww2auto painted: 606 / 476 / 268 / 34).  Each is refilled with the most
common colour of its already-silver neighbours (grown inwards), so the polished-metal streaks and panel lines run on.
The fuselage star (side blocks) is outside this area and stays.  usage: wing_marks_off.py IN.PIC OUT.PIC"""
import struct, sys, collections
import numpy as np
MARK = (159, 141, 144, 177)
R0, R1, U0 = 300, 700, 100
b = bytearray(open(sys.argv[1], 'rb').read())
fmt, w, h, po, ps, pao, pas = struct.unpack('<HIIIIII', b[:26]); ro, rs = struct.unpack('<II', b[0x22:0x2a])
assert fmt == 0 and w == 256
offs = struct.unpack('<%dI' % h, b[ro:ro + rs]) if rs == 4 * h else [po + i * w for i in range(h)]
P = np.array([list(b[o:o + w]) for o in offs[R0:R1]], np.int32)
bad = np.isin(P, MARK); bad[:, :U0] = False
cnt = collections.Counter(P[bad].tolist()); print('marking pixels', dict(cnt))
assert cnt == {159: 606, 141: 476, 144: 268, 177: 34}, 'unexpected marking pixels (PIC changed?)'
while bad.any():
    todo = []
    for y, x in zip(*np.nonzero(bad)):
        nb = [P[yy, xx] for yy in range(y - 1, y + 2) for xx in range(x - 1, x + 2)
              if 0 <= yy < P.shape[0] and U0 <= xx < w and not bad[yy, xx]]
        if len(nb) >= 3: todo.append((y, x, collections.Counter(nb).most_common(1)[0][0]))
    assert todo
    for y, x, v in todo: P[y, x] = v; bad[y, x] = False
for i, o in enumerate(offs[R0:R1]): b[o:o + w] = bytes(P[i].astype(np.uint8).tolist())
open(sys.argv[2], 'wb').write(b)
print('wrote', sys.argv[2])
