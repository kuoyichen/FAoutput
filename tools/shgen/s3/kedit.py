#!/usr/bin/env python3
"""Kuoyi's hand edits of S3VIK_1 (S3VIK_edited.SH, 2026-12-27: shorter nose, lower/narrower canopy edges, tail cone -7,
stab +4, fin +7, wingtip chord) carried into the build.  kedit.json = {"x,y,z": [x,y,z]} old -> new main-LOD positions
(made once by `kedit.py make S3VIK_1v.json S3VIK_editedv.json kedit.json` from vexp dumps).
Apply: kedit.py apply s1v.json map.json [kedit2.json]  -> main-LOD points at an edited position move exactly; LOD1/LOD2 points move by
the inverse-distance mean displacement of the 4 nearest main-LOD points (moved or not).  C4 part buffers are untouched."""
import json, sys, math
if sys.argv[1] == 'make':
    a = json.load(open(sys.argv[2])); b = json.load(open(sys.argv[3])); B = {v['id']: v['p'] for v in b['verts']}
    D = {}
    for v in a['verts']:
        if a['bufs'][v['buf']]['lod'] == 0 and v['p'] != B[v['id']]:
            k = ','.join(map(str, v['p'])); assert D.get(k, B[v['id']]) == B[v['id']], k; D[k] = B[v['id']]
    json.dump(D, open(sys.argv[4], 'w'), indent=0); print(len(D), 'edited positions'); sys.exit()
import os
KJ = sys.argv[4] if len(sys.argv) > 4 else 'kedit.json'   # v7: kedit2.json = his 2nd edit (S3VIK_6 -> canopy 2 lower)
D = {tuple(map(int, k.split(','))): v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), KJ))).items()}
m = json.load(open(sys.argv[2])); M = json.load(open(sys.argv[3]))
lod = {v['id']: m['bufs'][v['buf']]['lod'] for v in m['verts']}
part = {v['id'] for v in m['verts'] if m['bufs'][v['buf']]['id'] in (9, 10, 11)}
L0 = list({tuple(M[str(i)]) for i in M if lod[int(i)] == 0 and int(i) not in part})
n0 = n1 = 0
for i, p in M.items():
    i = int(i); t = tuple(p)
    if i in part: continue
    if lod[i] == 0:
        if t in D: M[str(i)] = list(D[t]); n0 += 1
        continue
    if t in D: M[str(i)] = list(D[t]); n1 += 1; continue
    near = sorted(L0, key=lambda q: (q[0]-t[0])**2 + (q[1]-t[1])**2 + (q[2]-t[2])**2)[:4]
    ws = [1 / (math.dist(q, t) + 0.5) for q in near]
    dd = [sum(w * ((D[q][k] - q[k]) if q in D else 0) for q, w in zip(near, ws)) / sum(ws) for k in range(3)]
    if any(abs(c) >= 0.5 for c in dd): M[str(i)] = [round(t[k] + dd[k]) for k in range(3)]; n1 += 1
json.dump(M, open(sys.argv[3], 'w')); print('kedit:', n0, 'main-LOD points,', n1, 'far-LOD points moved')
