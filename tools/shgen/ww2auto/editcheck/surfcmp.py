#!/usr/bin/env python3
"""surfcmp.py OLD.SH NEW.SH [state]   (2026-12-17, WWII flaps; method of the Korean-jet flap batch)
rest_same's height maps give false diffs on near-flat wings and big planes (painter-order / coplanar faces), so judge
"same at rest" by geometry: every vertex of a NEW drawn face must lie on an OLD drawn surface (off-surface > TOL = bend
or bulge) and vice versa (OLD vertex not on NEW surface = notch), and NEW must not have open edges (edge used by one face)
that OLD did not have (= crack).  Faces = union of 10 flowdump views, as rest_same."""
import sys, os, json, subprocess, numpy as np
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TMP = '/tmp/surfcmp_%d.json' % os.getpid()
TOL = float(os.environ.get('SC_TOL', '0.6'))
def faces(sh, st):
    F = {}
    for az, el in [(0,89),(0,-89),(90,0),(270,0),(0,0),(180,0),(45,40),(225,-40),(135,40),(315,-40)]:
        subprocess.run(['node', H+'/flowdump.cjs', sh, TMP, st, str(az), str(el)], check=True, capture_output=True)
        for f in json.load(open(TMP))['faces']:
            P = tuple(tuple(p) for p in f['P'])
            if len(set(P)) >= 3: F[tuple(sorted(P))] = P
    return list(F.values())
def tris(Fs):
    return np.array([[P[0], P[i], P[i+1]] for P in Fs for i in range(1, len(P)-1)], float)
def ptri(p, T):  # distance from points p (n,3) to triangles T (m,3,3): min over m
    best = np.full(len(p), 1e9)
    for t in T:
        a, b, c = t; ab, ac, ap = b-a, c-a, p-a
        n = np.cross(ab, ac); nn = np.dot(n, n)
        if nn < 1e-12: continue
        d = ap @ n / np.sqrt(nn); q = p - np.outer(ap @ n / nn, n)
        # barycentric of projection
        v0, v1, v2 = ab, ac, q-a
        d00, d01, d11 = v0@v0, v0@v1, v1@v1; d20, d21 = v2@v0, v2@v1; den = d00*d11-d01*d01
        v = (d11*d20-d01*d21)/den; w = (d00*d21-d01*d20)/den; u = 1-v-w
        inside = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6)
        dist = np.where(inside, np.abs(d), 1e9)
        for e0, e1 in ((a, b), (b, c), (c, a)):  # edge distance
            e = e1-e0; tt = np.clip((p-e0) @ e / (e@e), 0, 1); dist = np.minimum(dist, np.linalg.norm(p-(e0+np.outer(tt, e)), axis=1))
        best = np.minimum(best, dist)
    return best
def open_edges(Fs):
    from collections import Counter
    C = Counter()
    for P in Fs:
        for i in range(len(P)):
            a, b = P[i], P[(i+1) % len(P)]
            if a != b: C[tuple(sorted((a, b)))] += 1
    return {e for e, k in C.items() if k == 1}
o, n = sys.argv[1], sys.argv[2]; st = sys.argv[3] if len(sys.argv) > 3 else 'flight'
FO, FN = faces(o, st), faces(n, st); TO, TN = tris(FO), tris(FN)
VN = np.unique(np.array([p for P in FN for p in P], float), axis=0); VO = np.unique(np.array([p for P in FO for p in P], float), axis=0)
dn = ptri(VN, TO); do = ptri(VO, TN)
bn = VN[dn > TOL]; bo = VO[do > TOL]
eo, en = open_edges(FO), open_edges(FN)
# a new open edge only counts if it is not lying on an old open edge line (BSP splits of an old silhouette edge are fine)
newopen = [e for e in en - eo if ptri(np.array(e, float), TO).max() > TOL or True]
newopen = [e for e in newopen if not all(any(np.linalg.norm(np.cross(np.array(q)-np.array(a), np.array(b)-np.array(a))) / max(1e-9, np.linalg.norm(np.array(b)-np.array(a))) < 0.3 for a, b in eo) for q in e)]
print(f'faces {len(FO)} -> {len(FN)}; new verts off old surface {len(bn)} (max {dn.max():.2f}); old verts off new surface {len(bo)} (max {do.max():.2f}); new open edges {len(newopen)}')
for p in bn[:6]: print('   off', p.tolist())
for p in bo[:6]: print('   gone', p.tolist())
for e in newopen[:6]: print('   open', e)
print('SURF', len(bn)+len(bo)+len(newopen))
