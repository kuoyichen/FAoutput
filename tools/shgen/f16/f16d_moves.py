#!/usr/bin/env python3
"""F-16D vertex moves before f16d_cockpit.py (vexp json -> apply.cjs map):
LOD 0 sill points (+-3,42,7) -> (+-4,42,8): the F-16 sill dips inward at fwd 42 (one-seat canopy waist); the longer F18
canopy has a straight sill (4,52,7)..(3,30,9), so the body edge goes onto / just outside that line (no slot under the glass).
LOD 1: the coarse black canopy runs aft like the LOD 0 one (same moves as f16_var.py D).
usage: f16d_moves.py V.json MAP.json"""
import json, sys
J = json.load(open(sys.argv[1])); B = {b['id']: b for b in J['bufs']}
L1 = {(1, 30, 9): (1, 18, 9), (0, 28, 9): (0, 16, 9), (1, 26, 10): (1, 14, 10), (6, 26, 5): (6, 16, 5)}
L1.update({(-a[0], a[1], a[2]): (-b[0], b[1], b[2]) for a, b in list(L1.items())})
M = {}
for v in J['verts']:
    b = B[v['buf']]; p = tuple(v['p'])
    if b['lod'] == 0 and not b['sub'] and b['id'] == 0 and p in ((3, 42, 7), (-3, 42, 7)): M[v['id']] = [4 if p[0] > 0 else -4, 42, 8]
    if b['lod'] == 1 and p in L1: M[v['id']] = list(L1[p])
assert sum(1 for k in M if J['verts'][k]['p'][1] == 42) == 4, M
json.dump(M, open(sys.argv[2], 'w')); print(len(M), 'points moved')
