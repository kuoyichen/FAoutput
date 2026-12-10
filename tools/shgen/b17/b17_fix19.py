#!/usr/bin/env python3
"""B17_20 = B17_19 + chin turret + full-width engine cowl fronts (Kuoyi 2026-12-10:
"機鼻下機槍也加入小砲塔，引擎的頭部（靠螺旋槳側）不要縮細，調整成跟引擎最粗處一樣粗").

1. Cowl front: the A47 nacelle tapers from its thickest ring (inner f 18: half width 6, up 3 .. -11) to a small front
   ring (f 34: half width 4, up 1 .. -8).  Every cowl-front ring vertex (all four nacelles, main / medium / low LOD;
   spinner, hub, prop discs and blade frames excluded) is scaled about the nacelle axis to the thickest ring:
   x x1.5, up x14/9 (inner centre (31,-3.5) -> (31,-4), outer (66,-2.5) -> (66,-3)).  FC normals of every face
   using a moved vertex are recomputed.
2. Chin turret: the small turret (same as the ball / top ones) under the nose at f 50: top ring on the nose skin
   (ray cast up onto the b17_nose faces, rounded up into the skin), ring 2 units lower, pole; barrels from the
   lower ring front, slewP -20.  In the chin gun's 06 subtree (plane = nose bottom) via a 13-byte F0 goto.
Usage: python3 b17_fix19.py B17_19.SH B17_20.SH
"""
import math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks, parse_face
from f18g_growler import grow_vas
from f14_nose import face_bytes, normal_point
from b17_morph import walk

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
STOCK_F0 = 0x134d
GSLOT, NG = 730, 43
CHIN_SLOT = 794
GREY = 0x97
FL_T = 0x261
TOP = [(2, 5), (5, 2), (5, -2), (2, -5), (-2, -5), (-5, -2), (-5, 2), (-2, 5)]
LOW = [(1, 3), (3, 1), (3, -1), (1, -3), (-1, -3), (-3, -1), (-3, 1), (-1, 3)]
CHIN_F = 50
NAC = [(31, 34, -3.5, -4.0), (66, 28, -2.5, -3.0)]          # (|x| centre, front f, old centre u, new centre u)
KX, KU = 1.5, 14 / 9
SKIP = {(0x2fb3, s) for s in (36, 37, 38, 40, 90, 91, 92, 93)}   # medium-LOD spinner diamond


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG)
    thunk_va = struct.unpack_from('<I', c, STOCK_F0 + 0x12)[0]
    V = lambda a, k: struct.unpack_from('<3h', c, a + 6 + 6 * k)
    def setv(a, k, v): struct.pack_into('<3h', c, a + 6 + 6 * k, *[int(round(t)) for t in v])

    # ---- 1. cowl fronts
    moved = set(); blocks = []
    a = 0
    while True:
        a = c.find(b'\x82\x00', a + 1)
        if a < 0 or a > tail: break
        n, t = struct.unpack_from('<HH', c, a + 2)
        if not (0 < n < 400 and t % 8 == 0 and t // 8 + n <= 900): continue
        if t // 8 <= 461 <= t // 8 + n - 1 and t // 8 >= 461: continue          # blade frames
        hit = False
        for k in range(n):
            x, f, u = V(a, k); s = t // 8 + k
            if s in range(95, 113) or s in range(231, 252) or (a, s) in SKIP: continue
            for cx, ff, cu, nu in NAC:
                if f != ff or abs(abs(x) - cx) > 4.5: continue
                dx, du = abs(x) - cx, u - cu
                if abs(du) > 6 or not (abs(dx) >= 3 or abs(du) >= 4): continue
                sx = 1 if x > 0 else -1
                nx = max(-6, min(6, dx * KX)); nuu = max(-7, min(7, math.floor(du * KU + 0.5)))
                setv(a, k, (sx * round(cx + nx), f, round(nu + nuu)))     # clamp to the thickest ring (centre +-6 x, +-7 u)
                moved.add((a, k)); hit = True
            # outer cowl top ridge point just behind the front ring
            if 20 <= f < 28 and abs(abs(x) - 66) <= 1 and u == 2:
                setv(a, k, (x, f, 4)); moved.add((a, k)); hit = True
        if hit: blocks.append(a)
    print('cowl vertices moved', len(moved), 'in', [hex(b) for b in blocks])
    faces = {}
    for p, r in walk(bytes(c), [0x80, 0x2fb3, 0x3bee]).items():
        if r[0] == 'FC' and None not in r[2]: faces[p] = r[2]
    ren = 0
    for p, refs in faces.items():
        if not any(r in moved for r in refs): continue
        f = parse_face(c, p)
        if not f['fl'] & 0x60: continue
        P = [V(a_, k) for a_, k in refs]
        nrm, _ = normal_point(P, f['fl'])
        struct.pack_into('<3h', c, p + 5, *nrm)
        q = P[0]; pt = (q[0], q[2], q[1])
        if f['fl'] & 0x200:
            if all(-128 <= v <= 127 for v in pt): struct.pack_into('<3b', c, p + 11, *pt)
        else: struct.pack_into('<3h', c, p + 11, *pt)
        ren += 1
    unreached = {a_ for a_, k in moved} - {r[0] for refs in faces.values() for r in refs}
    print('renormalled faces', ren, 'blocks without walked faces', [hex(x) for x in unreached])

    # ---- 2. chin turret: nose skin height by ray cast
    tris = []
    for p, r in walk(bytes(c), [0x80]).items():
        if r[0] != 'FC' or None in r[2] or len(r[2]) < 3: continue
        P = [np.array(V(a_, k), float) for a_, k in r[2]]
        if min(q[1] for q in P) < 38 or max(abs(q[0]) for q in P) > 12: continue
        for k in range(1, len(P) - 1): tris.append((P[0], P[k], P[k + 1]))
    print('nose tris', len(tris))
    def skin(x, fw):
        best = None
        for A, B, C in tris:              # 2D barycentric in (x, f), lowest u
            M = np.array([[B[0] - A[0], C[0] - A[0]], [B[1] - A[1], C[1] - A[1]]])
            if abs(np.linalg.det(M)) < 1e-9: continue
            l1, l2 = np.linalg.solve(M, [x - A[0], fw - A[1]])
            if l1 < -1e-6 or l2 < -1e-6 or l1 + l2 > 1 + 1e-6: continue
            u = A[2] + l1 * (B[2] - A[2]) + l2 * (C[2] - A[2])
            best = u if best is None else min(best, u)
        return best
    ring = []
    for x, df in TOP:
        u = skin(x, CHIN_F + df); assert u is not None, (x, df)
        ring.append((x, CHIN_F + df, math.ceil(u)))
    lowest = min(v[2] for v in ring)
    u2, up = lowest - 2, lowest - 3
    TV = ring + [(x, CHIN_F + df, u2) for x, df in LOW] + [(0, CHIN_F, up)]
    dv = (math.cos(math.radians(20)), -math.sin(math.radians(20)))      # (fwd, up)
    bar = []
    for sx in (-1, 1):
        a0 = (sx, CHIN_F + 3, u2); bar += [a0, (sx, round(a0[1] + 9 * dv[0]), round(a0[2] + 9 * dv[1]))]
    allv = TV + bar
    print('chin skin ring', ring, 'ring2', u2, 'pole', up)
    blk = bytearray(b'\x82\x00' + struct.pack('<HH', len(allv), CHIN_SLOT * 8) + b''.join(struct.pack('<3h', *v) for v in allv))
    F = []
    for k in range(8):
        a_, b_ = k, (k + 1) % 8
        F += [[a_, b_, b_ + 8], [a_, b_ + 8, a_ + 8]]
    for k in range(8): F.append([8 + k, 8 + (k + 1) % 8, 16])
    cen = np.array([0, CHIN_F, lowest + 0.0])
    for q in F:
        Q = [allv[i] for i in q]
        g = np.zeros(3)
        for k in range(3): g += np.cross(Q[k], Q[(k + 1) % 3])
        if np.dot(g, np.mean(Q, 0) - cen) > 0: q = q[::-1]; Q = Q[::-1]
        blk += face_bytes(FL_T, GREY, [CHIN_SLOT + i for i in q], Q)
    for i in (17, 19):
        blk += bytes([0xBC, 0xA0]) + struct.pack('<BBHH', 0x96, 0, (CHIN_SLOT + i) * 8, (CHIN_SLOT + i + 1) * 8)
    blk += b'\x1e'
    # barrels of the chin gun in the guns 82 load (old lines kept as data; the subtree now draws the new block)
    G = c.find(struct.pack('<HH', NG, GSLOT * 8)) - 2
    assert c[G:G + 2] == b'\x82\x00'
    nodes = G + 6 + 6 * NG
    chin = nodes                                   # gun 0
    assert c[chin] == 0x06
    struct.pack_into('<3h', c, chin + 2, 0, 0, 0)  # placeholder overwritten below
    # plane: normal straight down through the nose bottom at the turret
    struct.pack_into('<6h', c, chin + 2, 0, 0, -32000, -lowest, 0, -CHIN_F)
    L = chin + 18 + struct.unpack_from('<h', c, chin + 16)[0]
    assert c[L:L + 2] == b'\xbc\xa0' and c[L + 16] == 0x1e, c[L:L + 17].hex()
    base_va = 0x1000 + tail
    c[L:L + 13] = b'\xf0\x00\x68' + struct.pack('<I', base_va) + b'\x68' + struct.pack('<I', thunk_va + len(blk)) + b'\xc3'
    c[L + 13:L + 17] = b'\x1e\x1e\x1e\x1e'
    extra_abs = [L + 3, L + 8]
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    o = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_abs=extra_abs)
    assert len(o) < 65536, len(o)
    open(dst, 'wb').write(o)
    print('chin turret block', len(blk), 'wrote', dst, len(o))


if __name__ == '__main__':
    main()
