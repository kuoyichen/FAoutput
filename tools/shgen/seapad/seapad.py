"""SEAPAD: a landable "seaplane alighting area" placed on the sea (Kuoyi 2026-12-06).

FA turns every touchdown on a water terrain tile into a crash (FA.EXE 0x4774f0: surface kind 1 -> result 7), but a
landable object box (F2 record flag 0x80, id 0x10, typedef +9 & 0x408000, as on runways / DTSTRP / carriers)
counts as dry ground. So: a copy of the stock dirt strip DTSTRP (SH + OT, _STRIPProc, typedef $108021) stretched
to a seaplane lane, repainted as a marked sea lane (seapad.PIC), its 0x10 box top a few FA ft above the water.
Place SEAPAD.OT on the sea in a mission like any airfield object.

    python3 seapad.py OUTDIR [SX] [SF] [TOP]
"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
sys.path[:0] = [os.path.join(HERE, '..', 'shuttle'), os.path.join(HERE, '..', 'u2'), os.path.join(HERE, '..')]
from sh_subdivide import pe_sections

SEA, SEA2, WHITE, YELLOW, ORANGE = 141, 140, 47, 187, 162


def build_sh(out, sx=1.5, sf=3.0, top=3):
    d = bytearray(open(os.path.join(REPO, 'SH', 'DTSTRP.SH'), 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE'); c0 = code['ro']
    rd16 = lambda o: struct.unpack_from('<h', d, c0 + o)[0]
    # texture name
    p = d.find(b'dtstrp.PIC', c0); assert p > 0; d[p:p + 10] = b'seapad.PIC'
    # vertex buffers (x, fwd, up in units of 4 ft) and the low-LOD face colour
    for o in (0x53, 0x160):
        assert d[c0 + o] == 0x82
        n = struct.unpack_from('<H', d, c0 + o + 2)[0]
        for i in range(n):
            q = c0 + o + 6 + 6 * i; x, f, u = struct.unpack_from('<3h', d, q)
            struct.pack_into('<3h', d, q, int(round(x * sx)), int(round(f * sf)), u)
    q = c0 + 0x160 + 6 + 24; assert d[q] == 0xFC; struct.pack_into('<H', d, q + 3, SEA)
    # F2 collision table: radius, bbox (x, up, fwd), records
    T = 0x12 + rd16(0x10)
    W, L = int(round(124 * sx)), int(round(596 * sf))
    struct.pack_into('<i', d, c0 + T, int(np.hypot(W, L)) << 8)
    struct.pack_into('<6h', d, c0 + T + 4, -W, W, -10, top, -L, L)
    q = c0 + T + 16
    while d[q] & 0x80:
        r = list(struct.unpack_from('<6h', d, q + 2))
        if d[q + 1] == 0x10: r = [-W, W, -10, top, -L, L]
        elif d[q] == 0xC0 and d[q + 1] not in (0x17, 0x18):
            r = [int(round(r[0] * sx)), int(round(r[1] * sx)), r[2], r[3], int(round(r[4] * sf)), int(round(r[5] * sf))]
        struct.pack_into('<6h', d, q + 2, *r); q += 14
    open(out, 'wb').write(d)
    return W, L


def paint(out):
    """256 x 128 lane texture: sea blue with swell streaks, white dashed centre line and edges, orange/yellow ends."""
    sys.path.insert(0, os.path.join(HERE, '..', 'm33'))
    import importlib.util
    spec = importlib.util.spec_from_file_location('m33pic', os.path.join(HERE, '..', 'm33', 'm33.py'))
    H, Wd = 128, 256
    img = np.full((H, Wd), SEA, np.uint8)
    rng = np.random.default_rng(7)
    for _ in range(260):                                   # swell streaks
        y, x = rng.integers(0, H), rng.integers(0, Wd - 12); img[y, x:x + rng.integers(4, 12)] = SEA2
    # middle panels: two texture halves u 0..87 and 90..179 (across the lane), v 35..124 runs along the lane
    for u0, u1 in ((0, 87), (90, 179)):
        um = (u0 + u1) // 2
        for v in range(35, 125):
            img[v, u0 + 1:u0 + 4] = WHITE; img[v, u1 - 3:u1] = WHITE               # edge lines
            if (v // 8) % 2 == 0: img[v, um - 2:um + 2] = WHITE                     # dashed centre line
        for v in range(40, 124, 22):                                                 # marker buoys along the edges
            img[v:v + 4, u0 + 6:u0 + 10] = ORANGE; img[v:v + 4, u1 - 9:u1 - 5] = ORANGE
    # end panels (v 2..38): threshold bars + orange buoys
    for u in range(96, 176, 10): img[6:30, u:u + 5] = WHITE
    img[2:5, 90:178] = YELLOW; img[33:38, 90:178] = YELLOW
    for u in (92, 172): img[14:22, u:u + 5] = ORANGE
    write_pic(out, img)


def write_pic(path, img):
    H, W = img.shape
    ref = open(os.path.join(REPO, 'PIC', '_F86.PIC'), 'rb').read()
    px = img.tobytes(); po = 0x40; ps = W * H; rt = po + ps; pal = rt + 4 * H
    hdr_ = bytearray(ref[:0x40])
    struct.pack_into('<HIIIIII', hdr_, 0, 0, W, H, po, ps, pal, 768)
    struct.pack_into('<II', hdr_, 0x22, rt, 4 * H)
    body = b''.join(px[(H - 1 - r) * W:(H - r) * W] for r in range(H))
    table = b''.join(struct.pack('<I', po + r * W) for r in range(H))
    palb = ref[struct.unpack_from('<I', ref, 18)[0]:][:768]
    open(path, 'wb').write(bytes(hdr_) + body + table + palb)


def build_ot(out):
    s = open(os.path.join(REPO, 'OT', 'DTSTRP.OT')).read()
    s = s.replace('string "Runway"', 'string "Sea Lane"').replace('string "Small Airport"', 'string "Seaplane Alighting Area"')
    s = s.replace('string "DTSTRP.OT"', 'string "SEAPAD.OT"').replace('string "dtstrp.SH"', 'string "seapad.SH"')
    assert 'seapad.SH' in s and 'SEAPAD.OT' in s
    open(out, 'w', newline='').write(s)


if __name__ == '__main__':
    o = sys.argv[1]; os.makedirs(o, exist_ok=True)
    a = [float(x) for x in sys.argv[2:4]] + [int(x) for x in sys.argv[4:5]]
    W, L = build_sh(os.path.join(o, 'SEAPAD.SH'), *a)
    paint(os.path.join(o, 'SEAPAD.PIC')); build_ot(os.path.join(o, 'SEAPAD.OT'))
    print('box x +-%d ft, fwd +-%d ft' % (W, L))
