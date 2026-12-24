#!/usr/bin/env python3
"""F-4E (USAF) from the approved F-4J (Kuoyi 2026-12-24): "主要就是拉長機鼻，機鼻下加上獨木舟狀機砲結構物 其他都相同".

Run on f4e_base.cjs output (F4J_4 with the main-LOD radome faces skipped) instead of f4j_stores.py; everything
else (stores, flame, gear, ctl) is the F4J chain unchanged.  This adds two fixed units to the f4j_stores set:

  NOSE  new nose for the main LOD, Gouraud shaded: a grey section from the stock radome ring (fwd 74) to the
        F-4E radome joint (fwd 95), then the black radome to the tip (fwd 109, up -8).  Fit to Kuoyi's 3-view
        line drawing (side 1.43 px/unit, aft fuselage aligned with F4J).
  GUN   M61 gun fairing ("canoe") under the nose: fwd 99 -> 70, 4 wide (front view: half the radome width), bottom at up -14, open top inside the
        nose, dark muzzle cap; it ends just ahead of the nose gear strut (fwd 66).

Draw order: NOSE hangs on the root itself with a plane at fwd 74 (eye ahead: after the whole aircraft, else
first, so the canopy paints over it from behind).  Inside NOSE an up = -10 plane puts the fairing after the nose
when the eye is below it.  The fairing is drawn a second time as unit G on the underside (root A) chain with an
eye up < -10 plane, so it also comes after the stock belly from below.
Usage: python3 f4e_stores.py IN.SH OUT.SH
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import f4j_stores as J
from f18g_growler import orient, FLAT, BASE

S = J.S
GOUR = 0x263                         # stock radome face flags (flat colour + Gouraud from F6)
GREYN, BELLY, BLACK, DARK = 153, 149, 159, 156
O = (0, -4, 92)                      # part origin (x, up, fwd): keeps part coordinates small

# stock F4J radome ring at fwd 74 (world x, up), clockwise from the top seen from the front; the stock ring is
# 1 unit narrower on the left - kept exactly so the new nose meets the fuselage with no gap
R74 = [(2, 2), (4, 1), (6, -1), (6, -9), (3, -11), (-2, -11), (-5, -9), (-5, -1), (-4, 1), (-2, 2)]
SX = [1/3, 2/3, 1, 1, 1/2]           # normalised half-ring (x / half width) and height (0 bottom .. 1 top)
TT = [1, 12/13, 10/13, 2/13, 0]


def ring(w, top, bot):
    half = [(sx * w, bot + t * (top - bot)) for sx, t in zip(SX, TT)]
    full = half + [(-x, u) for x, u in reversed(half)]
    return [(round(x), round(u)) for x, u in full]


# (fwd, ring) from the line drawing: top 1.7 @74, 0.3 @85, -2.4 @95 (radome joint), bottom -10.8; plan half
# width 6 @74, 5.5 @85, 4.3 @95, 2.8 @101; radome top -4.2 @101, tip (109, -8)
RINGS = [(74, R74), (84, ring(5.6, 0.4, -10.8)), (95, ring(4.3, -2.3, -10.8)), (101, ring(2.9, -4.2, -10.7))]
TIP = (0, 109, -8)


def loc(x, f, u):
    return (x - O[0], f - O[2], u - O[1])


class Gouraud(list):
    """faces + .f6 [(vertex index, colour, (nx, nup, nfwd) i8)] written right after the part's 82 table"""
    f6 = ()


def nose():
    V, F, ids = [], [], []
    for k, (f, r) in enumerate(RINGS):
        ids.append([len(V) + i for i in range(len(r))]); V += [loc(x, f, u) for x, u in r]
    # the radome joint ring twice: grey copy (fuselage faces) and black copy (radome faces)
    blk = [len(V) + i for i in range(len(RINGS[2][1]))]; V += [loc(x, RINGS[2][0], u) for x, u in RINGS[2][1]]
    tip = len(V); V.append(loc(*TIP))
    n = len(R74)
    quads = lambda a, b, col: [(GOUR, col, [a[i], a[(i+1) % n], b[(i+1) % n], b[i]]) for i in range(n)]
    faces = quads(ids[0], ids[1], GREYN) + quads(ids[1], ids[2], GREYN) + quads(blk, ids[3], BLACK)
    faces += [(GOUR, BLACK, [ids[3][i], ids[3][(i+1) % n], tip]) for i in range(n)]
    cen = loc(0, 88, -5)
    F = orient(V, faces, cen)
    # vertex normals: average of the outward face normals around each vertex (x, up, fwd); the fwd-74 ring
    # leans back toward the stock fuselage normals (radial)
    acc = [[0.0, 0.0, 0.0] for _ in V]
    for fl, col, idx in F:
        P = [V[i] for i in idx]; m = [0, 0, 0]
        for k in range(len(P)):
            p, q = P[k], P[(k+1) % len(P)]
            m[0] += p[1]*q[2]-p[2]*q[1]; m[1] += p[2]*q[0]-p[0]*q[2]; m[2] += p[0]*q[1]-p[1]*q[0]
        L = sum(c*c for c in m) ** .5 or 1
        nx, nu, nf = -m[0]/L, -m[2]/L, -m[1]/L        # FA winding: sum P x P points inward
        for i in idx: acc[i][0] += nx; acc[i][1] += nu; acc[i][2] += nf
    for i in ids[0]:
        x, f, u = V[i]; r = (x*x + (u - cen[2])**2) ** .5 or 1
        L = sum(c*c for c in acc[i]) ** .5 or 1
        acc[i] = [acc[i][0]/L + x/r, acc[i][1]/L + (u - cen[2])/r, acc[i][2]/L]
    f6 = []
    bottom = {ids[k][j] for k in (0, 1, 2) for j in (4, 5)}
    for i, a in enumerate(acc):
        L = sum(c*c for c in a) ** .5 or 1
        col = BLACK if (i in blk or i in ids[3] or i == tip) else (BELLY if i in bottom else GREYN)
        f6.append((i, col, tuple(round(c / L * 120) for c in a)))
    G = Gouraud(F); G.f6 = f6
    return V, G


def gun():
    """canoe fairing: sections (fwd, half width, bottom); top at up -10 (inside the nose), open"""
    TOP = -10
    secs = [(99, 2, -12), (97, 2, -14), (77, 2, -14), (70, 2, -12)]
    V, R = [], []
    for f, h, b in secs:
        pts = [(h, TOP), (h, b + 1), (h - 1, b), (-(h - 1), b), (-h, b + 1), (-h, TOP)]
        if b + 1 >= TOP: pts = [(h, TOP), (h - 1, b), (-(h - 1), b), (-h, TOP)]
        R.append([len(V) + i for i in range(len(pts))]); V += [loc(round(x), f, round(u)) for x, u in pts]
    faces = []
    for a, b in zip(R, R[1:]):
        if len(a) == len(b):
            faces += [(FLAT, BELLY, [a[i], a[i+1], b[i+1], b[i]]) for i in range(len(a) - 1)]
        else:                                          # 6-point section -> 4-point aft end
            m = [b[0], b[0], b[1], b[2], b[3], b[3]]
            for i in range(len(a) - 1):
                q = [a[i], a[i+1], m[i+1], m[i]]
                q = [v for j, v in enumerate(q) if v not in q[:j]]
                if len(q) >= 3: faces.append((FLAT, BELLY, q))
    faces.append((FLAT, DARK, list(R[0])))           # muzzle cap
    faces.append((FLAT, BELLY, list(R[-1])))
    return V, orient(V, faces, loc(0, 85, -11))


_fb = S.faces_bytes
def faces_bytes(V, F):
    pre = b''.join(struct.pack('<BHB3b', 0xF6, BASE + i, col, *n) for i, col, n in getattr(F, 'f6', ()))
    return pre + _fb(V, F)
S.faces_bytes = faces_bytes

S.PYLONS['nose'] = nose()
S.PYLONS['gunf'] = gun()
_pu = S.PYLON_UNITS
def pylon_units():
    return _pu() + [('NOSE', 'nose', O, 99), ('GUN1', 'gunf', O, -10), ('GUN2', 'gunf', O, -10)]
S.PYLON_UNITS = pylon_units

_groups = S.GROUPS
def groups(leaves, ubox):
    _groups(leaves, ubox)
    nose_, g1 = leaves.pop('NOSE'), leaves.pop('GUN1')
    leaves['N'] = [J.usplit(-10, nose_, g1)]          # eye below up -10: nose, then the fairing
    leaves['G'] = leaves.pop('GUN2')
S.GROUPS = groups

_placer = S.PLACER
def placer(c, ROOT, ugeo, ubox):
    plan, refs = _placer(c, ROOT, ugeo, ubox)
    (TA,) = list(refs)
    plan[TA].append(('G', (0, -16384, 0), (0, 10, 0)))         # eye up < -10: fairing after the underside
    plan['ROOT'] = [('N', (0, 0, 16384), (0, 0, -74))]         # eye fwd > 74: nose after everything
    print('  NOSE on the root (eye fwd 74), fairing G on root A (eye up -10)')
    return plan, refs
S.PLACER = placer

if __name__ == '__main__':
    print('nose verts', len(S.PYLONS['nose'][0]), 'faces', len(S.PYLONS['nose'][1]),
          '| gun verts', len(S.PYLONS['gunf'][0]), 'faces', len(S.PYLONS['gunf'][1]))
    S.main()
    # the longer nose + fairing take ~2.2 KB: leave 8 KB of CODE room for f4j_flame (2.2 KB) + f4j_gear (5.3 KB),
    # which only grow the image when they have < 4000 / 4096 B (f4j_ctl grows by itself)
    from sh_subdivide import pe_sections
    from f18g_growler import grow_vas
    dst = sys.argv[2]; d = open(dst, 'rb').read(); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    free = nxt - code['va'] - code['vs']
    if free < 0x2000:
        g = (0x2000 - free + 0xFFF) & ~0xFFF
        open(dst, 'wb').write(grow_vas(d, g)); print(f'grew CODE room by {g:#x} for the F4J chain')
