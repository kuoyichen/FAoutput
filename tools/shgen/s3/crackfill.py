#!/usr/bin/env python3
"""v7 (Kuoyi 2026-12-28 "主翼還有很多透空", tail holes): close the see-through cracks left by the E-2 morph + hand edits.
FA draws faces exactly as given, so where three edges that each belong to only ONE face form a triangle, the triangle
is a hole.  For every such open triangle (main LOD, body frame; not the wing-fold hinge plane x=+-45/46 or the
folding panels |x|>46, not slivers < 1 unit^2) a filler face is added, its corners traversing each edge opposite to
the face that owns it (so it faces the same way), colour/flags of that face but untextured.  Greedy smallest first,
each open edge used once.  Fillers are drawn right after one owning face: that face's bytes are copied into the dead
old-pod runs (0x1c10.. / 0x2763.., all `38` jumped by s3_engine; the run's first jump now spans the whole run) and
the face is replaced by `38` to its copy + fillers + `38` back.
usage: crackfill.py IN.SH OUT.SH"""
import json, os, struct, subprocess, sys, collections, itertools
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections
from f14_nose import face_bytes
RUNS = [0x1c10, 0x2763]
EYES = [[0, 300, 0], [0, -300, 0], [300, 0, 0], [-300, 0, 0], [0, 0, 300], [0, 0, -300], [200, 200, 200], [-200, -200, -200],
        [-200, 200, -200], [200, -200, 200], [200, 200, -200], [-200, -200, 200]]
# slits the triangle search can't see (an edge counted closed by a degenerate 2-point face, or the third edge on the
# hinge plane): the inner-wing leading-edge root on the left (0x8e7c / 0x8f6e / 0x2287 / 0x8eb0) and right (0x8d20)
EXTRA = [[(-46, 12, 6), (-10, 18, 8), (-6, 20, 8)], [(-46, 12, 6), (-6, 20, 8), (0, 20, 8)],
         [(-46, 12, 6), (-10, 22, 6), (-6, 24, 6)], [(-46, 12, 6), (-6, 24, 6), (-46, 15, 5)],
         [(8, 24, 4), (46, 15, 5), (46, 16, 5)]]
FILL_FL = 0x661                                     # flat single colour, normal + i8 plane point (wide idx added by face_bytes)

src, dst = sys.argv[1:3]
d = bytearray(open(src, 'rb').read())
pe, opt, secs = pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE'); ro = code['ro']
c = bytearray(d[ro:ro + code['vs']])
FF = json.loads(subprocess.run(['node', os.path.join(HERE, 'ff_idx.cjs'), src, json.dumps(EYES), '{"_PLgearDown":1}'],
                               capture_output=True, check=True).stdout)
U = {}
for L in FF:
    for f in L:
        if f['o'] not in U and all(f['p']): U[f['o']] = f
E = collections.Counter(); own = collections.defaultdict(list); slot = {}
for o, f in U.items():
    P = [tuple(q) for q in f['p']]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        if a == b: continue
        E[frozenset((a, b))] += 1; own[frozenset((a, b))].append((o, a, b))
        slot.setdefault((o, a), f['idx'][i])
op = {k for k, n in E.items() if n == 1}
adj = collections.defaultdict(set)
for k in op:
    a, b = tuple(k); adj[a].add(b); adj[b].add(a)
cand = set()
for a in adj:
    for b, cc in itertools.combinations(adj[a], 2):
        if cc in adj[b]: cand.add(frozenset((a, b, cc)))
def area(t):
    P = np.array(list(t), float); return np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) / 2
keep = []
for t in cand:
    xs = [abs(p[0]) for p in t]
    if area(t) < 1 or max(xs) > 46 or min(xs) >= 45: continue
    keep.append(t)
pts = {p for f in U.values() for p in map(tuple, f['p'])}
for t in EXTRA:
    if all(p in pts for p in t): keep.append(frozenset(t))
    else: print('  EXTRA skipped (vertex gone):', t)
EX = {frozenset(t) for t in EXTRA}
used = set(); fill = []
for t in sorted(keep, key=lambda t: (t not in EX, area(t))):
    es = [frozenset(e) for e in itertools.combinations(t, 2)]
    if t not in EX and any(e in used for e in es): continue
    used |= set(es)
    # orientation: reverse of the owning faces' traversal (majority)
    tl = list(t); votes = 0
    for e in es:
        if e not in own: continue
        o, a, b = own[e][0]
        i, j = tl.index(a), tl.index(b)
        votes += 1 if (j - i) % 3 == 1 else -1        # owner goes a->b in our order: we must go b->a -> flip
    if votes > 0: tl = tl[::-1]
    owners = [own[e][0][0] for e in es if e in own]
    anchor = min(owners)                               # stock/main-tree face first
    af = U[anchor]
    sl = []
    for p in tl:
        s = next((slot[(o, p)] for o in owners + list(U) if (o, p) in slot), None); sl.append(s)
    fill.append((anchor, tl, sl, af['col']))
    print(f'  fill {[tuple(p) for p in tl]} area {area(t):.1f} after {anchor:#x} col {af["col"]}')
# group by anchor, place in the dead runs
by = collections.defaultdict(list)
for a, tl, sl, col in fill: by[a].append(face_bytes(FILL_FL, col, sl, tl))
runs = []
for st in RUNS:
    p = st
    while c[p] == 0x38:
        q = p + 3 + struct.unpack_from('<h', c, p + 1)[0]
        if q <= p: break
        p = q
    c[st:st + 3] = b'\x38' + struct.pack('<h', p - (st + 3))
    runs.append([st + 3, p])
n = 0
for a, fbs in sorted(by.items()):
    end = U[a]['end']; L = end - a
    blk = bytes(c[a:end]) + b''.join(fbs)
    r = next(r for r in runs if r[1] - r[0] >= len(blk) + 3 and abs(r[0] - a) < 32000)
    o = r[0]; c[o:o + len(blk)] = blk; o2 = o + len(blk)
    c[o2:o2 + 3] = b'\x38' + struct.pack('<h', end - (o2 + 3))
    c[a:a + 3] = b'\x38' + struct.pack('<h', o - (a + 3))
    r[0] = o2 + 3; n += len(fbs)
d[ro:ro + code['vs']] = c
open(dst, 'wb').write(d)
print(f'{dst}: {n} crack fillers after {len(by)} faces, dead run room left {[r[1] - r[0] for r in runs]}')
