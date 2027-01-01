#!/usr/bin/env python3
"""A-4 Skyhawk pylons and stores (Kuoyi 2026-12-26: "外掛武器，A-4 應該主要掛各種對地武器，也能掛AIM-9" + "外掛物還有油箱").
Same machinery as the approved F-4J / F-15 stores (f18_stores.py: the SH reads the aircraft's own station records at
draw time and draws what is loaded, "掛幾枚就畫幾枚"; pylons hidden while their station was empty at take-off).

A-4M / A-4E PT stations (x, up, fwd; FA launch point = store centre), 5 store stations like the real A-4:
  hp2  centreline (0, -14, -6)       tank / bombs (short pylon under the belly, belly up -9.5)
  hp3  L inboard  (-17, -14, -11)    tank / bombs / AGM / rocket pod / AIM-9
  hp4  R inboard  (17, -14, -11)
  hp5  L outboard (-26, -14, -13)    bombs / AGM / rocket pod / AIM-9
  hp6  R outboard (26, -14, -13)
Every store hangs with its BODY TOP on the pylon bottom (F-4 rule): wing underside up -8, pylon 3 units -> top -11.
Shapes: tank = 330-gal style lathe (39 long, r 3); MK-82 / Snakeye / Rockeye / CBU = MK82.SH; MK-83 = MK83.SH;
MK-84 = MK84.SH (concave faces split, fins two-sided); AGM-65 / AGM-45 / other AGM = MAVRK.SH; AIM-9 = SIDEB.SH with
the blue band (F-8/F-4 look); LAU-10/61/68 = rocket pod lathe; GBU = PAVE.  Pylons do not stick out ahead of the wing LE.
Usage: python3 a4_stores.py IN.SH OUT.SH [--static]
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [HERE, SG]
import f18_stores as S
import fa_weapons
from f18g_growler import orient, lathe, FLAT, GREY, DARK

# f4j_stores' helpers (importing it configures S for the F-4J: everything is set again below)
import f4j_stores as F4
S.KIND_POS.clear(); S.RAW_CALLS.clear(); S.GROUPS = None; S.PLACER = None; S.STATIC_UNITS = set()

T, A9, BOMB, ARM, LGB = S.TANK, S.AIM9, S.BOMB, S.ARM, S.LGB
ROCKET, K83, K84 = 10, 11, 12
WHITE, OLIVE = 150, 156


def tank():
    """A-4 drop tank (300 gal): 39 long, radius 3, pointed nose and tail, top at up 0"""
    sec = [(0, 3), (2, 2), (3, 0), (2, -2), (0, -3), (-2, -2), (-3, 0), (-2, 2)]
    V, F, _ = lathe(sec, [(20, 0, -3), (17, .45, -3), (13, .8, -3), (8, 1, -3), (-9, 1, -3), (-15, .6, -3), (-19, 0, -3)], WHITE)
    return V, F


# Kuoyi 2026-12-26 22:37: "火箭筒前面要加孔洞貼圖" -> the pod front is a flat cap at full radius (LAU-61/10 with the
# frangible nose fairing gone) textured with the tube mouths that a4_pic.py paints into a free _A4.PIC block.
LAU_UV = (199, 257, 230, 296)          # u0, v0, u1, v1 (v counted from the bottom row, like the gear pictures)
HOLE = 0x7FFE                          # marker colour: faces_bytes writes such a face as a textured face
TEXF = 0x25C                           # textured, u16 UVs (v > 255) (face_bytes adds 0x400 for u16 indices)


# Kuoyi 22:57: rear shortened (was at the lowered-flap hinge); 23:32 stores 14 fwd -> rear back to -12 so the pod still
# reaches the pylons (inboard rear -9, outboard -11; flap hinge -17, aileron -22)
REAR = -12


def pod():
    """LAU-10/61/68 rocket pod: 26 long, radius 2.5, flat front with the tube-mouth picture, flat rear"""
    r = 2.5; e = r * .7
    sec = [(0, r), (e, e), (r, 0), (e, -e), (0, -r), (-e, -e), (-r, 0), (-e, e)]
    V, F, rings = lathe(sec, [(13, 1, -r), (11, 1, -r), (REAR, 1, -r)], WHITE)
    front = set(rings[0])
    F = [(fl, HOLE if set(q) == front else col, q) for fl, col, q in F]
    return V, F


_faces_bytes = S.faces_bytes
def faces_bytes(V, F):
    """HOLE faces -> textured face; UVs from the face's own x / up extent onto LAU_UV (vertices are (x, fwd, up))"""
    from f14_nose import face_bytes
    out = b''; rest = []
    def flush():
        nonlocal out, rest
        if rest: out += _faces_bytes(V, rest); rest = []
    for f in F:
        fl, col, q = f[:3]
        if col != HOLE: rest.append(f); continue
        flush()
        P = [V[i] for i in q]
        xs = [p[0] for p in P]; ups = [p[2] for p in P]
        u0, v0, u1, v1 = LAU_UV
        uv = [(round(u0 + (p[0] - min(xs)) * (u1 - u0) / (max(xs) - min(xs))),
               round(v0 + (p[2] - min(ups)) * (v1 - v0) / (max(ups) - min(ups)))) for p in P]
        m = dict(zip(q, uv)); n = len(q)
        # FA's texture mapper takes 3/4-corner faces only (stock textured faces are all <= 4): cut the cap into a strip
        for a in range(0, n // 2 - 1):
            sub = [q[a], q[a + 1], q[n - 2 - a], q[n - 1 - a]] if a + 1 < n - 2 - a else [q[a], q[a + 1], q[n - 1 - a]]
            sub = [i for k, i in enumerate(sub) if i != sub[k - 1]]
            out += face_bytes(TEXF, 0, [S.BASE + i for i in sub], [V[i] for i in sub], [m[i] for i in sub])
    flush()
    return out
S.faces_bytes = faces_bytes


FIN_ROLL = 45


def xfin(name, recolour=None, convex=False):
    """Kuoyi 2026-12-26 18:36: every finned store gets X fins - ONLY the fins turn 45 deg about the store axis, the
    body stays as it is (FA's + fins hit the 1-unit pylon); the store hangs by its BODY top (fa_weapons' top, never
    the fin top).  Fin faces (plane x = 0 or up = axis, two-sided after fa_weapons) get their own copies of the
    vertices; a fin root on the body is put back on the body surface along the 45 deg direction.  The fins are grouped
    by quadrant for fa_weapons.xfin_code (far fins, body, near fins: f18_stores builds the part with it)."""
    def f():
        V, F = fa_weapons.load(name)[:2]
        top = fa_weapons.LAST_TOP; au = -top                       # axis at up -top (body top at 0)
        F = [x[:3] for x in F]
        if recolour: F = recolour(V, F)
        def area(q):
            n = F4._normal(V, q); return math.sqrt(sum(x * x for x in n))
        isfin = lambda q: len(q) >= 3 and (all(V[i][0] == 0 for i in q) or all(V[i][2] == au for i in q)) and area(q) > .5
        body = [x for x in F if not isfin(x[2])]
        fins = [x for x in F if isfin(x[2])]
        if convex: body = F4.convex_split(V, body)
        bv = {i for _, _, q in body for i in q}

        def ext(fw):                                               # body half width / half depth at station fwd
            P = [V[i] for i in bv if V[i][1] == fw]
            xr = max([abs(p[0]) for p in P if p[2] == au] or [0]); ur = max([abs(p[2] - au) for p in P if p[0] == 0] or [0])
            return xr, ur
        c, s_ = math.cos(math.radians(FIN_ROLL)), math.sin(math.radians(FIN_ROLL))
        V = list(V); m = {}

        def rot(i):
            if i in m: return m[i]
            x, fw, u = V[i]; u -= au
            x2, u2 = x * c - u * s_, x * s_ + u * c
            r = math.hypot(x, u); xr, ur = ext(fw)
            if i in bv and xr and ur and 0 < r <= max(xr, ur) + .01:   # root on the body: onto the body surface (diamond)
                t = 1 / (abs(x2) / r / xr + abs(u2) / r / ur); x2, u2 = x2 / r * t, u2 / r * t
            V.append((round(x2), fw, round(u2 + au))); m[i] = len(V) - 1
            return m[i]
        fins = [(fl, col, [rot(i) for i in q]) for fl, col, q in fins]
        fins = [x for x in fins if len({V[i] for i in x[2]}) >= 3]
        # fins turned up to the pylon: hang the store lower on a launcher rail (2 wide) so the upper fins clear the
        # pylon bottom by 1 (AIM-9 / Maverick); bombs' fins stay below their body top
        fu = max([V[i][2] for _, _, q in fins for i in q if abs(V[i][0]) <= 2] or [-9])
        g = max(0, math.ceil(fu) + 1)
        if g:
            V = [(x, fw, u - g) for x, fw, u in V]; au -= g
            fc = round(sum(V[i][1] for i in bv) / len(bv))
            RV, RF = F4.box((-1, 1), (-g, 0), (fc - 7, fc + 7))
            o = len(V); V += RV; body = body + [(fl, col, [i + o for i in q]) for fl, col, q in RF]
            top += g
        G = body + fins
        used = sorted({i for _, _, q in G for i in q}); k = {v: j for j, v in enumerate(used)}
        V2 = [V[i] for i in used]; G = [(fl, col, [k[i] for i in q]) for fl, col, q in G]
        groups = {'body': list(range(len(body)))}
        for j in range(len(body), len(G)):
            q = G[j][2]
            cx = sum(V2[i][0] for i in q) / len(q); cu = sum(V2[i][2] for i in q) / len(q) - au
            groups.setdefault((cx > 0, cu > 0), []).append(j)
        fa_weapons.LAST_GROUPS = groups; fa_weapons.LAST_TOP = top
        return V2, G
    return f


def _band(V, F):                    # AIM-9B blue band (F-8 / F-4 look)
    return [(fl, F4.BLUE if col in (152, 155, 156) and all(V[i][1] in (8, 9) for i in q) else col, q) for fl, col, q in F]


def bomb(name): return xfin(name, convex=True)
def mav(): return xfin('MAVRK.SH')()
aim9 = xfin('SIDEB.SH', _band)


def _empty():
    """kinds no name maps to on the A-4 (AAM, AIM-7, AIM-54, JDAM): a tiny hidden part keeps the kind numbers"""
    fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 1
    return [(0, 0, 0), (0, 1, 0), (0, 0, 1)], [(FLAT, GREY, [0, 1, 2])]


S.SHAPES = {T: tank, A9: aim9, S.AAM: _empty, ARM: mav, LGB: S.SHAPES[LGB], BOMB: bomb('MK82.SH'),
            S.AIM7: _empty, S.AIM54: _empty, S.JDAM: _empty, ROCKET: pod, K83: bomb('MK83.SH'),
            K84: bomb('MK84.SH')}
assert sorted(S.SHAPES) == list(range(1, len(S.SHAPES) + 1))
# name -> kind (first 4 characters of the JT short name + optional 5th); first match wins
S.NAMES[:] = [(b'AIM-', b'9', A9), (b'AGM-', None, ARM), (b'GBU-', None, LGB), (b'MK-8', b'3', K83),
              (b'MK-8', b'4', K84), (b'MK-8', None, BOMB), (b'MK-2', None, BOMB), (b'CBU-', None, BOMB),
              (b'LAU-', None, ROCKET), (b'AIM-', None, A9)]
S.XFIN_KINDS = (A9, ARM, LGB, BOMB, K83, K84)
S.GENERIC = BOMB                    # any other ground weapon: drawn as a Mk-82


def top(kind):
    if kind in (T, ROCKET): return {T: 3, ROCKET: 2.5}[kind]
    S.SHAPES[kind]()
    return fa_weapons.LAST_TOP          # body top above the store centre


S.top_of = top

WING_UP = -8                        # flat wing underside
BELLY_UP = -9                       # belly at the centreline station (-9 .. -10)
ATT_UP = -11                        # every store's body top (pylon bottom)
PT = {2: (0, -6), 3: (-17, -11), 4: (17, -11), 5: (-26, -13), 6: (26, -13)}      # x, fwd
DEF = {2: T, 3: BOMB, 4: BOMB, 5: ARM, 6: ARM}
NAME = {2: 'C2', 3: 'L3', 4: 'R4', 5: 'L5', 6: 'R6'}
S.SLOTS = {NAME[st]: (st, 1, DEF[st], (x, ATT_UP, f)) for st, (x, f) in PT.items()}
# Kuoyi 23:30 + 23:32 (14 units in all): wing bombs, rocket pods and Mavericks hang further forward (tanks / AIM-9 / centreline unchanged)
FWD_KINDS, FWD_SHIFT = (BOMB, K83, K84, ROCKET, ARM, LGB), 14
FWD_KIND_SHIFT = {ARM: 9, ROCKET: 7}  # Kuoyi 23:38: Maverick back 5, rocket pod back 7
for s, (st, rank, d, ps) in S.SLOTS.items():
    for k in S.SHAPES:
        S.KIND_POS[(s, k)] = (ps[0], ps[1], ps[2] + FWD_KIND_SHIFT.get(k, FWD_SHIFT)) if st != 2 and k in FWD_KINDS else ps
S.FALL_SLOTS = {'C2': 0, 'L3': 1, 'R4': 2}


def wing_le(x):
    """A-4 wing leading edge (root (10, 14) -> tip (40, -25))"""
    return 14 - (abs(x) - 10) * 39 / 30


def vpylon(side, h, bot, top_):
    """1-unit wide pylon (F-15 rule): right x centre..+1, left -1..centre"""
    xo, xi = (1, 0) if side > 0 else (-1, 0)
    return F4.solid([(xo, h, xi, h, top_[0], top_[1]), (xo, 0, xi, 0, bot[0], bot[1])])


def le_clamp(x_out, bot, top_):
    """absolute fwd: top front <= LE - 1 at the pylon's outer x; the bottom moves back by the same amount"""
    d = max(0, top_[0] - math.floor(wing_le(x_out) - 1))
    return (bot[0] - d, bot[1]), (top_[0] - d, top_[1])


HW = WING_UP - ATT_UP + 1           # wing pylon height: 1 unit into the wing
HC = BELLY_UP - ATT_UP + 1
# Kuoyi 18:36: pylons shorter fore and aft - they must end ahead of the flap hinge (x 5..21, fwd -17/-18, the
# lowered flap drops to up -12) and the aileron hinge (fwd -22): inboard rear -15, outboard rear -19
PYI = ((13, -4), (15, -4))          # inboard: bottom / top (fwd front, back) relative to the store centre (-11)
PYO = ((4, -6), (3, -6))            # outboard (centre -13), top front behind the LE (-8 at x 27)
PYC = ((5, -7), (6, -8))


def rel(p, f0): return ((p[0][0] + f0, p[0][1] + f0), (p[1][0] + f0, p[1][1] + f0))


S.PYLONS = {}
for st in (3, 4, 5, 6):
    x, f0 = PT[st]
    bot, tp = le_clamp(abs(x) + 1, *rel(PYI if st in (3, 4) else PYO, f0))
    print('pylon', NAME[st], 'bottom', bot, 'top', tp, 'LE', round(wing_le(abs(x) + 1), 1))
    S.PYLONS['py' + NAME[st]] = vpylon(1 if x > 0 else -1, HW, bot, tp)
_c = rel(PYC, PT[2][1])
S.PYLONS['pyC2'] = F4.solid([(1, HC, -1, HC, _c[1][0], _c[1][1]), (1, 0, -1, 0, _c[0][0], _c[0][1])])


def pylon_units():
    out = []
    for st, (x, f0) in PT.items():
        s = NAME[st]
        out.append(('py' + s, 'py' + s, (x, ATT_UP, 0), WING_UP if st != 2 else BELLY_UP))
    return out


S.PYLON_UNITS = pylon_units

if __name__ == '__main__':
    S.main()
