"""pierce.py SH state: store faces vs body/gear faces and vs other stores (segment-triangle crossings)."""
import sys, json, subprocess, os, numpy as np, collections
FD = '/home/user/FAoutput/tools/shgen/ww2auto/flowdump.cjs'
sh, state = sys.argv[1], sys.argv[2]
ST = os.environ.get('ZST', '[null,null,null,["GAS",2],["AIM-9B",2],["MK-84",2]]')
def dump(st):
    env = dict(os.environ); env.pop('FD_STATIONS', None)
    if st: env['FD_STATIONS'] = st
    subprocess.run(['node', FD, sh, '/tmp/f100/st/p.json', state, '30', '-30'], check=True, env=env, stdout=subprocess.DEVNULL)
    return [f for f in json.load(open('/tmp/f100/st/p.json'))['faces'] if f['P'] and all(f['P'])]
key = lambda f: tuple(sorted(tuple(round(c, 2) for c in p) for p in f['P']))
A = dump(ST); base = collections.Counter(key(f) for f in dump(None))
store, body = [], []
for f in A:
    k = key(f)
    if base[k] > 0: base[k] -= 1; body.append(np.array(f['P'], float))
    else: store.append(np.array(f['P'], float))
def unit(P):
    c = P.mean(0); return (int(np.sign(c[0])), min((24, 34, 44), key=lambda s: abs(abs(c[0]) - s)))
def seg_tri(p, q, a, b, c):
    n = np.cross(b - a, c - a); nn = np.linalg.norm(n)
    if nn < 1e-9: return False
    dp, dq = (p - a) @ n / nn, (q - a) @ n / nn
    if dp * dq >= -1e-4 or abs(dp - dq) < 1e-9: return False
    x = p + (q - p) * (dp / (dp - dq))
    for u, v in ((a, b), (b, c), (c, a)):
        if np.cross(v - u, x - u) @ n < 1e-6 * nn: return False
    return True
def hit(P, Q):
    if (P.min(0) > Q.max(0) + .01).any() or (Q.min(0) > P.max(0) + .01).any(): return False
    for X, Y in ((P, Q), (Q, P)):
        for t in range(1, len(Y) - 1):
            for i in range(len(X)):
                if seg_tri(X[i], X[(i + 1) % len(X)], Y[0], Y[t], Y[t + 1]): return True
    return False
out = collections.Counter(); ex = {}
for i, P in enumerate(store):
    for Q in body:
        if hit(P, Q): out[('body', unit(P))] += 1; ex.setdefault(('body', unit(P)), (P.mean(0).round(1), Q.mean(0).round(1)))
    for Q in store[i + 1:]:
        if unit(P) != unit(Q) and hit(P, Q): out[('store', unit(P), unit(Q))] += 1; ex.setdefault(('store', unit(P), unit(Q)), (P.mean(0).round(1), Q.mean(0).round(1)))
print(state, 'store faces', len(store), 'body faces', len(body))
for k, v in out.items(): print('  PIERCE', k, v, 'e.g.', ex[k])
print('  total', sum(out.values()))
