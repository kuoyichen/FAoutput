#!/usr/bin/env python3
"""B-17 upper deck (Kuoyi 2026-12-10: "缺了這一塊突起" - the raised flat-topped cabin behind the cockpit).

On the B-17 the cockpit roof continues aft as a narrow flat-topped deck (top turret, radio room) that sits on the
round fuselage and fairs down into the spine just ahead of the dorsal fin (three-view: level to ~f -26, down to
the spine by f -42).  The A47 fuselage has one long top quad per side from the cockpit (ring f 22) to ring f -42.

This step replaces, per side, with 13-byte F0 gotos (out of rel16 reach) to a new block:
  * the top quad 0xe3a (R) / 0x1eaa (L) -> deck: shoulder line (|x| 9, u 11, on the old edge, no T-junction),
    top corner line (|x| DECK_X), centre line, stations DECK_F; level part = quads, descending part = triangles
  * the cockpit's rear triangle 0x1051 (R) / 0x20bd (L) -> two triangles through the deck's front top corner,
    so the cockpit roof runs straight into the deck (no gap)
Faces are flat olive (solid PIC patch like b17_fin).  Main LOD only.
Usage: python3 b17_deck.py in.SH out.SH painted.PIC
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks, parse_face
from f18g_growler import grow_vas
from f14_nose import face_bytes

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
STOCK_F0 = 0x134d                     # stock right-flap selector: push do_start_interp thunk at +0x12
SLOT = 700                            # free slots 700.. (nose 600..656, fin 820.., ctl 860.., bay 880..)
OLIVE = 0x69
FL = 0x5ED
TOPQ = {'R': 0xe3a, 'L': 0x1eaa}      # (9,-42,11) (0,-42,15) (0,22,18) (9,22,11) and mirror
COCK = {'R': 0x1051, 'L': 0x20bd}     # (9,22,11) (0,22,18) (10,27,14) and mirror
SH_X, SH_U = 9, 11                    # shoulder line (old top-quad side edge)
DECK_X = 6                            # top corner |x|
# stations (f, corner u, centre u); f 22 centre = cockpit roof vertex 159, f -42 = old ring (no corner)
DECK_F = [(22, 17, 18), (-26, 17, 18), (-30, 16, 17), (-34, 15, 16), (-38, 14, 15.5)]
END_F, END_U = -42, 15
PATCH = None


def main():
    global PATCH
    src, dst, pic = sys.argv[1:4]
    from f18m import pic_load
    _, _, t = pic_load(pic); ok = np.isin(t, [OLIVE, 0x6A])
    PATCH = next((x, y) for y in range(t.shape[0] - 10) for x in range(t.shape[1] - 10) if ok[y:y + 10, x:x + 10].all())
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    assert c[STOCK_F0:STOCK_F0 + 2] == b'\xf0\x00' and c[STOCK_F0 + 0x11] == 0x68
    thunk_va = struct.unpack_from('<I', c, STOCK_F0 + 0x12)[0]
    assert c[thunk_va - 0x1000:thunk_va - 0x1000 + 2] == b'\xff\x25' and thunk_va - 0x1000 > tail
    rel = next(s for s in secs if s['name'] == '.reloc')
    rva, rsz = struct.unpack_from('<II', d, pe + 24 + 96 + 8 * 5); p = rel['ro'] + rva - rel['va']; RL = set()
    while p < rel['ro'] + rva - rel['va'] + rsz:
        pg, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e >> 12: RL.add(pg + (e & 0xFFF) - 0x1000)
        p += sz
    def clean(a, n): assert not any(r - 3 <= a + q < r + 4 for r in RL for q in range(n)), hex(a)
    nmain = struct.unpack_from('<H', c, 0x82)[0]
    V = {i: struct.unpack_from('<3h', c, 0x86 + 6 * i) for i in range(nmain)}

    def find(f, want):
        return next(i for i in f['idx'] if tuple(V[i]) == want)

    pieces = []                       # (side, stock face, list of faces (idx list, points)), back address
    slot = SLOT
    for side in ('R', 'L'):
        s = 1 if side == 'R' else -1
        fq = parse_face(c, TOPQ[side]); fc = parse_face(c, COCK[side])
        for f, at in ((fq, TOPQ[side]), (fc, COCK[side])):
            assert f['end'] - at >= 13, hex(at); clean(at, 13)
        a0 = find(fq, (s * SH_X, 22, SH_U)); c0 = find(fq, (0, 22, 18))
        a9 = find(fq, (s * SH_X, END_F, SH_U)); c9 = find(fq, (0, END_F, END_U))
        ck = next(i for i in fc['idx'] if i not in (a0, c0)); assert V[ck] == (s * 10, 27, 14), V[ck]
        # new vertices
        pts = []; ids = {}
        def nv(key, v):
            ids[key] = slot + len(pts); pts.append(v)
        for k, (f_, cu, mu) in enumerate(DECK_F):
            if k: nv(('A', k), (s * SH_X, f_, SH_U))
            nv(('D', k), (s * DECK_X, f_, cu))
            if k: nv(('C', k), (0, f_, mu))
        ids[('A', 0)] = a0; ids[('C', 0)] = c0
        order = [k for k in ids if k not in (('A', 0), ('C', 0))]
        P = {ids[k]: pts[j] for j, k in enumerate(order)}
        for i in (a0, c0, a9, c9, ck): P[i] = V[i]
        n = len(DECK_F)
        out = None

        def tri_or_quad(q):
            pp = np.array([[P[i][0], P[i][1], P[i][2]] for i in q], float)
            if len(q) == 4:
                nrm = np.cross(pp[1] - pp[0], pp[2] - pp[0])
                if abs(np.dot(nrm / np.linalg.norm(nrm), pp[3] - pp[0])) > 0.05: return [q[:3], [q[0], q[2], q[3]]]
            return [q]
        F = []
        for k in range(n - 1):
            A, A1 = ids[('A', k)], ids[('A', k + 1)]
            D, D1 = ids[('D', k)], ids[('D', k + 1)]
            C, C1 = ids[('C', k)], ids[('C', k + 1)]
            F += tri_or_quad([A, A1, D1, D]) + tri_or_quad([D, D1, C1, C])
        A, D, C = ids[('A', n - 1)], ids[('D', n - 1)], ids[('C', n - 1)]
        F += [[A, a9, D], [D, a9, c9], [D, c9, C]]
        deck = F
        cock = [[a0, ids[('D', 0)], ck], [ids[('D', 0)], c0, ck]]
        pieces.append((TOPQ[side], fq['end'], pts, slot, deck, P, out))
        pieces.append((COCK[side], fc['end'], [pts[order.index(('D', 0))]], ids[('D', 0)], cock, P, out))
        slot += len(pts)

    def uv(q, P):
        Q = [P[i] for i in q]; fs = [v[1] for v in Q]; us = [v[2] for v in Q]
        return [(PATCH[0] + 1 + int(7 * (P[i][1] - min(fs)) / max(1e-9, max(fs) - min(fs))),
                 PATCH[1] + 1 + int(7 * (P[i][2] - min(us)) / max(1e-9, max(us) - min(us)))) for i in q]

    blk = bytearray(); relocs = []; gotos = []; nf = 0
    base_va = 0x1000 + tail
    for at, back, pts, s0, faces, P, out in pieces:
        gotos.append((at, base_va + len(blk)))
        blk += b'\x82\x00' + struct.pack('<HH', len(pts), s0 * 8) + b''.join(
            struct.pack('<3h', *[int(round(t)) for t in v]) for v in pts)
        for q in faces:
            Q = [tuple(int(round(t)) for t in P[i]) for i in q]
            nn = np.zeros(3)
            for k in range(len(Q)): nn += np.cross(Q[k], Q[(k + 1) % len(Q)])
            cen = np.mean(Q, 0)
            ref = np.array([cen[0], 0, cen[2] - 5.0])          # outward: from a point on the axis (u 5)
            if np.dot(nn, ref) > 0: q = q[::-1]; Q = Q[::-1]
            blk += face_bytes(FL, OLIVE, list(q), Q, uv(q, P)); nf += 1
        blk += b'\xf0\x00\x68'; relocs.append((len(blk), 'b')); blk += struct.pack('<I', 0x1000 + back)
        blk += b'\x68'; relocs.append((len(blk), 'i')); blk += struct.pack('<I', thunk_va) + b'\xc3'
    for r, kind in relocs:
        if kind == 'i': struct.pack_into('<I', blk, r, struct.unpack_from('<I', blk, r)[0] + len(blk))
    extra_abs = []
    for at, va in gotos:
        c[at:at + 13] = b'\xf0\x00\x68' + struct.pack('<I', va) + b'\x68' + struct.pack('<I', thunk_va + len(blk)) + b'\xc3'
        extra_abs += [at + 3, at + 8]
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    o = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=sorted(r for r, k in relocs), extra_abs=extra_abs)
    assert len(o) < 65536, len(o)
    open(dst, 'wb').write(o)
    print('deck block', len(blk), 'faces', nf, 'slots', SLOT, '..', slot - 1, 'wrote', dst, len(o))


if __name__ == '__main__':
    main()
