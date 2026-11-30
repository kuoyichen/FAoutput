#!/usr/bin/env python3
"""YF-23 step 1 (YF23_1): F-22 outline (after f22_outline) -> YF-23 planform.

  1. diamond wing: the trailing edge sweeps forward ~40 deg, from the tip (68.5, -27) to the root (17, -70).
     Wing vertices behind the hinge line (flaps, TE) shift with the TE; vertices between the LE and the hinge are
     stretched chordwise so the LE stays put.  The two flap states (0x323c / 0x3337 right, 0x3433 / 0x352e left)
     follow the same warp.
  2. horizontal stabilators removed (every face with a stab-tip vertex is turned into a jump over itself).
  3. vertical fins -> V-tails canted 50 deg out: each fin vertex is located in the old fin outline (height t,
     chord fraction s) and rebuilt in the new outline (root LE/TE at fwd -42/-80 on the nacelle, tip -66/-82).
  4. LOD2 / LOD3: same planform with index re-pointing (the LODs share few vertices).
Coordinates in the SH buffers: (x right, fwd, up), 10 units = 1 m.
Usage: python3 yf23_outline.py in.SH out.SH     (in = f22_outline output)
"""
import os, struct, sys, tempfile, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, parse_face
import sh_renormal

TIP_A, TIP_TE, TE_SLOPE = 68.5, -27.0, 0.84          # new TE: fwd = TIP_TE - (TIP_A - a) * TE_SLOPE  (40 deg)
HINGE_O = [(16, -28), (44, -22), (63, -26), (68.5, -27)]
TE_O = [(16, -33.5), (44, -34), (63, -29), (68.5, -27)]
NOT_WING = {(-20, -32, 1), (-20, -38, 1), (-20, -64, 1), (-18, -31, -1)}

# V-tail: (x, fwd, up) of root LE, root TE, tip LE, tip TE (right side; left mirrored)
CANT = 50.0
SLANT = 30.0
ROOT_X, ROOT_U = 16.0, 2.0
TIP_X, TIP_U = ROOT_X + SLANT * math.sin(math.radians(CANT)), ROOT_U + SLANT * math.cos(math.radians(CANT))
VT_NEW = ((ROOT_X, -42, ROOT_U), (ROOT_X, -80, ROOT_U), (TIP_X, -66, TIP_U), (TIP_X, -82, TIP_U))
FIN_OLD = {1: ((14, -16, 4), (13, -55, 1), (26, -35, 29), (26, -51, 29)),
           -1: ((13, -11, 5), (11, -55, 1), (24, -35, 30), (24, -51, 30))}     # |x|
FIN_IDX = {181, 182, 96, 183, 184, 185, 186, 187, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232}

MAIN_BUFS = [0x80, 0x323c, 0x3337, 0x3433, 0x352e]
LOD2, LOD3 = 0x3c12, 0x4b83


def pl(tab, a):
    if a <= tab[0][0]: return tab[0][1]
    for (a0, v0), (a1, v1) in zip(tab, tab[1:]):
        if a <= a1: return v0 + (v1 - v0) * (a - a0) / (a1 - a0)
    return tab[-1][1]


def te_new(a): return TIP_TE - (TIP_A - a) * TE_SLOPE
def le(a): return 34 - (a - 17.5) * 0.9


def is_wing(x, f, u):
    a = abs(x)
    if (x, f, u) in NOT_WING: return False
    if 16 <= a <= 18 and -34 <= f <= -28 and -3 <= u <= 1: return True       # root hinge / TE
    return a >= 20 and -6 <= u <= 2 and -40 <= f <= le(a) + 1


def wing(x, f, u):
    a = min(abs(x), TIP_A)
    h_o, t_o = pl(HINGE_O, a), pl(TE_O, a)
    d = te_new(a) - t_o
    if f <= h_o + 0.5: f2 = f + d
    else:
        L = le(a); f2 = L - (L - f) * (L - (h_o + d)) / (L - h_o)
    return x, round(f2), u


def fin(x, f, u):
    s_ = 1 if x > 0 else -1
    rl, rt, tl, tt = FIN_OLD[s_]
    t = min(1.0, max(0.0, (u - (rl[2] + rt[2]) / 2) / ((tl[2] + tt[2]) / 2 - (rl[2] + rt[2]) / 2)))
    lerp = lambda p, q: tuple(p[k] + (q[k] - p[k]) * t for k in range(3))
    L, T = lerp(rl, tl), lerp(rt, tt)
    s = (f - L[1]) / (T[1] - L[1]) if T[1] != L[1] else 0
    nl, nt, ntl, ntt = VT_NEW
    L2 = tuple(nl[k] + (ntl[k] - nl[k]) * t for k in range(3)); T2 = tuple(nt[k] + (ntt[k] - nt[k]) * t for k in range(3))
    p = tuple(L2[k] + (T2[k] - L2[k]) * s for k in range(3))
    return round(s_ * p[0]), round(p[1]), round(p[2])


def vt(side, k):
    p = VT_NEW[k]; return (round(side * p[0]), round(p[1]), round(p[2]))


def skip(c, o):
    f = parse_face(c, o); assert f, hex(o)
    L = f['end'] - o
    c[o:f['end']] = b'\x38' + struct.pack('<h', L - 3) + b'\x1e' * (L - 3)


def faces(c, o, end, n):
    p = o + 6 + 6 * n; out = []
    while p < end:
        f = parse_face(c, p) if c[p] == 0xFC else None
        if f and max(f['idx']) < n and f['col'] < 256: out.append(f); p = f['end']
        else: p += 1
    return out


def setv(c, o, i, v): struct.pack_into('<3h', c, o + 6 + 6 * i, *v)
def getv(c, o, i): return struct.unpack_from('<3h', c, o + 6 + 6 * i)


def reidx(c, fo, old, new):
    f = parse_face(c, fo); assert not (f['fl'] & 0x400)
    p = fo + (len(f['head']) + 1)
    k = f['idx'].index(old); c[p + 1 + k] = new


def build(d, log=print):
    d = bytearray(d)
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE'); ro = code['ro']
    c = memoryview(d)[ro:ro + code['vs']]
    # main LOD: global slot = t/8 + i for continuation buffers
    stab = []
    nmain = struct.unpack_from('<H', c, 0x80 + 2)[0]
    old_main = {i: getv(c, 0x80, i) for i in range(nmain)}
    for f in faces(c, 0x80, LOD2, 336):
        pass
    for o in MAIN_BUFS:
        assert c[o] == 0x82 and c[o + 1] == 0, hex(o)
        n, t = struct.unpack_from('<HH', c, o + 2); base = 0 if o == 0x80 else t // 8
        for i in range(n):
            x, f, u = getv(c, o, i)
            if base + i in FIN_IDX and o == 0x80: v = fin(x, f, u)
            elif is_wing(x, f, u): v = wing(x, f, u)
            else: continue
            setv(c, o, i, v)
    # stabs: faces of the main LOD using a stab-tip vertex (old coords |x| >= 40, fwd <= -50)
    tipv = {i for i, (x, f, u) in old_main.items() if abs(x) >= 40 and f <= -50}
    allv = dict(old_main)
    for o in MAIN_BUFS[1:]:
        n, t = struct.unpack_from('<HH', c, o + 2)
    p = 0x80 + 6 + 6 * nmain; nsk = 0
    while p < LOD2:
        f = parse_face(c, p) if c[p] == 0xFC else None
        if f and max(f['idx']) < 336 and f['col'] < 256:
            if tipv & set(f['idx']): skip(c, p); nsk += 1
            p = f['end']
        else: p += 1
    log('main LOD: %d stab faces removed' % nsk)
    # LOD2
    tw = lambda s: (round(s * 16), round(te_new(16)), 2)
    setv(c, LOD2, 69, tw(1)); setv(c, LOD2, 64, tw(-1))
    for fo in (0x4527, 0x453a): reidx(c, fo, 13, 69)
    for fo in (0x4498, 0x44ab): reidx(c, fo, 17, 64)
    for fo in (0x45f3, 0x4606, 0x46f4, 0x4707, 0x45df, 0x4619, 0x46e0, 0x471a): skip(c, fo)
    for s, rle, rte, tle, tte, oldroot, fos in ((1, 56, 67, 57, 58, 27, (0x4510, 0x454e)), (-1, 47, 63, 46, 45, 29, (0x4481, 0x44bf))):
        for i, k in ((rle, 0), (rte, 1), (tle, 2), (tte, 3)):
            v = vt(s, k); setv(c, LOD2, i, (v[0], v[1], max(v[2], 2)))
        for fo in fos: reidx(c, fo, oldroot, rte)
    # LOD3
    setv(c, LOD3, 21, (0, -72, -2))
    for v in (14, 15, 16, 11, 12, 13): pass
    n3 = struct.unpack_from('<H', c, LOD3 + 2)[0]
    for f in faces(c, LOD3, len(c), n3):
        if {14, 15, 16} <= set(f['idx']) or {11, 12, 13} <= set(f['idx']): skip(c, f['o'])
    for s, (r, t_, tip) in ((1, (4, 5, 6)), (-1, (8, 10, 9))):
        a, b = vt(s, 0), vt(s, 1); tl, tt = vt(s, 2), vt(s, 3)
        setv(c, LOD3, r, (a[0], a[1], -2)); setv(c, LOD3, t_, (b[0], b[1], -2))
        setv(c, LOD3, tip, (tl[0], (tl[1] + tt[1]) // 2, tl[2]))
    # F2 bbox: up max follows the V-tail tip
    f2 = 0x0E + 4 + struct.unpack_from('<h', c, 0x10)[0]
    struct.pack_into('<h', c, f2 + 10, round(TIP_U) + 1)
    return bytes(d)


def main(src, out):
    A = open(src, 'rb').read()
    B = build(A)
    tmp = tempfile.mktemp(suffix='.SH'); open(tmp, 'wb').write(B)
    sh_renormal.main(src, tmp, out); os.remove(tmp)


if __name__ == '__main__':
    main(*sys.argv[1:3])
