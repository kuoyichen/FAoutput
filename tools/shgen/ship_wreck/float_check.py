#!/usr/bin/env python3
"""浮空零件檢查（Kuoyi 2026-12-15）：SH 高 LOD 的面按共用頂點分成零件，算每個小零件到其他幾何的最近距離。
用法：python3 float_check.py X.SH [...]；列出距離 > 1.0（SH 單位）的零件。"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'invincible'))
from sh_view import load, run

def pt_tri(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0: return np.linalg.norm(ap)
    bp = p - b; d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3: return np.linalg.norm(bp)
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: return np.linalg.norm(p - (a + ab * d1 / (d1 - d3)))
    cp = p - c; d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6: return np.linalg.norm(cp)
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: return np.linalg.norm(p - (a + ac * d2 / (d2 - d6)))
    va = d3 * d6 - d5 * d4
    if va <= 0 and d4 - d3 >= 0 and d5 - d6 >= 0:
        return np.linalg.norm(p - (b + (c - b) * (d4 - d3) / ((d4 - d3) + (d5 - d6))))
    n = np.cross(ab, ac); n /= np.linalg.norm(n) + 1e-12
    return abs(ap @ n)

def check(path, lim=1.0):
    c = load(path)
    for st in (0x7c, 0x5a):
        try: fs = run(c, (-900, 300, 200), st); break
        except Exception: fs = []
    polys = [np.array(f[0], float) for f in fs if len(f[0]) >= 3]
    # 頂點座標合併 → 零件
    key = {}
    par = list(range(len(polys)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i, P in enumerate(polys):
        for v in P:
            k = tuple(np.round(v).astype(int))
            if k in key: par[find(i)] = find(key[k])
            else: key[k] = i
    comp = {}
    for i in range(len(polys)): comp.setdefault(find(i), []).append(i)
    big = max(comp.values(), key=len)
    tris = [(P[0], P[k], P[k + 1], ci) for ci, ids in comp.items() for i in ids for P in [polys[i]] for k in range(1, len(P) - 1)]
    out = []
    for ci, ids in comp.items():
        if len(ids) > len(big) // 3: continue
        V = np.unique(np.vstack([polys[i] for i in ids]), axis=0)
        lo, hi = V.min(0) - 30, V.max(0) + 30
        cand = [t for t in tris if t[3] != ci and (np.minimum(np.minimum(t[0], t[1]), t[2]) < hi).all() and (np.maximum(np.maximum(t[0], t[1]), t[2]) > lo).all()]
        d = min((pt_tri(p, a, b, cc) for p in V for a, b, cc, _ in cand), default=99)
        if d > lim:                                   # 反過來：別的零件頂點到這個零件的面（邊貼在面中間的情形）
            mine = [t for t in tris if t[3] == ci]
            W = [p for t in cand for p in t[:3]]
            d = min([d] + [pt_tri(p, a, b, cc) for p in W for a, b, cc, _ in mine])
        if d > lim:
            cen = V.mean(0)
            out.append((round(d, 1), len(ids), np.round(cen).astype(int).tolist()))
    return out

if __name__ == '__main__':
    for p in sys.argv[1:]:
        r = check(p)
        print(os.path.basename(p), 'floating parts:', len(r))
        for d, n, cen in sorted(r, reverse=True)[:12]: print('   gap %.1f  faces %d  at (x,y,z raw) %s' % (d, n, cen))
