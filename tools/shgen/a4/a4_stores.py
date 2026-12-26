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


def pod():
    """LAU-10/61/68 rocket pod: 26 long, radius 2.5, blunt front with the tube face, flat rear (F-8 LAU-10 lathe)"""
    r = 2.5; e = r * .7
    sec = [(0, r), (e, e), (r, 0), (e, -e), (0, -r), (-e, -e), (-r, 0), (-e, e)]
    V, F, _ = lathe(sec, [(13, .55, -r), (12, .85, -r), (10, 1, -r), (-13, 1, -r)], WHITE)
    return V, F


def bomb(name):
    def f():
        V, F = fa_weapons.load(name)[:2]
        return F4.axis_fins(V, F4.convex_split(V, [x[:3] for x in F]))
    return f


def mav():
    V, F = fa_weapons.load('MAVRK.SH')[:2]
    return F4.twosided_fins(V, [x[:3] for x in F])


def _empty():
    """kinds no name maps to on the A-4 (AAM, AIM-7, AIM-54, JDAM): a tiny hidden part keeps the kind numbers"""
    fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 1
    return [(0, 0, 0), (0, 1, 0), (0, 0, 1)], [(FLAT, GREY, [0, 1, 2])]


S.SHAPES = {T: tank, A9: F4.aim9b, S.AAM: _empty, ARM: mav, LGB: S.SHAPES[LGB], BOMB: bomb('MK82.SH'),
            S.AIM7: _empty, S.AIM54: _empty, S.JDAM: _empty, ROCKET: pod, K83: bomb('MK83.SH'),
            K84: bomb('MK84.SH')}
assert sorted(S.SHAPES) == list(range(1, len(S.SHAPES) + 1))
# name -> kind (first 4 characters of the JT short name + optional 5th); first match wins
S.NAMES[:] = [(b'AIM-', b'9', A9), (b'AGM-', None, ARM), (b'GBU-', None, LGB), (b'MK-8', b'3', K83),
              (b'MK-8', b'4', K84), (b'MK-8', None, BOMB), (b'MK-2', None, BOMB), (b'CBU-', None, BOMB),
              (b'LAU-', None, ROCKET), (b'AIM-', None, A9)]
S.GENERIC = BOMB                    # any other ground weapon: drawn as a Mk-82


def top(kind):
    if kind in (T, ROCKET): return {T: 3, ROCKET: 2.5}[kind]
    S.SHAPES[kind]()
    return fa_weapons.LAST_TOP


S.top_of = top

WING_UP = -8                        # flat wing underside
BELLY_UP = -9                       # belly at the centreline station (-9 .. -10)
ATT_UP = -11                        # every store's body top (pylon bottom)
PT = {2: (0, -6), 3: (-17, -11), 4: (17, -11), 5: (-26, -13), 6: (26, -13)}      # x, fwd
DEF = {2: T, 3: BOMB, 4: BOMB, 5: ARM, 6: ARM}
NAME = {2: 'C2', 3: 'L3', 4: 'R4', 5: 'L5', 6: 'R6'}
S.SLOTS = {NAME[st]: (st, 1, DEF[st], (x, ATT_UP, f)) for st, (x, f) in PT.items()}
for s, (st, rank, d, ps) in S.SLOTS.items():
    for k in S.SHAPES: S.KIND_POS[(s, k)] = ps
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
PYI = ((6, -19), (8, -17))          # inboard: bottom / top (fwd front, back) relative to the store centre
PYO = ((7, -7), (8, -7))            # outboard: short chord ahead of the aileron hinge (fwd -22)
PYC = ((8, -10), (9, -11))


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
