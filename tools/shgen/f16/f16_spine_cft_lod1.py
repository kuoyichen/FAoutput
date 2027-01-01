#!/usr/bin/env python3
"""Medium-distance LOD (LOD 1) hint of the spine / CFTs for f16_spine_cft.py: vertex moves only (that LOD is a handful of
coarse faces, no room for new ones): S lifts the dorsal ridge (+-1, 14 / -10) to up 11, C lifts / widens the shoulder
point (+-6, 16, 5) -> (+-8, 16, 8).   usage: f16_spine_cft_lod1.py V.json MAP.json FLAGS"""
import json, os, sys
J = json.load(open(sys.argv[1])); flags = sys.argv[3]
B = {b['id']: b for b in J['bufs']}
M = {}
def mv(a, b):
    M[tuple(a)] = list(b); M[(-a[0], a[1], a[2])] = [-b[0], b[1], b[2]]
if 'S' in flags:
    mv((1, 14, 10), (1, 14, 11)); mv((1, -10, 9), (1, -10, 11))
if 'C' in flags:
    mv((6, 16, 5), (8, 16, 8))
M0 = {}
if 'S' in flags and int(os.environ.get('SPV', '4')) >= 2:      # LOD 0 body points under the spine base (Kuoyi's tune)
    M0 = {(-4, -21, 7): [-4, -21, 8], (5, -21, 7): [5, -21, 8]}
    if int(os.environ.get('SPV', '4')) >= 4:    # Kuoyi's 2nd tune: spine base x +-3 at fwd -21 / -48
        M0 = {(-4, -21, 7): [-3, -21, 8], (5, -21, 7): [3, -21, 8], (-4, -48, 6): [-3, -48, 6], (5, -48, 6): [3, -48, 6]}
out = {}; hit = set()
for v in J['verts']:
    if B[v['buf']]['lod'] == 0 and v['buf'] == 0 and tuple(v['p']) in M0:
        out[v['id']] = M0[tuple(v['p'])]; continue
    if B[v['buf']]['lod'] != 1: continue
    k = tuple(v['p'])
    if k in M: out[v['id']] = M[k]; hit.add(k)
print('LOD 1 points not found (left as is):', sorted(set(M) - hit))
json.dump(out, open(sys.argv[2], 'w')); print('LOD 1:', len(out), 'vertices moved')
