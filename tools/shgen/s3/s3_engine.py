#!/usr/bin/env python3
"""S-3 engines v2 (Kuoyi 2026-12-27: "引擎不能這樣做，直接去拿737的引擎和派龍來用，前面會轉的渦輪扇面拿 A10 的來用").
The repo has no 737 shape; the P-8A (a 737) uses a310.SH, so its CFM nacelle + pylon faces are copied from SH/A310.SH:
8-sided fan cowl (fwd 22..2), 4-sided core (2..-9) with end caps, the two-sided pylon (both A310 copies).
Moved to the S-3 pod place (x +-32, up -9.5): x - 13, up + 2, fwd 22/17/2/-9/-10/-24 -> 32/27/11/-1/-3/-13, pylon wing
points up 1 (wing underside).  The A310 intake picture is replaced by the A-10 fan: op 40 (one face per frame, 4 frames,
48 jumps to the end) on an 8-gon 2 units inside the intake, plus a 16-triangle intake lip.  Texture: the borrowed
pictures go into the unused bottom 38 rows of _E2C.PIC (s3_pic.py -> _S3V.PIC; the SH texture name becomes _s3v.PIC (upper-case extension: FA only relocates '.PIC')).
Order inside one engine: z node at the cowl top (eye above: nacelle then pylon), y node at the cowl rear (eye ahead:
core then cowl); cowl = fan, lip, sides, rear ring.  Main LOD: the whole engine is one unit placed by sh_order.place
(painter vs depth from ~80 eyes); LOD1: called from the first old pod face of each side.  Old pod faces: 38 jumps.
usage: s3_engine.py IN.SH OUT.SH A310f.json A10f.json [PRE_FOLD.SH]   (fexp.cjs dumps of SH/A310.SH and SH/A10.SH)
Run after s3_fold (its root copy must stay within 32 KB of the root's branches); give the pre-fold file for placing."""
import json, math, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f14_nose import face_bytes
from f14_gear import node, SIG

COWL = [0x2135, 0x2150, 0x216b, 0x2186, 0x2433, 0x244e, 0x2469, 0x2484]
RING = [0x21a2, 0x24a0]
CORE = [0x21c0, 0x21db, 0x24be, 0x24d9, 0x21f8, 0x24f4]
PYLON = [0x20f5, 0x2108, 0x22d4, 0x22e7]
FAN = [0x109d, 0x10c8, 0x10f3, 0x111e]                    # A10.SH op 40 frames
FMAP = {22: 32, 17: 27, 2: 11, -9: -1, -10: -3, -24: -13}
DX, DU, WING_U = -13, 2, 1
CX, CU, FAN_F, FRONT = 32, -9.5, 30, 32
BASE = 720                                                # vertex slots (gear 520..595, fold 600..699)
BAND_V = 0                                                # band = the bottom 38 rows of _E2C.PIC (v 0..37, no S-3 face uses them)
SKIP_U = (166, 176)                                       # ... except the gear strut picture (u 168..174, v 20..40)
POD_COLS = (152, 157, 159, 160)
LIP_COL, FL_FLAT = 159, 0x661
# v6 (Kuoyi 2026-12-28 "引擎派龍要有一單位的厚度，引擎大小縮減為 2/3"): every nacelle point is scaled 2/3 about the cowl
# top at the cowl rear (x +-32, up -2, fwd 11), so the nacelle still hangs from the same pylon line; the pylon is a
# 1-unit thick box (x 32..33) with the A310 side outline, its wing edge (fwd -3..-13, up 1) unchanged.
K, KC = 2 / 3, (CX, -2, 11)
PYL_COL, PYL_FL = 155, 0x261
# v6 (Kuoyi 2026-12-28 穿透): sh_order.place put the engines inside the root's rear branch, which E-2's root node
# (fwd 42) draws AFTER the nose whenever the eye is ahead -> the far engine painted over the cockpit.  Now each engine
# sits at the root behind a tilted plane  up - ROOT_U - ROOT_K * (|x| - ROOT_X) >= 0  (eye high, or on the other
# side): engine first, everything after; else (eye low on its own side) engine last.  S3_ENG_K=0 -> old placer.
ROOT_K = float(os.environ.get('S3_ENG_K', 0.6))
ROOT_X, ROOT_U = 20, 1


def xf(p, side, pylon=False):
    x, f, u = p
    if pylon and u == -2 and f in (-10, -24): u2 = WING_U
    else: u2 = u + DU
    return (side * (x + DX), FMAP[f], u2)


def pack_rects(A310, A10):
    """[(key, pic, u0, v0, u1, v1)] -> {key: (du, dv)} offsets into the band (u, v counted like the face UVs)"""
    rects = []
    for i, o in enumerate(FAN):
        uv = A10[o]['uv']; rects.append(('fan%d' % i, 'A10', min(u for u, v in uv), min(v for u, v in uv), max(u for u, v in uv), max(v for u, v in uv)))
    groups = {'c1': [0x2135, 0x2186, 0x2433, 0x2484], 'c2': [0x2150, 0x216b, 0x244e, 0x2469, 0x21c0, 0x24be],
              'rg': RING, 'co': [0x21db, 0x24d9]}
    for k, L in groups.items():
        uv = [q for o in L for q in A310[o]['uv']]
        rects.append((k, 'A310', min(u for u, v in uv), min(v for u, v in uv), max(u for u, v in uv), max(v for u, v in uv)))
    place, u = {}, 0
    for k, pic, u0, v0, u1, v1 in rects:
        if u < SKIP_U[1] and u + u1 - u0 >= SKIP_U[0]: u = SKIP_U[1]
        place[k] = (pic, u0, v0, u1, v1, u, BAND_V)
        u += u1 - u0 + 1
    assert u <= 256, u
    band = max(v1 - v0 + 1 for k, pic, u0, v0, u1, v1 in rects); assert band <= 38, band
    return place, band


def group_of(o):
    for k, L in {'c1': [0x2135, 0x2186, 0x2433, 0x2484], 'c2': [0x2150, 0x216b, 0x244e, 0x2469, 0x21c0, 0x24be],
                 'rg': RING, 'co': [0x21db, 0x24d9]}.items():
        if o in L: return k


class Unit:
    def __init__(s): s.V = []; s.ix = {}
    def v(s, p):
        p = tuple(int(round(c)) for c in p)
        if p not in s.ix: s.ix[p] = len(s.V); s.V.append(p)
        return BASE + s.ix[p]
    def load(s): return struct.pack('<BBHH', 0x82, 0, len(s.V), BASE * 8) + b''.join(struct.pack('<3h', *p) for p in s.V)


def S(p):
    """v6 scale (x, fwd, up) about the cowl top/rear point of its side"""
    x, f, u = p; cx = KC[0] if x > 0 else -KC[0]
    return (cx + (x - cx) * K, KC[2] + (f - KC[2]) * K, KC[1] + (u - KC[1]) * K)


def fb(U, fl, col, pts, uv=None, scale=True):
    if scale: pts = [S(p) for p in pts]
    if len({tuple(int(round(c)) for c in p) for p in pts}) < len(pts): return b''   # corners merged by the rounding
    if uv is not None: fl &= ~0x100
    if fl & 2: fl = (fl & ~2) | 1                           # Gouraud needs F6 data for the slot: single colour
    return face_bytes(fl, col, [U.v(p) for p in pts], [tuple(int(round(c)) for c in p) for p in pts], uv)


def oriented(pts, out):
    """order pts so FA's rule holds (sum P x P points inward) for the outward direction out"""
    n = [0, 0, 0]
    for k in range(len(pts)):
        p, q = pts[k], pts[(k+1) % len(pts)]
        n[0] += p[1]*q[2]-p[2]*q[1]; n[1] += p[2]*q[0]-p[0]*q[2]; n[2] += p[0]*q[1]-p[1]*q[0]
    return pts if sum(n[k]*out[k] for k in range(3)) < 0 else pts[::-1]


def engine(side, A310, A10, place):
    U = Unit()
    def src(o, pylon=False):
        f = A310[o]; P = [xf(p, side, pylon) for p in f['P']]; uv = None
        if f['uv']:
            pic, u0, v0, u1, v1, bu, bv = place[group_of(o)]
            uv = [(bu + u - u0, bv + v - v0) for u, v in f['uv']]
        if side < 0: P = P[::-1]; uv = uv[::-1] if uv else None
        return f['fl'], f['col'], P, uv
    core = b''.join(fb(U, *src(o)) for o in CORE) + b'\x1e'
    # fan: 8-gon inside the intake (the cowl front ring scaled ~0.85 on integer points)
    ring_o = [(-5, 5.5), (-7, 0.5), (-5, -5.5), (0, -7.5), (5, -5.5), (7, 0.5), (5, 5.5), (0, 7.5)]
    ring_i = [(-4, 4.5), (-6, 0.5), (-4, -4.5), (0, -6.5), (4, -4.5), (6, 0.5), (4, 4.5), (0, 6.5)]
    Po = [(side * CX + dx, FRONT, CU + dz) for dx, dz in ring_o]
    Pi = [(side * CX + dx, FAN_F, CU + dz) for dx, dz in ring_i]
    frames = []
    for i, o in enumerate(FAN):
        fa = A10[o]; pic, u0, v0, u1, v1, bu, bv = place['fan%d' % i]
        cu = sum(p[0] for p in fa['P']) / 8; cz = sum(p[2] for p in fa['P']) / 8
        src_ang = sorted(range(8), key=lambda k: math.atan2(fa['P'][k][2] - cz, fa['P'][k][0] - cu))
        dst_ang = sorted(range(8), key=lambda k: math.atan2(Pi[k][2] - CU, Pi[k][0] - side * CX))
        uvd = {}
        for a, b in zip(src_ang, dst_ang):
            u, v = fa['uv'][a]; uvd[b] = (bu + u - u0, bv + v - v0)
        order = oriented(list(range(8)), None) if False else list(range(8))
        P = [Pi[k] for k in order]
        if oriented(P, (0, 1, 0)) is not P: order = order[::-1]
        frames.append(fb(U, 0x344, 0, [Pi[k] for k in order], [uvd[k] for k in order]))
    op40 = bytearray(b'\x40\x00\x04\x00') + bytes(8)
    pos = []; body = bytearray()
    for i, f in enumerate(frames):
        pos.append(len(op40) + len(body)); body += f
        if i < 3: body += b'\x48\x00\x00\x00'
    blk = op40 + body; end = len(blk)
    for i in range(4):
        struct.pack_into('<h', blk, 4 + 2*i, pos[i] - (4 + 2*i))
        if i < 3:
            j = pos[i] + len(frames[i]); struct.pack_into('<h', blk, j + 2, end - (j + 4))
    lip = b''
    for k in range(8):
        a, b = Po[k], Po[(k+1) % 8]; ai, bi = Pi[k], Pi[(k+1) % 8]
        for tri in ((a, b, bi), (a, bi, ai)):
            cen = [sum(p[j] for p in tri) / 3 for j in range(3)]
            inward = (side * CX - cen[0], 1, CU - cen[2])          # faces the axis and forward
            lip += fb(U, FL_FLAT, LIP_COL, oriented(list(tri), inward))
    cowl = bytes(blk) + lip + b''.join(fb(U, *src(o)) for o in COWL + RING) + b'\x1e'
    pyl = pylon_box(U, side) + b'\x1e'
    return U, core, cowl, pyl


PYL_A = [(11, -2), (-13, 1), (-3, 1), (22, -2)]          # (fwd, up): front part (A310 0x2108 outline, front scaled)
PYL_B = [(11, -5), (3, -5), (-13, 1), (11, -2)]           # rear/core part (0x20f5, core top scaled to -5)
PYL_EDGES = [((22, -2), (-3, 1)), ((-13, 1), (3, -5)), ((3, -5), (11, -5))]   # front top, rear, bottom strips


def pylon_box(U, side):
    x0, x1 = side * CX, side * (CX + 1)
    out = b''
    for prof in (PYL_A, PYL_B):
        for x, o in ((x0, -side), (x1, side)):
            P = [(x, f, u) for f, u in prof]
            out += fb(U, PYL_FL, PYL_COL, oriented(P, (o, 0, 0)), scale=False)
    cf = sum(f for f, u in PYL_A + PYL_B) / 8; cu = sum(u for f, u in PYL_A + PYL_B) / 8
    for (fa, ua), (fb_, ub) in PYL_EDGES:
        P = [(x0, fa, ua), (x0, fb_, ub), (x1, fb_, ub), (x1, fa, ua)]
        mf, mu = (fa + fb_) / 2 - cf, (ua + ub) / 2 - cu
        out += fb(U, PYL_FL, PYL_COL, oriented(P, (0, mf, mu)), scale=False)
    return out


def unit_block(at, U, core, cowl, pyl):
    """82 load; z node (eye above the cowl top: NAC then PYL); NAC = y node (eye ahead of the cowl rear: core then cowl)"""
    ld = U.load(); Z = at + len(ld); NAC = Z + 20; CO = NAC + 20; CW = CO + len(core); PY = CW + len(cowl)
    out = ld + node(Z, (0, 16384, 0), (0, -(-2), 0), NAC, PY) + node(NAC, (0, 0, 16384), (0, 0, -11), CO, CW) + core + cowl + pyl
    return out


def faces_of(F, lod):
    out = []
    for f in F:
        if f['lod'] != lod or f['col'] not in POD_COLS: continue
        c = [sum(p[k] for p in f['P']) / len(f['P']) for k in range(3)]
        if 22 < abs(c[0]) < 42 and -3 < c[1] < 34 and c[2] < 1: out.append(f)
    return out


def main():
    src, dst, a310, a10 = sys.argv[1:5]
    A310 = {f['o']: f for f in json.load(open(a310))}; A10 = {f['o']: f for f in json.load(open(a10))}
    place, band = pack_rects(A310, A10)
    json.dump({'band': band, 'place': place}, open(os.path.join(os.path.dirname(os.path.abspath(dst)), 's3v_band.json'), 'w'))
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG)
    os.system(f'node fexp.cjs {src} _eng_f.json')
    F = json.load(open('_eng_f.json'))
    old0, old1 = faces_of(F, 0), faces_of(F, 1)
    print('old pod faces: main', len(old0), 'LOD1', len(old1))
    units = {s: engine(s, A310, A10, place) for s in (1, -1)}
    # main LOD placement
    import sh_order
    ROOT = 0x1030; BODY12 = []
    if c[ROOT] == 0x12:                                   # after s3_fold: ROOT calls the fold F0, which goes on to the root copy
        t = ROOT + 4 + struct.unpack_from('<h', c, ROOT + 2)[0]
        def rc(v, depth=0):                               # F0 push -> 82 hinge points -> NR/NL nodes (A) -> BODY: 12 00 rel(RC)
            if depth > 6 or not 0 < v < len(c) - 4: return None
            if c[v] == 0x82 and c[v + 1] == 0: return rc(v + 6 + 6 * struct.unpack_from('<H', c, v + 2)[0], depth + 1)
            if c[v] == 0x06 and c[v + 1] == 0: return rc(v + 16 + struct.unpack_from('<h', c, v + 14)[0], depth + 1)
            if c[v] == 0x12 and c[v + 1] == 0:
                r = v + 4 + struct.unpack_from('<h', c, v + 2)[0]
                if c[r] == 0x06 and c[r + 1] == 0: BODY12.append(v); return r
        ROOT = next(r for r in (rc(struct.unpack_from('<I', c, q + 1)[0] - code['va']) for q in range(t, min(len(c) - 5, t + 3000)) if c[q] == 0x68) if r)
        print('root copy', hex(ROOT))
    ugeo, ubox = {}, {}
    for s, (U, core, cowl, pyl) in units.items():
        k = 'eR' if s > 0 else 'eL'
        P = [(x, u, f) for x, f, u in U.V]
        ugeo[k] = [(False, [P[0], P[1], P[2]])]
        # rough faces for the placer: the 8 cowl sides + pylon, model coords (x, up, fwd)
        fl = []
        for o in COWL + CORE:
            q = [S(xf(p, s)) for p in A310[o]['P']]
            fl.append((True, [(x, u, f) for x, f, u in q]))
        for prof in (PYL_A, PYL_B):
            fl.append((False, [(s * CX, u, f) for f, u in prof]))
        ugeo[k] = fl
        ubox[k] = ([min(p[j] for p in P) for j in range(3)], [max(p[j] for p in P) for j in range(3)])
    for o in [f['o'] for f in old0]: c[o:o+3] = b'\x38' + struct.pack('<h', next(f['end'] for f in old0 if f['o'] == o) - (o + 3))
    orig_init = sh_order.Model.__init__
    def init(self, *a, **k):
        orig_init(self, *a, **k)
        for T in [T for T, v in self.refs.items() if v[0] is None and T != "ROOT"]: self.refs.pop(T)
    sh_order.Model.__init__ = init
    cp = c
    if len(sys.argv) > 5:                                 # place on the pre-fold file (the fold's face trampolines hide the tree)
        dp = open(sys.argv[5], 'rb').read(); pp, _, sp = pe_sections(dp); cs = next(s for s in sp if s['name'] == 'CODE')
        cp = bytearray(dp[cs['ro']:cs['ro'] + cs['vs']]); ROOT = 0x1030
        for f in old0: cp[f['o']:f['o']+3] = b'\x38' + struct.pack('<h', f['end'] - (f['o'] + 3))
    if ROOT_K:                                            # v6: root-level tilted planes (see ROOT_K)
        assert BODY12, 'root mode needs the s3_fold body call'
        b12 = BODY12[-1]; rc0 = b12 + 4 + struct.unpack_from('<h', c, b12 + 2)[0]
        at = {}; o = tail + 40
        for s, k in ((1, 'eR'), (-1, 'eL')):
            at[k] = o; o += len(unit_block(o, *units[s]))
        Kq = 16384 / math.hypot(1, ROOT_K)
        N1, N2 = tail, tail + 20                            # N2 (left engine) wraps N1 (right engine) wraps the body
        blk = bytearray(node(N1, (int(round(-ROOT_K * Kq)), int(round(Kq)), 0), (-ROOT_X, -ROOT_U, 0), at['eR'], rc0))
        blk += node(N2, (int(round(ROOT_K * Kq)), int(round(Kq)), 0), (ROOT_X, -ROOT_U, 0), at['eL'], N1)
        struct.pack_into('<h', c, b12 + 2, N2 - (b12 + 4))
        json.dump({'body12': b12}, open(os.path.join(os.path.dirname(os.path.abspath(dst)), 's3_body.json'), 'w'))
        print(f'engines at the root: tilted planes up - {ROOT_U} - {ROOT_K}*(|x| - {ROOT_X}) >= 0 -> engine first')
    else:
        plan, refs, *_ = sh_order.place(bytes(cp), ROOT, ugeo, ubox, ['eR', 'eL'], tgt=(0, -5, 0), log=print)
        blk = None
    if blk is None:
        for T, (fa, base) in refs.items():
            assert fa is not None and cp[fa:fa+2] == c[fa:fa+2], hex(T)
        # plan nodes first (they reach back to the main tree: keep them within 32 KB), then the two engine units
        nn = sum(len(L) for L in plan.values())
        at = {}; o = tail + 20 * nn
        for s, k in ((1, 'eR'), (-1, 'eL')):
            at[k] = o; o += len(unit_block(o, *units[s]))
        blk = bytearray()
        for T, L in plan.items():
            fa, base = refs[T]; prev = T
            for u, n, dd in L:
                o = tail + len(blk)
                blk += node(o, n, tuple(int(math.floor(v + 0.5)) for v in dd), prev, at[u]); prev = o
            struct.pack_into('<h', c, fa, prev - base)
    for s, k in ((1, 'eR'), (-1, 'eL')):
        assert tail + len(blk) == at[k]; blk += unit_block(at[k], *units[s])
    # LOD1: first old face of each side calls the unit, the rest are jumped over
    for s, k in ((1, 'eR'), (-1, 'eL')):
        L1 = [f for f in old1 if (f['P'][0][0] > 0) == (s > 0)]
        f0 = min(L1, key=lambda f: f['o'])
        for f in L1:
            o = f['o']
            if f is f0:
                c[o:o+4] = b'\x12\x00' + struct.pack('<h', at[k] - (o + 4)); c[o+4:o+7] = b'\x38' + struct.pack('<h', f['end'] - (o + 7))
            else: c[o:o+3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3))
    while len(blk) % 4: blk += b'\x00'
    room = nxt - code['va'] - len(c); assert len(blk) <= room, (len(blk), room)
    out = bytearray(insert_blocks(bytes(d), pe, secs, code, c, tail, blk))
    n = 0
    for i in range(len(out) - 12):
        if out[i:i+2] == b'\xe2\x00' and out[i+2:i+10].lower() == b'_e2c.pic': out[i+2:i+10] = b'_s3v.PIC'; n += 1   # keep FA's upper-case .PIC: '.pic' loads the file but never relocates it (crash)
    open(dst, 'wb').write(out)
    print(f'{dst}: engines {len(blk)} B, texture names -> _s3v.PIC x{n}, file {len(out)}')


if __name__ == '__main__': main()
