"""Render check: draw lists (painter order, every face with its transformed points) for many eyes and random
F0 / LOD / animation states, on the original and on a copy whose dead bytes are overwritten with 0xFF."""
import sys, os, random, math, json, struct
import shreach as S, shdyn as D, paint2
def drawlists(c, sig, succ, seeds, eyes):
    out = []
    for sd in seeds:
        rnd = random.Random(sd)
        choice = {}
        def pick(k):
            if k not in choice:
                if isinstance(k, tuple): choice[k] = rnd.random() < 0.5
                else:
                    opts = sorted(succ.get(k, ()))
                    choice[k] = rnd.choice(opts) if opts else None
            return choice[k]
        fr = rnd.randrange(64)
        for e in eyes:
            L = paint2.run(c, 0x0E, e, pick, fr)
            out.append([(tuple(tuple(round(x, 3) for x in v) for v in P), col, nrm, tex) for P, col, nrm, tex in L])
    return out
def eyes_for(n=36, dist=600):
    E = []
    for i in range(n):
        y = 2 * math.pi * i / n; pt = math.radians([-60, -20, 0, 20, 60][i % 5])
        E.append((dist * math.sin(y) * math.cos(pt), dist * math.sin(pt), dist * math.cos(y) * math.cos(pt)))
    return E
if __name__ == '__main__':
    for f in sys.argv[1:]:
        w, rel, stray, d, code = S.analyse(f); w.protect()
        c = bytes(w.c); f0s = sorted(p for p, n in w.ops.items() if n == 'F0')
        touched, succ, errs = D.run_blocks(c, w.sig, f0s, trials=40)
        sp = w.spans(); pc = bytearray(c)
        for a, b in sp: pc[a:b] = b'\xff' * (b - a)
        E = eyes_for(); seeds = range(12)
        A = drawlists(c, w.sig, succ, seeds, E); B = drawlists(bytes(pc), w.sig, succ, seeds, E)
        nf = sum(len(x) for x in A)
        same = A == B
        # also: does any draw list of the original read a dead byte? (face count must be > 0)
        print(f'{os.path.basename(f):12s} poisoned {sum(b-a for a,b in sp):6d} B; {len(E)} eyes x {len(seeds)} states: {nf} faces drawn; identical={same}', flush=True)
