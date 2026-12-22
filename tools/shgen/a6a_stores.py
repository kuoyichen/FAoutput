#!/usr/bin/env python3
"""Loadout stores for the A-6A (A6A.SH = stock A6.SH morphed to the line drawing), same machinery as
f18_stores.py / f14_stores.py (runtime station read, F/A-18 store shapes = FA's own weapon models, stores
inserted into the model's BSP).  Kuoyi 2026-12-22: five hardpoints with pylons, one on the centreline, F18
stores (no Phoenix).  A6A.PT keeps the stock A6.PT station layout:
  hp3 centreline (tank)   hp4 / hp5 inner wing L / R   hp6 / hp7 outer wing L / R
Positions from the line drawing (top view): inner pylons 8.0 ft, outer 11.3 ft from the centreline (inboard of
the wing fold), store centres at s 22 / 23.5 ft from the nose (fwd = 66 - 3.048 s).  Wing underside up 2.3 at
both stations, belly up -9.6 at fwd -1 (from the A6A mesh).
Usage: python3 a6a_stores.py A6A_paint.SH out.SH [--static]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f18_stores as S
from f14_stores import solid

T, BOMB, ARM, NONE = S.TANK, S.BOMB, S.ARM, S.NONE
WING_UNDER = 2.3            # wing underside at x 24..35
BELLY = -9.6                # fuselage bottom at fwd -1
PYL_H = 3                   # pylon depth below the wing
PYL_C = 2                   # centreline pylon depth below the belly (tank clear of the deck)
XI, XO = 24, 34             # inner / outer pylon x
FI, FO, FC = -1, -6, -1     # store centre fwd
DEF = {3: T, 4: BOMB, 5: BOMB, 6: ARM, 7: ARM}


def att(kind, x, under, f):
    """attach point = store top, PYL_H (centreline PYL_C) below the surface"""
    return (x, round(under - (PYL_C if x == 0 else PYL_H)), f)


def pt_point(kind, x, under, f):
    """PT hardpoint = store centre (where FA launches it)"""
    top = 3.5 if kind == T else S.top_of(kind)
    return (x, round(under - (PYL_C if x == 0 else PYL_H) - top), f)


S.SLOTS = {
    'C3': (3, 1, T, att(T, 0, BELLY, FC)),
    'L4': (4, 1, BOMB, att(BOMB, -XI, WING_UNDER, FI)), 'R5': (5, 1, BOMB, att(BOMB, XI, WING_UNDER, FI)),
    'L6': (6, 1, ARM, att(ARM, -XO, WING_UNDER, FO)), 'R7': (7, 1, ARM, att(ARM, XO, WING_UNDER, FO)),
}
PT_POINTS = {3: pt_point(T, 0, BELLY, FC), 4: pt_point(BOMB, -XI, WING_UNDER, FI), 5: pt_point(BOMB, XI, WING_UNDER, FI),
             6: pt_point(ARM, -XO, WING_UNDER, FO), 7: pt_point(ARM, XO, WING_UNDER, FO)}


def aero7(h, f0, f1):
    """A-6 pylon: 2 units thick slab, from the store top (up 0) up into the wing (up h), raked front edge,
    long (Aero 7 rack), local fwd 0 = store centre."""
    return solid([(1, h, -1, h, f0 + 2, f1), (1, 0, -1, 0, f0, f1 + 2)])


S.PYLONS = {'pyW': aero7(PYL_H + 1, 10, -12), 'pyC': aero7(PYL_C + 1, 9, -9)}


def a6_pylon_units():
    out = []
    for s, part in (('C3', 'pyC'), ('L4', 'pyW'), ('R5', 'pyW'), ('L6', 'pyW'), ('R7', 'pyW')):
        x, u, f = S.SLOTS[s][3]
        out.append(('py' + s, part, (x, u, f), u + (PYL_C if x == 0 else PYL_H)))
    return out


S.PYLON_UNITS = a6_pylon_units
S.FALL_SLOTS = {'C3': 0}


def placer(c, ROOT, ugeo, ubox):
    import sh_order
    big = sorted(ugeo, key=lambda u: -(ubox[u][1][0] - ubox[u][0][0]) * (ubox[u][1][1] - ubox[u][0][1]) * (ubox[u][1][2] - ubox[u][0][2]))
    pyl = [u for u in big if u.startswith('py')]; rest = [u for u in big if not u.startswith('py')]
    plan, refs, *_ = sh_order.place(c, ROOT, ugeo, ubox, pyl + rest)
    return plan, refs


S.SHAPES[S.AIM54] = S.SHAPES[S.AAM]   # no Phoenix on the A-6 (Kuoyi): an AIM-54 load draws as an AIM-120
S.PLACER = placer if os.environ.get('A6_PLACER', 'order') == 'order' else None

if __name__ == '__main__':
    if '--pt' in sys.argv:
        for k, v in PT_POINTS.items(): print(k, v)
        sys.exit()
    S.main()
