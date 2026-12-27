#!/usr/bin/env python3
"""KA-6D tanker stores (Kuoyi 2026-12-27: "改KA6D ... A6翼下掛架全都掛油箱，中央掛點掛 buddy pod").
a6_stores.py configuration cut down to tanks: the four wing pylons (hp4 +-25, hp5 +-36) and the centreline (hp3) draw
only fuel tanks (every other store kind is an empty part, no MER / TER / bomb-by-bomb slots), which leaves room in the
64 KB SH for the buddy pod (buddy_pod.py runs after the whole A-6 build; it makes the centreline draw the pod instead
of a tank when BUDDY.GAS is loaded there).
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
for s in [k for k in S.SLOTS if k not in ('C3', 'R4', 'L4', 'R5', 'L5')]:
    del S.SLOTS[s]
for s in ('R4', 'L4', 'R5', 'L5'):
    st, rank, d, ps = S.SLOTS[s]
    S.SLOTS[s] = (st, rank, T, ps)
A6.MEMBERS.clear()
S.FALL_SLOTS = {'C3': 0, 'R4': 1, 'L4': 2, 'R5': 3, 'L5': 4}

if __name__ == '__main__':
    S.main()
