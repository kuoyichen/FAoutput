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
import json
_POLY0 = E.poly
# Kuoyi 2026-12-21: his hand-moved vertices (sponson platforms, Phalanx/RAM mounts) from his edited CVN68.SH, applied to
# every face corner that lands exactly on an old position (ref/cvn68_vert_kuoyi.json, (x, fwd, up) vu: old -> new)
VMOVE = {tuple(a): tuple(b) for a, b in json.load(open(os.path.join(HERE, 'ref', 'cvn68_vert_kuoyi.json')))['moves']}
_POLY = _POLY0
def vmove():
    """remap every built vertex that sits exactly on one of Kuoyi's old positions (after build, like his editor)"""
    for i, v in enumerate(E.V):
        if v in VMOVE: E.V[i] = VMOVE[v]
    for f in E.FACES:
        if not any(i < len(E.V) and E.V[i] != tuple(int(c) for c in f.P[j]) for j, i in enumerate(f.ids)): continue
        f.verts = [E.V[i] for i in f.ids]; f.P = np.array(f.verts, float)
        n = -sum(np.cross(f.P[k], f.P[(k + 1) % len(f.P)]) for k in range(len(f.P)))
        if np.linalg.norm(n) > 1e-6 and np.dot(n, f.n) > 0: f.n = n / np.linalg.norm(n)
        f.d = float(np.dot(f.n, f.P.mean(0)))
E.poly = _POLY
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


# ---------------------------------------------------------------- Phase 2 (NIMZ_15): hangar + 4 deck-edge elevators
ZC = 43                                        # hangar ceiling (hangar 7.6 m: ZH 24 .. ZC 43); gallery deck above it
HF0, HF1, HX = -292.0, 100.0, 50.0             # hangar interior box (f aft/fwd, half width)
EL_R, EL_M = 10 * 256, 20 * 256                # elevator cycle (clock ticks 1/256 s): rest 10 s at each end, move 20 s
EL_PER = 2 * (EL_R + EL_M)
EL_T = 1.5                                     # platform thickness

def _elev():
    out = []
    for k, (name, pg) in enumerate(G.ELEV):
        xs = [p[0] for p in pg]; fs = [p[1] for p in pg]
        s = 1 if sum(xs) > 0 else -1
        f0, f1 = min(fs), max(fs)
        xw = max(wk(f, s) for f in np.linspace(f0, f1, 9)) + 0.5          # inner edge = hull side (no overlap with the hull)
        xe = abs(edge_x((f0 + f1) / 2, s))                                 # outer edge = deck edge (no sliver left)
        xa, xb = (xw, xe) if s > 0 else (-xe, -xw)
        out.append(dict(k=k, name=name, s=s, f0=f0, f1=f1, xw=xw, xe=xe, xa=xa, xb=xb,
                        cx=(xa + xb) / 2, cf=(f0 + f1) / 2, ph=k * EL_PER // 4 + 3 * 256))
    return out
EL = _elev()
ELTOP = [[] for _ in EL]                       # platform deck cells (x, f) per elevator, filled by flight_deck(2)
INTF = []                                      # hangar interior faces (drawn first / last by the eye test)

def clip3(P, ax, v, keep_ge):
    out = []; n = len(P)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        ia = (a[ax] >= v) == keep_ge or a[ax] == v
        ib = (b[ax] >= v) == keep_ge or b[ax] == v
        if ia: out.append(a)
        if ia != ib:
            t = (v - a[ax]) / (b[ax] - a[ax]); out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
    return out

def door_cut(q, s):
    """hull side face (0..ZK) minus the hangar door openings (elevator f range, ZH..ZK) on side s"""
    pieces = [q]
    for e in EL:
        if e['s'] != s: continue
        nxt = []
        for Pq in pieces:
            fs = [p[1] for p in Pq]
            if max(fs) <= e['f0'] + 0.01 or min(fs) >= e['f1'] - 0.01: nxt.append(Pq); continue
            mid = clip3(clip3(Pq, 1, e['f0'], True), 1, e['f1'], False)
            for Q in (clip3(Pq, 1, e['f0'], False), clip3(Pq, 1, e['f1'], True), clip3(mid, 2, ZH, False)):
                if len(Q) >= 3: nxt.append(Q)
        pieces = nxt
    return pieces

def in_well(s, fa, fb):
    return any(e['s'] == s and fa >= e['f0'] - 0.01 and fb <= e['f1'] + 0.01 for e in EL)

def well_faces():
    for e in EL:
        s, f0, f1, xw = e['s'], e['f0'], e['f1'], e['s'] * e['xw']
        xe0, xe1 = edge_x(f0 - 0.01, s), edge_x(f1 + 0.01, s)
        u0, u1, v0, v1 = P.TILES['GAL']                                                    # NIMZ_34: Kuoyi's portal band
        uv = lambda p, f0=f0, f1=f1, s=s: (u0 + ((p[1] - f0) if s > 0 else (f1 - p[1])) * (u1 - u0) / (f1 - f0),
                                           v0 + (ZD - p[2]) * (v1 - v0) / (ZD - ZC))
        poly([(xw, f0, ZC), (xw, f1, ZC), (xw, f1, ZD), (xw, f0, ZD)], (s, 0, 0), uv=uv, tcol=0x9a)  # gallery wall above the door

def well_ends(e):
    """NIMZ_23: the well's end walls are drawn by the elevator's own variants, right BEFORE the platform: in the main
    tree they were painted over the raised platform (Kuoyi: grey wall over the elevator deck)"""
    s, f0, f1, xw = e['s'], e['f0'], e['f1'], e['s'] * e['xw']
    xe0, xe1 = edge_x(f0 - 0.01, s), edge_x(f1 + 0.01, s)
    def uv(tile, xe):                                  # NIMZ_34: Kuoyi's portal pillars, u = inboard -> outboard
        u0, u1, v0, v1 = P.TILES[tile]; a = abs(xw)
        return lambda p: (u0 + (abs(p[0]) - a) * (u1 - u0) / (abs(xe) - a), v0 + (ZD - p[2]) * (v1 - v0) / (ZD - ZK))
    poly([(xw, f0, ZK), (xe0, f0, ZK), (xe0, f0, ZD), (xw, f0, ZD)], (0, 1, 0), uv=uv('WENDA', xe0), tcol=0x9a)   # aft end of the well
    poly([(xw, f1, ZK), (xe1, f1, ZK), (xe1, f1, ZD), (xw, f1, ZD)], (0, -1, 0), uv=uv('WENDF', xe1), tcol=0x9a)  # fwd end

HANG_TEX = True                                # NIMZ_31: Kuoyi's 6-face hangar painting (_NIMZH.PIC, nimz_hangar_pic.py)
HANG_PIC = f'_CVN{G.CVN}H.PIC'                      # NIMZ_36: ship renamed CVN68 (Kuoyi keeps the stock NIMZ)
MAIN_PIC = f'_CVN{G.CVN}.PIC'
WRECK = os.environ.get('NIMZ_WRECK') == '1'     # NIMZ_37 (Kuoyi rule: every new ship gets its own wreck): CVN68_A.SH
if WRECK: MAIN_PIC = f'_CVN{G.CVN}_A.PIC'             # = the mid-detail ship (no hangar/elevators/wires/FLOLS x86) on the burnt PIC

def hangar_uv(tile):
    """UV into _NIMZH.PIC (tiles in nimz_hangar_pic.TILES): u along f (aft->fwd) on floor/ceiling/side walls,
    v across x (port->stbd) on floor/ceiling, v down from the ceiling on walls; end walls u across x"""
    fu = lambda p: (p[1] - HF0) * 255.0 / (HF1 - HF0)
    xv = lambda p, v0, n: v0 + (p[0] + HX) * n / (2 * HX)
    zv = lambda p, v0: v0 + (ZC - p[2]) * 47.0 / (ZC - ZH)
    return {'FLOOR': lambda p: (fu(p), xv(p, 0, 95)), 'CEIL': lambda p: (fu(p), xv(p, 96, 95)),
            'WALLP': lambda p: (fu(p), zv(p, 192)), 'WALLS': lambda p: (fu(p), zv(p, 240)),
            'ENDA': lambda p: ((HX - p[0]) * 127.0 / (2 * HX), zv(p, 288)),
            'ENDF': lambda p: (128 + (p[0] + HX) * 127.0 / (2 * HX), zv(p, 288))}[tile]

def hangar_faces():
    """interior box, normals inward; door tunnels to the hull side (x = xw) at each elevator"""
    FL, CE, WA = 0x9b, 0x9c, 0x9a
    T = (lambda t, c: dict(uv=hangar_uv(t), tcol=c)) if HANG_TEX else (lambda t, c: dict(col=c))
    poly([(-HX, HF0, ZH), (HX, HF0, ZH), (HX, HF1, ZH), (-HX, HF1, ZH)], (0, 0, 1), **T('FLOOR', FL))
    poly([(-HX, HF0, ZC), (HX, HF0, ZC), (HX, HF1, ZC), (-HX, HF1, ZC)], (0, 0, -1), **T('CEIL', CE))
    poly([(-HX, HF0, ZH), (HX, HF0, ZH), (HX, HF0, ZC), (-HX, HF0, ZC)], (0, 1, 0), **T('ENDA', WA))
    poly([(-HX, HF1, ZH), (HX, HF1, ZH), (HX, HF1, ZC), (-HX, HF1, ZC)], (0, -1, 0), **T('ENDF', WA))
    for s in (-1, 1):
        ds = sorted((e['f0'], e['f1']) for e in EL if e['s'] == s)
        cur = HF0
        for a_, b_ in ds + [(HF1, HF1)]:
            if a_ - cur > 0.5:
                poly([(s * HX, cur, ZH), (s * HX, a_, ZH), (s * HX, a_, ZC), (s * HX, cur, ZC)], (-s, 0, 0),
                     **T('WALLS' if s > 0 else 'WALLP', WA))
            cur = b_
    import nimz_hangar_pic as HP                       # NIMZ_35: door tunnel faces textured (Kuoyi's portal painting)
    def tun(tile, fu, fv):
        u0, u1, v0, v1 = HP.TILES[tile]
        return dict(uv=lambda p: (u0 + fu(p) * (u1 - u0), v0 + fv(p) * (v1 - v0)), tcol=WA) if HANG_TEX else dict(col=WA)
    for e in EL:
        s, f0, f1, xw = e['s'], e['f0'], e['f1'], e['s'] * e['xw']
        dx = lambda p, xw=xw: (abs(p[0]) - HX) / (abs(xw) - HX)          # 0 at the hangar wall, 1 at the hull side
        dz = lambda p: (ZC - p[2]) / (ZC - ZH)
        df = lambda p, f0=f0, f1=f1: (p[1] - f0) / (f1 - f0)
        poly([(s * HX, f0, ZH), (xw, f0, ZH), (xw, f0, ZC), (s * HX, f0, ZC)], (0, 1, 0), **tun('DJA', dx, dz))   # jambs
        poly([(s * HX, f1, ZH), (xw, f1, ZH), (xw, f1, ZC), (s * HX, f1, ZC)], (0, -1, 0), **tun('DJF', dx, dz))
        poly([(s * HX, f0, ZC), (xw, f0, ZC), (xw, f1, ZC), (s * HX, f1, ZC)], (0, 0, -1), **tun('DLIN', df, dx))  # lintel
        poly([(s * HX, f0, ZH), (xw, f0, ZH), (xw, f1, ZH), (s * HX, f1, ZH)], (0, 0, 1),
             **(T('FLOOR', FL) if HANG_TEX else dict(col=FL)))                                                     # sill

def platform(e, dz, local, ends=True):
    """platform at deck height + dz (local: around the C4 pivot (cx, cf, ZD)). Top = 2 textured quads (deck map at the
    TOP position, so the markings ride along); outer edge, ends (only seen below the overhang) and bottom."""
    px, pf = (e['cx'], e['cf']) if local else (0.0, 0.0)
    z1 = ZD + dz - (ZD if local else 0); z0 = z1 - EL_T
    uv = (lambda p: UVD((p[0] + px, p[1] + pf))) if local else UVD
    xa, xb, f0, f1 = e['xa'] - px, e['xb'] - px, e['f0'] - pf, e['f1'] - pf
    fm = (f0 + f1) / 2
    for a_, b_ in ((f0, fm), (fm, f1)):
        poly([(xa, a_, z1), (xb, a_, z1), (xb, b_, z1), (xa, b_, z1)], (0, 0, 1), uv=uv, tcol=DC)
    xo = xb if e['s'] > 0 else xa
    poly([(xo, f0, z0), (xo, f1, z0), (xo, f1, z1), (xo, f0, z1)], (e['s'], 0, 0), GREY)
    if ends:
        poly([(xa, f0, z0), (xb, f0, z0), (xb, f0, z1), (xa, f0, z1)], (0, -1, 0), GREY)
        poly([(xa, f1, z0), (xb, f1, z0), (xb, f1, z1), (xa, f1, z1)], (0, 1, 0), GREY)
    poly([(xa, f0, z0), (xb, f0, z0), (xb, f1, z0), (xa, f1, z0)], (0, 0, -1), col=0x9e)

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
                    for Q in (door_cut(q, s) if k == 1 and ST[i] != 'S' and ST[i] < F_FLARE else [q]):
                        side_quad(Q, (s, 0.05, 0))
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
            if detail >= 2 and in_well(s, fa, fb): continue          # elevator well: open below the platform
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
        if detail >= 2 and abs(xa - xb) < 0.01 and in_well(1 if xa > 0 else -1, min(fa, fb), max(fa, fb)): continue
        q = [(xa, fa, ZK), (xb, fb, ZK), (xb, fb, ZD), (xa, fa, ZD)]
        L = math.hypot(xb - xa, fb - fa)
        if detail >= 2 and L > 3 and abs(fb - fa) >= abs(xb - xa):
            cuts = [b_ for b_ in BANDS if min(fa, fb) + 0.5 < b_ < max(fa, fb) - 0.5]
            ts = [0.0] + sorted((c_ - fa) / (fb - fa) for c_ in cuts) + [1.0]
            for t0, t1 in zip(ts[:-1], ts[1:]):
                pa = (xa + (xb - xa) * t0, fa + (fb - fa) * t0); pb = (xa + (xb - xa) * t1, fa + (fb - fa) * t1)
                side_quad([(pa[0], pa[1], ZK), (pb[0], pb[1], ZK), (pb[0], pb[1], ZD), (pa[0], pa[1], ZD)], n)
        elif detail >= 2 and max(fa, fb) < F_AFT + 40 and abs(xb - xa) > 3:
            stern_wall(xa, fa, xb, fb, n)
        else:
            poly(q, n, GREY)

def stern_wall(xa, fa, xb, fb, n):
    """NIMZ_41 (Kuoyi): stern deck-edge wall ZK..ZD textured with the top band of his portal painting (GAL), one band
    copy per ~40 vu (FA maps each face affinely)"""
    u0, u1, v0, v1 = P.TILES['GAL']
    k = max(1, int(round(math.hypot(xb - xa, fb - fa) / 40)))
    for i in range(k):
        t0, t1 = i / k, (i + 1) / k
        pa = (xa + (xb - xa) * t0, fa + (fb - fa) * t0); pb = (xa + (xb - xa) * t1, fa + (fb - fa) * t1)
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        uv = lambda p, pa=pa, L=L: (u0 + math.hypot(p[0] - pa[0], p[1] - pa[1]) * (u1 - u0) / L,
                                    v0 + (ZD - p[2]) * (v1 - v0) / (ZD - ZK))
        poly([(pa[0], pa[1], ZK), (pb[0], pb[1], ZK), (pb[0], pb[1], ZD), (pa[0], pa[1], ZD)], n, uv=uv, tcol=0x9a)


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
            if area2(Q) < 1.0: continue
            for R in elev_split(Q):                 # elevator platforms are drawn by their own block (moving)
                poly([(x, f, ZD) for x, f in R], (0, 0, 1), uv=UVD, tcol=DC)

def area2(Q):
    return 0.5 * abs(sum(Q[k][0] * Q[(k + 1) % len(Q)][1] - Q[(k + 1) % len(Q)][0] * Q[k][1] for k in range(len(Q))))

def elev_split(Q):
    """deck cell -> the parts outside every platform rectangle; the inside parts go to ELTOP"""
    pieces = [Q]
    for e in EL:
        nxt = []
        for Pq in pieces:
            xs = [p[0] for p in Pq]; fs = [p[1] for p in Pq]
            if max(xs) <= e['xa'] + 0.01 or min(xs) >= e['xb'] - 0.01 or max(fs) <= e['f0'] + 0.01 or min(fs) >= e['f1'] - 0.01:
                nxt.append(Pq); continue
            M = clip(clip(Pq, 0, e['xa'], True), 0, e['xb'], False)
            ins = clip(clip(M, 1, e['f0'], True), 1, e['f1'], False)
            if len(ins) >= 3 and area2(ins) > 0.01: ELTOP[e['k']].append(ins)
            for R in (clip(Pq, 0, e['xa'], False), clip(Pq, 0, e['xb'], True), clip(M, 1, e['f0'], False), clip(M, 1, e['f1'], True)):
                if len(R) >= 3 and area2(R) > 0.01: nxt.append(R)
        pieces = nxt
    return pieces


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
        tri_barrel(np.array([X, f + d * 2, zt + 3.0]), np.array([0, d * 0.97, 0.24]), 5.0)

BARRELS = []
def tri_barrel(S, a, L):
    """Kuoyi 2026-12-21: Phalanx barrel = the smallest triangle section (1 vu legs). Queued and drawn after vmove() at
    his moved mount (delta of the nearest moved vertex), so its corners never merge with not-yet-moved vertices"""
    BARRELS.append((S, a, L, len(SPON)))

def emit_barrels():
    for S, a, L, si in BARRELS:
        near = min(VMOVE, key=lambda o: float(np.linalg.norm(np.array(o, float) - S)))
        if np.linalg.norm(np.array(near, float) - S) <= 6: S = S + np.array(VMOVE[near], float) - np.array(near, float)
        S = np.round(S); a = a / np.linalg.norm(a)
        u = np.array([1.0, 0, 0]); v = np.cross(a, u); v /= np.linalg.norm(v)
        if v[2] < 0: v = -v
        P0 = [S, S + u, S + np.round(v)]; P1 = [p_ + a * L for p_ in P0]
        n0 = len(E.FACES)
        for k in range(3):
            q = [P0[k], P0[(k + 1) % 3], P1[(k + 1) % 3], P1[k]]
            mid = (P0[k] + P0[(k + 1) % 3]) / 2 - sum(P0) / 3
            poly([tuple(p_) for p_ in q], tuple(mid), [0x49, 0x48, 0x45, 0x45])
        poly([tuple(p_) for p_ in P1], tuple(a), col=0x45)
        if si < len(SPON): SPON[si][1].extend(E.FACES[n0:])
    BARRELS.clear()


DECK, SPON = [], []
def build(detail):
    E.reset(); BARRELS.clear()
    hull(detail)
    overhang(detail)
    SPON.clear()
    if detail >= 1:
        for kind, f, X, r in G.SPONSONS:
            n0 = len(E.FACES); sponson(kind, f, X, r, detail); SPON.append(((f, X, r), E.FACES[n0:]))
    if detail >= 2: well_faces()
    n0 = len(E.FACES)
    for L_ in ELTOP: L_.clear()
    flight_deck(detail)
    if WRECK and detail >= 2:                                    # wreck: elevators fixed at the top (no x86)
        for e in EL: platform(e, 0, False)
    DECK[:] = E.FACES[n0:]
    INTF.clear()
    if detail >= 2:
        n0 = len(E.FACES); hangar_faces(); INTF[:] = E.FACES[n0:]
    vmove(); emit_barrels()
    return list(E.V), list(E.FACES)
E.build = build

from keystone import Ks, KS_ARCH_X86, KS_MODE_32
_KS = Ks(KS_ARCH_X86, KS_MODE_32)
CLOCK = 0x552928                     # FA game clock, 1/256 s (same for every ship: safe to drive shared SH bytes)
EYE = 0x51cdaa                       # eye in model units: i16 x, up, fwd

def x86(a, src, syms):
    """assemble x86 with symbolic absolute operands (labels / CODE offsets) -> each becomes an abs32 + HIGHLOW reloc"""
    dummy = {}; src0 = src
    for i, k in enumerate(syms):
        dummy[k] = 0x5A000000 + 0x10 * i
        src = src.replace('{' + k + '}', hex(dummy[k]))
    src = '\n'.join(l.strip() for l in src.splitlines() if l.strip())       # keystone: no indented labels
    code = bytes(_KS.asm(src, 0x10000000)[0])
    b0 = len(a.b); a.emit(code)
    for k, v in dummy.items():
        pat = struct.pack('<I', v); i = code.find(pat); assert i >= 0, k
        assert '{' + k + '} +' not in src0 and '{' + k + '}+' not in src0, f'{k}: use a separate symbol for an offset'
        t, add = syms[k]
        while i >= 0:                                    # every use of the symbol (e.g. [ST] and [ST + 4])
            a.abs.append((b0 + i, t, add)); i = code.find(pat, i + 4)

def emit_set(a, base_idx, V_, F_):
    """82 block of V_ at slot base_idx + the faces (built in their own vertex set)"""
    a.emit(struct.pack('<BBHH', 0x82, 0, len(V_), base_idx * 8))
    for v in V_: a.emit(struct.pack('<hhh', *v))
    keep = list(E.V); E.V[:] = [None] * base_idx + list(V_)
    for f in F_:
        f.ids = [i + base_idx for i in f.ids]; f.verts = [E.V[i] for i in f.ids]
        E.emit_face(a, f)
    E.V[:] = keep

def own_set(fn):
    """run fn() in a fresh vertex/face set; return (V, FACES)"""
    sv, si, sf = list(E.V), dict(E.VI), list(E.FACES)
    E.reset(); fn(); out = (list(E.V), list(E.FACES))
    E.reset(); E.V.extend(sv); E.VI.update(si); E.FACES.extend(sf)
    return out

_emit0 = E.emit_tree
def _emit_tree(a, t):
    if t[0] == 'raw': return t[1](a)
    return _emit0(a, t)
E.emit_tree = _emit_tree

EL_AUTO = True          # NIMZ_16: elevators driven by the planes on / next to them (False = NIMZ_15 clock cycle)
EL_SPEED = 10           # drop speed: 1/256 F2 units per clock tick -> 104 units (10.4 m) in 10.4 s
EL_WAIT = 3 * 256       # a plane must stand still this long (ticks) before the elevator moves
EL_IDLE = 60 * 256      # an empty elevator left down returns to the deck after this
EL_SLOTS = 4            # state slots (carrier object index & 3), 32 B each

def clock_drop(e):
    """NIMZ_15: drop (F2 units) from the clock: rest at the top, move, rest at the bottom, move back"""
    D4 = (ZD - ZH) * 4
    return f"""
        mov eax, dword ptr [{CLOCK:#x}]
        add eax, {e['ph']}
        xor edx, edx
        mov ecx, {EL_PER}
        div ecx
        mov eax, edx
        cmp eax, {EL_R}
        jb l_top
        sub eax, {EL_R}
        cmp eax, {EL_M}
        jb l_down
        sub eax, {EL_M}
        cmp eax, {EL_R}
        jb l_bot
        sub eax, {EL_R}
        imul eax, eax, {D4}
        xor edx, edx
        mov ecx, {EL_M}
        div ecx
        neg eax
        add eax, {D4}
        jmp l_have
    l_down:
        imul eax, eax, {D4}
        xor edx, edx
        mov ecx, {EL_M}
        div ecx
        jmp l_have
    l_top:
        xor eax, eax
        jmp l_have
    l_bot:
        mov eax, {D4}
"""

def elog_call():
    return """
        mov ecx, {PAR}
        mov eax, {LOG}
        call eax
"""

def elog_par(e):
    """per-elevator parameters of the shared brain: platform x0 x1 f0 f1, hangar call zone x0 x1 (F2 units), state slots"""
    x0, x1 = sorted((e['xa'] * 4, e['xb'] * 4))
    hx0, hx1 = sorted((e['s'] * 30 * 4, e['s'] * HX * 4))
    return [int(x0) + 8, int(x1) - 8, int(e['f0'] * 4) + 8, int(e['f1'] * 4) - 8, int(hx0), int(hx1)]

def elog_src():
    """NIMZ_16 elevator brain (far block, called from the elevator F0, returns eax = drop in F2 units 0..D4).
    Scans every aircraft, turns its world position into carrier coordinates (FA's own matrix 0x4D5E58 from the
    carrier heading/pitch/roll, transposed), then
      flags bit0 = an aircraft is on the platform (at the platform's current height)
            bit1 = ... and stands still          bit2 = an aircraft stands still in the hangar next to this door
    states: 0 top, 1 going down, 2 bottom, 3 going up, 4 top - wait until empty, 5 bottom - wait until empty.
    State per carrier slot (32 B): +0 last clock, +4 drop*256, +8 state, +10 still timer, +12 owner idx+1, +16 idle timer,
    +20/+24 carrier-local x/f of the plane on the platform (NIMZ_20: while the platform moves the plane is held there,
    re-placed every frame from the carrier position + matrix: FA does not carry a plane that is being lifted, it slid off aft)."""
    D4 = (ZD - ZH) * 4
    hy0, hy1 = ZH * 4 - 20, ZH * 4 + 150
    return f"""
        pushad
        sub esp, 0x40
        mov dword ptr [esp + 0x3c], ecx
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz quit
        mov edi, ecx
        and edi, {EL_SLOTS - 1}
        shl edi, 5
        mov eax, dword ptr [esp + 0x3c]
        add edi, dword ptr [eax + 24]
        lea eax, [ecx + 1]
        cmp dword ptr [edi + 12], eax
        je owner_ok
        mov dword ptr [edi + 12], eax
        xor eax, eax
        mov dword ptr [edi + 4], eax
        mov dword ptr [edi + 8], eax
        mov dword ptr [edi + 16], eax
        mov eax, dword ptr [{CLOCK:#x}]
        mov dword ptr [edi], eax
    owner_ok:
        mov eax, dword ptr [{CLOCK:#x}]
        mov edx, eax
        sub edx, dword ptr [edi]
        mov dword ptr [edi], eax
        jns dt_pos
        xor edx, edx
        mov dword ptr [edi + 4], edx
        mov dword ptr [edi + 8], edx
        mov dword ptr [edi + 16], edx
    dt_pos:
        cmp edx, 256
        jbe dt_ok
        mov edx, 256
    dt_ok:
        mov dword ptr [esp + 0x30], edx
        mov eax, dword ptr [edi + 4]
        sar eax, 8
        mov edx, {DT}
        sub edx, eax
        mov dword ptr [esp + 0x38], edx
        movzx eax, word ptr [esi + 0x21]
        push eax
        movzx eax, word ptr [esi + 0x1f]
        push eax
        movzx eax, word ptr [esi + 0x1d]
        push eax
        lea eax, [esp + 12]
        push eax
        mov eax, 0x4d5e58
        call eax
        mov dword ptr [esp + 0x34], 0
        xor ebx, ebx
    scan:
        movzx eax, word ptr [0x553838]
        cmp ebx, eax
        jae scanned
        mov eax, dword ptr [ebx*4 + 0x553848]
        test eax, eax
        jz next
        cmp byte ptr [eax], 4
        jne next
        test byte ptr [eax + 1], 1
        jz next
        mov dword ptr [esp + 0x2c], eax
        mov ecx, dword ptr [eax + 0x11]
        sub ecx, dword ptr [esi + 0x11]
        sar ecx, 8
        cmp ecx, 3000
        jg next
        cmp ecx, -3000
        jl next
        mov dword ptr [esp + 0x20], ecx
        mov ecx, dword ptr [eax + 0x15]
        sub ecx, dword ptr [esi + 0x15]
        sar ecx, 8
        cmp ecx, 3000
        jg next
        cmp ecx, -3000
        jl next
        mov dword ptr [esp + 0x24], ecx
        mov ecx, dword ptr [eax + 0x19]
        sub ecx, dword ptr [esi + 0x19]
        sar ecx, 8
        cmp ecx, 3000
        jg next
        cmp ecx, -3000
        jl next
        mov dword ptr [esp + 0x28], ecx
        movsx eax, word ptr [esp + 0]
        imul eax, dword ptr [esp + 0x20]
        mov ecx, eax
        movsx eax, word ptr [esp + 2]
        imul eax, dword ptr [esp + 0x24]
        add ecx, eax
        movsx eax, word ptr [esp + 4]
        imul eax, dword ptr [esp + 0x28]
        add ecx, eax
        sar ecx, 15
        movsx eax, word ptr [esp + 6]
        imul eax, dword ptr [esp + 0x20]
        mov edx, eax
        movsx eax, word ptr [esp + 8]
        imul eax, dword ptr [esp + 0x24]
        add edx, eax
        movsx eax, word ptr [esp + 10]
        imul eax, dword ptr [esp + 0x28]
        add edx, eax
        sar edx, 15
        movsx eax, word ptr [esp + 12]
        imul eax, dword ptr [esp + 0x20]
        mov ebp, eax
        movsx eax, word ptr [esp + 14]
        imul eax, dword ptr [esp + 0x24]
        add ebp, eax
        movsx eax, word ptr [esp + 16]
        imul eax, dword ptr [esp + 0x28]
        add ebp, eax
        sar ebp, 15
        mov eax, dword ptr [esp + 0x3c]
        cmp ebp, dword ptr [eax + 8]
        jl next
        cmp ebp, dword ptr [eax + 12]
        jg next
        cmp ecx, dword ptr [eax]
        jl try_call
        cmp ecx, dword ptr [eax + 4]
        jg try_call
        mov eax, edx
        sub eax, dword ptr [esp + 0x38]
        cmp eax, -20
        jl next
        cmp eax, 150
        jg next
        or byte ptr [esp + 0x34], 1
        movzx eax, byte ptr [edi + 8]
        cmp eax, 1
        je carry
        cmp eax, 3
        je carry
        mov dword ptr [edi + 20], ecx
        mov dword ptr [edi + 24], ebp
        jmp carried
    carry:
        mov ecx, dword ptr [edi + 20]
        mov ebp, dword ptr [edi + 24]
        cmp edx, dword ptr [esp + 0x38]
        jge ly_ok
        mov edx, dword ptr [esp + 0x38]
    ly_ok:
        push ebx
        mov ebx, dword ptr [esp + 0x30]
        movsx eax, word ptr [esp + 4]
        imul eax, ecx
        mov dword ptr [esp + 0x24], eax
        movsx eax, word ptr [esp + 10]
        imul eax, edx
        add dword ptr [esp + 0x24], eax
        movsx eax, word ptr [esp + 16]
        imul eax, ebp
        add eax, dword ptr [esp + 0x24]
        sar eax, 7
        add eax, dword ptr [esi + 0x11]
        mov dword ptr [ebx + 0x11], eax
        movsx eax, word ptr [esp + 6]
        imul eax, ecx
        mov dword ptr [esp + 0x24], eax
        movsx eax, word ptr [esp + 12]
        imul eax, edx
        add dword ptr [esp + 0x24], eax
        movsx eax, word ptr [esp + 18]
        imul eax, ebp
        add eax, dword ptr [esp + 0x24]
        sar eax, 7
        add eax, dword ptr [esi + 0x15]
        mov dword ptr [ebx + 0x15], eax
        movsx eax, word ptr [esp + 8]
        imul eax, ecx
        mov dword ptr [esp + 0x24], eax
        movsx eax, word ptr [esp + 14]
        imul eax, edx
        add dword ptr [esp + 0x24], eax
        movsx eax, word ptr [esp + 20]
        imul eax, ebp
        add eax, dword ptr [esp + 0x24]
        sar eax, 7
        add eax, dword ptr [esi + 0x19]
        mov dword ptr [ebx + 0x19], eax
        pop ebx
    carried:
        mov eax, dword ptr [esp + 0x2c]
        mov eax, dword ptr [eax + 0x34]
        add eax, 0x180
        cmp eax, 0x300
        ja next
        or byte ptr [esp + 0x34], 2
        jmp next
    try_call:
        cmp ecx, dword ptr [eax + 16]
        jl next
        cmp ecx, dword ptr [eax + 20]
        jg next
        cmp edx, {hy0}
        jl next
        cmp edx, {hy1}
        jg next
        mov eax, dword ptr [esp + 0x2c]
        mov eax, dword ptr [eax + 0x34]
        add eax, 0x180
        cmp eax, 0x300
        ja next
        or byte ptr [esp + 0x34], 4
    next:
        inc ebx
        jmp scan
    scanned:
        mov edx, dword ptr [esp + 0x30]
        mov cl, byte ptr [esp + 0x34]
        movzx eax, byte ptr [edi + 8]
        cmp eax, 1
        je s_down
        cmp eax, 2
        je s_bot
        cmp eax, 3
        je s_up
        cmp eax, 4
        je s_topw
        cmp eax, 5
        je s_botw
        test cl, 1
        jz top_nobody
        test cl, 2
        jz t_reset
        jmp still
    top_nobody:
        test cl, 4
        jz t_reset
    still:
        add word ptr [edi + 10], dx
        cmp word ptr [edi + 10], {EL_WAIT}
        jb done
        mov byte ptr [edi + 8], 1
        jmp t_reset
    s_down:
        imul eax, edx, {EL_SPEED}
        add dword ptr [edi + 4], eax
        cmp dword ptr [edi + 4], {D4 * 256}
        jl done
        mov dword ptr [edi + 4], {D4 * 256}
        mov byte ptr [edi + 8], 2
        test cl, 1
        jz t_reset
        mov byte ptr [edi + 8], 5
        jmp t_reset
    s_up:
        imul eax, edx, {EL_SPEED}
        sub dword ptr [edi + 4], eax
        jg done
        mov dword ptr [edi + 4], 0
        mov byte ptr [edi + 8], 0
        test cl, 1
        jz t_reset
        mov byte ptr [edi + 8], 4
        jmp t_reset
    s_bot:
        test cl, 1
        jz bot_empty
        mov dword ptr [edi + 16], 0
        test cl, 2
        jz t_still0
        add word ptr [edi + 10], dx
        cmp word ptr [edi + 10], {EL_WAIT}
        jb done
        mov byte ptr [edi + 8], 3
        jmp t_reset
    bot_empty:
        mov word ptr [edi + 10], 0
        add dword ptr [edi + 16], edx
        cmp dword ptr [edi + 16], {EL_IDLE}
        jb done
        mov byte ptr [edi + 8], 3
        jmp t_reset
    s_topw:
        mov al, 0
        jmp wait_empty
    s_botw:
        mov al, 2
    wait_empty:
        test cl, 1
        jnz t_still0
        add word ptr [edi + 10], dx
        cmp word ptr [edi + 10], 256
        jb done
        mov byte ptr [edi + 8], al
    t_reset:
        mov dword ptr [edi + 16], 0
    t_still0:
        mov word ptr [edi + 10], 0
    done:
        mov eax, dword ptr [edi + 4]
        sar eax, 8
        mov dword ptr [esp + 0x40 + 28], eax
        add esp, 0x40
        popad
        ret
    quit:
        mov dword ptr [esp + 0x40 + 28], 0
        add esp, 0x40
        popad
        ret
"""

def elog_far(f):
    """the shared elevator brain + per-elevator parameter blocks (6 dwords + abs32 pointer to its state slots)"""
    f.label('ELOG')
    x86(f, elog_src(), {})
    for e in EL:
        k = e['k']; f.label(f'EPAR{k}')
        f.emit(struct.pack('<6i', *elog_par(e)))
        f.abs32(f'EST{k}')
    for e in EL: f.label(f'EST{e["k"]}'); f.emit(bytes(32 * EL_SLOTS))

def elev_block(a, e, ctx, base_idx, rng, far=None):
    """F0: cycle from the clock -> F2 box top + C4 height, then the static top / static bottom / moving platform"""
    k = e['k']; D = ZD - ZH; D4 = D * 4
    T, B_, M_, C4L = f'E{k}T', f'E{k}B', f'E{k}M', f'E{k}C'
    rec = ctx['p_f2'] + ctx['el_rec'][k]
    a.emit(b'\xF0\x00')
    src_drop = elog_call() if EL_AUTO else clock_drop(e)
    x86(a, src_drop + f"""
    l_have:
        mov edx, {DT}
        sub edx, eax
        mov word ptr [{{YMAX}}], dx
        sub edx, 10
        mov word ptr [{{YMIN}}], dx
        add eax, 2
        shr eax, 2
        test eax, eax
        jz l_ptop
        cmp eax, {D}
        jae l_pbot
        mov edx, {ZD}
        sub edx, eax
        mov word ptr [{{C4UP}}], dx
        push {{MOV}}
        jmp l_out
    l_ptop:
        push {{TOP}}
        jmp l_out
    l_pbot:
        push {{BOT}}
    l_out:
        push {{THUNK}}
        ret
    """, dict(YMAX=(rec + 8, 0), YMIN=(rec + 6, 0), C4UP=(C4L, 4), MOV=(M_, 0), TOP=(T, 0), BOT=(B_, 0),
              THUNK=(ctx['thunk'], 0), **({'LOG': ('ELOG', 0), 'PAR': (f'EPAR{k}', 0)} if EL_AUTO else {})))
    a.ext.update(ctx['far_labels'])

def elev_far(f, e, base_idx, rng):
    """the 3 platform variants of elevator e (far block, reached only by the F0's absolute pushes)"""
    k = e['k']; D = ZD - ZH
    f.label(f'E{k}T'); emit_set(f, base_idx, *own_set(lambda: (well_ends(e), platform(e, 0, False, ends=False)))); f.ret()
    f.label(f'E{k}B'); emit_set(f, base_idx, *own_set(lambda: (well_ends(e), platform(e, -D, False)))); f.ret()
    f.label(f'E{k}M'); emit_set(f, base_idx, *own_set(lambda: well_ends(e)))
    f.label(f'E{k}C')
    f.emit(struct.pack('<BB6h', 0xC4, 0, int(round(e['cx'])), ZD, int(round(e['cf'])), 0, 0, 0)); f.rel16(f'E{k}P')
    f.ret()
    f.emit(struct.pack('<3h', *rng)); f.label(f'E{k}P')
    emit_set(f, base_idx, *own_set(lambda: platform(e, 0, True))); f.ret()

# ---------------------------------------------------------------- NIMZ_16: arresting wires as deck lines, the caught one
# pulled into a V to the hook (FA_TR1.EXE trap roll-out data at NZ_*), then easing back to straight (WREC ticks)
NZ_SIG, NZ_FLAG, NZ_WIRE, NZ_T0, NZ_PIDX, NZ_PAY = 0x5C5000, 0x5C5800, 0x5C5801, 0x5C5808, 0x5C580C, 0x5C5810
NZ_IMAGE = 0x1C6000                  # SizeOfImage of an EXE that has .nz (FA_TR1); smaller = stock: wires stay straight
NZ_SIG4 = 0x58003D80                 # first 4 bytes of .nz (cmp byte ptr [FLAG], 0)
WREC = 4 * 256                       # wire recovery after the trap ends
HOOK_AFT = 10                        # hook behind the plane origin (vu); Kuoyi v20/v21: 20 and 15 left the wire tip behind the hook
# NIMZ_22: the hook point follows the PLANE's heading (was a fixed offset along the landing line: 'sometimes a bit right')
WIRE_COL = 0x9f

def wire_ends():
    (fa_, xa_), (fb_, xb_) = G.LAND
    dv = np.array([fb_ - fa_, xb_ - xa_], float); dv /= np.hypot(*dv); nv = np.array([-dv[1], dv[0]])
    out = []
    for fw in G.WIRES:
        c = np.array([fw, G.lc(fw)]); a_, b_ = c - nv * 38, c + nv * 38
        out.append(((int(round(a_[1])), int(round(a_[0]))), (int(round(b_[1])), int(round(b_[0]))),
                    (int(round(c[1])), int(round(c[0])))))      # (x, f) of end A, end B, rest middle
    return out

def line_face(i, j):
    return struct.pack('<BHH3h3hB3H', 0xFC, 0x441, WIRE_COL, 0, 32767, 0, 0, ZD, 0, 3, i, j, j)

def wire_far(f, base):
    """each wire = 2 lines A-M-B with M 1 vu up (a line exactly level on screen has no scanline and is not drawn, so a
    straight wire would vanish when seen along the landing line); the caught wire uses the hook point H instead of M"""
    W = wire_ends()
    pts = []
    for a_, b_, c_ in W: pts += [(a_[0], a_[1], ZD), (b_[0], b_[1], ZD), (c_[0], c_[1], ZD + 1)]
    def load_ends():
        f.emit(struct.pack('<BBHH', 0x82, 0, len(pts), base * 8))
        for x_, f_, z_ in pts: f.emit(struct.pack('<hhh', x_, f_, z_))
    H = base + len(pts)
    f.label('WSTAT'); load_ends()
    for k in range(4): f.emit(line_face(base + 3 * k, base + 3 * k + 2)); f.emit(line_face(base + 3 * k + 2, base + 3 * k + 1))
    f.ret()
    f.label('WHV'); f.emit(struct.pack('<BBHH', 0x82, 0, 1, H * 8)); f.label('WH'); f.emit(struct.pack('<hhh', 0, 0, ZD)); f.ret()
    for k in range(4):
        f.label(f'WDYN{k}'); f.call('WHV'); load_ends()
        for j in range(4):
            m = H if j == k else base + 3 * j + 2
            f.emit(line_face(base + 3 * j, m)); f.emit(line_face(m, base + 3 * j + 1))
        f.ret()
    f.label('WTAB')
    for k in range(4): f.abs32(f'WDYN{k}')
    f.label('WREST')
    for _, _, c in W: f.emit(struct.pack('<2i', *c))
    f.label('WST'); f.emit(bytes(16))                    # last hook point x, f (vu)
    f.label('WLOG')
    x86(f, f"""
        pushad
        sub esp, 0x40
        mov eax, dword ptr [0x40003c]
        cmp eax, 0x1000
        jae stat
        cmp dword ptr [eax + 0x400050], {NZ_IMAGE:#x}
        jb stat
        cmp dword ptr [{NZ_SIG:#x}], {NZ_SIG4:#x}
        jne stat
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz stat
        movzx eax, byte ptr [{NZ_WIRE:#x}]
        sub eax, 0x12
        cmp eax, 3
        ja stat
        mov dword ptr [esp + 0x3c], eax
        mov eax, dword ptr [{CLOCK:#x}]
        sub eax, dword ptr [{NZ_T0:#x}]
        js stat
        cmp byte ptr [{NZ_FLAG:#x}], 0
        jne caught
        sub eax, dword ptr [{NZ_PAY:#x}]
        js stat
        cmp eax, {WREC}
        jae stat
        mov ebx, dword ptr [esp + 0x3c]
        lea ebx, [ebx*8 + {{REST}}]
        mov ecx, {WREC}
        sub ecx, eax
        mov edi, eax
        mov eax, dword ptr [{{ST}}]
        sub eax, dword ptr [ebx]
        imul eax, ecx
        cdq
        mov ebp, {WREC}
        idiv ebp
        add eax, dword ptr [ebx]
        mov word ptr [{{H}}], ax
        mov eax, dword ptr [{{ST4}}]
        sub eax, dword ptr [ebx + 4]
        imul eax, ecx
        cdq
        idiv ebp
        add eax, dword ptr [ebx + 4]
        mov word ptr [{{H2}}], ax
        jmp dyn
    caught:
        movzx ecx, word ptr [{NZ_PIDX:#x}]
        mov ebx, dword ptr [ecx*4 + 0x553848]
        test ebx, ebx
        jz stat
        movzx eax, word ptr [esi + 0x21]
        push eax
        movzx eax, word ptr [esi + 0x1f]
        push eax
        movzx eax, word ptr [esi + 0x1d]
        push eax
        lea eax, [esp + 12]
        push eax
        mov eax, 0x4d5e58
        call eax
        mov ecx, dword ptr [ebx + 0x11]
        sub ecx, dword ptr [esi + 0x11]
        sar ecx, 8
        mov dword ptr [esp + 0x20], ecx
        mov ecx, dword ptr [ebx + 0x15]
        sub ecx, dword ptr [esi + 0x15]
        sar ecx, 8
        mov dword ptr [esp + 0x24], ecx
        mov ecx, dword ptr [ebx + 0x19]
        sub ecx, dword ptr [esi + 0x19]
        sar ecx, 8
        mov dword ptr [esp + 0x28], ecx
        movsx eax, word ptr [esp + 0]
        imul eax, dword ptr [esp + 0x20]
        mov ecx, eax
        movsx eax, word ptr [esp + 2]
        imul eax, dword ptr [esp + 0x24]
        add ecx, eax
        movsx eax, word ptr [esp + 4]
        imul eax, dword ptr [esp + 0x28]
        add ecx, eax
        sar ecx, 17
        movsx eax, word ptr [esp + 12]
        imul eax, dword ptr [esp + 0x20]
        mov ebp, eax
        movsx eax, word ptr [esp + 14]
        imul eax, dword ptr [esp + 0x24]
        add ebp, eax
        movsx eax, word ptr [esp + 16]
        imul eax, dword ptr [esp + 0x28]
        add ebp, eax
        sar ebp, 17
        sub ebp, {HOOK_AFT}
        movsx eax, word ptr [ebx + 0x1d]
        movsx edx, word ptr [esi + 0x1d]
        sub eax, edx
        cwde
        imul eax, eax, {round(HOOK_AFT * 2 * math.pi * 256)}
        sar eax, 24
        sub ecx, eax
        mov word ptr [{{H}}], cx
        mov word ptr [{{H2}}], bp
        mov dword ptr [{{ST}}], ecx
        mov dword ptr [{{ST4}}], ebp
    dyn:
        mov eax, dword ptr [esp + 0x3c]
        mov eax, dword ptr [eax*4 + {{TAB}}]
        jmp out
    stat:
        mov eax, {{STAT}}
    out:
        mov dword ptr [esp + 0x40 + 28], eax
        add esp, 0x40
        popad
        ret
    """, dict(REST=('WREST', 0), ST=('WST', 0), ST4=('WST', 4), H=('WH', 0), H2=('WH', 2), TAB=('WTAB', 0), STAT=('WSTAT', 0)))

def wire_block(a, ctx):
    a.emit(b'\xF0\x00')
    x86(a, """
        mov eax, {LOG}
        call eax
        push eax
        push {THUNK}
        ret
    """, dict(LOG=('WLOG', 0), THUNK=(ctx['thunk'], 0)))
    a.ext.update(ctx['far_labels'])

# ---------------------------------------------------------------- NIMZ_16: FLOLS (meatball) on the port deck edge
# lines (degenerate faces: always >= 1 pixel, so the lens shows from far away): green datum arms, amber ball in one of
# 5 cells (bottom cell red) chosen from the PLAYER's glide angle to the touchdown point (x86 FLOG), + dark lens box.
FL_X, FL_F, FL_Z = -96, -205, ZD + 4          # lens centre (vu); real FLOLS: port side abeam the wires
FL_TD = sum(G.WIRES) / len(G.WIRES)           # FA's own glide path (HUD 'N' dashes, 0x409D28) ends at F2 point 0x13 = wire-zone middle,
FL_GS, FL_CELL = 105, 10                      # climbing back at [carrier +0x10D] = 0x444 = 6.0 deg (tan = 105 mrad); one cell = 10 mrad
FL_DY = 26                                    # ... from the 0x13 box centre height (DT+4..DT+48)
C_GREEN, C_AMBER, C_RED, C_LENS = 0xa5, 0xa3, 0xa1, 0x9e

def aft_line(i, j, col):
    return struct.pack('<BHH3h3hB3H', 0xFC, 0x441, col, 0, 0, -32767, FL_X, FL_Z, FL_F, 3, i, j, j)   # normal + point (x, up, fwd)

def flols_far(f, base):
    """lights = small quads (a degenerate line seen exactly level, as from the approach, has no scanline: not drawn),
    scaled up with the player's distance (x86 writes the FLV vertices: at least ~2 px from 2.5 mi)"""
    Q = [(-8, 8, 0, 32, 1), (-48, -12, 14, 18, 0), (12, 48, 14, 18, 0)]            # lens box, datum arms (quarter vu)
    for k in range(5): Q.append((-5, 5, 16 + (k - 2) * 6 - 2, 16 + (k - 2) * 6 + 2, 0))   # ball cells
    OFS = []
    for x0_, x1_, z0_, z1_, back in Q:
        fo = 0 if back else -1
        OFS += [(x0_, fo, z1_), (x1_, fo, z1_), (x1_, fo, z0_), (x0_, fo, z0_)]           # TL TR BR BL = faces aft
    def quad(q, col):
        i = base + 4 * q
        return struct.pack('<BHH3h3hB4H', 0xFC, 0x441, col, 0, 0, -32767, FL_X, FL_Z, FL_F, 4, i, i + 1, i + 2, i + 3)
    def base_faces():                              # small sponson under the lens, flush with the deck (not floating)
        xe = G.edge_x(FL_F, -1) + 1; x0_, f0_, f1_ = FL_X - 4, FL_F - 4, FL_F + 4; z1, z0 = ZD, ZD - 2
        poly([(x0_, f0_, z1), (xe, f0_, z1), (xe, f1_, z1), (x0_, f1_, z1)], (0, 0, 1), col=0x9b)
        poly([(x0_, f0_, z0), (x0_, f1_, z0), (x0_, f1_, z1), (x0_, f0_, z1)], (-1, 0, 0), col=0x9c)
        poly([(x0_, f0_, z0), (xe, f0_, z0), (xe, f0_, z1), (x0_, f0_, z1)], (0, -1, 0), col=0x9d)
        poly([(x0_, f1_, z0), (xe, f1_, z0), (xe, f1_, z1), (x0_, f1_, z1)], (0, 1, 0), col=0x9d)
        poly([(x0_, f0_, z0), (xe, f0_, z0), (xe, f1_, z0), (x0_, f1_, z0)], (0, 0, -1), col=0x9e)
    f.label('FLBASE'); emit_set(f, base + len(OFS), *own_set(base_faces)); f.ret()
    f.label('FLVB'); f.emit(struct.pack('<BBHH', 0x82, 0, len(OFS), base * 8)); f.label('FLV')
    for dx, fo, dz in OFS: f.emit(struct.pack('<hhh', FL_X + dx // 4, FL_F + fo, ZD + dz // 4))
    f.ret()
    f.label('FLOFS')
    for v in OFS: f.emit(struct.pack('<3h', *v))
    def common():
        f.call('FLBASE'); f.call('FLVB')
        f.emit(quad(0, C_LENS)); f.emit(quad(1, C_GREEN)); f.emit(quad(2, C_GREEN))
    for k in range(5):
        f.label(f'FL{k}'); common(); f.emit(quad(3 + k, C_RED if k == 0 else C_AMBER)); f.ret()
    f.label('FLOFF'); common(); f.ret()
    f.label('FLTAB')
    for k in range(5): f.abs32(f'FL{k}')
    f.label('FLNV'); f.emit(struct.pack('<I', len(OFS)))
    f.label('FLOG')
    x86(f, f"""
        pushad
        sub esp, 0x40
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz off
        movzx ecx, word ptr [0x520a1c]
        cmp cx, word ptr [0x553838]
        jae off
        mov ebx, dword ptr [ecx*4 + 0x553848]
        test ebx, ebx
        jz off
        cmp byte ptr [ebx], 4
        jne off
        mov ecx, dword ptr [ebx + 0x11]
        sub ecx, dword ptr [esi + 0x11]
        sar ecx, 8
        cmp ecx, 60000
        jg off
        cmp ecx, -60000
        jl off
        mov dword ptr [esp + 0x20], ecx
        mov ecx, dword ptr [ebx + 0x15]
        sub ecx, dword ptr [esi + 0x15]
        sar ecx, 8
        cmp ecx, 20000
        jg off
        cmp ecx, {DT}
        jle off
        mov dword ptr [esp + 0x24], ecx
        mov ecx, dword ptr [ebx + 0x19]
        sub ecx, dword ptr [esi + 0x19]
        sar ecx, 8
        cmp ecx, 60000
        jg off
        cmp ecx, -60000
        jl off
        mov dword ptr [esp + 0x28], ecx
        movzx eax, word ptr [esi + 0x21]
        push eax
        movzx eax, word ptr [esi + 0x1f]
        push eax
        movzx eax, word ptr [esi + 0x1d]
        push eax
        lea eax, [esp + 12]
        push eax
        mov eax, 0x4d5e58
        call eax
        movsx eax, word ptr [esp + 6]
        imul eax, dword ptr [esp + 0x20]
        mov edx, eax
        movsx eax, word ptr [esp + 8]
        imul eax, dword ptr [esp + 0x24]
        add edx, eax
        movsx eax, word ptr [esp + 10]
        imul eax, dword ptr [esp + 0x28]
        add edx, eax
        sar edx, 15
        mov dword ptr [esp + 0x30], edx
        movsx eax, word ptr [esp + 12]
        imul eax, dword ptr [esp + 0x20]
        mov ebp, eax
        movsx eax, word ptr [esp + 14]
        imul eax, dword ptr [esp + 0x24]
        add ebp, eax
        movsx eax, word ptr [esp + 16]
        imul eax, dword ptr [esp + 0x28]
        add ebp, eax
        sar ebp, 15
        mov ecx, {int(FL_TD * 4)}
        sub ecx, ebp
        cmp ecx, 150
        jl off
        cmp ecx, 50000
        jg off
        mov eax, ecx
        cdq
        mov ebx, 300
        idiv ebx
        cmp eax, 16
        jge s_ok
        mov eax, 16
    s_ok:
        mov dword ptr [esp + 0x34], eax
        sub edx, edx
        mov edx, dword ptr [esp + 0x30]
        sub edx, {DT + FL_DY}
        jle off
        imul eax, edx, 1000
        cdq
        idiv ecx
        sub eax, {FL_GS - 2 * FL_CELL - FL_CELL // 2}
        jge pos
        xor eax, eax
    pos:
        cdq
        mov ecx, {FL_CELL}
        idiv ecx
        cmp eax, 4
        jbe cell
        mov eax, 4
    cell:
        mov eax, dword ptr [eax*4 + {{TAB}}]
        jmp out
    off:
        mov dword ptr [esp + 0x34], 16
        mov eax, {{OFF}}
    out:
        mov dword ptr [esp + 0x40 + 28], eax
        mov edi, dword ptr [esp + 0x34]
        cmp edi, 320
        jbe s_cap
        mov edi, 320
    s_cap:
        mov esi, {{OFS}}
        mov ebx, {{FLV}}
        mov ecx, dword ptr [{{NV}}]
    vloop:
        movsx eax, word ptr [esi]
        imul eax, edi
        sar eax, 6
        add eax, {FL_X}
        mov word ptr [ebx], ax
        movsx eax, word ptr [esi + 2]
        add eax, {FL_F}
        mov word ptr [ebx + 2], ax
        movsx eax, word ptr [esi + 4]
        imul eax, edi
        sar eax, 6
        add eax, {ZD}
        mov word ptr [ebx + 4], ax
        add esi, 6
        add ebx, 6
        dec ecx
        jnz vloop
        add esp, 0x40
        popad
        ret
    """, dict(TAB=('FLTAB', 0), OFF=('FLOFF', 0), OFS=('FLOFS', 0), FLV=('FLV', 0), NV=('FLNV', 0)))

def flols_block(a, ctx):
    a.emit(b'\xF0\x00')
    x86(a, """
        mov eax, {LOG}
        call eax
        push eax
        push {THUNK}
        ret
    """, dict(LOG=('FLOG', 0), THUNK=(ctx['thunk'], 0)))
    a.ext.update(ctx['far_labels'])

# ---------------------------------------------------------------- NIMZ_16: jet blast deflectors behind the 4 catapults
# up while a plane waits on that catapult (and 2 s after it leaves = the launch), then down; each pose drawn static
# (flush = only the deck paint; 25 deg; 55 deg). x86 JLOG (ecx = catapult) scans the aircraft like the elevators.
JBD_HINGE, JBD_LEN, JBD_W = 26, 11, 12           # vu: hinge (forward edge) behind the launch point, panel length, width
JBD_ZONE_F, JBD_ZONE_X, JBD_SLOW = 12 * 4, 10 * 4, 0x2800
JBD_HOLD, JBD_RISE = 2 * 256, 48
JBD_IN_SH = False       # NIMZ_24: the JBDs (thick plates + arms) moved to NIMZT.SH (NIMZ.SH reached the 65,024 B limit)

def jbd_geom(k):
    (f0, x0), (f1, x1) = G.CATS[k]
    d = np.array([f1 - f0, x1 - x0], float); d /= np.hypot(*d); n = np.array([-d[1], d[0]])
    h = np.array([f0, x0]) - d * JBD_HINGE
    return d, n, h

def jbd_faces(k, ang):
    d, n, h = jbd_geom(k)
    a_ = math.radians(ang); back = h - d * JBD_LEN * math.cos(a_); zt = ZD + JBD_LEN * math.sin(a_)
    P = lambda fx, z: (fx[1], fx[0], z)
    H1, H2 = P(h - n * JBD_W / 2, ZD), P(h + n * JBD_W / 2, ZD)
    T1, T2 = P(back - n * JBD_W / 2, zt), P(back + n * JBD_W / 2, zt)
    B1, B2 = P(back - n * JBD_W / 2, ZD), P(back + n * JBD_W / 2, ZD)
    fwd_up = (d[1] * math.sin(a_), d[0] * math.sin(a_), math.cos(a_))      # (x, f, z) face toward the plane
    poly([H1, H2, T2, T1], fwd_up, col=0x9a)
    poly([H1, T1, T2, H2], (-fwd_up[0], -fwd_up[1], -fwd_up[2]), col=0x9c)  # back (blast side away from the plane)
    sx = (n[1], n[0], 0)
    poly([H1, T1, B1], (-sx[0], -sx[1], 0), col=0x9d); poly([H2, B2, T2], sx, col=0x9d)
    poly([B1, T1, T2, B2], (-d[1], -d[0], 0), col=0x9d)                      # supports seen from aft

def jbd_far(f, base):
    for k in range(4):
        for nm, ang in (('H', 25), ('U', 55)):
            f.label(f'J{nm}{k}'); emit_set(f, base, *own_set(lambda k=k, ang=ang: jbd_faces(k, ang))); f.ret()
    f.label('JNONE'); f.ret()
    f.label('JPAR')
    for k in range(4):
        (f0, x0), _ = G.CATS[k]
        f.emit(struct.pack('<4i', int(x0 * 4) - JBD_ZONE_X, int(x0 * 4) + JBD_ZONE_X, int(f0 * 4) - JBD_ZONE_F, int(f0 * 4) + JBD_ZONE_F))
        f.abs32(f'JH{k}'); f.abs32(f'JU{k}')
    f.label('JST'); f.emit(bytes(4 * 4 * 8))         # slot (carrier idx & 3) x catapult: first, last clock
    f.label('JLOG')
    x86(f, f"""
        pushad
        sub esp, 0x40
        imul ecx, ecx, 24
        add ecx, {{PAR}}
        mov dword ptr [esp + 0x3c], ecx
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz none
        and ecx, 3
        shl ecx, 5
        mov edi, dword ptr [esp + 0x3c]
        sub edi, {{PAR}}
        xor edx, edx
        mov eax, edi
        mov ebx, 24
        div ebx
        lea edi, [ecx + eax*8 + {{JST}}]
        movzx eax, word ptr [esi + 0x21]
        push eax
        movzx eax, word ptr [esi + 0x1f]
        push eax
        movzx eax, word ptr [esi + 0x1d]
        push eax
        lea eax, [esp + 12]
        push eax
        mov eax, 0x4d5e58
        call eax
        mov dword ptr [esp + 0x34], 0
        xor ebx, ebx
    scan:
        movzx eax, word ptr [0x553838]
        cmp ebx, eax
        jae scanned
        mov eax, dword ptr [ebx*4 + 0x553848]
        test eax, eax
        jz next
        cmp byte ptr [eax], 4
        jne next
        test byte ptr [eax + 1], 1
        jz next
        mov ecx, dword ptr [eax + 0x34]
        add ecx, {JBD_SLOW}
        cmp ecx, {2 * JBD_SLOW}
        ja next
        mov ecx, dword ptr [eax + 0x11]
        sub ecx, dword ptr [esi + 0x11]
        sar ecx, 8
        cmp ecx, 3000
        jg next
        cmp ecx, -3000
        jl next
        mov dword ptr [esp + 0x20], ecx
        mov ecx, dword ptr [eax + 0x15]
        sub ecx, dword ptr [esi + 0x15]
        sar ecx, 8
        sub ecx, {DT}
        cmp ecx, 150
        ja next
        add ecx, {DT}
        mov dword ptr [esp + 0x24], ecx
        mov ecx, dword ptr [eax + 0x19]
        sub ecx, dword ptr [esi + 0x19]
        sar ecx, 8
        cmp ecx, 3000
        jg next
        cmp ecx, -3000
        jl next
        mov dword ptr [esp + 0x28], ecx
        movsx eax, word ptr [esp + 0]
        imul eax, dword ptr [esp + 0x20]
        mov ecx, eax
        movsx eax, word ptr [esp + 2]
        imul eax, dword ptr [esp + 0x24]
        add ecx, eax
        movsx eax, word ptr [esp + 4]
        imul eax, dword ptr [esp + 0x28]
        add ecx, eax
        sar ecx, 15
        movsx eax, word ptr [esp + 12]
        imul eax, dword ptr [esp + 0x20]
        mov ebp, eax
        movsx eax, word ptr [esp + 14]
        imul eax, dword ptr [esp + 0x24]
        add ebp, eax
        movsx eax, word ptr [esp + 16]
        imul eax, dword ptr [esp + 0x28]
        add ebp, eax
        sar ebp, 15
        mov eax, dword ptr [esp + 0x3c]
        cmp ecx, dword ptr [eax]
        jl next
        cmp ecx, dword ptr [eax + 4]
        jg next
        cmp ebp, dword ptr [eax + 8]
        jl next
        cmp ebp, dword ptr [eax + 12]
        jg next
        mov dword ptr [esp + 0x34], 1
    next:
        inc ebx
        jmp scan
    scanned:
        mov eax, dword ptr [{CLOCK:#x}]
        mov ebx, dword ptr [esp + 0x3c]
        cmp dword ptr [esp + 0x34], 0
        je absent
        cmp dword ptr [edi], 0
        jne have_first
        mov dword ptr [edi], eax
    have_first:
        mov dword ptr [edi + 4], eax
        mov ecx, eax
        sub ecx, dword ptr [edi]
        js reset
        cmp ecx, {JBD_RISE}
        jb half
        jmp up
    absent:
        mov dword ptr [edi], 0
        mov ecx, dword ptr [edi + 4]
        test ecx, ecx
        jz none
        neg ecx
        add ecx, eax
        js reset
        cmp ecx, {JBD_HOLD}
        jb up
        cmp ecx, {JBD_HOLD + JBD_RISE}
        jb half
        jmp none
    reset:
        mov dword ptr [edi], 0
        mov dword ptr [edi + 4], 0
    none:
        mov eax, {{NONE}}
        jmp out
    half:
        mov eax, dword ptr [ebx + 16]
        jmp out
    up:
        mov eax, dword ptr [ebx + 20]
    out:
        mov dword ptr [esp + 0x40 + 28], eax
        add esp, 0x40
        popad
        ret
    """, dict(PAR=('JPAR', 0), JST=('JST', 0), NONE=('JNONE', 0)))

def jbd_block(a, ctx, k):
    a.emit(b'\xF0\x00')
    x86(a, f"""
        mov ecx, {k}
        mov eax, {{LOG}}
        call eax
        push eax
        push {{THUNK}}
        ret
    """, dict(LOG=('JLOG', 0), THUNK=(ctx['thunk'], 0)))
    a.ext.update(ctx['far_labels'])

def deck_top_block(a, ctx):
    """drawn after the deck (eye above it): the wires, then the FLOLS (each a stub that F0-jumps into the far block)"""
    ws, fs, end = a.new('WS'), a.new('FS'), a.new('DE')
    js = [a.new(f'JS{k}') for k in range(4)] if JBD_IN_SH else []
    a.call(ws); a.call(fs)
    for j in js: a.call(j)
    a.jmp(end)
    a.label(ws); wire_block(a, ctx)
    a.label(fs); flols_block(a, ctx)
    for k, j in enumerate(js): a.label(j); jbd_block(a, ctx, k)
    a.label(end)

def lod_blob(detail, base, ctx=None, fl=None):
    """like essex_build.lod_blob, but the flight deck sits on its own top node (plane z = ZD): nothing in NIMZ.SH is
    above the deck (the island is NIMZT.SH), so the deck is never split and is drawn last when seen from above.
    High LOD (NIMZ_15): hangar interior + 4 moving elevator platforms (x86 F0 blocks, need ctx = thunk/F2 offsets)."""
    from bsp import count
    from shasm import Asm
    build(detail)
    hang = detail >= 2 and ctx is not None
    sep = {id(f) for f in DECK} | {id(f) for _, fs in SPON for f in fs} | {id(f) for f in INTF}
    below = [f for f in E.FACES if id(f) not in sep]
    def add_vertex(p, i, j, t): return E.vid(p)
    B = E.Ord(E.V, add_vertex); tb = B.build(below, [])
    for (f, X, r), fs in SPON:                                   # each sponson behind its own vertical plane at the deck edge
        Xc, s = spon_x(f, X, r)
        xi = Xc - s * r * 0.87
        ts = B.build(fs, [])
        tb = ('node', np.array([float(s), 0.0, 0.0]), float(s * xi), tb, ts, [], [])
    V0 = list(E.V)
    A_ = np.array(V0, float); half = (A_.max(0) - A_.min(0)) / 2 * 1.2
    rng = (int(2 * half[0] + 1), int(2 * half[2] + 1), int(2 * half[1] + 1))   # C4 part range header (x, up, fwd)
    if hang:                                                     # platform behind the hull-side plane, like a sponson
        for e in EL:
            tb = ('node', np.array([float(e['s']), 0.0, 0.0]), float(e['xw']), tb,
                  ('raw', lambda a, e=e: elev_block(a, e, ctx, len(E.V), rng)), [], [])
    tree = ('node', np.array([0.0, 0.0, 1.0]), float(ZD), tb, ('leaf', [], []), list(DECK), [])
    if hang:                                                     # wires drawn after the deck when seen from above
        tree = ('node', np.array([0.0, 0.0, 1.0]), float(ZD), tree, ('raw', lambda a: deck_top_block(a, ctx)), [], [])
    nn, nf = count(tree) if not hang else (0, len(E.FACES))
    far = b''
    if hang:                                                     # far block: hangar interior + platform variants
        fa = Asm(ctx['p_far'])
        fa.label('INTF')
        E2 = lambda name: b'\xE2\x00' + name.encode().ljust(14, b'\0')
        if HANG_TEX: fa.emit(E2(HANG_PIC))                       # hangar texture, then back to the ship's
        for f in INTF: E.emit_face(fa, f)
        if HANG_TEX: fa.emit(E2(MAIN_PIC))
        fa.ret()
        for e in EL: elev_far(fa, e, len(E.V), rng)
        if EL_AUTO:
            elog_far(fa)
        wire_far(fa, len(E.V))
        flols_far(fa, len(E.V))
        ctx['fl_base'] = len(E.V)
        if JBD_IN_SH: jbd_far(fa, len(E.V))
        far, rel_far = fa.link()
        ctx['far_labels'] = dict(fa.labels); ctx['rel_far'] = rel_far
    print(f'LOD{detail}: {len(E.V)} verts, {len(E.FACES)} faces -> {nf} (splits {B.splits}), {nn} nodes')
    if len(E.V) > E.MAXV: sys.exit('too many vertices')
    a = Asm(base)
    a.emit(struct.pack('<BBHH', 0x82, 0, len(E.V), 0))
    for v in E.V: a.emit(struct.pack('<hhh', *v))
    if not hang:
        E.emit_tree(a, tree)
        if fl is not None:                                       # low / mid LOD: the FLOLS too (seen from 2.5 mi)
            fs = a.new('FS'); a.call(fs); a.ret(); a.label(fs); flols_block(a, fl)
        a.ret()
    else:
        # eye inside the hull below the deck (in the hangar) -> ship first, hangar interior last; else interior first
        LA, LB, LI, LM = 'HG_OUT', 'HG_IN', 'HG_INT', 'HG_MAIN'
        a.emit(b'\xF0\x00')
        x86(a, f"""
            movsx eax, word ptr [{EYE:#x}]
            add eax, 56
            cmp eax, 112
            ja l_outside
            movsx eax, word ptr [{EYE + 2:#x}]
            cmp eax, {ZD}
            jae l_outside
            movsx eax, word ptr [{EYE + 4:#x}]
            sub eax, {int(HF0)}
            cmp eax, {int(HF1 - HF0)}
            ja l_outside
            push {{IN}}
            jmp l_done
        l_outside:
            push {{OUT}}
        l_done:
            push {{THUNK}}
            ret
        """, dict(IN=(LB, 0), OUT=(LA, 0), THUNK=(ctx['thunk'], 0)))
        a.label(LA); a.call(LI); a.call(LM); a.ret()
        a.label(LB); a.call(LM); a.call(LI); a.ret()
        a.label(LI); a.emit(b'\xF0\x00')                        # -> far hangar interior, returns after the call
        x86(a, "push {INT}\npush {THUNK}\nret", dict(INT=(ctx['far_labels']['INTF'], 0), THUNK=(ctx['thunk'], 0)))
        a.label(LM); E.emit_tree(a, tree); a.ret()
    blob, rel = a.link()
    assert hang or fl is not None or not rel
    if hang: rel = rel + ctx['rel_far']; ctx['far'] = far
    return blob, np.array(E.V, float), rel


# ---------------------------------------------------------------- collision / named points
DT = ZD * 4
# NIMZ_34 (Kuoyi's marked deck map): spot 6 (0x1e) from the bow beside cat 2 to the starboard stern, 7/8 inboard of the island, 9 stern
SPOTS = [(80, 150), (80, 120), (78, 12), (-83.25, -164.75), (44.5, -193.5), (66, -318), (29.5, -111.75), (34.75, -164.5), (70, -361), (-84, -200)]  # Kuoyi hand-tuned 2026-12-21 (F2 = x4)
LAUNCH_DEG = -2.4   # Kuoyi 2026-12-21: launch heading (F2 0x17) -2.4 deg (was -1.5); None = along the cat track
CAT = 1                                                          # Phase 1: bow catapult 2 (straight, port of centre)

def f2_table(allv, hangar=True):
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
    Pt(0x17, int(round((LAUNCH_DEG if LAUNCH_DEG is not None else math.degrees(hd)) * 182)), 0, 0, 0, 0, 0)
    Pt(0x18, int(round(-G.LANG * 182)), 0, 0, 0, 0, 0)
    for i, (X, f) in zip(range(0x1e, 0x23), SPOTS[5:]): Pt(i, int(X * 4) - 4, int(X * 4) + 4, DT, DT + 12, int(f * 4) - 4, int(f * 4) + 4)
    fd = 405.0
    xd = x0 + (x1 - x0) * (fd - f0) / (f1 - f0)
    Pt(0x23, int(xd * 4), int(xd * 4), DT, DT, int(fd * 4), int(fd * 4))
    W = lambda x: int(round(x * 4))
    BASE = [(-40, 40, 290, F_FWD), (-45, 45, 231, 290), (-62, 62, 170, 231), (-100, 95, 80, 170), (-91, 96, -396, 80)]
    if not hangar:
        for xl, xr, f0, f1 in BASE: Bx(0x10, W(xl), W(xr), 0, DT, W(f0), W(f1))
    else:
        # thin deck slabs (a hangar under them), cut around the elevator wells; hangar floor; elevator boxes (x86 moves them)
        cuts = sorted({c for e in EL for c in (e['f0'], e['f1'])})
        for xl, xr, f0, f1 in BASE:
            fs = [f0] + [c for c in cuts if f0 < c < f1] + [f1]
            for a_, b_ in zip(fs[:-1], fs[1:]):
                l, r = xl, xr
                for e in EL:
                    if a_ >= e['f0'] - 0.01 and b_ <= e['f1'] + 0.01:
                        if e['s'] > 0: r = min(r, e['xw'])
                        else: l = max(l, -e['xw'])
                Bx(0x10, W(l), W(r), DT - 10, DT, W(a_), W(b_))
        xh = max(e['xw'] for e in EL)
        Bx(0x10, W(-xh), W(xh), ZH * 4 - 10, ZH * 4, W(HF0), W(HF1))
    Bx(0x0F, W(-46), W(72), 60, DT, W(F_AFT), W(-396))
    el_rec = []
    if hangar:
        for e in EL:
            # CVSHOW 2026-12-27: the EXE spawns the island at F2 x 360 (= this box's outer edge): on a rolling deck
            # (rough sea, wind 30) the spawn sweep missed it and the island stayed in the sea -> reach 10 vu past it
            xb = e['xb']
            if e['s'] > 0 and e['f0'] <= G.NIMZT_ORIGIN[1] <= e['f1']: xb = max(xb, G.NIMZT_ORIGIN[0] + 10)
            el_rec.append(16 + 14 * len(R)); Bx(0x10, W(e['xa']), W(xb), DT - 10, DT, W(e['f0']), W(e['f1']))
    hdr = struct.pack('<I6h', rad * 256, -xs, xs, 0, zt, fa, fb)
    return hdr + b''.join(R), el_rec


def main(src, dst):
    d = open(src, 'rb').read()
    pe, opt, secs = E.pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    R0, R1 = E.R0, E.R1
    assert c[R0] == 0x82 and c[R1:R1 + 2] == b'\x00\x00' and c[R1 + 2:R1 + 5] == b'\x01\x02\x03'
    import inv_build as IB
    E.TILES = P.TILES; E.poly = _POLY                       # inv_build swaps these on import
    th_iat = IB.import_va(d, b'do_start_interp')
    th0 = next(i for i in range(len(c) - 5) if c[i:i + 2] == b'\xff\x25' and struct.unpack_from('<I', c, i + 2)[0] == th_iat)
    def layout(th, p_f2_guess):
        _, el_rec = f2_table(np.zeros((1, 3)))
        ctx = dict(thunk=th, p_f2=p_f2_guess[0], p_far=p_f2_guess[1], el_rec=el_rec)
        if WRECK: hi, _, rel_hi = lod_blob(2, R0); ctx['far'] = b''; allv = list(E.V)
        else: hi, _, rel_hi = lod_blob(2, R0, ctx); allv = list(E.V)
        # layout hi | 1e1e | F2 | low | mid: the header's rel16s (C8/A6 -> LOD starts, F2) only need each START within
        # 32 KB, so the big high LOD goes first and the small LODs after the F2 table (wake_curve inserts before F2).
        p_end_hi = R0 + len(hi)
        if WRECK:                       # wreck: one textured LOD for every distance: hi | 1e1e | F2 (ship_sink inserts at F2)
            p_f2 = p_end_hi + 2
            f2, _ = f2_table(allv, hangar=False)
            return hi, f2, b'', b'', allv, list(rel_hi), p_end_hi, p_f2, R0, R0, p_f2 + len(f2)
        p_f2 = p_end_hi + 2
        f2, _ = f2_table(allv)
        # 48-jump stubs right after the F2 table (also end it: 0x48 has no 0x80 bit): the header's rel16s reach them,
        # the LODs themselves may start past 32 KB (the hangar made the high LOD bigger)
        p_sl = p_f2 + len(f2); p_sm = p_sl + 4
        p_low = p_sm + 4
        low, _, rel_low = lod_blob(0, p_low, fl=None if WRECK else ctx)
        p_mid = p_low + len(low) + 2
        mid, _, rel_mid = lod_blob(1, p_mid, fl=None if WRECK else ctx)
        rel_hi = list(rel_hi) + list(rel_low) + list(rel_mid)
        stubs = b'\x48\x00' + struct.pack('<h', p_low - (p_sl + 4)) + b'\x48\x00' + struct.pack('<h', p_mid - (p_sm + 4))
        return hi, f2 + stubs, low, mid + ctx['far'], allv, rel_hi, p_end_hi, p_f2, p_sl, p_sm, p_mid + len(mid)
    hi, f2, low, mid, allv, rel_hi, p_end_hi, p_f2, p_low, p_mid, p_far = layout(th0, (0, 0))   # p_low/p_mid = the stubs
    region_len = len(hi) + 2 + len(f2) + len(low) + 2 + len(mid)
    delta0 = region_len - (R1 - R0)
    region = (hi + b'\x1e\x1e' + f2) if WRECK else (hi + b'\x1e\x1e' + f2 + low + b'\x1e\x1e' + mid)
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
    th_iat = IB.import_va(d, b'do_start_interp')
    th = next(i for i in range(len(c) - 5) if c[i:i + 2] == b'\xff\x25' and struct.unpack_from('<I', c, i + 2)[0] == th_iat)
    th += delta if th >= R1 else 0
    hi2, f2, low, mid, allv, rel_hi, p_end_hi2, p_f2_2, p_low, p_mid, p_far2 = layout(th, (p_f2, p_far))
    assert len(hi2) == len(hi) and p_f2_2 == p_f2 and p_far2 == p_far
    region = (hi2 + b'\x1e\x1e' + f2) if WRECK else (hi2 + b'\x1e\x1e' + f2 + low + b'\x1e\x1e' + mid)
    nc = bytearray(c[:R0] + region + c[R1:])
    def setrel(at, target, end): struct.pack_into('<h', nc, at, target - end)
    setrel(0x10, p_f2, 0x12); setrel(0x39, p_low, 0x3b); setrel(0x41, p_mid, 0x43)
    setrel(0x45, p_end_hi, 0x49 if WRECK else 0x47); setrel(0x61, p_mid, 0x63)   # A6 at 0x43: base 0x49 (ship: lands on F2's 00 = end, harmless)
    nc[0x7e:0x8c] = MAIN_PIC.encode().ljust(14, b'\0')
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
    out = IB.add_relocs(out, rel_hi)
    if len(out) >= 65536: sys.exit('SH over 64 KB')
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B; radius {rad}, centre {cen.astype(int)}, half {hx},{hz},{hf}')


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
