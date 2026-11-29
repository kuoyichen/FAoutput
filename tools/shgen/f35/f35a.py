#!/usr/bin/env python3
"""F-35A from Kuoyi's F35A.SH (a stretched Y141 / Yak-141).  Step 1 (F35A_1):

  1. remove the two dorsal plates of the Yak (faces at x = +-10..12, up 3..6, fwd -65..13; incl. the cyan strip)
  2. grey radome: nose faces colour 159 -> 155 and the F6 colour of their vertices
  3. fatter belly: every vertex below up 0 between fwd -40 and 66 is pushed down (x1.3 in the middle,
     tapering to x1 at both ends), in the main LOD and the middle LOD; normals recomputed (sh_renormal)
  4. EOTS: small faceted pod under the chin with gold glass facets, in a new block hooked on the chin face
     (06 node: eye below the chin -> chin then pod, else pod then chin)

Usage: python3 f35a.py F35A.SH out.SH
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, parse_face, insert_blocks
from sh_scale import walk
from f14_nose import normal_point
import sh_renormal

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
MAIN = 0x81            # main LOD vertex buffer
MID = 0x3E77           # middle LOD vertex buffer
GREY = 155
EOTS_BASE = 600        # vertex slots for the EOTS pod
HUMP_BASE = 400        # vertex slots for the dorsal hump

# outer outline of the old flat top (x, up, fwd), from the boundary edges of the removed faces
RIGHT = [(14, 3, 47), (14, 3, 28), (14, 3, 9), (14, 3, -26), (14, 3, -31), (14, 3, -37), (11, 3, -38), (6, 3, -49)]
LEFT = [(-13, 3, 47), (-13, 3, 28), (-12, 3, 9), (-13, 3, -26), (-13, 3, -31), (-13, 3, -37), (-10, 3, -38), (-5, 3, -49)]
FRONT = [(-13, 3, 47), (-11, 3, 47), (-5, 3, 47), (-3, 6, 45), (1, 7, 44), (4, 6, 45), (6, 3, 47), (14, 3, 47)]
ROWS = [47, 38, 28, 18, 9, 0, -9, -18, -26, -31, -37, -43, -49]
CREST = {47: 7, 38: 7.0, 28: 7.0, 18: 6.9, 9: 6.8, 0: 6.6, -9: 6.3, -18: 5.9, -26: 5.4, -31: 5.0, -37: 4.5, -43: 3.8, -49: 3}


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def vbuf(c, o):
    n, t = struct.unpack_from('<HH', c, o + 2)
    return {t // 8 + i: list(struct.unpack_from('<hhh', c, o + 6 + 6 * i)) for i in range(n)}   # (x, fwd, up)


def put_vbuf(c, o, V):
    n, t = struct.unpack_from('<HH', c, o + 2)
    for i in range(n): struct.pack_into('<hhh', c, o + 6 + 6 * i, *V[t // 8 + i])


def f6_records(c, o):
    n = struct.unpack_from('<H', c, o + 2)[0]; p = o + 6 + 6 * n; r = {}
    while c[p] == 0xF6:
        r.setdefault(struct.unpack_from('<H', c, p + 1)[0], []).append(p); p += 7
    return r


def skip_face(c, f):
    o, e = f['o'], f['end']
    c[o:e] = b'\x38' + struct.pack('<h', e - (o + 3)) + b'\x1e' * (e - o - 3)


def main_faces(c):
    ops, unk, c4t = walk(c)
    lim = min(c4t)
    return [parse_face(c, p) for p in sorted(ops) if ops[p] == 'FC' and p < lim]


def belly_w(fwd):
    if fwd <= -40 or fwd >= 66: return 0.0
    if fwd < -25: return (fwd + 40) / 15
    if fwd > 40: return (66 - fwd) / 26
    return 1.0


def fatten(V, k=0.35):
    moved = set()
    for i, (x, f, u) in V.items():
        if u >= 0: continue
        nu = round(u * (1 + k * belly_w(f)))
        if nu != u: V[i][2] = nu; moved.add(i)
    return moved


# ---- mid wing (F35A_4): wing and chine down to the nose-tip level, upper body squashed into a hill
LOW = 0x4D0A           # low LOD vertex buffer
FLAPS = (0x3CC8, 0x3D1D, 0x3D8B, 0x3DE0)    # flap parts (absolute coordinates, no C4)
DROP = 9               # wing up 3 -> -6 (nose tip)
FLOOR = -14            # below this nothing moves; between FLOOR and 3 the side is squashed


def _ramp(v, a, b):
    return min(1.0, max(0.0, (v - a) / (b - a)))


def drop_at(x, fwd):
    sx = _ramp(abs(x), 5, 13)                             # spine stays, full drop at the chine / wing root
    sf = _ramp(fwd, -40, -37) * (1 - _ramp(fwd, 48, 56))  # wing region only (tail and forebody stay)
    return DROP * sx * sf


def warp_up(x, up, fwd):
    D = drop_at(x, fwd)
    if up >= 3: return up - D
    if up <= FLOOR: return up
    return FLOOR + (up - FLOOR) * (3 - D - FLOOR) / (3 - FLOOR)


# intake mouth: square Yak box -> canted polygon (top lip out to the chine, bottom outer corner in)
INTAKE_TOPS = (0x16E5, 0x2E47)
INTAKE = {(12, 57, 2): (14, -3), (-11, 57, 2): (-13, -3), (12, 48, -10): (10, -12), (-11, 48, -10): (-9, -12)}


def warp_v(x, fwd, up):
    """(x, fwd, up) vertex -> new (x, up).  Fin roots (left floating when the Yak fences went) go onto the body."""
    if (x, fwd, up) in INTAKE: return INTAKE[(x, fwd, up)]
    if 10 <= abs(x) <= 12 and 6 <= up <= 8 and fwd <= -40:
        return x, round(warp_up(x, 3, fwd)) + (up - 6)
    return x, round(warp_up(x, up, fwd))


def warp_buf(c, o):
    V = vbuf(c, o); moved = set()
    for i, v in V.items():
        nx, nu = warp_v(*v)
        if (nx, nu) != (v[0], v[2]): v[0], v[2] = nx, nu; moved.add(i)
    put_vbuf(c, o, V)
    return moved


def refresh_f6(c, o, lo, hi, moved):
    """F6 normals of moved vertices = mean of the (renormalled) normals of the faces using them, CODE lo..hi."""
    acc = {i: [0, 0, 0] for i in moved}
    n = struct.unpack_from('<H', c, o + 2)[0]
    for p in range(lo, hi):
        if c[p] != 0xFC: continue
        F = parse_face(c, p)
        if not F or not all(i in range(n + 1000) for i in F['idx']): continue
        if not any(i in acc for i in F['idx']): continue
        nrm = struct.unpack_from('<3h', c, p + 5)
        for i in F['idx']:
            if i in acc:
                for j in range(3): acc[i][j] += nrm[j]
    rec = f6_records(c, o)
    for i, a in acc.items():
        L = sum(v * v for v in a) ** 0.5
        if not L: continue
        for p in rec.get(i, []): struct.pack_into('<3b', c, p + 4, *[round(v / L * 127) for v in a])


def face_rec(P, idx, col, fl=0x661):
    """P in (x, up, fwd)."""
    nrm, pt = normal_point([(p[0], p[2], p[1]) for p in P], fl)
    b = struct.pack('<BHH', 0xFC, fl, col) + struct.pack('<hhh', *nrm)
    b += struct.pack('<bbb' if fl & 0x200 else '<hhh', *pt)
    return b + bytes([len(idx)]) + b''.join(struct.pack('<H', i) for i in idx) if fl & 0x400 else \
        b + bytes([len(idx)]) + bytes(idx)


def oriented(V, idx, cen):
    """FA: sum P x P in (x, y=fwd, z=up) points inward.  V in (x, up, fwd)."""
    P = [(V[i][0], V[i][2], V[i][1]) for i in idx]; n = [0, 0, 0]
    for k in range(len(P)):
        p, q = P[k], P[(k + 1) % len(P)]
        n[0] += p[1]*q[2]-p[2]*q[1]; n[1] += p[2]*q[0]-p[0]*q[2]; n[2] += p[0]*q[1]-p[1]*q[0]
    fc = [sum(p[j] for p in P) / len(P) for j in range(3)]
    cc = (cen[0], cen[2], cen[1])
    if sum(n[j] * (fc[j] - cc[j]) for j in range(3)) > 0: idx = idx[::-1]
    return idx


def eots():
    """Faceted EOTS pod under the chin.  Vertices (x, up, fwd).  Returns (verts, faces[(idx, col)])."""
    V = []
    def a(x, u, f): V.append((x, u, f)); return len(V) - 1
    # back ramp point on the chin, body box, front window facets
    R = a(0, -10, 65)
    B = [a(-2, -10, 67), a(3, -10, 67), a(2, -13, 68), a(-1, -13, 68)]      # back ring
    F = [a(-2, -10, 74), a(3, -10, 74), a(2, -13, 73), a(-1, -13, 73)]      # front ring
    T = a(0, -12, 76)                                                       # window apex (forward, low)
    BODY, GLASS, GLASS2 = 156, 88, 92
    faces = [([R, B[1], B[2]], BODY), ([R, B[2], B[3]], BODY), ([R, B[3], B[0]], BODY),
             ([B[1], F[1], F[2], B[2]], BODY), ([B[2], F[2], F[3], B[3]], BODY), ([B[3], F[3], F[0], B[0]], BODY),
             ([F[0], F[1], T], GLASS), ([F[1], F[2], T], GLASS2), ([F[2], F[3], T], GLASS), ([F[3], F[0], T], GLASS2)]
    cen = [sum(v[j] for v in V) / len(V) for j in range(3)]
    return V, [(oriented(V, idx, cen), col) for idx, col in faces]


def edge_x(poly, f):
    """x of a side outline at fwd f (linear between outline points)."""
    for a, b in zip(poly, poly[1:]):
        if min(a[2], b[2]) <= f <= max(a[2], b[2]):
            if a[2] == b[2]: return a[0]
            t = (f - a[2]) / (b[2] - a[2]); return a[0] + t * (b[0] - a[0])
    raise ValueError(f)


def hump():
    """Rounded dorsal hump over the old flat top: grid of ROWS x 8 points, outline points fixed (shared with the
    neighbours), interior heights 3 + (crest-3) * (1-u^2)^0.8.  Returns rows of (x, up, fwd) and the F6 normals."""
    tf = [(p[0] + 13) / 27 for p in FRONT]
    G = []
    for f in ROWS:
        if f == 47: G.append([tuple(p) for p in FRONT]); continue
        xl, xr = edge_x(LEFT, f), edge_x(RIGHT, f)
        a = min(1.0, (47 - f) / 20)
        row = []
        for k, t0 in enumerate(tf):
            t = (1 - a) * t0 + a * k / 7
            x = xl + t * (xr - xl)
            u = 2 * t - 1
            if f == -49 or k in (0, 7): up = 3
            else: up = 3 + (CREST[f] - 3) * max(0.0, 1 - u * u) ** 0.8
            row.append((round(x), round(up), f))
        G.append(row)
    return G


def tri_ok(P):
    return len({tuple(p) for p in P}) == 3


def down_oriented(P):
    """P (x, up, fwd); FA wants sum P x P in (x, fwd, up) pointing inward = down for the top skin."""
    Q = [(p[0], p[2], p[1]) for p in P]; n = [0, 0, 0]
    for k in range(3):
        p, q = Q[k], Q[(k + 1) % 3]
        n[0] += p[1]*q[2]-p[2]*q[1]; n[1] += p[2]*q[0]-p[0]*q[2]; n[2] += p[0]*q[1]-p[1]*q[0]
    return n[2] < 0


def add_hump(d, orig):
    """orig: main-LOD vertices before the mid-wing warp (top faces and the outline are found there; the hump
    is built in the old shape, then every point goes through the same warp as the mesh)."""
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    faces = main_faces(c)
    MV = orig
    pos2idx = {}
    for i, (x, f, u) in MV.items(): pos2idx.setdefault((x, u, f), i)
    top = []
    for f in faces:
        if c[f['o']] != 0xFC: continue
        P = [MV[i] for i in f['idx']]
        if all(p[2] >= 2 for p in P) and all(abs(p[0]) <= 14 for p in P) and all(-50 <= p[1] <= 47 for p in P):
            top.append(f)
    assert len(top) == 30, len(top)
    G = hump()
    # vertices: outline points shared with the old mesh keep their index, the rest get new slots
    new, idx = [], {}
    for row in G:
        for p in row:
            if p in idx: continue
            if p in pos2idx and (p[1] == 3 or p in FRONT): idx[p] = pos2idx[p]
            else: idx[p] = HUMP_BASE + len(new); new.append(p)
    tris = []
    for r in range(len(G) - 1):
        A, B = G[r], G[r + 1]
        for k in range(7):
            for T in ((A[k], A[k + 1], B[k + 1]), (A[k], B[k + 1], B[k])):
                if tri_ok(T): tris.append(list(T))
        # outline corners skipped between the two rows (e.g. (14,3,-37) -> (11,3,-38))
        for side, poly, ka in ((0, LEFT, 0), (1, RIGHT, 7)):
            fa, fb = A[ka][2], B[ka][2]
            for q in poly:
                if fb < q[2] < fa and q not in (A[ka], B[ka]) and edge_x(poly, q[2]) == q[0]:
                    if q not in idx: idx[q] = pos2idx[q]
                    T = [A[ka], q, B[ka]]
                    if tri_ok(T): tris.append(T)
    W = lambda p: warp_v(p[0], p[2], p[1]) + (p[2],)
    tris = [T for T in tris if tri_ok([W(p) for p in T])]
    for T in tris:
        if not down_oriented([W(p) for p in T]): T.reverse()
    # smooth vertex normals (average of face normals), (x, up, fwd) i8: new vertices, and the shared outline
    # vertices that had no F6 (their shade byte was garbage -> speckles on the Gouraud hump faces)
    f6 = f6_records(c, MAIN)
    acc = {p: [0.0, 0.0, 0.0] for p in idx if p in new or idx[p] not in f6}
    for T in tris:
        nrm, _ = normal_point([(W(p)[0], W(p)[2], W(p)[1]) for p in T], 0x661)
        for p in T:
            if p in acc:
                for j in range(3): acc[p][j] += nrm[j]
    blk = bytearray(struct.pack('<BBHH', 0x82, 0, len(new), HUMP_BASE * 8))
    for p in new: x, u, f = W(p); blk += struct.pack('<hhh', x, f, u)
    for p, n in acc.items():
        L = sum(v * v for v in n) ** 0.5 or 1
        blk += struct.pack('<BHBbbb', 0xF6, idx[p], GREY, *[round(v / L * 127) for v in n])
    for T in tris: blk += face_rec([W(p) for p in T], [idx[p] for p in T], GREY, 0x663)
    blk += b'\x00\x00'
    # hook the centre face, skip the other top faces
    hook_f = next(f for f in top if {tuple(MV[i]) for i in f['idx']} == {(0, -1, 4), (11, -25, 3), (-10, -25, 3)})
    tail = c.find(SIG)
    for f in top:
        if f is not hook_f: skip_face(c, f)
    o, e = hook_f['o'], hook_f['end']
    hook = struct.pack('<BBh', 0x12, 0, tail - (o + 4)) + b'\x38' + struct.pack('<h', e - (o + 7))
    c[o:e] = hook + b'\x1e' * (e - o - len(hook))
    print(f'hump: {len(new)} new vertices, {len(acc) - len(new)} F6 added, {len(tris)} faces, {len(blk)} bytes')
    return insert_blocks(d, pe, secs, code, c, tail, bytes(blk))


def free_areas(c, pb, sizes=((32, 32), (24, 24))):
    """White (255) PIC areas (w, h) that no face's UV box touches (default: 32x32 and 24x24 for the hubs)."""
    import numpy as np
    sys.path.insert(0, HERE)
    w, h = struct.unpack_from('<II', pb, 2); rt = struct.unpack_from('<I', pb, 0x22)[0]
    rows = [struct.unpack_from('<I', pb, rt + 4 * r)[0] for r in range(h)]
    T = np.array([np.frombuffer(bytes(pb[rows[h - 1 - v]:rows[h - 1 - v] + w]), np.uint8) for v in range(h)])
    used = np.zeros((h, w), bool)
    for p in range(len(c) - 6):
        if c[p] != 0xFC: continue
        F = parse_face(c, p)
        if F and F['uv']:
            us = [u for u, v in F['uv']]; vs = [v for u, v in F['uv']]
            if max(us) < w and max(vs) < h: used[min(vs):max(vs) + 1, min(us):max(us) + 1] = True
    free = (T == 255) & ~used
    got = []
    for sw, sh in sizes:
        for v in range(0, h - sh, 2):
            ok = None
            for u in range(0, w - sw, 2):
                if free[v:v + sh, u:u + sw].all(): ok = (u, v); break
            if ok:
                got.append(ok); free[ok[1]:ok[1] + sh, ok[0]:ok[0] + sw] = False; break
        else: raise RuntimeError(f'no free {sw}x{sh} PIC area')
    return got


def add_gear(d, pb):
    import keystone
    import f35_gear as FG
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    FG.setup_textures(pb, c, free_areas(c, pb))
    print('hubs', FG.HUB_MAIN, FG.HUB_NOSE)
    header = bytes(c[FG.OLD['R'] - 6:FG.OLD['R']])
    for side, o in FG.OLD.items():
        assert c[o] == 0x82 and bytes(c[o - 6:o]) == header, side
        C = FG.OLD_C4[side]; assert c[C] == 0xC4 and C + 16 + struct.unpack_from('<h', c, C + 14)[0] == o
    f0 = 0x3413                                   # existing F0: push ret; push do_start_interp; ret
    assert c[f0:f0 + 3] == b'\xf0\x00\x68' and c[f0 + 7] == 0x68 and c[f0 + 12] == 0xC3
    thunk = struct.unpack_from('<I', c, f0 + 8)[0]
    tail = c.find(SIG)
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    blk = bytearray(); relocs = []; starts = {}
    # the angle table first (needs a fixed address), then the three legs
    tbl = tail; blk += bytes(32 * 8)
    for side in 'RLN':
        at = tail + len(blk); starts[side] = at
        b, r = FG.leg_block(side, at, header, tbl, thunk, code['va'], ks)
        relocs += [at - tail + x for x in r]; blk += b
    # trampolines at the old part starts (only the old C4 jumps there)
    for side, o in FG.OLD.items():
        tr = b'\xf0\x00\x68' + struct.pack('<I', code['va'] + starts[side]) + b'\x68' + struct.pack('<I', thunk) + b'\xc3'
        c[o:o + len(tr)] = tr
        relocs += [o + 3 - tail, o + 8 - tail]
    # thunk VA moves with the signature: every absolute reference to it is reloc'd and insert_blocks fixes the
    # old ones; our new pushes (in blk) must already hold the moved value
    L = len(blk)
    for side in 'RLN':
        pass
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    # fix our own thunk pushes (insert_blocks only shifts values found at old reloc sites)
    pe2, secs2, code2, c2 = code_of(out)
    for r in relocs:
        p = tail + r; v = struct.unpack_from('<I', c2, p)[0]
        if v == thunk: struct.pack_into('<I', c2, p, thunk + L)
    out = bytearray(out); out[code2['ro']:code2['ro'] + code2['vs']] = c2
    print(f'gear: {L} bytes')
    return out


def build(src_bytes, grow=0x3000, pic=None):
    from f18g_growler import grow_vas
    from f35_imports import add_imports
    d = bytearray(src_bytes)
    if pic is not None: d = bytearray(add_imports(d, ['_PLafterBurner', '_PLbayOpen', '_PLbayDoorPos'])[0])
    d = bytearray(grow_vas(d, grow)) if grow else d
    pe, secs, code, c = code_of(d)
    faces = main_faces(c)
    MV = vbuf(c, MAIN)

    # 1. dorsal plates
    def P_of(f): return [MV[i] for i in f['idx']]            # (x, fwd, up)
    gone = []
    for f in faces:
        P = P_of(f)
        if all(10 <= abs(p[0]) <= 12 for p in P) and all(3 <= p[2] <= 6 for p in P) and all(-66 <= p[1] <= 13 for p in P):
            skip_face(c, f); gone.append(f['o'])
    assert len(gone) == 18, len(gone)

    # 2. grey radome
    f6 = f6_records(c, MAIN); nosev = set()
    for f in faces:
        if f['o'] in gone: continue
        if (f['col'] & 0xFF) == 159 and all(MV[i][1] >= 79 for i in f['idx']):
            struct.pack_into('<H', c, f['o'] + 3, (f['col'] & 0xFF00) | GREY); nosev |= set(f['idx'])
    for i in nosev:
        for p in f6.get(i, []): c[p + 3] = GREY

    # 3. fatter belly (main + middle LOD), then renormal against the unmodified vertices
    before = bytes(d[:code['ro']]) + bytes(c) + bytes(d[code['ro'] + code['vs']:])
    fatten(MV); put_vbuf(c, MAIN, MV)
    W = vbuf(c, MID); fatten(W); put_vbuf(c, MID, W)
    # 3b. mid wing: warp every LOD, the flap parts drop as a whole
    orig = {i: list(v) for i, v in MV.items()}
    moved = {o: warp_buf(c, o) for o in (MAIN, MID, LOW)}
    for o in FLAPS:
        V = vbuf(c, o)
        for v in V.values(): v[2] -= DROP
        put_vbuf(c, o, V)
    after = bytearray(d[:code['ro']]) + c + d[code['ro'] + code['vs']:]
    open('/tmp/_f35_a', 'wb').write(before); open('/tmp/_f35_b', 'wb').write(after)
    sh_renormal.main('/tmp/_f35_a', '/tmp/_f35_b', '/tmp/_f35_c')
    d = bytearray(open('/tmp/_f35_c', 'rb').read())
    pe, secs, code, c = code_of(d)
    refresh_f6(c, MAIN, MAIN, MID, moved[MAIN]); refresh_f6(c, MID, MID, LOW, moved[MID])
    MV = vbuf(c, MAIN)
    # 3c. faces touching the moved intake corners: fresh normal + plane point (sh_renormal leaves the mouth
    #     faces alone), keeping the stored facing
    ivs = {i for i, v in orig.items() if tuple(v) in INTAKE}
    for f in faces:
        o = f['o']
        if c[o] != 0xFC or not ivs & set(f['idx']) or o in INTAKE_TOPS: continue
        F = parse_face(c, o); fl = F['fl']
        nrm, pt = normal_point([tuple(MV[i]) for i in F['idx']], fl)
        old = struct.unpack_from('<3h', c, o + 5)
        if sum(a * b for a, b in zip(nrm, old)) < 0: nrm = [-v for v in nrm]
        struct.pack_into('<3h', c, o + 5, *nrm)
        struct.pack_into('<3b' if fl & 0x200 else '<3h', c, o + 11, *pt)
    # 3d. the intake top covers (textured, dark) now slope down to the chine and show: plain grey flat faces
    for o in INTAKE_TOPS:
        F = parse_face(c, o); assert F['fl'] == 0x7EE and any(tuple(orig[i]) in INTAKE for i in F['idx']), hex(o)
        P = [(MV[i][0], MV[i][2], MV[i][1]) for i in F['idx']]
        b = face_rec(P, F['idx'], GREY)
        b += b'\x38' + struct.pack('<h', F['end'] - (o + len(b) + 3))
        assert len(b) <= F['end'] - o
        c[o:F['end']] = b + b'\x1e' * (F['end'] - o - len(b))

    # 4. EOTS on the chin face (bottom quad fwd 66..79)
    chin = next(f for f in faces if (f['col'] & 0xFF) == 153 and sorted(MV[i][1] for i in f['idx'])[0] >= 66)
    EV, EF = eots()
    tail = c.find(SIG)
    blk = bytearray()
    at = tail                                   # block address in c
    # layout: [82 verts] [06 node] 00 00 | A: chin face 00 00 | B: pod faces 00 00
    vb = struct.pack('<BBHH', 0x82, 0, len(EV), EOTS_BASE * 8) + b''.join(struct.pack('<hhh', x, f, u) for x, u, f in EV)
    chin_b = bytes(c[chin['o']:chin['end']])
    pod_b = b''.join(face_rec([EV[i] for i in idx], [EOTS_BASE + i for i in idx], col) for idx, col in EF)
    node_at = len(vb); a_at = node_at + 18 + 2; b_at = a_at + len(chin_b) + 2
    node = struct.pack('<BBhhhhhh', 0x06, 0, 0, 0, -16384, 11, 0, 0)        # eye up <= -11 -> A (chin) then B (pod)
    node += struct.pack('<hh', a_at - (node_at + 16), b_at - (node_at + 18))
    blk = vb + node + b'\x00\x00' + chin_b + b'\x00\x00' + pod_b + b'\x00\x00'
    # hook: chin face -> 12 call block ; 38 jump to face end
    o, e = chin['o'], chin['end']
    hook = struct.pack('<BBh', 0x12, 0, at - (o + 4)) + b'\x38' + struct.pack('<h', e - (o + 7))
    c[o:e] = hook + b'\x1e' * (e - o - len(hook))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk))

    # 5. rounded dorsal hump replacing the flat top
    out = add_hump(out, orig)
    if pic is not None:
        import f35_bay_ab as BA
        import f35_gear as FG
        # 6. weapon bays (header = the range header in front of the old gear parts)
        pe, secs, code, c = code_of(out)
        out = BA.add_bay(out, bytes(c[FG.OLD['R'] - 6:FG.OLD['R']]))
        # 7. afterburner flame: 3 frames 41x61 in free PIC areas
        pe, secs, code, c = code_of(out)
        out = BA.add_ab(out, pic, free_areas(c, pic, [(41, 61)] * 3))
        # 8. 3D gear, spinning wheels, gear doors
        out = add_gear(out, pic)
    pe, secs, code, c2 = code_of(out)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert code['va'] + code['vs'] <= nxt, 'CODE overlaps .idata'
    assert len(out) < 65536
    return out


if __name__ == '__main__':
    pb = bytearray(open(sys.argv[3], 'rb').read()) if len(sys.argv) > 4 else None
    out = build(open(sys.argv[1], 'rb').read(), pic=pb)
    open(sys.argv[2], 'wb').write(out)
    if pb is not None: open(sys.argv[4], 'wb').write(pb)
    print('wrote', sys.argv[2], len(out))
