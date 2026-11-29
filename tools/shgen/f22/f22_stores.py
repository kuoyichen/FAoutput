#!/usr/bin/env python3
"""F-22 underwing stores (F22_3), same machinery as f18_stores.py / f14_stores.py (runtime station read, FA
weapon models, stores and pylons inserted into the model's BSP).  Kuoyi 2026-11-29: production F-22 pylons are
removable, so a pylon (and its store) is drawn only when its station is loaded.

PT hardpoints (the game's F22.PT already has two external wing stations hp7/hp8 with no default load;
f22_pt.py moves them onto the pylons, mirrored pairs of 1):
  hp7  inner  x +-28  600-gal class tank or missiles     hp8  outer  x +-42  AIM-120 / AIM-9 / AGM
(F22_3 used new hp8/hp9 on Kuoyi's work-folder F22.PT; the game uses PT/F22.PT with shape atf.SH -> ATF_1.)
Wing (after f22_outline): single surface at up -1..1, chord at x 28 fwd 24..-22, at x 42 fwd 11..-23.
Usage: imported by f22.py (make(d) -> new file bytes)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import f18_stores as S

T, AAM, NONE = S.TANK, S.AAM, S.NONE
# store centre (FA launch point) per station, (x, up, fwd); also written into the PT
PT = {7: (28, -8, 2), 8: (42, -6, -2)}
DEF = {7: T, 8: AAM}          # only for sizing / viewers: the PT has no default load (pylons hidden)
UNDER = -1                                     # wing underside
ATT = {st: (x, round(u + S.top_of(DEF[st])), f) for st, (x, u, f) in PT.items()}
mx = lambda p: (-p[0],) + tuple(p[1:])
SLOTS = {
    'R7': (7, 2, T, ATT[7]), 'L7': (7, 1, T, mx(ATT[7])),
    'R8': (8, 2, AAM, ATT[8]), 'L8': (8, 1, AAM, mx(ATT[8])),
}
PYLONS = {
    # bottom on the store top around its centre, top inside the wing ahead of the flaperon hinge
    'pyW7': S.pylon(round(UNDER + 1 - ATT[7][1]), (ATT[7][2] + 8, ATT[7][2] - 10), (ATT[7][2] + 10, ATT[7][2] - 12)),
    'pyW8': S.pylon(round(UNDER + 1 - ATT[8][1]), (ATT[8][2] + 6, ATT[8][2] - 8), (ATT[8][2] + 7, ATT[8][2] - 9)),
}


def pylon_units():
    out = []
    for s in ('R7', 'L7', 'R8', 'L8'):
        st = SLOTS[s][0]; x, u, f = SLOTS[s][3]
        out.append(('py' + s, 'pyW%d' % st, (x, u, 0), u + 3))
    return out


def make(d):
    S.SLOTS, S.PYLONS, S.PYLON_UNITS = SLOTS, PYLONS, pylon_units
    S.PT, S.DEF, S.ATT = PT, DEF, ATT
    S.HIDE_EMPTY_PYLONS = True
    S.FALL_SLOTS = {'R7': 0, 'L7': 1}
    S.KIND_POS = {}
    out, at = S.make(d)
    return out
