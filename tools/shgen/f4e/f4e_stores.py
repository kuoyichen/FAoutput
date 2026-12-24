#!/usr/bin/env python3
"""F-4E (USAF) from the approved F-4J (Kuoyi 2026-12-24): "主要就是拉長機鼻，機鼻下加上獨木舟狀機砲結構物 其他都相同".

Run on f4e_base.cjs output (F4J_4 with the main-LOD radome faces skipped) instead of f4j_stores.py; everything
else (stores, flame, gear, ctl) is the F4J chain unchanged.  This adds two fixed units to the f4j_stores set:

  NOSE  new nose for the main LOD, Gouraud shaded: a textured grey section (skin seams, f4e_pic.py) from the stock
        radome ring (fwd 74) to the F-4E radome joint (fwd 92), the anti-glare strip continued, then the black radome
        to the tip (fwd 106, up -8).  First fit to the 3-view line drawing, then hand-tuned by Kuoyi in SH Editor.
  GUN   M61 gun fairing ("canoe") under the nose: fwd 89 -> 70, 4 wide, bottom at up -13, open top inside the
        nose, dark muzzle cap; it ends ahead of the nose gear strut (fwd 66).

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
# Kuoyi 22:14 (F4E_5 in game) "機頭在飛行時會震動，然後出現跟機身的偏差": a C4 part is placed through its own eye transform
# (rounded), so the nose shook and stood off the body.  NOSE and the fairing are now drawn WITHOUT C4 (S.STATIC_UNITS:
# a plain 12 call to the part, its 82 in model coordinates, like stable_part's static path), so the part origin is 0.
O = (0, 0, 0)

# Kuoyi's hand-tuned nose (SH Editor, 2026-12-24 18:42, C:\\Temp\\FAoutput\\F4\\F4E.SH): world (x, fwd, up) rings, clockwise
# from the top seen from the front.  Ring 74 = the stock radome ring, left side widened by him to x -6 (the stock F4J
# fuselage was 1 unit narrower on the left; f4e_base.cjs moves those body vertices too).
# Kuoyi 21:47 "有些角度 機頭與機身會有明顯的裂縫": the part is projected through its own C4 transform, so its fwd-74 edge and the
# body's do not land on the same pixels.  A sleeve ring with the stock ring-74 shape is added 2 units back inside the body (SLEEVE): eye
# behind -> the body paints over the overlap, eye ahead -> the nose paints over the seam; the sleeve samples the stock nose skin
# there (u 118 at fwd 72), so it looks like the body underneath.
SLEEVE = 72
RINGS = [
    (SLEEVE, [(2, 2), (4, 1), (6, -1), (6, -9), (3, -11), (-2, -11), (-6, -9), (-6, -1), (-4, 1), (-2, 2)]),
    (74, [(2, 2), (4, 1), (6, -1), (6, -9), (3, -11), (-2, -11), (-6, -9), (-6, -1), (-4, 1), (-2, 2)]),
    (84, [(2, 0), (4, -1), (6, -2), (6, -9), (3, -11), (-3, -11), (-6, -9), (-6, -2), (-4, -1), (-2, 0)]),
    (92, [(1, -2), (3, -3), (4, -4), (4, -9), (2, -11), (-2, -11), (-4, -9), (-4, -4), (-3, -3), (-1, -2)]),   # radome joint
    (98, [(1, -4), (2, -5), (3, -6), (3, -10), (1, -11), (-1, -11), (-3, -10), (-3, -6), (-2, -5), (-1, -4)]),
]
TIP = (0, 106, -8)
JR = 3                             # RINGS index of the radome joint (grey before it, black after)
# Kuoyi 18:42 "灰色部分要有貼圖，貼圖上要有蒙皮紋 ... 要跟原先機頭的接好": the grey sides are textured like the stock nose
# side (u 112 at fwd 74, 3 texels per unit forward, decreasing), from a skin block that f4e_pic.py paints at u 58..111
# (fwd 92..74) in the same texture rows.  v per ring point = the stock ring-74 v (rows 274+ there belong to other faces:
# the top side point is held at 273/272).
U74, DU = 112, 3                   # u = U74 - DU * (fwd - 74): also valid behind 74 (stock skin)
V_OF = {1: 273, 2: 266, 3: 250, 4: 242, 5: 244, 6: 252, 7: 267, 8: 272}
SIDE = [1, 2, 3, 5, 6, 7]          # textured side bands (point i -> i+1)
TOP = [8, 9, 0]                    # anti-glare black strip continues to the radome (stock: black between x +-4 to fwd 74)
BOT = 4                            # belly band, plain grey
TEX = 0x2EE                        # stock nose-side faces: textured, Gouraud, u16 UVs


def loc(x, f, u):
    return (x - O[0], f - O[2], u - O[1])


class Gouraud(list):
    """faces + .f6 [(vertex index, colour, (nx, nup, nfwd) i8)] written right after the part's 82 table, .uvs per face"""
    f6 = ()
    uvs = ()


def _cross(V, idx):
    P = [V[i] for i in idx]; m = [0, 0, 0]
    for k in range(len(P)):
        p, q = P[k], P[(k+1) % len(P)]
        m[0] += p[1]*q[2]-p[2]*q[1]; m[1] += p[2]*q[0]-p[0]*q[2]; m[2] += p[0]*q[1]-p[1]*q[0]
    return m


def nose():
    V, ids, blk_top = [], [], []
    for f, r in RINGS:
        ids.append([len(V) + i for i in range(len(r))]); V += [loc(x, f, u) for x, u in r]
    for k in range(JR + 1):                               # black copies of the strip points (own black F6 shade)
        f, r = RINGS[k]
        blk_top.append({i: len(V) + j for j, i in enumerate((8, 9, 0, 1))}); V += [loc(*((r[i][0], f, r[i][1]))) for i in (8, 9, 0, 1)]
    blk = [len(V) + i for i in range(len(RINGS[JR][1]))]; V += [loc(x, RINGS[JR][0], u) for x, u in RINGS[JR][1]]
    tip = len(V); V.append(loc(*TIP))
    n = 10
    faces = []                                           # (fl, col, idx, uv or None)
    for k in range(JR):                                   # grey section: sleeve 72-74, 74-84, 84-92
        a, b = ids[k], ids[k + 1]; fa, fb = RINGS[k][0], RINGS[k + 1][0]
        ua, ub = U74 - DU * (fa - 74), U74 - DU * (fb - 74)
        for i in SIDE:
            j = i + 1
            faces.append((TEX, GREYN, [a[i], a[j], b[j], b[i]], [(ua, V_OF[i]), (ua, V_OF[j]), (ub, V_OF[j]), (ub, V_OF[i])]))
        faces.append((GOUR, BELLY, [a[BOT], a[BOT + 1], b[BOT + 1], b[BOT]], None))
        ta, tb = blk_top[k], blk_top[k + 1]
        for i in TOP:
            j = (i + 1) % n
            faces.append((GOUR, BLACK, [ta[i], ta[j], tb[j], tb[i]], None))
    for i in range(n):                                   # radome
        faces.append((GOUR, BLACK, [blk[i], blk[(i+1) % n], ids[JR+1][(i+1) % n], ids[JR+1][i]], None))
        faces.append((GOUR, BLACK, [ids[JR+1][i], ids[JR+1][(i+1) % n], tip], None))
    cen = loc(0, 88, -5)
    F, UV = [], []
    for fl, col, idx, uv in faces:                       # FA wants sum P x P pointing inward
        m = _cross(V, idx); P = [V[i] for i in idx]
        fc = [sum(p[k] for p in P) / len(P) - cen[k] for k in range(3)]
        if sum(m[k] * fc[k] for k in range(3)) > 0:
            idx = idx[::-1]; uv = uv[::-1] if uv else uv
        F.append((fl, col, idx)); UV.append(uv)
    # vertex normals: average of the outward face normals; the fwd-74 ring leans toward the stock body (radial)
    acc = [[0.0, 0.0, 0.0] for _ in V]
    for fl, col, idx in F:
        m = _cross(V, idx); L = sum(c*c for c in m) ** .5 or 1
        nx, nu, nf = -m[0]/L, -m[2]/L, -m[1]/L
        for i in idx: acc[i][0] += nx; acc[i][1] += nu; acc[i][2] += nf
    ring0 = set(ids[0]) | set(ids[1]) | set(blk_top[0].values()) | set(blk_top[1].values())
    for i in ring0:
        x, f, u = V[i]; r = (x*x + (u - cen[2])**2) ** .5 or 1
        L = sum(c*c for c in acc[i]) ** .5 or 1
        acc[i] = [acc[i][0]/L + x/r, acc[i][1]/L + (u - cen[2])/r, acc[i][2]/L]
    black = set(blk) | set(ids[JR+1]) | {tip} | {v for t in blk_top for v in t.values()}
    bottom = {ids[k][j] for k in range(JR + 1) for j in (4, 5)}
    f6 = []
    for i, a in enumerate(acc):
        L = sum(c*c for c in a) ** .5 or 1
        if L < 1e-6: continue
        col = BLACK if i in black else (BELLY if i in bottom else GREYN)
        f6.append((i, col, tuple(round(c / L * 120) for c in a)))
    G = Gouraud(F); G.f6 = f6; G.uvs = UV
    return V, G


def gun():
    """canoe fairing (Kuoyi's tuned size): sections (fwd, bottom).  Kuoyi 22:14: from the side only about half of it may
    show below the nose (his 2nd shot) -> the top corners sit ON the nose's flat bottom (x +-2, up -11), the sides slope
    to the keel (x +-1, bottom); nothing reaches up inside the nose, so the copy painted after the body (G) hides nothing."""
    TOP = -11
    secs = [(89, -12), (87, -13), (77, -13), (70, -12)]
    V, R = [], []
    for f, b in secs:
        pts = [(2, TOP), (1, b), (-1, b), (-2, TOP)]
        R.append([len(V) + i for i in range(len(pts))]); V += [loc(x, f, u) for x, u in pts]
    faces = []
    for a, b in zip(R, R[1:]):
        faces += [(FLAT, BELLY, [a[i], a[i+1], b[i+1], b[i]]) for i in range(len(a) - 1)]
    faces.append((FLAT, DARK, list(R[0])))           # muzzle cap
    faces.append((FLAT, BELLY, list(R[-1])))
    return V, orient(V, faces, loc(0, 80, -11))


_fb = S.faces_bytes
def faces_bytes(V, F):
    if not isinstance(F, Gouraud): return _fb(V, F)
    from f14_nose import face_bytes
    pre = b''.join(struct.pack('<BHB3b', 0xF6, BASE + i, col, *n) for i, col, n in F.f6)
    return pre + b''.join(face_bytes(fl, col, [BASE + i for i in idx], [V[i] for i in idx], uv)
                          for (fl, col, idx), uv in zip(F, F.uvs))
S.faces_bytes = faces_bytes

S.PYLONS['nose'] = nose()
S.PYLONS['gunf'] = gun()
_pu = S.PYLON_UNITS
def pylon_units():
    return _pu() + [('NOSE', 'nose', O, 99), ('GUN1', 'gunf', O, -11), ('GUN2', 'gunf', O, -11)]
S.STATIC_UNITS = {'NOSE', 'GUN1', 'GUN2'}
S.PYLON_UNITS = pylon_units

_groups = S.GROUPS
def groups(leaves, ubox):
    _groups(leaves, ubox)
    nose_, g1 = leaves.pop('NOSE'), leaves.pop('GUN1')
    leaves['N'] = [J.usplit(-11, nose_, g1)]          # eye below up -11: nose, then the fairing
    leaves['G'] = leaves.pop('GUN2')
S.GROUPS = groups

_placer = S.PLACER
def placer(c, ROOT, ugeo, ubox):
    plan, refs = _placer(c, ROOT, ugeo, ubox)
    (TA,) = list(refs)
    plan[TA].append(('G', (0, -16384, 0), (0, 11, 0)))         # eye up < -11: fairing after the underside
    plan['ROOT'] = [('N', (0, 0, 16384), (0, 0, -74))]         # eye fwd > 74: nose after everything
    print('  NOSE on the root (eye fwd 74), fairing G on root A (eye up -11)')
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
