import os
import sys, struct, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
import shreach as S, shdyn as D, paint2, poison as P
A, B = sys.argv[1:3]
def load(f):
    d, secs, code, c = S.load(f); return bytes(c), c.find(S.SIG)
ca, sa = load(A); cb, sb = load(B)
def f0s(c, sig):
    full, rel, stray, _, _ = S.analyse(A if c is ca else B)
    return sorted(p for p, n in full.ops.items() if n == 'F0')
fa = f0s(ca, sa); fb = f0s(cb, sb)
_, succA, _ = D.run_blocks(ca, sa, fa, trials=60)
_, succB, _ = D.run_blocks(cb, sb, fb, trials=60)
new = [p for p in fb if p not in fa]
print('new F0s', [hex(p) for p in new], {hex(p): [hex(x) for x in succB.get(p, ())] for p in new})
E = P.eyes_for(36)
def faces(c, succ, extra, seed):
    rnd = random.Random(seed); ch = {}
    def pick(k):
        if k in extra: return sorted(extra[k])[0]
        if k not in ch:
            if isinstance(k, tuple): ch[k] = rnd.random() < 0.5
            else:
                o = sorted(succ.get(k, ())) if k not in extra else sorted(extra[k])
                ch[k] = rnd.choice(o) if o else None
        return ch[k]
    fr = rnd.randrange(64); out = []
    for e in E:
        L = paint2.run(c, 0x0E, e, pick, fr)
        out.append(sorted((tuple(tuple(round(x, 2) for x in v) for v in Pp), col) for Pp, col, nrm, tex in L))
    return out
ok = True; nf = 0
for sd in range(12):
    # old F0s: same choices in both files (succ from A); new hooks: their emulated successor
    x = faces(ca, succA, {}, sd); y = faces(cb, succA, {p: succB[p] for p in new}, sd)
    nf += sum(map(len, x))
    if x != y:
        ok = False
        for i, (p, q) in enumerate(zip(x, y)):
            if p != q: print('diff eye', i, len(p), len(q), set(p) ^ set(q) and list(set(p) ^ set(q))[:3]); break
print('faces', nf, 'same face sets at pitch 0:', ok)
