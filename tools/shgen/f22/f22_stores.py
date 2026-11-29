#!/usr/bin/env python3
"""F-22 underwing stores (F22_3), same machinery as f18_stores.py / f14_stores.py (runtime station read, FA
weapon models, stores and pylons inserted into the model's BSP).  Kuoyi 2026-11-29: production F-22 pylons are
removable, so a pylon (and its store) is drawn only when its station is loaded.

PT hardpoints: Kuoyi's corrected F22.PT (ATF_6): hp6 inner x +-31 (AIM-120), hp7 outer x +-47 (AIM-9X), mirrored
pairs of 1, with default loads.  (ATF_1..5 used f22_pt.py's stations 7/8 at x 28 / 42.)
Wing (ATF): single surface at up -1..1, LE fwd 20 at x 31 and fwd 4 at x 47, flaperon hinge fwd -7.
Usage: imported by f22.py (make(d) -> new file bytes)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import f18_stores as S

T, AAM, AIM9, NONE = S.TANK, S.AAM, S.AIM9, S.NONE
# store centre (FA launch point) per station, (x, up, fwd): Kuoyi's corrected F22.PT (2026-11-29, ATF_6)
#   hp6 $84  (31, -6, 12) x2 AIM-120     hp7 $225 (47, -5, 1) x2 AIM-9X   (hp4/hp5 = internal bays, not drawn here)
PT = {6: (31, -6, 12), 7: (47, -5, 1)}
DEF = {6: AAM, 7: AIM9}
UNDER = -1                                     # wing underside
ATT = {st: (x, round(u + S.top_of(DEF[st])), f) for st, (x, u, f) in PT.items()}
mx = lambda p: (-p[0],) + tuple(p[1:])
SLOTS = {
    'R6': (6, 2, AAM, ATT[6]), 'L6': (6, 1, AAM, mx(ATT[6])),
    'R7': (7, 2, AIM9, ATT[7]), 'L7': (7, 1, AIM9, mx(ATT[7])),
}
# wing at x 31: LE fwd 20, TE ~-33; at x 47: LE fwd 4, flaperon hinge fwd -7 -> pylon tops stay inside those
PYLONS = {
    'pyW6': S.pylon(round(UNDER + 1 - ATT[6][1]), (ATT[6][2] + 7, ATT[6][2] - 11), (ATT[6][2] + 5, ATT[6][2] - 12)),
    'pyW7': S.pylon(round(UNDER + 1 - ATT[7][1]), (ATT[7][2] + 3, ATT[7][2] - 7), (ATT[7][2] + 2, ATT[7][2] - 7)),
}


def pylon_units():
    out = []
    for s in ('R6', 'L6', 'R7', 'L7'):
        st = SLOTS[s][0]; x, u, f = SLOTS[s][3]
        out.append(('py' + s, 'pyW%d' % st, (x, u, 0), u + 3))
    return out


def groups(leaves, ubox):
    """Both stations of a wing (each = pylon, then store) become one leaf: a 06 node on the x plane half way
    between them draws the far one first (ATF_6 drew the far store over the near one)."""
    mid = round((PT[6][0] + PT[7][0]) / 2)
    for inner, outer, sgn in (('R6', 'R7', 1), ('L6', 'L7', -1)):
        # eye beyond the plane (outboard side): inner, then outer; else outer, then inner
        leaves[inner] = [('node', (16384 * sgn, 0, 0), (-mid * sgn, 0, 0), leaves[inner], leaves.pop(outer))]
        a, b = ubox.pop(outer), ubox[inner]
        DESC[inner] = b                        # ATF_9: descend the BSP with the inner station's box only
        ubox[inner] = ([min(a[0][j], b[0][j]) for j in range(3)], [max(a[1][j], b[1][j]) for j in range(3)])


DESC = {}


def placer(c, ROOT, ugeo, ubox):
    """The wing group goes into the wing's BSP branch f18_stores finds for it, separated from that branch by the
    wing underside (eye below: wing, then stores).  The branch is found with the inner station's box (ATF_9): the
    whole group's box (x 28..50) made the right side descend into a tiny aft-fuselage leaf (0x2330) instead of the
    right wing's leaf, so the right pylons were overdrawn by the wing at some angles; the left side was unaffected."""
    plan, refs = S.place_units(c, ROOT, {u: DESC.get(u, b) for u, b in ubox.items()})
    for T, lst in plan.items():
        plan[T] = [(u, (0, -16384, 0), (0, -UNDER, 0)) for u, n, d in lst]
    return plan, refs


def make(d):
    S.SLOTS, S.PYLONS, S.PYLON_UNITS = SLOTS, PYLONS, pylon_units
    S.PT, S.DEF, S.ATT = PT, DEF, ATT
    S.HIDE_EMPTY_PYLONS = True
    S.MERGE_PYLONS = True
    S.PLACER = placer
    S.GROUPS = groups
    S.FALL_SLOTS = {'R6': 0, 'L6': 1}
    S.KIND_POS = {}
    out, at = S.make(d)
    return out
