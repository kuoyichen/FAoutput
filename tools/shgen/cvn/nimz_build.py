#!/usr/bin/env python3
"""NIMZ.SH: USS Nimitz CVN-68 hull + flight deck (the island is the separate ~nimzt.OT object, NIMZT.SH, which FA.EXE
spawns for nimz.NT, so it costs nothing here). WASP.SH container, essex_build pipeline (same as KUZN/ELIZ/ww2cv).
Measured from Kuoyi's vector-templates 3-view: see nimz_geom.py. Phase 1 (2026-12-19): real shape, deck map texture,
4 deck-edge elevators drawn static at deck level, weapons sponsons (Sea Sparrow, RAM, Phalanx).
F2 table: stock NIMZ ids (wires 0x12..0x15, catapult 0x11/0x17, landing heading 0x18, spots 0x19..0x22, 0x23, deck 0x10,
stern 0x0F).
usage: python3 nimz_build.py WASP.SH NIMZ.SH"""
import sys, os, struct, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [HERE, os.path.join(HERE, '..', 'invincible')]
import essex_build as E
import nimz_pic as P
import nimz_geom as G
E.TILES = P.TILES
E.UV16 = True
E.TEXFL = 0x854   # 原廠 NIMZ 甲板旗標：0x10 -> DE（每頂點移位高精度）、0x800 -> 透視；不設 0x08/0x01
E.VMAX = P.DV1
poly, box, frustum, tquad, rect_xy = E.poly, E.box, E.frustum, E.tquad, E.rect_xy
from nimz_geom import ZD, ZK, ZH, ZB, F_AFT, F_FWD, OUT, edge_x, w_wl, stem, F_FLARE

GREY = [0x99, 0x9a, 0x9b, 0x9c]     # Kitty Hawk hull greys (NIMZ_9)
DARK = [0x9b, 0x9c, 0x9d, 0x9e]
WHITE = [0x91, 0x92, 0x93, 0x94]
BLACK = 0x9f
DC = 0x4a                                    # untextured deck colour (stock navy-grey)
HC = 0x9d


# coarse outline for the mid / low LODs
OUT_C = [(36, 400), (45, 276), (51, 220), (96, 167), (96, -205), (90, -297), (72, -381), (72, F_AFT), (-46, F_AFT),
         (-57, -340), (-91, -300), (-91, 11), (-104, 80), (-104, 131), (-80, 170), (-47, 211), (-45, 273), (-36, 400), (2, F_FWD)]

def wk(f, s=0):
    w = float(np.interp(f, [p[0] for p in G.W_K], [p[1] for p in G.W_K]))
    if s: w = min(w, abs(edge_x(f, s)) - 1.5)          # the hull never sticks out past the deck edge
    else: w = min(w, abs(edge_x(f, 1)) - 1.5, abs(edge_x(f, -1)) - 1.5)
    return w


# ---------------------------------------------------------------- hull
def stations(detail):
    if detail >= 2:                                  # + the side-texture band edges (a face must stay inside one band)
        st = sorted({F_AFT, -370, -330, -250, -120, 20, 150, 220, 250, F_FLARE, 330, 360, 385, 400} | set(BANDS))
        return st + ['S']
    if detail == 1: return [F_AFT, -300, 200, F_FLARE, 360, 'S']
    return [F_AFT, 200, F_FLARE, 'S']

def ring(f, s, fine=False):
    """hull points (x, f, z) bottom -> top for one side (fine: extra levels forward of F_FLARE so the stem curves)"""
    if f == 'S':
        return [(0, stem(z), z) for z in (G.BOW_Z if fine else (ZB, 0, ZK))] + ([] if fine else [(0, F_FWD, ZD)])
    pts = []
    for z, w in ((ZB, w_wl(f) * 0.96), (0, w_wl(f))):
        fz = stem(z)
        pts.append((s * w, f, z) if (w > 0.05 and f < fz) else (0, min(f, fz), z))
    if f <= F_FLARE:
        pts.append((s * wk(f, s), f, ZK))
        return pts
    t = (f - F_FLARE) / (F_FWD - F_FLARE)
    xe = edge_x(f, s)
    w0 = wk(F_FLARE, s)
    xk = s * min(abs(xe) * 0.95, w0 * (1 - t) + abs(xe) * 0.9 * t)
    if not fine:
        pts.append((xk if f < stem(ZK) else 0, min(f, stem(ZK)), ZK))
        pts.append((xe, f, ZD))
        return pts
    x0 = pts[1][0]
    for z in G.BOW_Z[2:]:
        x = x0 + (xk - x0) * z / ZK if z <= ZK else xk + (xe - xk) * (z - ZK) / (ZD - ZK)
        fz = stem(z)
        pts.append((x, f, z) if f < fz else (0, fz, z))
    return pts

FINE_F = F_FLARE + 0.01        # every bow station gets the stem levels (NIMZ_12 look; Kuoyi: v13 with fewer looked straight in game)

def stitch(A, B):
    """faces joining two rings with different level counts (merged by z)"""
    i = j = 0; out = []
    while i < len(A) - 1 or j < len(B) - 1:
        if i < len(A) - 1 and j < len(B) - 1 and abs(A[i + 1][2] - B[j + 1][2]) < 0.01:
            out.append([A[i], B[j], B[j + 1], A[i + 1]]); i += 1; j += 1
        elif j < len(B) - 1 and (i == len(A) - 1 or B[j + 1][2] < A[i + 1][2]):
            out.append([A[i], B[j], B[j + 1]]); j += 1
        else:
            out.append([A[i], B[j], A[i + 1]]); i += 1
    return out

def hull(detail):
    ST = stations(detail)
    for s in (-1, 1):
        for i in range(len(ST) - 1):
            fine = lambda f: detail >= 2 and (f == 'S' or f >= FINE_F)   # curve levels only on the stem end (Kitty Hawk style)
            A, B = ring(ST[i], s, fine(ST[i])), ring(ST[i + 1], s, fine(ST[i + 1]))
            if len(A) != len(B):                     # F_FLARE: the bow levels (and the overhang top) appear
                if len(A) < len(B) and A[-1][2] < ZD: A = A + [(edge_x(ST[i], s), ST[i], ZD)]
                if len(B) < len(A) and B[-1][2] < ZD: B = B + [B[-1]]
                faces = stitch(A, B) if len(A) != len(B) else [[A[k], B[k], B[k + 1], A[k + 1]] for k in range(len(A) - 1)]
            else:
                faces = [[A[k], B[k], B[k + 1], A[k + 1]] for k in range(len(A) - 1)]
            for k, q in enumerate(faces):
                fa, fb = q[0][1], q[1][1]
                if detail >= 2 and ST[i] != 'S' and ST[i] >= F_FLARE or (detail >= 2 and ST[i] == 'S'):
                    poly(q, (s, 0.2, 0), uv=P.bow_uv, tcol=HC)      # bow: its own tile (Kitty Hawk bow, hand-editable)
                elif detail >= 2 and abs(fb - fa) > 2 and k < 2:
                    side_quad(q, (s, 0.05, 0))
                elif detail >= 2 and abs(fb - fa) > 2 and k == 2 and ST[i] != 'S' and ST[i] >= F_FLARE:
                    side_quad(q, (s, 0.2, 0))
                else:
                    poly(q, (s, 0.15, -0.05 if k == 0 else 0.05), GREY)
    A, B = ring(F_AFT, -1), ring(F_AFT, 1)                       # transom (below the overhang)
    for k in range(2):
        q = [A[k], B[k], B[k + 1], A[k + 1]]
        if detail >= 2: tquad(q, (0, -1, 0), 'HULLL', 0, -50, 50, 2, ZK, ZB, tcol=HC)
        else: poly(q, (0, -1, 0), GREY)


# ---------------------------------------------------------------- overhang underside + deck-edge walls
def fbreaks(detail):
    fs = {p[1] for p in OUT if p[1] <= F_FLARE + 0.01}
    fs |= {F_AFT, F_FLARE}
    if detail >= 2: fs |= {-370, -330, -250, -120, 20, 150, 220, 250}
    else: fs = {F_AFT, -300, 200, F_FLARE} | {p[1] for p in OUT_C if p[1] <= F_FLARE}
    return sorted(f for f in fs if F_AFT <= f <= F_FLARE)

def overhang(detail):
    fs = fbreaks(detail)
    for s in (-1, 1):
        for fa, fb in zip(fs[:-1], fs[1:]):
            if fb - fa < 0.05: continue
            xa, xb = edge_x(fa + 0.01, s), edge_x(fb - 0.01, s)
            q = [(s * wk(fa, s), fa, ZK), (xa, fa, ZK), (xb, fb, ZK), (s * wk(fb, s), fb, ZK)]
            poly(q, (0, 0, -1), col=0x9e)
    # walls: along the outline, f <= F_FLARE
    pts = (OUT if detail >= 2 else OUT_C)
    pts = pts + pts[:1]
    for a, b in zip(pts[:-1], pts[1:]):
        if a[1] > F_FLARE + 0.01 and b[1] > F_FLARE + 0.01: continue
        (xa, fa), (xb, fb) = a, b
        if max(fa, fb) > F_FLARE:                           # clip at F_FLARE
            t = (F_FLARE - fa) / (fb - fa)
            if fa > F_FLARE: xa, fa = xa + (xb - xa) * t, F_FLARE
            else: xb, fb = xa + (xb - xa) * t, F_FLARE
        n = (-(fb - fa), xb - xa, 0)
        if math.hypot(fb - fa, xb - xa) < 0.3: continue
        q = [(xa, fa, ZK), (xb, fb, ZK), (xb, fb, ZD), (xa, fa, ZD)]
        L = math.hypot(xb - xa, fb - fa)
        if detail >= 2 and L > 3 and abs(fb - fa) >= abs(xb - xa):
            cuts = [b_ for b_ in BANDS if min(fa, fb) + 0.5 < b_ < max(fa, fb) - 0.5]
            ts = [0.0] + sorted((c_ - fa) / (fb - fa) for c_ in cuts) + [1.0]
            for t0, t1 in zip(ts[:-1], ts[1:]):
                pa = (xa + (xb - xa) * t0, fa + (fb - fa) * t0); pb = (xa + (xb - xa) * t1, fa + (fb - fa) * t1)
                side_quad([(pa[0], pa[1], ZK), (pb[0], pb[1], ZK), (pb[0], pb[1], ZD), (pa[0], pa[1], ZD)], n)
        else:
            poly(q, n, GREY)


# ---------------------------------------------------------------- flight deck (convex slabs between outline vertices)
def clip(Pg, ax, v, keep_ge):
    out = []; n = len(Pg)
    for k in range(n):
        a, b = Pg[k], Pg[(k + 1) % n]
        ia = (a[ax] >= v) == keep_ge or a[ax] == v
        ib = (b[ax] >= v) == keep_ge or b[ax] == v
        if ia: out.append(a)
        if ia != ib:
            t = (v - a[ax]) / (b[ax] - a[ax]); out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(2)))
    return out

BANDS = [F_AFT + k * P.BAND_L for k in range(1, P.NBAND)]

def side_quad(q, n):
    """hull / deck-edge wall face textured with the stock side strip (NIMZ_7)"""
    fc = sum(p[1] for p in q) / len(q)
    return poly(q, n, uv=P.side_uv(fc), tcol=HC)

UVD = lambda p: (P.u_of(p[0]), P.v_of(p[1]))

GRID_F, GRID_X = 48, (-75, -25, 25, 75)     # FA maps textures affinely per face: keep deck faces small (Kuoyi NIMZ_1 test)

def deck_cuts(detail):
    cs = sorted({p[1] for p in (OUT if detail >= 2 else OUT_C)})
    if detail < 2: return cs
    g = [f for f in np.arange(-400, 420, GRID_F) if all(abs(f - c) > 10 for c in cs)]
    return sorted(cs + [float(f) for f in g])

def flight_deck(detail):
    cs = deck_cuts(detail)
    for fa, fb in zip(cs[:-1], cs[1:]):
        if fb - fa < 0.05: continue
        Pg = clip(clip(OUT if detail >= 2 else OUT_C, 1, fa, True), 1, fb, False)
        if len(Pg) < 3: continue
        if detail < 2:
            poly([(x, f, ZD) for x, f in Pg], (0, 0, 1), col=DC); continue
        xs = [-1e9] + list(GRID_X) + [1e9]
        for xa, xb in zip(xs[:-1], xs[1:]):
            Q = clip(clip(Pg, 0, xa, True), 0, xb, False)
            Q = [q for k, q in enumerate(Q) if q != Q[k - 1]]
            if len(Q) < 3: continue
            A = 0.5 * abs(sum(Q[k][0] * Q[(k + 1) % len(Q)][1] - Q[(k + 1) % len(Q)][0] * Q[k][1] for k in range(len(Q))))
            if A < 1.0: continue
            poly([(x, f, ZD) for x, f in Q], (0, 0, 1), uv=UVD, tcol=DC)


# ---------------------------------------------------------------- weapons sponsons
def ngon(cx, cy, r, n=6, rot=0.0):
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.arange(n) * 2 * math.pi / n + rot]

def spon_x(f, X, r):
    """sponson centre pushed out so its inner side sits on the deck edge (a vertical plane then separates it from the ship)"""
    s = 1 if X > 0 else -1
    return s * (abs(edge_x(f, s)) + r * 0.87), s

def sponson(kind, f, X, r, detail):
    X, s = spon_x(f, X, r)
    xe = s * abs(edge_x(f, s))
    zt = ZD - 5
    O = ngon(X, f, r, 6, math.pi / 2)                            # flat side toward the ship
    frustum(O, O, zt - 2, zt, GREY, skip_bot=False, cols={"b": 0x9e})
    xi = X - s * r * 0.87
    q = [(xi, f - r * 0.4, zt - 2), (xi, f + r * 0.4, zt - 2), (xi, f + r * 0.25, ZK), (xi, f - r * 0.25, ZK)]
    poly([(X - s * r * 0.3, p[1], p[2]) if k < 2 else (xi, p[1], p[2]) for k, p in enumerate(q)], (0, 0, -1), GREY)  # knee bracket
    if detail < 2: return
    d = 1 if f > 0 else -1
    if kind == 'NSSM':                                           # Mk 29 8-cell launcher on its pedestal
        box(X - 1.5, X + 1.5, f - 1.5, f + 1.5, zt, zt + 3, GREY, skip=('b',))
        box(X - 3.5, X + 3.5, f - 3, f + 3, zt + 3, zt + 7, WHITE, skip=('b',))
    elif kind == 'RAM':                                          # Mk 49 21-cell launcher
        box(X - 1.2, X + 1.2, f - 1.2, f + 1.2, zt, zt + 3, GREY, skip=('b',))
        box(X - 2.2, X + 2.2, f - 3, f + 3, zt + 3, zt + 6, WHITE, skip=('b',))
    else:                                                        # Phalanx: white radome cylinder + gun
        H = ngon(X, f, 2.2)
        frustum(H, H, zt, zt + 6, WHITE)
        frustum(H, ngon(X, f, 1.1), zt + 6, zt + 8, WHITE)
        E.barrel(np.array([X, f + d * 2, zt + 3]), np.array([0, d * 0.97, 0.24]), 5.0, 0.9)


DECK, SPON = [], []
def build(detail):
    E.reset()
    hull(detail)
    overhang(detail)
    SPON.clear()
    if detail >= 1:
        for kind, f, X, r in G.SPONSONS:
            n0 = len(E.FACES); sponson(kind, f, X, r, detail); SPON.append(((f, X, r), E.FACES[n0:]))
    n0 = len(E.FACES)
    flight_deck(detail)
    DECK[:] = E.FACES[n0:]
    return list(E.V), list(E.FACES)
E.build = build

def lod_blob(detail, base):
    """like essex_build.lod_blob, but the flight deck sits on its own top node (plane z = ZD): nothing in NIMZ.SH is
    above the deck (the island is NIMZT.SH), so the deck is never split and is drawn last when seen from above"""
    from bsp import count
    from shasm import Asm
    build(detail)
    sep = {id(f) for f in DECK} | {id(f) for _, fs in SPON for f in fs}
    below = [f for f in E.FACES if id(f) not in sep]
    def add_vertex(p, i, j, t): return E.vid(p)
    B = E.Ord(E.V, add_vertex); tb = B.build(below, [])
    for (f, X, r), fs in SPON:                                   # each sponson behind its own vertical plane at the deck edge
        Xc, s = spon_x(f, X, r)
        xi = Xc - s * r * 0.87
        ts = B.build(fs, [])
        tb = ('node', np.array([float(s), 0.0, 0.0]), float(s * xi), tb, ts, [], [])
    tree = ('node', np.array([0.0, 0.0, 1.0]), float(ZD), tb, ('leaf', [], []), list(DECK), [])
    nn, nf = count(tree)
    print(f'LOD{detail}: {len(E.V)} verts, {len(E.FACES)} faces -> {nf} (splits {B.splits}), {nn} nodes')
    if len(E.V) > E.MAXV: sys.exit('too many vertices')
    a = Asm(base)
    a.emit(struct.pack('<BBHH', 0x82, 0, len(E.V), 0))
    for v in E.V: a.emit(struct.pack('<hhh', *v))
    E.emit_tree(a, tree); a.ret()
    blob, rel = a.link(); assert not rel
    return blob, np.array(E.V, float)


# ---------------------------------------------------------------- collision / named points
DT = ZD * 4
SPOTS = [(80, 150), (80, 120), (78, 12), (62, -6), (76, -190), (-30, 350), (-82, -120), (-82, -160), (-80, -70), (-84, -200)]
CAT = 1                                                          # Phase 1: bow catapult 2 (straight, port of centre)

def f2_table(allv):
    allv = np.array(allv, float)
    rad = int(np.sqrt((allv[:, :2] ** 2).sum(1)).max() * 4) + 8
    xs = int(np.abs(allv[:, 0]).max() * 4) + 1
    zt = max(int(allv[:, 2].max() * 4), DT + 100)   # header box must contain the wire boxes (DT+4..DT+48): FA sweeps only inside it
    fa, fb = int(allv[:, 1].min() * 4), int(allv[:, 1].max() * 4)
    R = []
    Pt = lambda i, *b: R.append(struct.pack('<BB6h', 0xC0, i, *b))
    Bx = lambda i, *b: R.append(struct.pack('<BB6h', 0x80, i, *b))
    for i, fw in zip((0x15, 0x14, 0x13, 0x12), G.WIRES[::-1]):  # 0x12 = aft-most wire (stock NIMZ order)
        # FA.EXE traps only via point 0x13 (carrier fn +0xC, 0x4BAB80): on deck, heading within 30 deg of 0x18 and
        # within 0xC800 (= 200 F2 units = 20 m) of the 0x13 box centre -> put 0x13 in the MIDDLE of the wire zone so
        # a touchdown anywhere between wire 1 and wire 4 is caught (the other three ids are not read by FA.EXE).
        if i == 0x13: fw = sum(G.WIRES) / len(G.WIRES)
        xc = G.lc(fw) * 4
        Pt(i, int(xc - 180), int(xc + 180), DT + 4, DT + 48, int(fw * 4 - 34), int(fw * 4 + 34))
    (f0, x0), (f1, x1) = G.CATS[CAT]
    Pt(0x11, int(x0 * 4) - 2, int(x0 * 4) + 2, DT, DT, int(f0 * 4) - 4, int(f0 * 4) + 4)
    hd = math.atan2(x1 - x0, f1 - f0)
    for i, (X, f) in zip(range(0x19, 0x1e), SPOTS[:5]): Pt(i, int(X * 4) - 4, int(X * 4) + 4, DT, DT + 12, int(f * 4) - 4, int(f * 4) + 4)
    Pt(0x17, int(round(math.degrees(hd) * 182)), 0, 0, 0, 0, 0)
    Pt(0x18, int(round(-G.LANG * 182)), 0, 0, 0, 0, 0)
    for i, (X, f) in zip(range(0x1e, 0x23), SPOTS[5:]): Pt(i, int(X * 4) - 4, int(X * 4) + 4, DT, DT + 12, int(f * 4) - 4, int(f * 4) + 4)
    fd = 405.0
    xd = x0 + (x1 - x0) * (fd - f0) / (f1 - f0)
    Pt(0x23, int(xd * 4), int(xd * 4), DT, DT, int(fd * 4), int(fd * 4))
    W = lambda x: int(round(x * 4))
    Bx(0x10, W(-40), W(40), 0, DT, W(290), W(F_FWD))
    Bx(0x10, W(-45), W(45), 0, DT, W(231), W(290))
    Bx(0x10, W(-62), W(62), 0, DT, W(170), W(231))
    Bx(0x10, W(-100), W(95), 0, DT, W(80), W(170))
    Bx(0x10, W(-91), W(96), 0, DT, W(-396), W(80))
    Bx(0x0F, W(-46), W(72), 60, DT, W(F_AFT), W(-396))
    hdr = struct.pack('<I6h', rad * 256, -xs, xs, 0, zt, fa, fb)
    return hdr + b''.join(R)


def main(src, dst):
    d = open(src, 'rb').read()
    pe, opt, secs = E.pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    R0, R1 = E.R0, E.R1
    assert c[R0] == 0x82 and c[R1:R1 + 2] == b'\x00\x00' and c[R1 + 2:R1 + 5] == b'\x01\x02\x03'
    hi, _ = lod_blob(2, R0); allv = list(E.V)
    # layout hi | 1e1e | F2 | low | mid: the header's rel16s (C8/A6 -> LOD starts, F2) only need each START within
    # 32 KB, so the big high LOD goes first and the small LODs after the F2 table (wake_curve inserts before F2).
    p_end_hi = R0 + len(hi)
    p_f2 = p_end_hi + 2
    f2 = f2_table(allv)
    p_low = p_f2 + len(f2)
    low, _ = lod_blob(0, p_low)
    p_mid = p_low + len(low) + 2
    mid, _ = lod_blob(1, p_mid)
    region = hi + b'\x1e\x1e' + f2 + low + b'\x1e\x1e' + mid
    # real rel16 limits (wake_curve inserts its LOD wrappers + ~10 KB wake block AT p_f2): the header C8/A6 reach the
    # wrappers at p_f2 (+4 x 24 B), and the wrappers' 48 jumps reach the low/mid LODs that end up shifted by the wake.
    print('sizes hi/mid/low/f2', len(hi), len(mid), len(low), len(f2), 'F2 at', p_f2, '(limit 32600)', 'mid-F2', p_mid - p_f2)
    if p_f2 > 32600 or p_mid - p_f2 + 12000 > 32700: sys.exit('rel16 range exceeded')
    delta = len(region) - (R1 - R0)
    room = min(s['va'] for s in secs if s['va'] > code['va']) - code['va']
    need = len(c) + delta
    if need > room:
        grow = (need - room + 0xFFF) // 0x1000 * 0x1000
        d = E.grow_vas(d, grow); print(f'VA +{grow:#x}')
        pe, opt, secs = E.pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE')
        c = bytes(d[code['ro']:code['ro'] + code['vs']])          # re-read after grow_vas (import thunks moved)
    nc = bytearray(c[:R0] + region + c[R1:])
    def setrel(at, target, end): struct.pack_into('<h', nc, at, target - end)
    setrel(0x10, p_f2, 0x12); setrel(0x39, p_low, 0x3b); setrel(0x41, p_mid, 0x43)
    setrel(0x45, p_end_hi, 0x47); setrel(0x61, p_mid, 0x63)
    nc[0x7e:0x8c] = b'_NIMZ.PIC'.ljust(14, b'\0')
    A = np.array(allv, float)
    lo, hi_ = A.min(0), A.max(0)
    rad = int(math.ceil(np.sqrt((A ** 2).sum(1)).max() * 1.16))
    cen = (lo + hi_) / 2; half = (hi_ - lo) / 2 * 1.2
    hx, hf, hz = (int(half[0]), int(half[1]), int(half[2]))
    struct.pack_into('<hh', nc, 2, rad * 4, rad)
    struct.pack_into('<3h', nc, 8, 2 * hx + 1, 2 * hz + 1, 2 * hf + 1)
    struct.pack_into('<3h', nc, 0x1f, int(cen[0]), int(cen[1]), int(cen[2]))
    struct.pack_into('<3h', nc, 0x2b, hx, hz, hf)
    out = E.replace_code(d, bytes(nc), R0, R1, delta)
    if len(out) >= 65536: sys.exit('SH over 64 KB')
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B; radius {rad}, centre {cen.astype(int)}, half {hx},{hz},{hf}')


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
