#!/usr/bin/env python3
"""F-22 underwing stores (F22_3), same machinery as f18_stores.py / f14_stores.py (runtime station read, FA
weapon models, stores and pylons inserted into the model's BSP).  Kuoyi 2026-11-29: production F-22 pylons are
removable, so a pylon (and its store) is drawn only when its station is loaded.

New PT hardpoints (F22_1.PT, f22_pt.py), each a mirrored pair:
  hp8  inner  x +-28  600-gal class tank (F500.GAS) or missiles     hp9  outer  x +-42  AIM-120 / AIM-9 / AGM
Wing (after f22_outline): single surface at up -1..1, chord at x 28 fwd 24..-22, at x 42 fwd 11..-23.
Usage: imported by f22.py (make(d) -> new file bytes)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import f18_stores as S

T, AAM, NONE = S.TANK, S.AAM, S.NONE
# store centre (FA launch point) per station, (x, up, fwd); also written into the PT
PT = {8: (28, -8, 2), 9: (42, -6, -2)}
DEF = {8: T, 9: AAM}
UNDER = -1                                     # wing underside
ATT = {st: (x, round(u + S.top_of(DEF[st])), f) for st, (x, u, f) in PT.items()}
mx = lambda p: (-p[0],) + tuple(p[1:])
SLOTS = {
    'R8': (8, 2, T, ATT[8]), 'L8': (8, 1, T, mx(ATT[8])),
    'R9': (9, 2, AAM, ATT[9]), 'L9': (9, 1, AAM, mx(ATT[9])),
}
PYLONS = {
    # bottom on the store top around its centre, top inside the wing ahead of the flaperon hinge
    'pyW8': S.pylon(round(UNDER + 1 - ATT[8][1]), (ATT[8][2] + 8, ATT[8][2] - 10), (ATT[8][2] + 10, ATT[8][2] - 12)),
    'pyW9': S.pylon(round(UNDER + 1 - ATT[9][1]), (ATT[9][2] + 6, ATT[9][2] - 8), (ATT[9][2] + 7, ATT[9][2] - 9)),
}


def pylon_units():
    out = []
    for s in ('R8', 'L8', 'R9', 'L9'):
        st = SLOTS[s][0]; x, u, f = SLOTS[s][3]
        out.append(('py' + s, 'pyW%d' % st, (x, u, 0), u + 3))
    return out


def make(d):
    S.SLOTS, S.PYLONS, S.PYLON_UNITS = SLOTS, PYLONS, pylon_units
    S.PT, S.DEF, S.ATT = PT, DEF, ATT
    S.HIDE_EMPTY_PYLONS = True
    S.FALL_SLOTS = {'R8': 0, 'L8': 1}
    S.KIND_POS = {}
    out, at = S.make(d)
    return out
