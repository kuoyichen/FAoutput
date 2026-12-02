#!/usr/bin/env python3
"""Draw-order check (painter's order, no z-buffer): for 90 eyes, every stabilator face's order against every other
face must be the same in the original and the new SH.  Stab faces = faces whose points all sit in the box of the
stabilator vertex set (main LOD).  Usage: order_check.py ORIG.SH NEW.SH R1,R2,..:L1,L2,.."""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools')); sys.path.insert(0, HERE)
import shreach as S, shdyn as D, paint2, poison
import f18_ctlsurf as M

def prep(f):
    w, rel, stray, d, code = S.analyse(f); c = bytes(w.c); f0s = sorted(p for p, n in w.ops.items() if n == 'F0')
    touched, succ, errs = D.run_blocks(c, w.sig, f0s, trials=40); return c, succ

def seq(c, succ, eye, box):
    def pick(k):
        if isinstance(k, tuple): return False
        o = sorted(succ.get(k, ())); return o[0] if o else None
    L = []
    for P, col, nrm, tex in paint2.run(c, 0x0E, eye, pick, 0):
        st = all(any(all(b[0][j] - 1 <= p[j] <= b[1][j] + 1 for j in range(3)) for b in box) for p in P)
        L.append((st, tuple(sorted(tuple(round(v) for v in p) for p in P))))
    return L

orig, new, sets = sys.argv[1:4]
r, l = sets.split(':')
d = open(orig, 'rb').read(); pt = M.f22_cs.Patch(d); o = M.main_buf(pt.c)
box = []
for side in (r, l):
    V = [(lambda v: (v[0], v[2], v[1]))(struct.unpack_from('<hhh', pt.c, o + 6 + 6 * int(i))) for i in side.split(',')]
    box.append((tuple(min(v[j] for v in V) for j in range(3)), tuple(max(v[j] for v in V) for j in range(3))))
A = prep(orig); B = prep(new)
E_ = poison.eyes_for(72) + [(x, y, z) for x in (-300, 0, 300) for y in (-200, 0, 200) for z in (-500, 500)]
bad = tot = ns = 0
for e in E_:
    a = seq(*A, e, box); b = seq(*B, e, box)
    ka = [k for _, k in a]; kb = [k for _, k in b]; common = set(ka) & set(kb)
    pa = {k: i for i, k in enumerate(ka)}; pb = {k: i for i, k in enumerate(kb)}
    ns += sum(s for s, _ in a) != sum(s for s, _ in b)
    for st, k in a:
        if not st or k not in pb: continue
        for k2 in common:
            if k2 == k: continue
            tot += 1; bad += (pa[k2] > pa[k]) != (pb[k2] > pb[k])
print(os.path.basename(new), 'box', box, 'eyes', len(E_), 'stab face count differs', ns, 'pairs', tot, 'flipped', bad)
sys.exit(1 if bad or not tot else 0)
