#!/usr/bin/env python3
"""F-14 radome rebuilt the F-18 way: few long panels between a few rings, single colour, lit (Kuoyi 2026-12-27).

Kuoyi: the factory radome is 94 small Gouraud faces on 7 rings (fwd 100 .. 124).  F14_38 (textured) showed every facet,
F14_39 (unlit) lost the shape.  Wanted: the F-18 nose method (tip + one or two mid rings joined by long panels, like
F18E/F/M and F5EV_3), keep the outline, single colour 152 with the lighting flag.

What it does (F14.SH radome block `82 load(57 verts, slots 500..556); F6 shades; FC faces; 00 00`):
  * keeps the radome's base loop (the boundary of the old radome faces at fwd 95, incl. the detour round the two
    textured faces of the left-side panel at fwd 95..99) and picks rings from the old vertices, so the outline stays
    on the old surface: RINGS (default fwd 104..105 and 113..115) and the tip vertex (0, 124, -3);
  * stitches base -> ring1 -> ring2 -> tip with triangles (by angle round the ring centre, x/up plane);
  * faces: flags 0x673 / colour 152 like the old ones, outward FC normal = plane normal (optionally turned up to
    SMOOTH deg toward the mean of its vertices' F6 normals for an even look), plane point = its first vertex;
  * the old F6 records (vertex shading normals) are kept for every vertex still used, dropped for the rest;
  * the two textured panel faces are kept unchanged;
  * written back in place (the new block is smaller; the rest of the old span becomes 1E padding).  File size unchanged.
Usage: python3 f14_radome_rings.py IN.SH OUT.SH [--rings 104-105,113-115] [--smooth 0]
"""
import argparse, math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sh_scale import walk
from f14_gear_order import code_of
from f14_nose_tex import face_len

TIP_FWD = 124


def build(d, rings=((104, 105), (113, 115)), smooth=0.0):
    pe, secs, code, c = code_of(d)
    ops, unk, c4t = walk(bytearray(c), follow_jcc=True)
    keys = sorted(ops)
    # the radome block = the 82 load of 57 verts at slot 500
    p82 = next(p for p in keys if ops[p] == '82' and struct.unpack_from('<HH', c, p + 2) == (57, 500 * 8))
    i = keys.index(p82); j = i + 1; items = []
    while ops[keys[j]] in ('F6', 'FC'): items.append(keys[j]); j += 1
    end = keys[j]; assert ops[end] == '00'
    V = {500 + k: np.array(struct.unpack_from('<3h', c, p82 + 6 + 6 * k), float) for k in range(57)}   # (x, fwd, up)
    f6 = {struct.unpack_from('<H', c, q + 1)[0]: q for q in items if ops[q] == 'F6'}
    faces = [q for q in items if ops[q] == 'FC']
    flat = [q for q in faces if not face_len(c, q)[0] & 0x04]
    texd = [q for q in faces if face_len(c, q)[0] & 0x04]
    # positions of the base-loop vertices outside the 82 load: the body load that holds all of them at fwd 93..101
    need = set(k for q in flat for k in face_len(c, q)[2]) - set(V)
    pos = None
    for p in keys:
        if ops[p] != '82': continue
        n, t = struct.unpack_from('<HH', c, p + 2)
        L = {t // 8 + k: np.array(struct.unpack_from('<3h', c, p + 6 + 6 * k), float) for k in range(n)}
        if need <= set(L) and all(93 <= L[k][1] <= 101 for k in need): pos = L; break
    assert pos is not None, 'no vertex load holds the radome base ring'
    pos = dict(pos); pos.update(V)
    # boundary loop of the old untextured radome faces
    from collections import Counter, defaultdict
    ec = Counter(); dir_ = {}
    for q in flat:
        idx = face_len(c, q)[2]
        for a, b in zip(idx, idx[1:] + idx[:1]):
            ec[frozenset((a, b))] += 1; dir_[(a, b)] = 1
    bedges = [(a, b) for (a, b) in dir_ if ec[frozenset((a, b))] == 1]
    nxt = defaultdict(list)
    for a, b in bedges: nxt[a].append(b)
    # the outer loop (the one at fwd ~95); faces wind outward, so boundary edges run one way round
    start = min((a for a, b in bedges), key=lambda a: pos[a][1])
    loop = [start]
    while True:
        b = nxt[loop[-1]]
        assert len(b) == 1, (loop[-1], b)
        if b[0] == start: break
        loop.append(b[0])
    assert len(loop) == len(set(a for a, b in bedges)), 'more than one boundary loop'
    ringsv = [[k for k, p in V.items() if lo <= p[1] <= hi and k not in loop] for lo, hi in rings]
    tip = next(k for k, p in V.items() if p[1] == TIP_FWD)

    def ang(k, cen):
        p = pos[k]; return math.atan2(p[2] - cen[1], p[0] - cen[0])
    def order(ks):
        cen = np.mean([[pos[k][0], pos[k][2]] for k in ks], 0)
        return sorted(ks, key=lambda k: ang(k, cen)), cen
    # orient the base loop like the rings (by angle, increasing)
    loop_o, cen0 = order(loop)
    # keep the loop's own sequence (the detour round the panel), only fix its direction/start
    a0 = [ang(k, cen0) for k in loop]
    inc = sum(((a0[(t + 1) % len(a0)] - a0[t] + math.pi) % (2 * math.pi) - math.pi) for t in range(len(a0)))
    if inc < 0: loop = loop[::-1]
    tris = []
    def stitch(A, B):
        """A, B rings (lists, increasing angle); triangles between them"""
        ca = np.mean([[pos[k][0], pos[k][2]] for k in A], 0); cb = np.mean([[pos[k][0], pos[k][2]] for k in B], 0)
        ua = np.unwrap([ang(k, ca) for k in A]); ub = [ang(k, cb) for k in B]
        # rotate B so it starts at the angle closest to A[0]
        s = min(range(len(B)), key=lambda t: abs(((ub[t] - ua[0] + math.pi) % (2 * math.pi)) - math.pi))
        B = B[s:] + B[:s]; ub = np.unwrap([ang(k, cb) for k in B])
        ub = ub + 2 * math.pi * round((ua[0] - ub[0]) / (2 * math.pi))
        ia = ib = 0; na, nb = len(A), len(B)
        while ia < na or ib < nb:
            ta = ua[ia + 1] if ia + 1 <= na - 1 else ua[0] + 2 * math.pi
            tb = ub[ib + 1] if ib + 1 <= nb - 1 else ub[0] + 2 * math.pi
            if ib >= nb or (ia < na and ta <= tb):
                tris.append((A[ia % na], A[(ia + 1) % na], B[ib % nb])); ia += 1
            else:
                tris.append((A[ia % na], B[(ib + 1) % nb], B[ib % nb])); ib += 1
    R = [loop] + [order(r)[0] for r in ringsv]
    for A, B in zip(R, R[1:]): stitch(A, B)
    last = R[-1]
    for t in range(len(last)): tris.append((last[t], last[(t + 1) % len(last)], tip))
    # outward winding: (x, up, fwd) cross must point away from the axis
    def xuf(k): p = pos[k]; return np.array([p[0], p[2], p[1]])
    out_tris = []
    for t in tris:
        a, b, e = (xuf(k) for k in t)
        if len(set(t)) < 3: continue
        n = np.cross(b - a, e - a)
        if np.linalg.norm(n) < 1e-9: continue
        m = (a + b + e) / 3                              # inside reference: on the axis, fwd clamped to 112
        if np.dot(n, m - np.array([0, -1.5, min(m[2], 112.0)])) < 0: t = (t[0], t[2], t[1]); n = -n
        out_tris.append((t, n / np.linalg.norm(n)))
    def f6n(k):
        if k not in f6: return None
        q = f6[k]; nx, nu, nf = struct.unpack_from('<3b', c, q + 4); v = np.array([nx, nu, nf], float)
        return v / (np.linalg.norm(v) or 1)
    body = bytearray()
    used = set(k for t, n in out_tris for k in t)
    for q in items:
        if ops[q] == 'F6' and struct.unpack_from('<H', c, q + 1)[0] in used: body += c[q:q + 7]
    for t, n in out_tris:
        if smooth > 0:
            m = [f6n(k) for k in t]; m = [v for v in m if v is not None]
            if m:
                s = np.mean(m, 0); s /= np.linalg.norm(s); a = math.acos(max(-1, min(1, float(np.dot(n, s)))))
                if a > 1e-6:
                    w = min(1.0, math.radians(smooth) / a); n = n * (1 - w) + s * w; n /= np.linalg.norm(n)
        p0 = xuf(t[0]).astype(int)
        body += b'\xfc' + struct.pack('<HH', 0x673, 152) + struct.pack('<3h', *[int(round(v * 32767)) for v in n])
        body += struct.pack('<3b', *p0) + bytes([3]) + struct.pack('<3H', *t)
    for q in texd: body += c[q:face_len(c, q)[4]]
    body += b'\x00\x00'
    s0 = items[0]; room = end + 2 - s0
    assert len(body) <= room, (len(body), room)
    out = bytearray(d); ro = code['ro']
    out[ro + s0:ro + s0 + room] = bytes(body) + b'\x1e' * (room - len(body))
    return bytes(out), dict(old_faces=len(flat), new_faces=len(out_tris), loop=len(loop),
                            rings=[len(r) for r in ringsv], bytes=len(body), room=room)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--rings', default='104-105,113-115'); ap.add_argument('--smooth', type=float, default=0.0)
    a = ap.parse_args()
    rings = tuple(tuple(map(int, r.split('-'))) for r in a.rings.split(','))
    out, st = build(open(a.src, 'rb').read(), rings, a.smooth)
    open(a.dst, 'wb').write(out); print('wrote', a.dst, len(out), st)
