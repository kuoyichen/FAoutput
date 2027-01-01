#!/usr/bin/env python3
"""F-101A stores from its PT (Kuoyi 2026-12-25 23:29 "照 PT 畫出武器外型，貼近機身一點就不用派龍只有油箱和炸彈").
f18_stores.py machinery (the SH reads this aircraft's stations at run time and draws the loaded store; dropped
tanks fall away) as an aircraft module like f15_stores.py / f4j_stores.py, but no pylons: the stores sit right
against the belly.
  hp3  F350.GAS x2  PT (10, -10, 0) -> drawn centre (±10, -9, 0): tank top up -6 just under the nacelle bottom (-5)
  hp5  MK82 x1      PT (0, -10, -5) -> centre (0, -10, -5): bomb top up -8 just under the belly (-7.1 there)
Shapes: tank = f18_stores.tank330 (r 3, 39 long), MK-82 = f18_stores.mk82 lathe (r 2, 22 long) in bomb green 108 with a yellow 164 nose band - real size
at ~10 units/m.  Every other kind is an invisible stub (only these two are loaded on this plane).
usage: f101_stores.py IN.SH OUT.SH"""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')]
import f18_stores as S
import fa_weapons
from f18g_growler import FLAT, GREY

T, BOMB = S.TANK, S.BOMB
CEN = {3: (10, -9, 0), 5: (0, -10, -5)}     # store centres (x, up, fwd); PT updated to the same points
TOP = {T: 3, BOMB: 2}                         # tank330 / mk82: origin = top, centre this far below


def _empty():
    fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 1
    return [(0, 0, 0), (0, 1, 0), (0, 0, 1)], [(FLAT, GREY, [0, 1, 2])]


def _plain(f):
    def g():
        fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 1
        return f()
    return g


S.NATIVE = True
for k in list(S.SHAPES): S.SHAPES[k] = _empty
S.SHAPES[T] = S.tank330
GREEN, YELLOW = 108, 164          # Kuoyi-approved bomb look (F15E_2): bomb green, yellow nose band


def mk82():
    """f18_stores.mk82 (8-sided lathe r 2, fwd -11..11, dark tail fins) in bomb green with a yellow band at fwd 9..7.5"""
    from f18g_growler import lathe
    sec = [(0, 2), (1.4, 1.4), (2, 0), (1.4, -1.4), (0, -2), (-1.4, -1.4), (-2, 0), (-1.4, 1.4)]
    st = [(11, 0, -2), (9, .6, -2), (7.5, .85, -2), (6, 1, -2), (-5, 1, -2), (-11, .4, -2)]
    V, F, rings = lathe(sec, st, GREEN)
    F = list(F)
    for k in range(8, 16):
        fl, _, idx = F[k]; F[k] = (fl, YELLOW, idx)
    for k in (1, 3, 5, 7):
        x, z = sec[k]; L = (x * x + z * z) ** .5
        V.append((round(x / L * 3), -11, round(-2 + z / L * 3)))
        tri = [rings[4][k], rings[5][k], len(V) - 1]
        F += [(FLAT, S.DARK, tri), (FLAT, S.DARK, tri[::-1])]
    fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 1
    return V, F


S.SHAPES[BOMB] = mk82


def att(st, kind, side=1):
    x, u, f = CEN[st]
    return (side * x, u + TOP[kind], f)


S.SLOTS = {'R3': (3, 2, T, att(3, T, 1)), 'L3': (3, 1, T, att(3, T, -1)),
           'C5': (5, 1, BOMB, att(5, BOMB))}
S.PYLONS = {}
S.PYLON_UNITS = lambda: []
S.FALL_SLOTS = {'R3': 0, 'L3': 1}
S.FALL_PIVOT = (-3, -19)          # tank330 tail

if __name__ == '__main__':
    S.main()
