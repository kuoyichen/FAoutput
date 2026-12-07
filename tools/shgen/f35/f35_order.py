#!/usr/bin/env python3
"""F35A_14: rebuild the main-LOD draw order (FA paints in tree order, no z-buffer).

The Yak-141 tree no longer fits the reshaped F-35 (mid wing, new back, tails, nozzle, Kuoyi's hand edits), so the
painter showed far faces over near ones ("the tailplanes cut through the flaps, holes behind the cockpit and by
the nozzle").  This pass flattens everything the old tree draws into faces, keeps the animated pieces as objects
with a bounding box (3 gear legs, 4 flap parts, the weapon bay), and compiles a fresh painter tree with
glb2sh/bsp.py (occlusion graph, topological order, 06 plane nodes only where faces form a cycle).  The model's
root (inside the afterburner block) is pointed at the new tree; the old tree stays in the file but is unused.

  * vertices: main LOD slots 0..315 stay; every other vertex (back/blend block, EOTS, ...) and every split vertex
    gets a slot in FREE_SLOTS and one 82 load at the start of the new tree, with its F6 shade record
  * faces keep their flags, colour, stored normal and UVs; split pieces get interpolated UVs and a new plane point
  * gear legs: the chained gear F0s are cut into three callable units (their `push next leg` -> a shared 00 00)
"""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'glb2sh')):
    if p not in sys.path: sys.path.insert(0, p)
import bsp
from bsp import Face, Obj, Order
from sh_subdivide import parse_face, insert_blocks

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
PACK = True                     # F35A_34: lay the new tree into the old tree's dead bytes (pack_holes)
NMAIN = 316
FREE_SLOTS = list(range(684, 800)) + list(range(832, 900)) + list(range(316, 460))   # 368..387 = the old flap parts (hooked)
if os.environ.get('F35_LOWSLOTS'):   # test: keep every new vertex below 788
    FREE_SLOTS = list(range(684, 788)) + list(range(316, 368)) + list(range(388, 460))
GEAR_LEGS = [(0x33D3, 0x3420), (0x3420, 0x3470), (0x3470, 0x34CC)]       # [start, old join) per leg
GEAR_END = 0x34CC
FLAP_UNITS = [(0x35CA, 0x35F2), (0x386B, 0x3893), (0x39C7, 0x39EF), (0x3B26, 0x3B4E)]
bsp.EPS = float(os.environ.get('F35_EPS', '1.5'))


COPLANAR = 0.3
DECAL_ON = {}
FACE_HOOK = None      # F -> F (changed) or None (dropped), applied to the collected faces
WRAP = []             # F35C wing fold: [(normal (x, fwd, up), point (x, fwd, up), ('call', block))]: the tree is wrapped
                      # in a plane node per entry (eye on the normal's side: tree, then the object; else the other way)
EXTRA_FACES = []      # F35A_24: hole fillers [(points (x, fwd, up), colour, flags, outward hint (x, fwd, up))]
MINC = int(os.environ.get('F35_MINC', '0'))       # cycles smaller than this are not split
NOCUT = os.environ.get('F35_NOCUT', '1') == '1'     # faces are never cut: a straddling face goes whole to its larger side
SMAX = int(os.environ.get('F35_SMAX', '1000'))     # most faces a node may cut; above it the cycle is drawn in a best-effort order


def area(e):
    if not isinstance(e, Face): return 200.0
    P = e.P; n = np.zeros(3)
    for k in range(len(P)): n += np.cross(P[k], P[(k + 1) % len(P)])
    return np.linalg.norm(n) / 2 + 1e-3


def fas_order(els, E, comp):
    """draw order for a cycle that is not split: greedy feedback-arc-set (Eades), edges weighted by the smaller
    area, so the fewest / smallest occlusions come out wrong.  E[i] = j's that i must be drawn after."""
    rem = set(comp); A = {v: area(els[v]) for v in comp}
    out_ = {v: {w for w in E[v] if w in rem} for v in comp}
    in_ = {v: set() for v in comp}
    for v in comp:
        for w in out_[v]: in_[w].add(v)
    front, back = [], []
    w8 = lambda a, b: min(A[a], A[b])
    while rem:
        moved = True
        while moved:
            moved = False
            for v in list(rem):
                if not out_[v]: front.append(v)
                elif not in_[v]: back.append(v)
                else: continue
                rem.discard(v); moved = True
                for w in in_[v]: out_[w].discard(v)
                for w in out_[v]: in_[w].discard(v)
        if not rem: break
        v = max(rem, key=lambda v: sum(w8(v, w) for w in in_[v]) - sum(w8(v, w) for w in out_[v]))
        front.append(v); rem.discard(v)
        for w in in_[v]: out_[w].discard(v)
        for w in out_[v]: in_[w].discard(v)
    return [els[v] for v in front + back[::-1]]


def side_strict(f, n, d):
    """like Face.side, but 'C' (drawn with the node) only for faces really on the plane; a face within EPS of it
    on one side goes to that side (EPS was lumping a wall standing on the tailplane in with the tailplane)"""
    v = f.P @ n - d
    if (np.abs(v) <= COPLANAR).all(): return 'C'
    if (v >= -bsp.EPS).all() and (v > COPLANAR).any() and not (v < -COPLANAR).any(): return 'F'
    if (v <= bsp.EPS).all() and (v < -COPLANAR).any() and not (v > COPLANAR).any(): return 'B'
    if (v >= -COPLANAR).all(): return 'F'
    if (v <= COPLANAR).all(): return 'B'
    return 'S'


class DeepOrder(Order):
    MAXD = 60

    def split(s, f, n, d):
        """Builder.split with the strict on-plane tolerance (matches side_strict)"""
        old = bsp.EPS; bsp.EPS = COPLANAR
        try: return Order.split(s, f, n, d)
        finally: bsp.EPS = old

    def build(s, faces, objs, depth=0):
        faces = [f for f in faces if f is not None]
        els = faces + objs
        if not els: return ('leaf', [], [])
        E = bsp.occl_graph(els)
        for i, a in enumerate(els):           # a decal lying on a face is drawn after it, from both sides
            on = DECAL_ON.get(id(a))
            if not on: continue
            for j, b in enumerate(els):
                if id(b) in on: E[i].add(j); E[j].discard(i)
        comps = bsp.sccs(E)
        big = [c for c in comps if len(c) > 1]
        key = lambda v: els[v].d if isinstance(els[v], Face) else -1e9
        flat = lambda: ('list', [e for c in comps for e in (fas_order(els, E, c) if len(c) > 1 else [els[c[0]]])])
        if not big or depth > s.MAXD: return flat()
        comp = max(big, key=len)
        if len(comp) < MINC: return flat()
        cf = [els[v] for v in comp if isinstance(els[v], Face)]
        co = [els[v] for v in comp if not isinstance(els[v], Face)]
        best = None
        planes = [(f.n, f.d) for f in cf]
        for o in co:
            for ax in range(3):
                for val in (o.lo[ax], o.hi[ax]):
                    n = np.zeros(3); n[ax] = 1; planes.append((n, val))
        if NOCUT:
            cset = set(comp)
            for n, d in planes:
                wrong = 0.0; fr = bk = 0; ok = [False, False]
                for v, f in enumerate(els):
                    if isinstance(f, Face):
                        k = side_strict(f, n, d)
                        if k == 'S':
                            x = f.P @ n - d; pos, neg = np.clip(x, 0, None).sum(), -np.clip(x, None, 0).sum()
                            wrong += area(f) * min(pos, neg) / (pos + neg); k = 'F' if pos >= neg else 'B'
                    else:
                        k = f.side(n, d)
                        if k == 'S': wrong += 1000; k = 'F' if np.dot((f.lo + f.hi) / 2, n) - d >= 0 else 'B'
                        elif k == 'C': k = 'F' if np.dot((f.lo + f.hi) / 2, n) - d >= 0 else 'B'   # as the split below does
                    fr += k == 'F'; bk += k == 'B'
                    if v in cset:
                        if k in 'FC': ok[0] = True
                        if k in 'BC': ok[1] = True
                        if k == 'C': ok = [True, True]
                if not all(ok): continue
                score = wrong + abs(fr - bk) * 0.02
                if best is None or score < best[0]: best = (score, n, d)
            planes = []
        for n, d in planes:
            sp = fr = bk = 0
            for f in faces:
                k = f.side(n, d); sp += k == 'S'; fr += k == 'F'; bk += k == 'B'
            ost = sum(o.side(n, d) == 'S' for o in objs)
            cs = [side_strict(els[v], n, d) if isinstance(els[v], Face) else els[v].side(n, d) for v in comp]
            if not (any(k in 'FS' for k in cs) and any(k in 'BS' for k in cs)) and not any(k == 'C' for k in cs): continue
            score = sp * 10 + ost * 1000 + abs(fr - bk) * 0.05
            if best is None or score < best[0]: best = (score, n, d)
        if best is None or (not NOCUT and best[0] >= SMAX * 10): return flat()
        _, n, d = best
        F, B, coF, coB = [], [], [], []
        for f in faces:
            k = side_strict(f, n, d)
            if k == 'F': F.append(f)
            elif k == 'B': B.append(f)
            elif k == 'C': (coF if np.dot(f.n, n) > 0 else coB).append(f)
            elif NOCUT:                  # no new vertices: the face goes whole to the side holding most of it
                v = f.P @ n - d
                (F if np.clip(v, 0, None).sum() >= -np.clip(v, None, 0).sum() else B).append(f)
            else:
                a, b = s.split(f, n, d)
                if a: F.append(a)
                if b: B.append(b)
        OF, OB = [], []
        for o in objs:
            k = o.side(n, d)
            if k == 'F': OF.append(o)
            elif k == 'B': OB.append(o)
            else: (OF if np.dot((o.lo + o.hi) / 2, n) - d >= 0 else OB).append(o)
        if not coF and not coB and (not (B or OB) or not (F or OF)): return flat()
        return ('node', n, d, s.build(B, OB, depth + 1), s.build(F, OF, depth + 1), coF, coB)


def collect(c, model):
    """Flatten the old tree from `model`: static faces (with the vertex coordinates current when drawn), F6 records,
    and the call targets of animated units.  Coordinates are file order (x, fwd, up)."""
    h = lambda p: struct.unpack_from('<h', c, p)[0]
    vt = {}
    n, t = struct.unpack_from('<HH', c, 0x81 + 2)
    for i in range(n): vt[t // 8 + i] = struct.unpack_from('<3h', c, 0x81 + 6 + 6 * i)
    faces, f6, calls, seen = [], {}, [], set()
    unit_at = {s: e for s, e in GEAR_LEGS + FLAP_UNITS}

    def seq(p, depth=0):
        assert depth < 80
        for _ in range(50000):
            op = c[p]
            if (op == 0 and c[p + 1] == 0) or op == 0x1E: return
            if p in unit_at:
                if ('unit', p) not in seen: seen.add(('unit', p)); calls.append(('unit', p))
                p = unit_at[p]
                continue
            if op == 0x82 and c[p + 1] == 0:
                n, t = struct.unpack_from('<HH', c, p + 2)
                for i in range(n): vt[t // 8 + i] = struct.unpack_from('<3h', c, p + 6 + 6 * i)
                p += 6 + 6 * n
            elif op == 0xF6:
                f6[struct.unpack_from('<H', c, p + 1)[0]] = bytes(c[p + 3:p + 7]); p += 7
            elif op == 0xFC:
                F = parse_face(c, p)
                if p not in seen:
                    seen.add(p)
                    faces.append(dict(o=p, fl=F['fl'], col=F['col'], idx=list(F['idx']), uv=F['uv'],
                                      P=[tuple(vt[i]) for i in F['idx']], nrm=struct.unpack_from('<3h', c, p + 5) if F['fl'] & 0x60 else None,
                                      ptb=bytes(c[p + 11:p + (14 if F['fl'] & 0x200 else 17)]) if F['fl'] & 0x60 else b''))
                p = F['end']
            elif op == 0x06 and c[p + 1] == 0:
                seq(p + 16 + h(p + 14), depth + 1); seq(p + 18 + h(p + 16), depth + 1); p += 18
            elif op in (0x0C, 0x0E, 0x10) and c[p + 1] == 0:
                seq(p + 12 + h(p + 10), depth + 1); seq(p + 14 + h(p + 12), depth + 1); p += 14
            elif op == 0x6C and c[p + 1] == 0:
                seq(p + 8 + h(p + 6), depth + 1); seq(p + 10 + h(p + 8), depth + 1); p += 10
            elif op == 0x12 and c[p + 1] == 0:
                tgt = p + 4 + h(p + 2)
                if c[tgt] == 0xF0:                          # animated block (weapon bay): an object
                    if ('call', tgt) not in seen: seen.add(('call', tgt)); calls.append(('call', tgt))
                else: seq(tgt, depth + 1)
                p += 4
            elif op == 0x38: p = p + 3 + h(p + 1)
            elif op == 0x48 and c[p + 1] == 0: p = p + 4 + h(p + 2)
            elif op in (0xD0, 0xE0) and c[p + 1] == 0: p += 4   # D0 = wingtip trail, put back by add_order
            elif op == 0xE2 and c[p + 1] == 0: p += 16          # texture select (always _f35a.PIC here)
            else:
                raise RuntimeError(f'unhandled op {op:#x} at {p:#x}')
    seq(model)
    return faces, f6, calls, vt


def dead_spans(c, model, units, keep=()):
    """Bytes reached only by walking the old painter tree from `model` (units [s,e) are skipped, not marked)."""
    h = lambda p: struct.unpack_from('<h', c, p)[0]
    unit_at = dict(units); mark = bytearray(len(c)); seen = set()
    def m(a, b):
        for i in range(a, b): mark[i] = 1
    def seq(p, depth=0):
        assert depth < 80
        while True:
            if p in seen: return
            seen.add(p)
            op = c[p]
            if op == 0 and c[p + 1] == 0: m(p, p + 2); return
            if op == 0x1E: m(p, p + 1); return
            if p in unit_at: p = unit_at[p]; continue
            if op == 0x82 and c[p + 1] == 0:
                n = struct.unpack_from('<H', c, p + 2)[0]; m(p, p + 6 + 6 * n); p += 6 + 6 * n
            elif op == 0xF6: m(p, p + 7); p += 7
            elif op == 0xFC:
                e = parse_face(c, p)['end']; m(p, e); p = e
            elif op == 0x06 and c[p + 1] == 0:
                m(p, p + 18); seq(p + 16 + h(p + 14), depth + 1); seq(p + 18 + h(p + 16), depth + 1); p += 18
            elif op in (0x0C, 0x0E, 0x10) and c[p + 1] == 0:
                m(p, p + 14); seq(p + 12 + h(p + 10), depth + 1); seq(p + 14 + h(p + 12), depth + 1); p += 14
            elif op == 0x6C and c[p + 1] == 0:
                m(p, p + 10); seq(p + 8 + h(p + 6), depth + 1); seq(p + 10 + h(p + 8), depth + 1); p += 10
            elif op == 0x12 and c[p + 1] == 0:
                m(p, p + 4); tgt = p + 4 + h(p + 2)
                if c[tgt] != 0xF0: seq(tgt, depth + 1)
                p += 4
            elif op == 0x38:
                m(p, p + 3); q = p + 3 + h(p + 1)
                if p + 3 < q < p + 80 and all(x == 0x1E for x in c[p + 3:q]): m(p + 3, q)
                p = q
            elif op == 0x48 and c[p + 1] == 0: m(p, p + 4); p = p + 4 + h(p + 2)
            elif op in (0xD0, 0xE0) and c[p + 1] == 0: m(p, p + 4); p += 4
            elif op == 0xE2 and c[p + 1] == 0: m(p, p + 16); p += 16
            else: raise RuntimeError(f'op {op:#x} at {p:#x}')
    seq(model)
    for s, e in list(units) + list(keep):
        for i in range(s, e): mark[i] = 0
    spans = []; i = 0
    while i < len(c):
        if mark[i]:
            j = i
            while j < len(c) and mark[j]: j += 1
            spans.append((i, j)); i = j
        else: i += 1
    return spans

def pack_holes(out, tail, holes, log=print, targets=None):
    """F35A_34: lay the linear tree block `out` (built for address `tail`: header, `38` skip, trampolines, tree)
    into the dead holes of the old tree instead of appending it.  The block is cut into ops; each rel16 is kept as a
    reference to an op (or, for a trampoline, to its absolute target) and refilled at the new addresses.  A `38`
    link joins two holes where the flow falls through.  What does not fit goes back to the tail.
    Returns (patches [(addr, bytes)], entry address, tail bytes)."""
    h = lambda p: struct.unpack_from('<h', out, p)[0]
    items = []                                     # [offset, size, refs [(at, base, target), ...], falls through]
    p = 0
    while out[p] in (0x82, 0xF6):
        n = 6 + 6 * struct.unpack_from('<H', out, p + 2)[0] if out[p] == 0x82 else 7
        items.append([p, n, [], True]); p += n
    assert out[p] == 0x38; tr0 = p + 3; tr1 = tr0 + h(p + 1)
    hdr_end = p; tramps = []
    for k, q in enumerate(range(tr0, tr1, 3)):     # F35A_46: absolute targets given (they may be > 32K from the tail)
        tramps.append([q, 3, [(1, 3, ('abs', targets[k] if targets else tail + q + 3 + h(q + 1)))], False])
    p = tr1
    while p < len(out):
        op = out[p]
        if op == 0x06: items.append([p, 18, [(14, 16, p + 16 + h(p + 14)), (16, 18, p + 18 + h(p + 16))], True]); p += 18
        elif op == 0x38: items.append([p, 3, [(1, 3, p + 3 + h(p + 1))], False]); p += 3
        elif op == 0x12: items.append([p, 4, [(2, 4, p + 4 + h(p + 2))], True]); p += 4
        elif op == 0x00: items.append([p, 2, [], False]); p += 2
        elif op == 0xD0: items.append([p, 4, [], True]); p += 4
        elif op == 0xFC: e = parse_face(out, p)['end']; items.append([p, e - p, [], True]); p = e
        else: raise RuntimeError(f'pack: op {op:#x} at block +{p:#x}')
    assert p == len(out)
    stream = tramps + items                        # trampolines first: they go into the first (highest) hole
    addr = {}; holes = sorted(holes, key=lambda ab: -ab[0]); hi = 0; cur = holes[0][0] if holes else None
    links = []; rest = []
    for k, it in enumerate(stream):
        n = it[1]; last = k == len(stream) - 1
        while cur is not None:
            room = holes[hi][1] - cur
            if n + (0 if last else 3) <= room: break
            hi += 1; nxt = holes[hi][0] if hi < len(holes) else None
            if k and stream[k - 1][3] and it is not items[0]:
                links.append((cur, nxt))                       # flow continues in the next hole (or the tail)
            cur = nxt
        if cur is None: rest.append(it); continue
        addr[it[0]] = cur; cur += n
    tb = bytearray()
    for it in rest: addr[it[0]] = tail + len(tb); tb += out[it[0]:it[0] + it[1]]
    patches = []
    for it in stream:
        a = addr[it[0]]; b = bytearray(out[it[0]:it[0] + it[1]])
        for off, base, tgt in it[2]:
            t = tgt[1] if isinstance(tgt, tuple) else addr[tgt]
            assert -32768 <= t - (a + base) <= 32767, ('rel16 out of range', hex(a), hex(t))
            struct.pack_into('<h', b, off, t - (a + base))
        if a >= tail: tb[a - tail:a - tail + len(b)] = b
        else: patches.append((a, bytes(b)))
    for at, nxt in links:
        t = nxt if nxt is not None else tail
        patches.append((at, b'\x38' + struct.pack('<h', t - (at + 3))))
        assert -32768 <= t - (at + 3) <= 32767
    free = sum(b - a for a, b in holes) - sum(len(b) for a, b in patches)
    log(f'pack: {len(stream) - len(rest)} of {len(stream)} ops in {len(holes)} holes, {len(links)} links, '
        f'{len(tb)} bytes left for the tail, {free} hole bytes still free')
    return patches, addr[items[0][0]], bytes(tb)


def add_order(d, boxes, code_of, log=print, extra=()):
    """boxes: {('unit'|'call', address): (lo, hi)} in file order (x, fwd, up).  extra: more ('call', address)
    objects that the old tree does not reach (the stores, f35_stores.py).  Returns the new file."""
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    VA = code['va']
    root = 0xCDB
    assert c[root] == 0x12
    ab = root + 4 + struct.unpack_from('<h', c, root + 2)[0]
    if c[ab] == 0xF0:                  # F35B_6: PRE F0 before node N (f35_bay_ab)
        import f35_bay_ab as BA_; ab = BA_.AT['node']
    model = ab + 20
    assert c[ab] == 0x06 and c[model] == 0x6C, (hex(ab), hex(c[model]))
    faces, f6, calls, vt = collect(c, model)
    keep = [(e, e + 2) for s, e in FLAP_UNITS] + [(GEAR_END, GEAR_END + 2), (model, model + 12)]
    holes = [(a, b) for a, b in dead_spans(c, model, GEAR_LEGS + FLAP_UNITS, keep) if b - a >= 8] if PACK else []
    calls += [k for k in extra if k not in calls]
    wrapped = [w[2] for w in WRAP]
    calls += [k for k in wrapped if k not in calls]
    if FACE_HOOK is not None:                   # a hook may also return a list (a face split in pieces)
        faces = [H for G in map(FACE_HOOK, faces) if G is not None for H in (G if isinstance(G, list) else [G])]
    # F35A_35: FA draws its wingtip vapour trails (from the CE header points) at SH op `D0 00 side 00` (handler
    # 0x4D47B8 -> 0x49FD90; side 0 = left, 1 = right).  The Yak's two D0 ops sat in front of wing faces that the
    # rebuild dropped, so since F35A_14 no trail was ever drawn.  Like the stock F-14/F-18, put each one in front
    # of the outermost wing face of its side.
    for side, sgn in ((0, -1), (1, 1)):
        tip = max((F for F in faces if all(sgn * q[0] > 0 for q in F['P'])), key=lambda F: min(sgn * q[0] for q in F['P']))
        tip['pre'] = bytes([0xD0, 0, side, 0])
    if EXTRA_FACES:                     # new flat faces on existing points (their slots, so F6 shading is shared)
        at_p = {}
        for F in faces:
            for i, q in zip(F['idx'], F['P']): at_p.setdefault(tuple(q), i)
        for k, e in enumerate(EXTRA_FACES):
            pts, col, fl, hint = e[:4]
            g6 = e[4] if len(e) > 4 else None           # F35A_51: own F6 record per corner -> own vertex slots
            P = [np.array(q, float) for q in pts]
            n = np.zeros(3)
            for j in range(len(P)): n += np.cross(P[j], P[(j + 1) % len(P)])
            n /= np.linalg.norm(n)
            if np.dot(n, hint) < 0: n = -n; pts = pts[::-1]; g6 = g6[::-1] if g6 else g6
            if g6 and not os.environ.get('F35_OLDWIND'):   # F35A_52: FA fills only corners whose sum P x P points INWARD
                pts = pts[::-1]; g6 = g6[::-1]                # (A51/C7 nose was wound the other way: drawn as bare edges)
            idx = [at_p.get(tuple(q), 5000 + 10 * k + j) if not g6 else 5000 + 10 * k + j for j, q in enumerate(pts)]
            if g6:
                for i, r6 in zip(idx, g6): f6[i] = r6
            nrm = tuple(int(round(v * 32767)) for v in (n[0], n[2], n[1]))
            faces.append(dict(o=-1 - k, fl=fl, col=col, idx=idx, uv=None, P=[tuple(q) for q in pts], nrm=nrm, ptb=b''))
    log(f'order: {len(faces)} faces, {len(calls)} objects {[(k, hex(a)) for k, a in calls]}')
    # gear: each leg's `push <next leg>` -> the shared end (00 00 there), so every leg is a callable unit
    for (s, e) in GEAR_LEGS[:2]:
        for q in range(s, e):
            if c[q] == 0xF0 and c[q + 1] == 0:
                for k in range(q + 2, q + 90):
                    if c[k] == 0x68 and struct.unpack_from('<I', c, k + 1)[0] == VA + e:
                        struct.pack_into('<I', c, k + 1, VA + GEAR_END)
    c[GEAR_END:GEAR_END + 2] = b'\x00\x00'
    for s, e in FLAP_UNITS: c[e:e + 2] = b'\x00\x00'
    # vertices
    MV = {i: vt0 for i, vt0 in enumerate(struct.unpack_from(f'<{3 * NMAIN}h', c, 0x81 + 6)[k:k + 3] for k in range(0, 3 * NMAIN, 3))}
    V = [None] * 900; slot_of = {}; src_slot = {}; free = list(FREE_SLOTS); newv = []
    for i, p in MV.items(): V[i] = np.array(p, float)
    def vid(slot, p):
        if slot < NMAIN and tuple(MV[slot]) == tuple(p): return slot
        k = (slot, tuple(p))
        if k not in slot_of:
            s = free.pop(0); slot_of[k] = s; V[s] = np.array(p, float); src_slot[s] = slot; newv.append(s)
        return slot_of[k]
    parents = {}
    at_pos = {}
    def add_vertex(p, i, j, t):
        k = tuple(np.round(np.array(p, float)).astype(int))
        for s0 in range(NMAIN):
            if tuple(MV[s0]) == k: return s0
        if k in at_pos: return at_pos[k]
        if not free: raise RuntimeError(f'out of vertex slots ({len(newv)} new)')
        s = free.pop(0); V[s] = np.array(k, float); parents[s] = (i, j, t); newv.append(s); at_pos[k] = s
        return s
    els = []
    for F in faces:
        ids = [vid(s, p) for s, p in zip(F['idx'], F['P'])]
        P = [V[i] for i in ids]
        n = np.zeros(3)
        for k in range(len(P)): n += np.cross(P[k], P[(k + 1) % len(P)])
        if np.linalg.norm(n) < 1e-6: continue                     # zero-area face: draws nothing
        F['uvmap'] = dict(zip(ids, F['uv'])) if F['uv'] else None
        f = Face(ids, P, F); f.orig = True
        if F['nrm']:                     # FA culls with the stored normal (x, up, fwd): use it, not the vertex order
            sn = np.array([F['nrm'][0], F['nrm'][2], F['nrm'][1]], float); sn /= np.linalg.norm(sn)
            f.n = sn; f.d = float(np.dot(sn, f.P.mean(0)))
        els.append(f)
    objs = []
    for kind, a in calls:
        if (kind, a) in wrapped: continue
        lo, hi = boxes[(kind, a)]
        objs.append(Obj((kind, a), lo, hi, None))
    DECAL_ON.clear()
    for a in els:
        if not a.col['fl'] & 4: continue
        for b in els:
            if b is a or b.col['fl'] & 4 or abs(np.dot(a.n, b.n)) < 0.97: continue
            if np.abs(a.P @ b.n - b.d).max() > 1.6: continue
            # overlap in the plane: a's centre inside b's bbox (grown 1)
            cen = a.P.mean(0)
            if (cen >= b.P.min(0) - 1).all() and (cen <= b.P.max(0) + 1).all(): DECAL_ON.setdefault(id(a), set()).add(id(b))
    log(f'order: {len(DECAL_ON)} decals on {sum(len(v) for v in DECAL_ON.values())} faces')
    B = DeepOrder(V, add_vertex)
    tree = B.build(els, objs)
    for n, p, key in WRAP:
        n = np.array(n, float); n /= np.linalg.norm(n)
        tree = ('node', n, None, tree, ('list', [Obj(key, (0, 0, 0), (0, 0, 0), None)]), [], [], np.array(p, float))
    global DEBUG
    DEBUG = dict(els=els, objs=objs, tree=tree, V=V)
    log(f'order: {B.splits} splits, {len(newv)} new vertex slots (last {max(newv) if newv else None})')
    assert free, 'out of vertex slots'
    # ---- emit
    tail = c.find(SIG)
    out = bytearray(); fix = []                     # (offset in out, target address) for rel16 of 12 calls
    def uv_of(F, i):
        if i in F['uvmap']: return F['uvmap'][i]
        # a split vertex: the face's UVs are affine in position, so fit them on its original corners
        ks = list(F['uvmap']); A = np.array([list(V[k]) + [1.0] for k in ks]); U = np.array([F['uvmap'][k] for k in ks], float)
        sol = np.linalg.lstsq(A, U, rcond=None)[0]; u = np.append(V[i], 1.0) @ sol
        hi = 255 if F['fl'] & 0x100 else 65535
        return tuple(int(min(hi, max(0, round(x)))) for x in u)
    def face_bytes(f):
        F = f.col; ids = f.ids; fl = F['fl']
        if any(i > 255 for i in ids): fl |= 0x400
        b = bytearray(F.get('pre', b'')) + struct.pack('<BHH', 0xFC, fl, F['col'])
        if fl & 0x60:
            b += struct.pack('<3h', *F['nrm'])
            b += F['ptb'] if (getattr(f, 'orig', False) and F['ptb']) else pt_bytes(f, fl)
        b.append(len(ids))
        b += b''.join(struct.pack('<H', i) for i in ids) if fl & 0x400 else bytes(ids)
        if fl & 4:
            b += b''.join(bytes(uv_of(F, i)) if fl & 0x100 else struct.pack('<HH', *uv_of(F, i)) for i in ids)
        return bytes(b)
    def pt_bytes(f, fl):
        q = V[f.ids[0]]
        pt = [int(round(q[0])), int(round(q[2])), int(round(q[1]))]          # (x, up, fwd)
        if fl & 0x200:
            pt = [max(-128, min(127, v)) for v in pt]; return struct.pack('<3b', *pt)
        return struct.pack('<3h', *pt)
    def emit_el(e):
        nonlocal out
        if isinstance(e, Face): out += face_bytes(e)
        else:
            fix.append((len(out), e.name[1])); out += b'\x12\x00\x00\x00'
    def emit(t):
        nonlocal out
        if t[0] == 'list':
            for e in t[1]: emit_el(e)
            return
        if t[0] == 'leaf': return
        _, n, d, At, Bt, coF, coB = t[:7]
        # a point on the plane: a vertex of a face lying on it, else n*d rounded
        pp = t[7] if len(t) > 7 else None
        for f in coF + coB:
            pp = V[f.ids[0]]; break
        if pp is None: pp = np.array(n) * d
        nn = [int(round(n[k] * 16384)) for k in (0, 2, 1)]                 # (x, up, fwd)
        dd = [-int(round(pp[k])) for k in (0, 2, 1)]
        node_at = len(out); out += bytes(18)
        jmp_at = len(out); out += bytes(3)
        a_at = len(out)
        for f in coB: emit_el(f)
        emit(At); out += b'\x00\x00'
        b_at = len(out)
        for f in coF: emit_el(f)
        emit(Bt); out += b'\x00\x00'
        end = len(out)
        out[node_at:node_at + 18] = struct.pack('<BB6h', 0x06, 0, nn[0], dd[0], nn[1], dd[1], nn[2], dd[2]) + \
            struct.pack('<hh', a_at - (node_at + 16), b_at - (node_at + 18))
        out[jmp_at:jmp_at + 3] = b'\x38' + struct.pack('<h', end - (jmp_at + 3))
    # header: 82 loads of the new slots (contiguous runs) + F6 records
    hdr = bytearray()
    ns = sorted(newv); runs = []
    for s in ns:
        if runs and runs[-1][-1] == s - 1: runs[-1].append(s)
        else: runs.append([s])
    for r in runs:
        hdr += struct.pack('<BBHH', 0x82, 0, len(r), r[0] * 8)
        for s in r: x, f, u = (int(round(v)) for v in V[s]); hdr += struct.pack('<3h', x, f, u)
    def f6_of(s):
        if s in src_slot: return f6.get(src_slot[s])
        if s in parents: return f6_of(parents[s][0])
        return f6.get(s)
    for s in ns:
        r6 = f6_of(s)
        if r6: hdr += struct.pack('<BH', 0xF6, s) + r6
    for s, r6 in f6.items():                    # F6 written for main slots by the old blocks
        if s < NMAIN: hdr += struct.pack('<BH', 0xF6, s) + r6
    # trampolines (`38` jumps to the animated units) right after the header, so the 12 calls from the far end of a
    # big tree stay within rel16 range
    targets = [a for _, a in calls]
    tramp0 = len(hdr) + 3
    out = bytearray(hdr) + b'\x38' + struct.pack('<h', 3 * len(targets))
    for k, a in enumerate(targets):
        at = len(out); r = a - (tail + at + 3)
        out += b'\x38' + struct.pack('<h', r if -32768 <= r <= 32767 or not holes else 0)   # packed: refilled
    emit(tree); out += b'\x00\x00'
    for o, a in fix:
        struct.pack_into('<h', out, o + 2, (tramp0 + 3 * targets.index(a)) - (o + 4))
    # root: MODEL (the old 6C, 10 bytes + 00 00) -> call the new tree
    log(f'order: tree {len(out)} bytes')
    entry = tail
    if holes:                                   # F35A_34: the old tree's dead bytes take the new tree
        for a, b in holes: c[a:b] = b'\x1e' * (b - a)
        patches, entry, out = pack_holes(out, tail, holes, log, targets)
        for a, b in patches: c[a:a + len(b)] = b
    c[model:model + 12] = struct.pack('<BBh', 0x12, 0, entry - (model + 4)) + b'\x00\x00' + b'\x1e' * 6
    return insert_blocks(d, pe, secs, code, c, tail, bytes(out))
