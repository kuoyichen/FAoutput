#!/usr/bin/env python3
"""Mirage 2000-5 nose with two more rings (Kuoyi 2026-12-31 "機鼻多兩環，我要手調，目前機鼻超醜").
The M2K5_1 nose was one cone: tip (0,88,-3) straight to the 8-point ring at fwd 70.  This replaces the 8 cone
faces with tip -> ring 82 -> ring 76 -> ring 70, each new ring = the ring-70 section (same 8 points, mirrored) scaled
toward the tip on whole units (F5EV_3 nose rule), slightly ogive after the colour 3-view.  The tip goes up 2 (-3 -> -1, colour 3-view).
New points: one 82 block (slots NOSE_SLOT.., model coordinates) + one F6 per point, inside a new BSP unit hung under
a fwd=70 plane (eye in front: body first, then nose), the old cone faces become `38` skips.  Faces are triangles
(safe to hand-tune: a moved point can't make a twisted quad), Gouraud + textured like the old cone, UVs taken from
the old cone face of the same sector (radome grey).
usage: python3 nose2.py IN.SH OUT.SH"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
for p in (SG, os.path.join(SG, 'f16'), os.path.join(SG, 'a4'), os.path.join(SG, 'a6m')): sys.path.insert(0, p)
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
from f14_nose import face_bytes, normal_point
from f16_canard import SIG

SLOT = int(os.environ.get('NOSE_SLOT', '420'))
CFG = os.environ.get('NOSE_CFG', 'm2k5')     # m2k5 (M2K5_2) or mr5 (stock MR5.SH, Kuoyi "原廠MR5機鼻加三環")
FL = 0x3EE
NCOL = int(os.environ.get('NOSE_COL', '154'))
if CFG == 'mr5':
    R70 = [(0, 3), (3, 1), (4, -2), (3, -4), (0, -5), (-3, -4), (-4, -2), (-3, 1)]  # stock ring at fwd 67
    HALF = {90: [(0, -1), (1, -2), (2, -3), (1, -4), (0, -4)], 82: [(0, 1), (2, -1), (3, -2), (2, -4), (0, -4)],
            75: [(0, 2), (2, 0), (3, -2), (2, -4), (0, -5)]}
    TIP_F, RING_F, TIP_UP0 = 97, 67, -3
    MODE_DEF = 'tex'
else:
    R70 = [(0, 4), (3, 1), (4, -2), (3, -4), (0, -5), (-3, -4), (-4, -2), (-3, 1)]  # (x, up), clockwise from top
    # new rings (x, up) per ring-70 point, fwd 82 (t = 1/3 from the tip) and fwd 76 (t = 2/3)
    HALF = {82: [(0, 1), (1, 0), (2, -2), (1, -3), (0, -3)], 76: [(0, 3), (2, 1), (3, -2), (2, -4), (0, -4)]}
    TIP_F, RING_F, TIP_UP0 = 88, 70, -1
    MODE_DEF = 'smooth'
RINGS = sorted(HALF, reverse=True)                         # tip side first
TIP_UP = int(os.environ.get('NOSE_TIP_UP', str(TIP_UP0)))
MODE = os.environ.get('NOSE_MODE', MODE_DEF)     # smooth = untextured Gouraud (F6 colour), tex = old cone UVs


def ring(f):
    h = HALF[f]
    return h + [(-x, z) for x, z in reversed(h[1:4])]


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x800:
        d = bytearray(grow_vas(d, 0x1000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG); assert tail > 0
    assert c[0x80] == 0x82 and struct.unpack_from('<HH', c, 0x82) == (275, 0)
    V = lambda s: struct.unpack_from('<3h', c, 0x86 + 6 * s)                 # (x, fwd, up)
    f6 = {}
    p = 0x86 + 6 * 275
    while c[p] == 0xF6:
        vid, col = struct.unpack_from('<HB', c, p + 1); f6.setdefault(vid, col); p += 7
    # ---- old cone faces: walk the FC records of LOD 0 that touch the tip
    from shlib import load
    _, _, _, _, ops = load(src)
    old = []
    for o, op in sorted(ops.items()):
        if op != 'FC' or o > 0x3863: continue
        fl, col = struct.unpack_from('<HH', c, o + 1)
        q = o + 5 + (12 if fl & 0x60 and not fl & 0x200 else 9 if fl & 0x60 else 0)
        n = c[q]; q += 1
        idx = [struct.unpack_from('<H', c, q + 2 * i)[0] for i in range(n)] if fl & 0x400 else list(c[q:q + n])
        q += n * (2 if fl & 0x400 else 1)
        uv = [tuple(c[q + 2 * i:q + 2 * i + 2]) for i in range(n)] if fl & 0x104 == 0x104 else None
        end = q + (2 * n if fl & 0x104 == 0x104 else 4 * n if fl & 4 else 0)
        P = [V(i) for i in idx]
        if any(v[1] == TIP_F for v in P):
            assert uv and all(v[1] in (TIP_F, RING_F) for v in P) and n == 3, (hex(o), P)
            old.append(dict(o=o, end=end, idx=idx, P=P, uv=uv, fl=fl, col=col))
    assert len(old) == 8, len(old)
    sector = {}
    for f in old:
        ti = [i for i, v in enumerate(f['P']) if v[1] == TIP_F][0]
        rk = sorted(R70.index((v[0], v[2])) for v in f['P'] if v[1] == RING_F)
        k = rk[0] if rk[1] - rk[0] == 1 else rk[1]                          # sector k = ring points k, k+1
        rs = {R70.index((v[0], v[2])): (f['idx'][i], f['uv'][i]) for i, v in enumerate(f['P']) if v[1] == RING_F}
        sector[k] = dict(tip=(f['idx'][ti], f['uv'][ti]), r=rs, col=f['col'], fl=f['fl'])
    assert sorted(sector) == list(range(8))
    # ---- tip up
    tips = {s['tip'][0] for s in sector.values()}
    for t in tips:
        x, fw, u = V(t); assert (x, fw) == (0, TIP_F)
        struct.pack_into('<3h', c, 0x86 + 6 * t, 0, TIP_F, TIP_UP)
    # ---- remove old cone faces
    for f in old:
        o, e = f['o'], f['end']
        c[o:e] = b'\x38' + struct.pack('<h', e - (o + 3)) + b'\x1e' * (e - o - 3)
    # ---- new points
    rings = {f: ring(f) for f in RINGS}
    T = {f: (TIP_F - f) / (TIP_F - RING_F) for f in RINGS}
    newp = []; slot = {}
    for f in RINGS:
        for k, (x, z) in enumerate(rings[f]):
            slot[(f, k)] = SLOT + len(newp); newp.append((x, f, z))
    tipP = (0, TIP_F, TIP_UP)
    nsid = {}
    if MODE == 'smooth':                       # own copies of the tip + ring 70 (their F6 colour = radome grey)
        nsid[(TIP_F, 0)] = SLOT + len(newp); newp.append(tipP)
        for k, (x, z) in enumerate(R70):
            nsid[(RING_F, k)] = SLOT + len(newp); newp.append((x, RING_F, z))
    def pos(key):
        f, k = key
        if f == TIP_F: return tipP
        if f == RING_F: return (R70[k][0], RING_F, R70[k][1])
        return newp[slot[key] - SLOT]
    allslots = dict(slot); allslots.update(nsid)
    vcol = {}                                  # tex mode: F6 underlay colour per slot = the sector's stock colour
    if MODE != 'smooth':                       # (stock MR5: sides 88 tan, belly 150 grey) -> a point between two
        scol = lambda sec: f6.get(sector[sec]['tip'][0], 88)   # colours gets one copy per colour, like stock
        for f in RINGS:
            for k in range(8):
                vcol[slot[(f, k)]] = scol(k)
                if scol((k - 1) % 8) != scol(k):
                    s2 = SLOT + len(newp); newp.append(newp[slot[(f, k)] - SLOT])
                    allslots[(f, k, 'b')] = s2; vcol[s2] = scol((k - 1) % 8)
    def uvat(sec, key):
        f, k = key
        s = sector[sec]; tu = s['tip'][1]
        if f == TIP_F: return tu
        ru = s['r'][k][1]
        t = 1.0 if f == RING_F else T[f]
        return tuple(int(round(tu[j] + t * (ru[j] - tu[j]))) for j in range(2))
    def sid(sec, key):
        f, k = key
        if f == TIP_F: return sector[sec]['tip'][0]
        if f == RING_F: return sector[sec]['r'][k][0]
        if MODE != 'smooth' and (f, k, 'b') in allslots and vcol[slot[key]] != scol(sec): return allslots[(f, k, 'b')]
        return slot[key]
    tris = []                                                               # (sector, [keys]) outward order later
    for k in range(8):
        k1 = (k + 1) % 8
        tris.append((k, [(TIP_F, 0), (RINGS[0], k), (RINGS[0], k1)]))
        for a, b in zip(RINGS, RINGS[1:] + [RING_F]):
            if k < 4:                                                       # right side; left side mirrored
                tris.append((k, [(a, k), (a, k1), (b, k1)])); tris.append((k, [(a, k), (b, k1), (b, k)]))
            else:
                tris.append((k, [(a, k), (a, k1), (b, k)])); tris.append((k, [(a, k1), (b, k1), (b, k)]))
    # outward = away from the nose axis line (tip -> ring-70 centre)
    def outward(P):
        cx = sum(q[0] for q in P) / 3; cf = sum(q[1] for q in P) / 3; cz = sum(q[2] for q in P) / 3
        t = (TIP_F - cf) / (TIP_F - RING_F); az = TIP_UP + t * (-0.5 - TIP_UP)
        return (cx, cz - az, 0.3)                                           # (x, up, fwd)
    faces = []; acc = {}
    for sec, keys in tris:
        P = [pos(q) for q in keys]
        n, _ = normal_point(P, FL)
        if sum(n[i] * outward(P)[i] for i in range(3)) < 0: keys = keys[::-1]; P = P[::-1]
        n, _ = normal_point(P, FL)
        faces.append((sec, keys, P))
        e1 = [P[1][i] - P[0][i] for i in range(3)]; e2 = [P[2][i] - P[0][i] for i in range(3)]
        area = 0.5 * math.sqrt(sum(((e1[1] * e2[2] - e1[2] * e2[1]), (e1[2] * e2[0] - e1[0] * e2[2]), (e1[0] * e2[1] - e1[1] * e2[0]))[i] ** 2 for i in range(3)))
        for q in keys:
            if q[0] in RINGS:
                a = acc.setdefault(q, [0, 0, 0])
                for i in range(3): a[i] += n[i] / 32767 * area
    # ---- unit: 82 + F6 + faces + 1E
    g = bytearray(struct.pack('<BBHH', 0x82, 0, len(newp), SLOT * 8))
    for p in newp: g += struct.pack('<3h', *p)
    for key, s in sorted(allslots.items(), key=lambda kv: kv[1]):
        f, k = key[:2]
        if f == TIP_F:
            g += struct.pack('<BHB3b', 0xF6, s, NCOL, 0, 40, 120); continue
        # smooth normal: around-the-ring tangent x along-the-nose tangent (central differences, mirror symmetric)
        seq = [TIP_F] + RINGS + [RING_F]
        i = seq.index(f) if f != RING_F else len(seq) - 1
        fp, fn = seq[i - 1], seq[min(i + 1, len(seq) - 1)]
        A = pos((f, (k + 1) % 8)); B = pos((f, (k - 1) % 8)); Cm = pos((fp, k if fp != TIP_F else 0)); D = pos((fn, k))
        tc = [A[i] - B[i] for i in range(3)]; tm = [Cm[i] - D[i] for i in range(3)]
        n = [tc[1] * tm[2] - tc[2] * tm[1], tc[2] * tm[0] - tc[0] * tm[2], tc[0] * tm[1] - tc[1] * tm[0]]   # (x, fwd, up)
        a = [n[0], n[2], n[1]]
        P0 = pos((f, k)); o = outward([P0, P0, P0])
        if sum(a[i] * o[i] for i in range(3)) < 0: a = [-x for x in a]
        L = math.sqrt(sum(x * x for x in a))
        nrm = [int(round(127 * x / L)) for x in a]
        col = NCOL if MODE == 'smooth' else vcol[s]
        g += struct.pack('<BHB3b', 0xF6, s, col, *nrm)
    for sec, keys, P in faces:
        if MODE == 'smooth':
            g += face_bytes(FL & ~0x104, NCOL, [sid(sec, q) if q[0] in RINGS else nsid[q] for q in keys], P)
        else:
            g += face_bytes(sector[sec]['fl'] & ~0x400, sector[sec]['col'], [sid(sec, q) for q in keys], P,
                            [uvat(sec, q) for q in keys])
    g += b'\x1e\x00'
    # ---- hang the unit under a fwd = 70 plane wrapped around the LOD-0 BSP root: eye ahead of fwd 70 -> whole body,
    # then nose; eye behind -> nose first (the nose is the foremost convex piece, it only touches the body at ring 70)
    from f16_canard import find_root
    p = find_root(c); op = c[p]
    NL, fA, fB = {0x06: (18, 14, 16), 0x6C: (10, 6, 8)}.get(op, (14, 10, 12))
    tA = p + fA + 2 + struct.unpack_from('<h', c, p + fA)[0]
    tB = p + fB + 2 + struct.unpack_from('<h', c, p + fB)[0]
    blk = bytearray(g); hs = 0
    NN = len(blk); RC = NN + 19; TRa = RC + NL + 1; TRb = TRa + 7
    nn, dd = [0, 0, 16384], [0, 0, -RING_F]
    blk += struct.pack('<BB6h', 0x06, 0, nn[0], dd[0], nn[1], dd[1], nn[2], dd[2])
    blk += struct.pack('<hh', RC - (NN + 16), hs - (NN + 18)) + b'\x1e'
    cp = bytearray(c[p:p + NL])
    struct.pack_into('<h', cp, fA, TRa - (RC + fA + 2)); struct.pack_into('<h', cp, fB, TRb - (RC + fB + 2))
    blk += cp + b'\x1e'
    blk += b'\x6e\x00' + struct.pack('<i', tA - (tail + TRa + 6)) + b'\x1e'
    blk += b'\x6e\x00' + struct.pack('<i', tB - (tail + TRb + 6)) + b'\x1e'
    cc = bytearray(c)
    pat = b'\x6e\x00' + struct.pack('<i', (tail + NN) - (p + 6)) + b'\x38' + struct.pack('<h', (p + NL) - (p + 9))
    assert len(pat) <= NL
    cc[p:p + NL] = pat + b'\x00' * (NL - len(pat))
    print(f'  nose: LOD-0 root {hex(p)} op {op:#x} wrapped in a fwd>={RING_F} plane, '
          f'{len(newp)} points at slots {SLOT}..{SLOT + len(newp) - 1}, {len(faces)} faces')
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    out = insert_blocks(d, pe, secs, code, cc, tail, bytes(blk), extra_relocs=[])
    out = shrink_reloc(out)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: nose block {len(blk)} B, file {len(out)} B')
    for f in RINGS: print(f'  ring {f}:', rings[f])


if __name__ == '__main__':
    main()
