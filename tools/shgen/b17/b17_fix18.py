#!/usr/bin/env python3
"""B17_19 = binary patch of Kuoyi's hand-edited B17_18.SH (2026-12-10; his file is the base).

Kuoyi's edits (B17_17 -> B17_18): inner-wing TE (+-10,-42,-6)->(+-10,-48,-6) and (+-98,-34,2)->(+-98,-37,2),
fin top (-138,46->47) / (-146,44->43), dorsal points -62/-73/-84 down 1, deck at f -38 down 1, ball turret
lower ring -16 -> -13 and pole -17 -> -14 (smaller turret).

This patch:
  1. follow-up of his vertex moves in the buffers he did not touch, so no gaps open: the aileron inner TE corner
     (98,-34) in the 8 other b17_ctl aileron frames, the stock neutral / lowered aileron buffers (0x2e65 / 0x2df6,
     -3 in fwd), and the medium / low LOD wing-root TE (+-10,-42,-6) -> -48; FC normals of every face using a
     moved vertex recomputed
  2. ball-turret barrels start on the turret's (new) lower ring front vertices (+-1,-55,-13)
  3. top (Sperry) turret = the same small turret upside down on the deck (ring on the deck top u 17, ring u 20,
     pole u 21, olive), barrels from its upper ring front; drawn in the top gun's 06 subtree (plane = deck top
     u 18) through a 13-byte F0 goto that replaces the old line subtree
Usage: python3 b17_fix18.py B17_18.SH B17_19.SH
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
GSLOT, NG = 730, 43                   # b17_guns 82 load (B17_17/18 layout)
TOP_SLOT = 773
OLIVE, GREY = 0x69, 0x97
FL_T = 0x261
BALL_TOP = [(2, 5), (5, 2), (5, -2), (2, -5), (-2, -5), (-5, -2), (-5, 2), (-2, 5)]     # (x, fwd offset)
BALL_LOW = [(1, 3), (3, 1), (3, -1), (1, -3), (-1, -3), (-3, -1), (-3, 1), (-1, 3)]
TOP_F, TOP_U = 14, (17, 20, 21)       # top turret centre fwd; ring on deck / upper ring / pole


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG)
    thunk_va = struct.unpack_from('<I', c, STOCK_F0 + 0x12)[0]
    V = lambda a, k: struct.unpack_from('<3h', c, a + 6 + 6 * k)
    def setv(a, k, v): struct.pack_into('<3h', c, a + 6 + 6 * k, *v)
    def b82(a):
        assert c[a] == 0x82 and c[a + 1] == 0, hex(a)
        return struct.unpack_from('<HH', c, a + 2)
    moved = set()                     # (82 address, index)

    # ---- 1. follow-up vertex moves
    edits = 0
    a = 0
    while True:
        a = c.find(b'\x82\x00', a + 1)
        if a < 0 or a > tail: break
        n, t = struct.unpack_from('<HH', c, a + 2)
        if not (0 < n < 400 and t % 8 == 0 and t // 8 + n <= 900): continue
        for k in range(n):
            x, f, u = V(a, k); s = t // 8 + k
            if s in (297, 309) and abs(x) == 98 and f in (-34, -33):       # aileron inner TE corner (ctl frames + stock)
                setv(a, k, (x, f - 3, u)); moved.add((a, k)); edits += 1
            elif s in (289, 303) and (abs(x), f, u) == (97, -33, -3):      # lowered aileron
                setv(a, k, (x, f - 3, u)); moved.add((a, k)); edits += 1
            elif a in (0x2fb3, 0x3bee) and (abs(x), f, u) == (10, -42, -6):  # medium / low LOD wing-root TE
                setv(a, k, (x, -48, u)); moved.add((a, k)); edits += 1
    print('follow-up vertex moves', edits)
    # main LOD vertices Kuoyi moved (their faces already renormalled by his editor; redo to be sure)
    for k in (45, 46, 211, 212): moved.add((0x80, k))
    # renormal faces using moved vertices: tree walks + sequential runs after each touched 82
    faces = {}
    rec = walk(bytes(c), [0x80, 0x2fb3, 0x3bee])
    for p, r in rec.items():
        if r[0] == 'FC' and None not in r[2]: faces[p] = r[2]
    for a_ in sorted({a for a, k in moved}):
        if a_ in (0x80, 0x2fb3, 0x3bee): continue
        n, t = b82(a_); p = a_ + 6 + 6 * n; slots = {t // 8 + k: (a_, k) for k in range(n)}
        while c[p] in (0xFC, 0xF6):
            if c[p] == 0xF6: p += 7; continue
            f = parse_face(c, p)
            faces[p] = [slots.get(i) for i in f['idx']]
            p = f['end']
    ren = 0
    for p, refs in faces.items():
        if not any(r in moved for r in refs) or None in refs: continue
        f = parse_face(c, p)
        if not f['fl'] & 0x60: continue
        P = [V(a_, k) for a_, k in refs]                      # (x, fwd, up)
        nrm, _ = normal_point(P, f['fl'])
        struct.pack_into('<3h', c, p + 5, *nrm)
        q = P[0]; pt = (q[0], q[2], q[1])
        if f['fl'] & 0x200:
            if all(-128 <= v <= 127 for v in pt): struct.pack_into('<3b', c, p + 11, *pt)
        else: struct.pack_into('<3h', c, p + 11, *pt)
        ren += 1
    print('renormalled faces', ren)

    # ---- 2./3. guns
    G = c.find(struct.pack('<HH', NG, GSLOT * 8)) - 2
    assert c[G:G + 2] == b'\x82\x00', hex(G)
    gv = lambda s: V(G, s - GSLOT)
    assert gv(764) == (1, -55, -13) and gv(771) == (-1, -55, -13), (gv(764), gv(771))
    setv(G, 744 - GSLOT, (-1, -55, -13)); setv(G, 745 - GSLOT, (-1, -49, -19))      # ball barrels from the ring
    setv(G, 746 - GSLOT, (1, -55, -13)); setv(G, 747 - GSLOT, (1, -49, -19))
    nodes = G + 6 + 6 * NG
    top = nodes + 19 * 3
    assert c[top] == 0x06 and struct.unpack_from('<3h', c, top + 2)[1:] != None
    assert struct.unpack_from('<h', c, top + 8)[0] == -19, struct.unpack_from('<h', c, top + 8)[0]
    struct.pack_into('<h', c, top + 8, -18)                   # plane through the deck top
    L = top + 18 + struct.unpack_from('<h', c, top + 16)[0]   # old top line subtree (B branch)
    assert c[L:L + 2] == b'\xbc\xa0' and c[L + 2] == 0x96 and c[L + 16] == 0x1e, c[L:L + 17].hex()
    # top turret block
    TV = [(x, TOP_F + df, TOP_U[0]) for x, df in BALL_TOP] + [(x, TOP_F + df, TOP_U[1]) for x, df in BALL_LOW] + \
         [(0, TOP_F, TOP_U[2])]
    barrels = [(-1, TOP_F + 3, TOP_U[1]), (-1, TOP_F + 11, TOP_U[1] + 4), (1, TOP_F + 3, TOP_U[1]), (1, TOP_F + 11, TOP_U[1] + 4)]
    allv = TV + barrels
    blk = bytearray(b'\x82\x00' + struct.pack('<HH', len(allv), TOP_SLOT * 8) + b''.join(struct.pack('<3h', *v) for v in allv))
    F = []
    for k in range(8):
        a_, b_ = k, (k + 1) % 8
        F += [[a_, b_, b_ + 8], [a_, b_ + 8, a_ + 8]]
    for k in range(8): F.append([8 + k, 8 + (k + 1) % 8, 16])
    cen = np.array([0, TOP_F, 18.0])
    for q in F:
        Q = [allv[i] for i in q]
        nn = np.zeros(3)
        for k in range(3): nn += np.cross(Q[k], Q[(k + 1) % 3])
        if np.dot(nn, np.mean(Q, 0) - cen) > 0: q = q[::-1]; Q = Q[::-1]
        blk += face_bytes(FL_T, OLIVE, [TOP_SLOT + i for i in q], Q)
    for i in (17, 19):
        blk += bytes([0xBC, 0xA0]) + struct.pack('<BBHH', 0x96, 0, (TOP_SLOT + i) * 8, (TOP_SLOT + i + 1) * 8)
    blk += b'\x1e'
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
    else:
        d[code['ro']:code['ro'] + len(c)] = c
    o = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_abs=extra_abs)
    assert len(o) < 65536, len(o)
    open(dst, 'wb').write(o)
    print('top turret', len(TV), 'verts', len(F), 'faces; block', len(blk), 'wrote', dst, len(o))


if __name__ == '__main__':
    main()
