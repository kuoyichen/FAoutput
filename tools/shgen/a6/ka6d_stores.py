#!/usr/bin/env python3
"""KA-6D tanker stores (Kuoyi 2026-12-27: "改KA6D ... A6翼下掛架全都掛油箱，中央掛點掛 buddy pod").
a6_stores.py configuration cut down to tanks: the four wing pylons (hp4 +-25, hp5 +-36) and the centreline (hp3) draw
only fuel tanks (every other store kind is an empty part, no MER / TER / bomb-by-bomb slots), which leaves room in the
64 KB SH for the buddy pod (buddy_pod.py runs after the whole A-6 build; it makes the centreline draw the pod instead
of a tank when BUDDY.GAS is loaded there).
2026-12-27 22:00 Kuoyi: no .GAS, the pod is part of the SH (buddy_pod --always); wing pylons drawn.
Usage: python3 ka6d_stores.py IN.SH OUT.SH"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import a6_stores as A6
S = A6.S
T = S.TANK

for k in list(S.SHAPES):
    if k != T: S.SHAPES[k] = A6.A._empty
S.RAW_PARTS = {}
S.MULTI = []
S.SLOT_KINDS.clear()
S.KIND_POS.clear()
S.GROUPS = None
for s in [k for k in S.SLOTS if k not in ('R4', 'L4', 'R5', 'L5')]:     # centreline: the pod (buddy_pod --always)
    del S.SLOTS[s]
for s in ('R4', 'L4', 'R5', 'L5'):
    st, rank, d, ps = S.SLOTS[s]
    S.SLOTS[s] = (st, rank, T, ps)
A6.MEMBERS.clear()
S.FALL_SLOTS = {'R4': 0, 'L4': 1, 'R5': 2, 'L5': 3}


def pylon_units():
    # a6_stores draws pylons only for its MER member slots + C3; here: the four wing pylons + the centreline (pod) one
    out = [('py' + s, 'py' + s, (ps[0], ps[1], 0), A6.UNDER[st]) for s, (st, rank, d, ps) in S.SLOTS.items()]
    out.append(('pyC3', 'pyC3', (A6.PT[3][0], A6.ATT[3], 0), A6.UNDER[3]))
    return out


S.PYLON_UNITS = pylon_units

if __name__ == '__main__':
    S.main()
