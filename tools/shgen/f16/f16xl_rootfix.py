#!/usr/bin/env python3
"""F16XL_7 (Kuoyi 2026-12-29 "主翼與機身接合處有一個空缺"): wing root front closed.
F16XL_5 raised only the UPPER copy of the root leading-edge point (19,34,1) -> (19,34,2); the lower copy stayed at up 1,
so the lower wing's root fan triangle (14,-34,0)-(19,34,1)-(18,34,0) stood at 45 deg, faced sideways and was lit
black: the long dark band along the body seen from the side.  And the root front was open between the two copies.
Here (after `f16xl_lept.py ... 19,34,1 19,34,0 lower`, which flattens that triangle) each side gets a small block, called
(`6E` rel32) from its lower-surface site right after the surface table, with 3 faces that close the root front:
  wedge (19,34,0)-(21,27,1)-(19,34,2) (the wing's root end, facing out / forward) and the two triangles between the
  wing root (18..19,34, up 0 / 2) and the strake leading-edge point (19,34,1), facing forward.
usage: python3 f16xl_rootfix.py IN.SH OUT.SH"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [SG, os.path.join(SG, 'f15'), HERE]
from sh_subdivide import pe_sections, insert_blocks
from f18_gear import shrink_reloc
import f16xl_split as SP

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
FLAT, COL = 0x261, int(os.environ.get('ROOT_COL', '156'))
src, dst = sys.argv[1:3]
d = bytearray(open(src, 'rb').read())
pe, opt, secs = pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE')
c = bytearray(d[code['ro']:code['ro'] + code['vs']])
tail = bytes(c).rfind(SIG); assert tail > 0
tables = {}
k = 0
while True:
    k = bytes(c).find(b'\x82\x00\x0f\x00\xc0\x12', k)
    if k < 0: break
    P = [struct.unpack_from('<3h', c, k + 6 + 6 * i) for i in range(15)]
    sx = 1 if P[0][0] > 0 else -1
    if P[0][2] == 0:
        assert P[3] == (sx * 19, 34, 0), ('run f16xl_lept lower first', P[3])
        tables[sx] = k
    k += 1
assert len(tables) == 2
sites = {}
for o in range(0x80, tail - 9):
    if c[o] == 0x6E and c[o + 1] == 0 and c[o + 6] == 0x38:
        t = o + 6 + struct.unpack_from('<i', c, o + 2)[0]
        for sx, tk in tables.items():
            if t == tk - 18 or t == tk or (tk - 40 < t < tk):
                sites[sx] = o
assert len(sites) == 2, sites
blk = bytearray(); calls = {}
for sx in (1, -1):
    X = lambda x: sx * x
    pts = [(X(18), 34, 0), (X(19), 34, 0), (X(21), 27, 1), (X(19), 34, 2), (X(18), 34, 2), (X(19), 34, 1)]
    calls[sx] = tail + len(blk)
    b = bytearray(struct.pack('<BBHH', 0x82, 0, len(pts), 600 * 8) + b''.join(struct.pack('<3h', *p) for p in pts))
    for idx, ref in (([1, 2, 3], (sx, 0, 1)), ([0, 1, 5], (0, 0, 1)), ([4, 5, 3], (0, 0, 1))):
        fb, n, p = SP.face(FLAT, COL, [600 + i for i in idx], [pts[i] for i in idx], ref)
        b += fb
    b += b'\x1e'
    blk += b
blk += b'\x00' * (len(blk) % 2)
for sx, o in sites.items():
    end = o + 9 + struct.unpack_from('<h', c, o + 7)[0]
    assert end - o >= 15, ('no room at the site', hex(o), end - o)
    c[o + 6:o + 15] = b'\x6e\x00' + struct.pack('<i', calls[sx] - (o + 12)) + b'\x38' + struct.pack('<h', end - (o + 15))
out = shrink_reloc(insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk)))
open(dst, 'wb').write(out)
print('root front closed: sites', {k: hex(v) for k, v in sites.items()}, '+%d B ->' % len(blk), dst, len(out))
