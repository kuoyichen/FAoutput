#!/usr/bin/env python3
"""Stock M20.SH (Mirage 2000) nose with three more rings for hand tuning (Kuoyi 2026-12-31 "把原廠M20 機鼻加三環給我").
Stock nose: tip (0,68,-2) -> one 6-point ring at fwd 60, 7 flat-colour Gouraud faces (col 156, fl 0x263; the right
top sector was split by an odd extra point (1,63,-2)).  New: tip -> ring 66 -> ring 64 -> ring 62 -> ring 60, same
6-point topology, whole units (M20 is coarse: the ring at 60 is only 4 wide x 4 tall, so the new rings are starting
points for hand tuning, not a smooth ogive).  Triangles only, same flag/colour as stock, one F6 per new point (smooth
normals, F6 colour of the stock ring).  Tip and ring 60 keep their stock slots (no copies: move them in one place).
New points: own 82 block at slots SLOT.. inside a new unit hung under a fwd>=60 plane wrapped around the LOD-0 BSP root.
usage: python3 nose_m20.py IN.SH OUT.SH"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
for p in (SG, os.path.join(SG, 'f16'), os.path.join(SG, 'a4'), os.path.join(SG, 'a6m')): sys.path.insert(0, p)
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
from f14_nose import face_bytes, normal_point
from f16_canard import SIG, find_root

SLOT = int(os.environ.get('NOSE_SLOT', '400'))
FL, COL = 0x263, 156
TIP_F, RING_F = 68, 60
R60 = [(1, 0), (2, -2), (1, -4), (-1, -4), (-2, -2), (-1, 0)]      # (x, up) clockwise from top right (seen from front)
HALF = {66: [(1, -1), (1, -2), (1, -3)], 64: [(1, -1), (2, -2), (1, -3)], 62: [(1, 0), (2, -2), (1, -3)]}
RINGS = (66, 64, 62)
OLD = (0x2025, 0x2118, 0x212a, 0x22e5, 0x22f7, 0x2309, 0x2494)    # stock nose faces


def ring(f):
    h = HALF[f]; return h + [(-x, z) for x, z in reversed(h)]


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x900:
        d = bytearray(grow_vas(d, 0x1000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG); assert tail > 0
    assert c[0x80] == 0x82 and struct.unpack_from('<HH', c, 0x82) == (283, 0)
    V = lambda s: struct.unpack_from('<3h', c, 0x86 + 6 * s)             # (x, fwd, up)
    sid = {}
    for s in range(283):
        x, f, u = V(s)
        if (x, f, u) == (0, TIP_F, -2): sid.setdefault(('t',), s)
        if f == RING_F and (x, u) in R60: sid.setdefault((RING_F, R60.index((x, u))), s)
    f6 = {}
    p = 0x86 + 6 * 283
    while c[p] == 0xF6:
        vid, col = struct.unpack_from('<HB', c, p + 1); f6.setdefault(vid, col); p += 7
    # stock ring/tip slots = the ones the stock nose faces use
    used = {}
    for o in OLD:
        fl = struct.unpack_from('<H', c, o + 1)[0]; assert c[o] == 0xFC and fl == FL, hex(o)
        n = c[o + 14]; idx = list(c[o + 15:o + 15 + n]); end = o + 15 + n
        for i in idx:
            x, f, u = V(i)
            if f == TIP_F: used[('t',)] = i
            elif f == RING_F: used[(RING_F, R60.index((x, u)))] = i
        c[o:end] = b'\x38' + struct.pack('<h', end - (o + 3)) + b'\x1e' * (end - o - 3)
    assert len(used) == 7, used
    sid = used
    newp = []; slot = {}
    for f in RINGS:
        for k, (x, z) in enumerate(ring(f)):
            slot[(f, k)] = SLOT + len(newp); newp.append((x, f, z))
    def pos(key):
        if key[0] == 't': return (0, TIP_F, -2)
        f, k = key
        if f == RING_F: return (R60[k][0], RING_F, R60[k][1])
        return newp[slot[key] - SLOT]
    sl = lambda key: sid[key] if key[0] in ('t', RING_F) else slot[key]
    seq = list(RINGS) + [RING_F]
    tris = []
    for k in range(6):
        k1 = (k + 1) % 6
        tris.append([('t',), (seq[0], k), (seq[0], k1)])
        for a, b in zip(seq, seq[1:]):
            if k in (3, 4):                                                # left side = mirror of the right
                tris.append([(a, k), (a, k1), (b, k)]); tris.append([(a, k1), (b, k1), (b, k)])
            else:
                tris.append([(a, k), (a, k1), (b, k1)]); tris.append([(a, k), (b, k1), (b, k)])
    def outward(P):
        cx = sum(q[0] for q in P) / 3; cz = sum(q[2] for q in P) / 3
        return (cx, cz + 2, 0.3)                                            # nose axis at up -2
    faces = []
    for keys in tris:
        P = [pos(q) for q in keys]
        if len(set(P)) < 3: continue
        n, _ = normal_point(P, FL)
        if sum(n[i] * outward(P)[i] for i in range(3)) < 0: keys = keys[::-1]; P = P[::-1]
        faces.append((keys, P))
    g = bytearray(struct.pack('<BBHH', 0x82, 0, len(newp), SLOT * 8))
    for q in newp: g += struct.pack('<3h', *q)
    nb = {66: (('t',), 64), 64: (66, 62), 62: (64, RING_F)}
    for (f, k), s in sorted(slot.items(), key=lambda kv: kv[1]):
        fp, fn = nb[f]
        A = pos((f, (k + 1) % 6)); B = pos((f, (k - 1) % 6)); Cm = pos(fp if fp == ('t',) else (fp, k)); D = pos((fn, k))
        tc = [A[i] - B[i] for i in range(3)]; tm = [Cm[i] - D[i] for i in range(3)]
        n = [tc[1] * tm[2] - tc[2] * tm[1], tc[2] * tm[0] - tc[0] * tm[2], tc[0] * tm[1] - tc[1] * tm[0]]
        a = [n[0], n[2], n[1]]                                             # (x, up, fwd)
        P0 = pos((f, k)); o = outward([P0, P0, P0])
        if sum(a[i] * o[i] for i in range(3)) < 0: a = [-x for x in a]
        L = math.sqrt(sum(x * x for x in a))
        g += struct.pack('<BHB3b', 0xF6, s, f6.get(sid[(RING_F, k)], COL), *[int(round(127 * x / L)) for x in a])
    for keys, P in faces:
        g += face_bytes(FL, COL, [sl(q) for q in keys], P)
    g += b'\x1e\x00'
    p = find_root(c); op = c[p]
    NL, fA, fB = {0x06: (18, 14, 16), 0x6C: (10, 6, 8)}.get(op, (14, 10, 12))
    tA = p + fA + 2 + struct.unpack_from('<h', c, p + fA)[0]
    tB = p + fB + 2 + struct.unpack_from('<h', c, p + fB)[0]
    blk = bytearray(g); hs = 0
    NN = len(blk); RC = NN + 19; TRa = RC + NL + 1; TRb = TRa + 7
    blk += struct.pack('<BB6h', 0x06, 0, 0, 0, 0, 0, 16384, -RING_F)
    blk += struct.pack('<hh', RC - (NN + 16), hs - (NN + 18)) + b'\x1e'
    cp = bytearray(c[p:p + NL])
    struct.pack_into('<h', cp, fA, TRa - (RC + fA + 2)); struct.pack_into('<h', cp, fB, TRb - (RC + fB + 2))
    blk += cp + b'\x1e'
    blk += b'\x6e\x00' + struct.pack('<i', tA - (tail + TRa + 6)) + b'\x1e'
    blk += b'\x6e\x00' + struct.pack('<i', tB - (tail + TRb + 6)) + b'\x1e'
    cc = bytearray(c)
    pat = b'\x6e\x00' + struct.pack('<i', (tail + NN) - (p + 6)) + b'\x38' + struct.pack('<h', (p + NL) - (p + 9))
    cc[p:p + NL] = pat + b'\x00' * (NL - len(pat))
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    out = insert_blocks(d, pe, secs, code, cc, tail, bytes(blk), extra_relocs=[])
    out = shrink_reloc(out)
    open(dst, 'wb').write(out)
    print(f'  nose: root {hex(p)} op {op:#x}, {len(newp)} new points slots {SLOT}..{SLOT + len(newp) - 1}, '
          f'{len(faces)} faces, tip slot {sid[("t",)]}, ring 60 slots {[sid[(RING_F, k)] for k in range(6)]}')
    print(f'{dst}: {len(out)} B')
    for f in RINGS: print(f'  ring {f}:', ring(f))


if __name__ == '__main__':
    main()
