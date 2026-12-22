#!/usr/bin/env python3
"""TCS Tiger's Claw CV-07 SH builder (Kuoyi 2026-12-22): flying carrier PT shape, all-new geometry.
WASP.SH container (vu 0.4 m, 3 LODs + F2 carrier table) with essex_build's face/BSP/relocation tools.
usage: python3 tc_build.py WASP.SH OUT.SH"""
import sys, os, struct, math
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, '..', '..', '..'))
sys.path[:0] = [_HERE, _REPO + '/tools/shgen/invincible', _REPO + '/tools/shgen']
import numpy as np
import essex_build as E
import tc_geom as G
import tc_pic

poly, box, frustum, rect_xy = E.poly, E.box, E.frustum, E.rect_xy
E.TILES = tc_pic.TILES


def tq(P, out, tile, ax, a0, a1, bx, b0, b1, tcol=0x93):
    return E.tquad(P, out, tile, ax, a0, a1, bx, b0, b1, tcol=tcol)


def mirror(pts): return [(-x, f, z) for x, f, z in pts]


# ---------------------------------------------------------------- loft helper
def loft(stations, sect, ramp, tex=None, skip_edges=(), seg=None, detail=2, cols=None):
    """stations: list of f; sect(f) -> list of (x, z) closed polygon (same count, CCW seen from +f).
    each edge k between consecutive stations becomes a quad with outward normal; tex(k) -> tile name or None."""
    cols = cols or {}
    for i in range(len(stations) - 1):
        fa, fb = stations[i], stations[i + 1]
        A, B = sect(fa), sect(fb)
        n = len(A)
        ca = np.mean(np.array(A, float), 0)
        for k in range(n):
            if k in skip_edges: continue
            a0, a1 = A[k], A[(k + 1) % n]
            b0, b1 = B[k], B[(k + 1) % n]
            q = [(a0[0], fa, a0[1]), (a1[0], fa, a1[1]), (b1[0], fb, b1[1]), (b0[0], fb, b0[1])]
            m = (np.array(a0) + np.array(a1)) / 2 - ca
            out = (m[0], 0, m[1])
            t = tex(k) if (tex and detail >= 2) else None
            if t:
                # u along f, v along the section edge (whichever axis varies more)
                ax2 = 0 if abs(a1[0] - a0[0]) > abs(a1[1] - a0[1]) else 2
                lo, hi = (a0[0], a1[0]) if ax2 == 0 else (a0[1], a1[1])
                if abs(hi - lo) < 0.5: hi = lo + 1
                tq(q, out, t, 1, fa, fb, ax2, lo, hi, tcol=ramp[1])
            else:
                poly(q, out, ramp, cols.get(k))


def split_f(f0, f1, step):
    n = max(1, int(math.ceil((f1 - f0) / step)))
    return list(np.linspace(f0, f1, n + 1))


# ---------------------------------------------------------------- stern block
def stern_sect(f):
    w, w2, zt, zb = G.SB_HW, G.SB_HW2, G.SB_ZT, G.SB_ZB
    # taper toward the aft face a little
    k = 1.0 if f > -400 else 0.94
    w, w2 = w * k, w2 * k
    return [(-w2, zb), (w2, zb), (w, -18), (w, 22), (w2, zt), (-w2, zt), (-w, 22), (-w, -18)]


def stern_block(detail):
    """v2 (Kuoyi 2026-12-22): the flight deck runs through the stern block to the stern -> the block is a U: two
    green side blocks (x DECK_HW..SB_HW) above the deck, the full-width hull below it."""
    st = [G.SB_F0, -400.0, G.SB_F1] if detail >= 1 else [G.SB_F0, G.SB_F1]
    if detail >= 2: st = sorted(set(st + [-310.0]))
    w = G.DECK_HW
    def tex(k):
        return {4: 'ARMOR', 2: 'HULL', 6: 'HULL', 3: 'ARMOR', 5: 'ARMOR'}.get(k)
    # stern_sect edges: 0 bottom, 1 lower chamfer R, 2 side R, 3 upper chamfer R, 4 top, 5 upper chamfer L,
    # 6 side L, 7 lower chamfer L -> top edge 4 is replaced by the two side-block tops + channel walls
    loft(st, stern_sect, G.GREYR, tex, skip_edges=(4,), detail=detail)
    for i in range(len(st) - 1):
        fa, fb = st[i], st[i + 1]
        for sg in (1, -1):
            w2 = stern_sect(fa)[4][0]                      # x of the top corner (taper)
            w2b = stern_sect(fb)[4][0]
            q = [(sg * w, fa, G.SB_ZT), (sg * w2, fa, G.SB_ZT), (sg * w2b, fb, G.SB_ZT), (sg * w, fb, G.SB_ZT)]
            if detail >= 2: tq(q, (0, 0, 1), 'ARMOR', 1, fa, fb, 0, sg * w, sg * w2, tcol=G.GREYR[1])
            else: poly(q, (0, 0, 1), col=G.GREEN[1])
            # channel wall facing the deck
            poly([(sg * w, fa, G.ZD), (sg * w, fb, G.ZD), (sg * w, fb, G.SB_ZT), (sg * w, fa, G.SB_ZT)], (-sg, 0, 0), G.GREYD)
    # aft face (engines) and front face: lower full-width part + two side-block parts
    for f, o, ramp in ((G.SB_F0, -1, G.GREYD), (G.SB_F1, 1, G.GREYR)):
        A = stern_sect(f)
        sw = A[2][0]
        poly([(A[0][0], f, A[0][1]), (A[1][0], f, A[1][1]), (sw, f, -18), (sw, f, G.ZD), (-sw, f, G.ZD), (-sw, f, -18)], (0, o, 0), ramp)
        for sg in (1, -1):
            poly([(sg * w, f, G.ZD), (sg * sw, f, G.ZD), (sg * sw, f, 22), (sg * A[4][0], f, G.SB_ZT), (sg * w, f, G.SB_ZT)], (0, o, 0), ramp)
    # engines: octagonal nozzles on the aft face (inner pair lowered below the deck edge)
    for x, z, r in ((32, -12, 18), (-32, -12, 18), (86, 6, 17), (-86, 6, 17)):
        nozzle(x, z, r, detail)


def octo(x, z, r, n=8):
    return [(x + r * math.cos(a + math.pi / n), z + r * math.sin(a + math.pi / n)) for a in np.arange(n) * 2 * math.pi / n]


def nozzle(x, z, r, detail):
    f0, f1 = G.SB_F0, G.SB_F0 - (14 if detail >= 1 else 6)
    n = 8 if detail >= 2 else 6
    O = octo(x, z, r, n)
    for k in range(n):
        a, b = O[k], O[(k + 1) % n]
        m = ((a[0] + b[0]) / 2 - x, (a[1] + b[1]) / 2 - z)
        poly([(a[0], f0, a[1]), (b[0], f0, b[1]), (b[0], f1, b[1]), (a[0], f1, a[1])], (m[0], 0, m[1]), G.DARK)
    I = octo(x, z, r * 0.86, n)
    if detail >= 2:
        poly([(px, f1, pz) for px, pz in I], (0, -1, 0), uv=E.tuv('NOZ', 0, x + r, x - r, 2, z + r, z - r), tcol=G.C_GLOW)
    else:
        poly([(px, f1, pz) for px, pz in I], (0, -1, 0), col=G.C_GLOW)


# ---------------------------------------------------------------- deck hull + prongs
def rail_z(f):
    """v7: prong top height along the deck hull: deck level in the middle third (parking aprons), ramps at its ends"""
    a, b, r = G.MID_F[0], G.MID_F[1], G.MID_RAMP
    if a <= f <= b: return G.ZD
    d = (a - f) if f < a else (f - b)
    return G.ZD + (G.RAIL_Z - G.ZD) * min(1.0, d / r)


def deck_sect(f):
    """closed section, CCW seen from +f; edge 11 (last -> first) = flight deck top (drawn separately)"""
    w, po, pm, pb, zr, zb, kh = G.DECK_HW, G.PR_OUT, G.PR_MID, G.PR_BOT, rail_z(f), G.HULL_ZB, G.KEEL_HW
    return [(w, G.ZD), (w, zr), (-w, zr)][:0] + \
        [(-w, G.ZD), (-w, zr), (-po, zr), (-pm, 4), (-pb, -24), (-kh, zb), (kh, zb), (pb, -24), (pm, 4), (po, zr), (w, zr), (w, G.ZD)]


# edges of deck_sect: 0 inner wall L, 1 rail top L, 2 upper outer L, 3 lower outer L, 4 bottom chamfer L, 5 keel,
# 6 bottom chamfer R, 7 lower outer R, 8 upper outer R, 9 rail top R, 10 inner wall R, 11 deck (skipped)
def deck_tex(k):
    return {1: 'ARMOR', 9: 'ARMOR', 2: 'HULL', 8: 'HULL', 3: 'HULL', 7: 'HULL'}.get(k)


def prong_sect(s, f):
    """right prong (s=1) / left (s=-1) forward of the deck end, tapering to the tip"""
    t = (f - G.D_F1) / (G.L_FWD - G.D_F1)          # 0 at deck end .. 1 at tip
    t = max(0.0, min(1.0, t))
    w = G.DECK_HW
    po = G.PR_OUT + (w + 6 - G.PR_OUT) * t
    pm = G.PR_MID + (w + 8 - G.PR_MID) * t
    pb = G.PR_BOT + (w + 5 - G.PR_BOT) * t
    zr = G.RAIL_Z - 10 * t
    zb = -24 + 22 * t
    zl = -12 + 10 * t
    P = [(w, zl), (w, zr), (po, zr), (pm, 4 * (1 - t) + 4 * t), (pb, zb), (w + 2, zb - 2)]
    if s < 0: P = [(-x, z) for x, z in reversed(P)]
    return P


def deck_hull(detail):
    a, b, r = G.MID_F[0], G.MID_F[1], G.MID_RAMP
    st = [G.H_F0, a - r, a, b, b + r, G.D_F1]
    if detail >= 2: st = sorted(set(st + [300.0]))
    flat = lambda fa, fb: a <= fa and fb <= b
    for fa, fb in zip(st[:-1], st[1:]):
        loft([fa, fb], deck_sect, G.GREYR, deck_tex, skip_edges=(0, 10, 11) + ((1, 9) if flat(fa, fb) else ()),
             detail=detail, cols={1: G.GREEN[0], 9: G.GREEN[0]} if detail < 2 else None)
    # inner walls between deck and rail top, facing the deck (v1: loft gave them outward normals -> culled = gaps);
    # none on the flat aprons, triangles on the ramps
    for sg in (1, -1):
        x = sg * G.DECK_HW
        for fa, fb in zip(st[:-1], st[1:]):
            za, zb = rail_z(fa), rail_z(fb)
            if za <= G.ZD + 0.01 and zb <= G.ZD + 0.01: continue
            P = [(x, fa, G.ZD), (x, fb, G.ZD), (x, fb, zb), (x, fa, za)]
            P = [p for k, p in enumerate(P) if not (k == 2 and zb <= G.ZD + 0.01) and not (k == 3 and za <= G.ZD + 0.01)]
            poly(P, (-sg, 0, 0), G.GREYD)
        # v7 parking aprons: deck-level cells on the flattened prong tops, one PARK cell per spot
        w, po = G.DECK_HW, G.PR_OUT
        cuts = apron_cuts()
        for fa, fb in zip(cuts[:-1], cuts[1:]):
            inner = [f for f in deck_splits(detail) if fa + 0.5 < f < fb - 0.5]     # no T-junction cracks
            q = [(sg * w, fa, G.ZD), (sg * po, fa, G.ZD), (sg * po, fb, G.ZD), (sg * w, fb, G.ZD)] + \
                [(sg * w, f, G.ZD) for f in reversed(inner)]
            if sg < 0: q = q[::-1]
            if detail >= 2:
                u0, u1, v0, v1 = tc_pic.TILES['PARK']
                fu = lambda p, fa=fa, fb=fb, u0=u0, u1=u1: u0 + (p[1] - fa) / (fb - fa) * (u1 - u0)
                fv = lambda p, v0=v0, v1=v1: v0 + (abs(p[0]) - w) / (po - w) * (v1 - v0)
                poly(q, (0, 0, 1), uv=lambda p, fu=fu, fv=fv: (fu(p), fv(p)), tcol=G.C_DECK)
            else:
                poly(q, (0, 0, 1), col=G.C_DECK)
    # deck end wall (between prongs, below deck) at D_F1
    w = G.DECK_HW
    poly([(-w, G.D_F1, G.ZD), (w, G.D_F1, G.ZD), (w, G.D_F1, -12), (-w, G.D_F1, -12)], (0, 1, 0), G.GREYD)
    poly([(-w, G.D_F1, -12), (w, G.D_F1, -12), (G.KEEL_HW, G.D_F1, G.HULL_ZB), (-G.KEEL_HW, G.D_F1, G.HULL_ZB)], (0, 1, -0.3), G.GREYD)
    # v8 (Kuoyi 2026-12-23: two gaps seen from dead ahead): the front of the deck hull at D_F1 below the prong roots,
    # between the end wall's lower edge (w,-12)->(keel,-30) and the prong bottom (w+2,-26)/(PR_BOT,-24), was open
    pr0 = prong_sect(1, G.D_F1)
    kh, pb = G.KEEL_HW, G.PR_BOT
    for sg in (1, -1):
        a, b, c, e = (sg * kh, G.HULL_ZB), (sg * pb, -24.0), (sg * pr0[5][0], pr0[5][1]), (sg * w, pr0[0][1])
        for tri in ((a, b, c), (a, c, e)):
            poly([(x, G.D_F1, z) for x, z in tri], (0, 1, 0), G.GREYD)
    # prongs
    pst = [G.D_F1, 385.0, G.L_FWD - 4] if detail >= 1 else [G.D_F1, G.L_FWD - 4]
    for s in (1, -1):
        loft(pst, lambda f, s=s: prong_sect(s, f), G.GREYR, None, detail=detail, cols={1 if s > 0 else 3: G.GREEN[0]})
        tip = prong_sect(s, G.L_FWD - 4)
        poly([(x, G.L_FWD - 4, z) for x, z in tip], (0, 1, 0), G.GREYD)
    flight_deck(detail)


def deck_splits(detail):
    return [G.D_F0, G.H_F0, 0, 200, G.D_F1] if detail < 2 else split_f(G.D_F0, G.D_F1, 48)


def apron_cuts():
    a, b = G.MID_F
    return [a] + [(G.PARK_F[k] + G.PARK_F[k + 1]) / 2 for k in range(len(G.PARK_F) - 1)] + [b]


def edge_quad(xa, xb, a, b, w):
    """deck cell; its edges on the apron side (|x| = w) also carry the apron cut points (no T-junction cracks)"""
    ex = lambda: [f for f in apron_cuts() if a + 0.5 < f < b - 0.5]
    q = [(xa, a, G.ZD), (xb, a, G.ZD)]
    if abs(xb - w) < 0.01: q += [(xb, f, G.ZD) for f in ex()]
    q += [(xb, b, G.ZD), (xa, b, G.ZD)]
    if abs(xa + w) < 0.01: q += [(xa, f, G.ZD) for f in reversed(ex())]
    return q


def flight_deck(detail):
    w = G.DECK_HW
    if detail < 2:
        fs = deck_splits(detail)
        for a, b in zip(fs[:-1], fs[1:]):
            poly(edge_quad(-w, w, a, b, w), (0, 0, 1), col=G.C_DECK)
        return
    # textured cells <= 50 vu (FA maps affinely per face; 0x854 = perspective flag)
    def tile_at(fc):
        if G.WIRES_F[0] - 30 <= fc <= G.WIRES_F[-1] + 30: return 'LAND'
        if G.CAT[1] - 10 <= fc <= G.D_F1 - 50: return 'CAT'
        if fc > G.D_F1 - 50: return 'BOW'
        return 'DECK'
    fs = split_f(G.D_F0, G.D_F1, 48)
    xs = [-w, -w / 3, w / 3, w]
    for a, b in zip(fs[:-1], fs[1:]):
        t = tile_at((a + b) / 2)
        u0, u1, v0, v1 = tc_pic.TILES[t]
        for xa, xb in zip(xs[:-1], xs[1:]):
            fu = lambda x, u0=u0, u1=u1: u0 + (x + w) / (2 * w) * (u1 - u0)
            fv = lambda f, a=a, b=b, v0=v0, v1=v1: v0 + (f - a) / (b - a) * (v1 - v0)
            poly(edge_quad(xa, xb, a, b, w), (0, 0, 1),
                 uv=lambda p, fu=fu, fv=fv: (fu(p[0]), fv(p[1])), tcol=G.C_DECK)


# ---------------------------------------------------------------- arms, pods, keel
def arms(detail):
    for s in (1, -1):
        A = [(s * x, f) for x, f in G.ARM]
        if s < 0: A = A[::-1]
        frustum(A, A, G.ARM_Z0, G.ARM_Z1, G.GREYR, skip_bot=False, cols={'t': G.GREEN[1], 'b': G.C_UNDER})
        x0, x1, f0, f1, z0, z1 = G.POD
        if s < 0: x0, x1 = -x1, -x0
        c = 8 if detail >= 1 else 0
        B = rect_xy(x0, x1, f0, f1, c)
        T = rect_xy(x0 + 3, x1 - 3, f0 + 6, f1 - 4, c)
        if detail >= 2:
            uv = {k: ('HULL', 1, B[k][1], B[(k + 1) % len(B)][1], 2, z1, z0, 0x93) for k in range(len(B))
                  if abs(B[(k + 1) % len(B)][1] - B[k][1]) > 20}
        else: uv = None
        frustum(B, T, z0, z1, G.GREYR, skip_bot=False, cols={'t': G.GREEN[1], 'b': G.C_UNDER}, uvs=uv)
        if detail >= 2:
            turret(s * 184, -300, z0, -1, s, detail)
            turret(s * 184, -340, z0, -1, s, detail)
    # keel pod under the stern / mid
    kb = rect_xy(-48, 48, -390, -90, 14 if detail >= 1 else 0)
    kt = rect_xy(-40, 40, -380, -100, 10 if detail >= 1 else 0)
    frustum(kt, kb, -52, G.SB_ZB + 0.5, G.GREYD, skip_top=True, skip_bot=True)
    poly([(x, f, -52) for x, f in kt], (0, 0, -1), col=G.C_UNDER)


def turret(x, f, z, up, s, detail):
    """box base + twin barrels pointing forward; up = +1 on top, -1 hanging below"""
    h = 7 * up
    box(x - 6, x + 6, f - 7, f + 7, min(z, z + h), max(z, z + h), G.GREYD, skip=('t',) if up < 0 else ('b',))
    zc = z + h * 0.6
    barrel((x, f + 7, zc), (0, 1, 0), 17, 2.6)


def barrel(S0, a, L, w):
    """twin barrels as one flat triangular prism (cheap)"""
    S0 = np.array(S0, float); a = np.array(a, float)
    up = np.array([0, 0, 1.0]); side = np.cross(a, up)
    cs = [-side * w - up * 0.6, side * w - up * 0.6, up * 0.9]
    P0 = [S0 + c for c in cs]; P1 = [S0 + a * L + c for c in cs]
    for k in range(3):
        q = [P0[k], P0[(k + 1) % 3], P1[(k + 1) % 3], P1[k]]
        m = (P0[k] + P0[(k + 1) % 3]) / 2 - S0
        poly([tuple(p) for p in q], tuple(m), G.DARK)
    poly([tuple(p) for p in P1], tuple(a), col=0x9e)


# ---------------------------------------------------------------- bridge
def bridge(detail):
    x0, x1, f0, f1, z0, z1 = G.BR1
    c = 8 if detail >= 1 else 0
    B = rect_xy(x0, x1, f0, f1, c); T = rect_xy(x0 + 4, x1 - 4, f0 + 4, f1 - 2, c)
    frustum(B, T, z0, z1, G.GREYR, cols={'t': G.GREEN[1]})
    x0, x1, f0, f1, z0, z1 = G.BR2
    B = rect_xy(x0, x1, f0, f1, 5 if detail >= 1 else 0); T = rect_xy(x0 + 2, x1 - 2, f0 + 2, f1 - 1, 5 if detail >= 1 else 0)
    uv = None
    if detail >= 2:
        k = max(range(len(B)), key=lambda k: (B[k][1] + B[(k + 1) % len(B)][1]) - 0.01 * abs(B[k][0] - B[(k + 1) % len(B)][0]))
        # front face (largest f): windows
        for kk in range(len(B)):
            a, b = B[kk], B[(kk + 1) % len(B)]
            if abs(a[1] - f1) < 0.1 and abs(b[1] - f1) < 0.1: k = kk
        uv = {k: ('WIN', 0, B[k][0], B[(k + 1) % len(B)][0], 2, z1, z0, 0x9c)}
    frustum(B, T, z0, z1, G.GREYR, cols={'t': G.GREYR[0]}, uvs=uv)
    bx = G.BR_X
    if detail >= 1:
        O = octo(bx, -280, 6, 8 if detail >= 2 else 6)
        O2 = octo(bx, -280, 4.5, 8 if detail >= 2 else 6)
        frustum([(p[0], p[1]) for p in O], [(p[0], p[1]) for p in O2], z1, z1 + 7, G.GREYD)
    if detail >= 2:
        box(bx - 1, bx + 1, -287, -285, z1, z1 + 20, G.DARK, skip=('b',))     # mast
        box(bx - 8, bx + 8, -287, -285, z1 + 14, z1 + 15.5, G.DARK)          # yard
        turret(95, -390, G.SB_ZT, 1, 1, detail); turret(-88, -330, G.SB_ZT, 1, -1, detail)
        turret(-88, -390, G.SB_ZT, 1, -1, detail)


# ---------------------------------------------------------------- gear (fixed, sci-fi landing struts)
def gear(detail):
    if detail < 1: return
    for x, f, ztop in G.GEAR:
        box(x - 3, x + 3, f - 3, f + 3, G.ZG + 3, ztop, G.DARK, skip=('t',))
        box(x - 9, x + 9, f - 11, f + 11, G.ZG, G.ZG + 3, G.DARK, skip=())


# ---------------------------------------------------------------- side detail: turrets on the prong flanks
def flank(detail):
    if detail < 2: return
    for s in (1, -1):
        for f in (40, 230):
            x = s * (G.PR_MID - 1)
            box(min(x, x + s * 8), max(x, x + s * 8), f - 8, f + 8, -6, 10, G.GREYD, skip=('l',) if s > 0 else ('r',))
            barrel((x + s * 4, f + 8, 2), (0, 1, 0), 16, 2.6)


WRECK = os.environ.get('TC_WRECK', '')      # A..D: wreck pieces (rule: every new ship gets its own NAME_A.SH;
                                            # as a PT, FA loads NAME_A..D from the shadow name like any plane)
def piece(c):
    """A = hull without the starboard arm; B = the starboard arm + pod (flies off); C = deck/prongs (front);
    D = stern block + bridge (FA spawns A+B or C+D together)"""
    x, f, z = c
    if x > 108 and f < -200: return 'B'
    return 'D' if f < -215 else 'C'

def darker(col):
    if 0x90 <= col <= 0x9f: return min(max(col + 6, 0x9b), 0x9e)
    if 0x60 <= col <= 0x6f: return 0x9c
    if 0xa0 <= col <= 0xaf: return 0x9d
    return 0x9c

def build(detail):
    E.reset()
    stern_block(detail); deck_hull(detail); arms(detail); bridge(detail); gear(detail); flank(detail)
    if WRECK:
        keep = []
        for fc in E.FACES:
            p = piece(np.array([E.V[i] for i in fc.ids], float).mean(0))
            if (WRECK == 'A' and p != 'B') or p == WRECK:
                if fc.uvfn is None: fc.col = darker(fc.col)
                keep.append(fc)
        used = sorted({i for fc in keep for i in fc.ids})
        P = np.array([E.V[i] for i in used], float)
        sh = np.round((P.min(0) + P.max(0)) / 2) if WRECK in 'BD' else np.zeros(3)
        if WRECK in 'BD': sh[2] = 0
        old = list(E.V); E.reset()
        for fc in keep:
            ids = [E.vid(tuple(np.array(old[i]) - sh)) for i in fc.ids]
            g = E.Face(ids, [E.V[i] for i in ids], 0); g.smooth = False; g.col = fc.col
            g.uvfn = None if fc.uvfn is None else (lambda fn, sh: lambda q: fn(tuple(np.array(q) + sh)))(fc.uvfn, sh)
            E.FACES.append(g)
    return list(E.V), list(E.FACES)
E.build = build


# ---------------------------------------------------------------- F2 carrier table (units = vu * 4)
def f2_table(allv):
    A = np.array(allv, float)
    DT = int(round(G.ZD * 4))
    rad = int(np.sqrt((A ** 2).sum(1)).max() * 4) + 8
    xs = int(np.abs(A[:, 0]).max() * 4) + 1
    zt = int(A[:, 2].max() * 4) + 8
    zb = int(G.ZG * 4)
    fa, fb = int(A[:, 1].min() * 4), int(A[:, 1].max() * 4)
    R = []
    Pt = lambda i, *b: R.append(struct.pack('<BB6h', 0xC0, i, *b))
    Bx = lambda i, *b: R.append(struct.pack('<BB6h', 0x80, i, *b))
    q = lambda v: int(round(v * 4))
    wx0, wx1 = q(G.WIRE_X[0]), q(G.WIRE_X[1])
    for i, fc in zip((0x12, 0x13, 0x14, 0x15), G.WIRES_F):   # arresting wires (0x12 aft .. 0x15 fwd)
        Pt(i, wx0, wx1, DT + 4, DT + 48, q(fc) - 34, q(fc) + 34)
    tx, tf = q(G.CAT[0]), q(G.CAT[1])
    Pt(0x11, tx - 2, tx + 2, DT, DT, tf - 4, tf + 4)                  # catapult start
    Pt(0x23, tx, tx, DT, DT, tf + 1750, tf + 1750)                    # launch direction point
    Pt(0x17, 0, 0, 0, 0, 0, 0); Pt(0x18, 0, 0, 0, 0, 0, 0)            # launch / landing heading 0
    for i, (x, f) in zip(range(0x19, 0x23), G.SPOTS): Pt(i, q(x) - 4, q(x) + 4, DT, DT + 12, q(f), q(f) + 8)
    W = q(G.DECK_HW)
    # landing area first (nearest box wins only by height; deck is the top surface between the prongs)
    Bx(0x10, -W, W, DT - 60, DT, q(G.D_F0), q(G.D_F1))
    ma, mb = q(G.MID_F[0]), q(G.MID_F[1])
    Bx(0x10, W, q(G.PR_OUT), DT - 60, DT, ma, mb)                                         # v7 parking aprons
    Bx(0x10, -q(G.PR_OUT), -W, DT - 60, DT, ma, mb)
    Bx(0x24, W, q(G.SB_HW), DT, q(G.SB_ZT), q(G.SB_F0), q(G.SB_F1))                      # stern side blocks
    Bx(0x24, -q(G.SB_HW), -W, DT, q(G.SB_ZT), q(G.SB_F0), q(G.SB_F1))
    Bx(0x24, -q(G.SB_HW), q(G.SB_HW), q(G.SB_ZB), DT - 60, q(G.SB_F0), q(G.SB_F1))        # stern hull under the deck
    Bx(0x24, q(G.BR1[0]), q(G.BR1[1]), q(G.SB_ZT), q(G.BR2[5]) + 40, q(G.BR1[2]), q(G.BR1[3]))       # bridge
    for s in (1, -1):
        x0, x1 = (W, q(G.PR_MID)) if s > 0 else (-q(G.PR_MID), -W)
        Bx(0x24, x0, x1, q(G.HULL_ZB), q(G.RAIL_Z), q(G.H_F0), ma)                         # prongs (aft of the aprons)
        Bx(0x24, x0, x1, q(G.HULL_ZB), q(G.RAIL_Z), mb, q(G.L_FWD))                        # prongs (fwd)
        Bx(0x24, x0, x1, q(G.HULL_ZB), DT - 60, ma, mb)                                    # under the apron
        px0, px1 = (q(G.POD[0]), q(G.POD[1])) if s > 0 else (-q(G.POD[1]), -q(G.POD[0]))
        Bx(0x24, px0, px1, q(G.POD[4]), q(G.POD[5]), q(G.POD[2]), q(G.POD[3]))            # leg pods
    Bx(0x24, -W, W, q(G.HULL_ZB), DT - 60, q(G.H_F0), q(G.D_F1))                          # under-deck hull
    hdr = struct.pack('<I6h', rad * 256, -xs, xs, zb, zt, fa, fb)
    return hdr + b''.join(R)


def main(src, dst):
    E.TEXFL = 0x854
    E.VMAX = 255
    d = open(src, 'rb').read()
    pe, opt, secs = E.pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    R0, R1 = E.R0, E.R1
    assert c[R0] == 0x82 and c[R1:R1 + 2] == b'\x00\x00' and c[R1 + 2:R1 + 5] == b'\x01\x02\x03'
    hi, _ = E.lod_blob(2, R0); allv = list(E.V)
    p_end_hi = R0 + len(hi)
    f2 = f2_table(allv)
    # high-LOD wrapper like wake_curve's (12 call | E2 tex | 48 -> high LOD) so ship_wires.py can hook the wires
    p_wr = p_end_hi + 2
    TEXN = (b'_TCLAW_A.PIC' if WRECK else b'_TCLAW.PIC').ljust(14, b'\0')
    wrap = b'\x12\x00' + struct.pack('<h', (p_wr + 24) - (p_wr + 4)) + b'\xE2\x00' + TEXN + \
        b'\x48\x00' + struct.pack('<h', R0 - (p_wr + 24)) + b'\x00\x00'
    p_f2 = p_wr + len(wrap)
    p_sl = p_f2 + len(f2); p_sm = p_sl + 4                      # jump stubs (op 48) end the F2 table
    p_low = p_sm + 4
    low, _ = E.lod_blob(0, p_low)
    p_mid0 = p_low + len(low) + 2
    mid, _ = E.lod_blob(1, p_mid0)
    stubs = b'\x48\x00' + struct.pack('<h', p_low - (p_sl + 4)) + b'\x48\x00' + struct.pack('<h', p_mid0 - (p_sm + 4))
    region = hi + b'\x1e\x1e' + wrap + f2 + stubs + low + b'\x1e\x1e' + mid
    print('sizes hi/mid/low/f2', len(hi), len(mid), len(low), len(f2), 'F2 at', p_f2, 'region end', R0 + len(region))
    if p_f2 > 32600 or p_mid0 - p_sm > 32000: sys.exit('rel16 range exceeded')
    p_low, p_mid = p_sl, p_sm
    delta = len(region) - (R1 - R0)
    room = min(s['va'] for s in secs if s['va'] > code['va']) - code['va']
    need = len(c) + delta
    if need > room:
        grow = (need - room + 0xFFF) // 0x1000 * 0x1000
        d = E.grow_vas(d, grow); print(f'VA +{grow:#x}')
        pe, opt, secs = E.pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE')
        c = bytes(d[code['ro']:code['ro'] + code['vs']])
    nc = bytearray(c[:R0] + region + c[R1:])
    def setrel(at, target, end): struct.pack_into('<h', nc, at, target - end)
    setrel(0x10, p_f2, 0x12); setrel(0x39, p_low, 0x3b); setrel(0x41, p_mid, 0x43)
    setrel(0x45, p_end_hi, 0x47); setrel(0x61, p_mid, 0x63)   # low/mid via the stubs
    nc[0x7c:0x8c] = b'\x48\x00' + struct.pack('<h', p_wr - 0x80) + TEXN[:12]      # -> wrapper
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
    if len(out) >= 65536: sys.exit('SH > 64KB')
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B; radius {rad}, centre {cen.astype(int)}, half {hx},{hz},{hf}')


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
