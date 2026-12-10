"""WWII shared mesh fixes for the painter-tree builders (f6f_build / a6m_build: bsp.Face lists in a tree of
('list', faces) / ('leaf',) / (node, ..., front, back, before, after) tuples).  Moved from tools/shgen/a6m/a6m_build.py
(F6F_9 .. ZERO21_1); a6m_build imports them and its output is byte-identical.

  convex(ids, IP)          rounded polygon convex (FA's flat filler crashes on concave polygons, F6F_9)
  tjfix / tjfix_tree       insert T-junction vertices; a face that would turn concave becomes a triangle fan
  open_edges / crackfill_tree   fill thin triangular slits between neighbouring faces (ZERO21 fuselage cracks)
Rule (F6F_9 / F6F_16): never leave a concave or collinear-corner polygon; prefer triangles."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'shuttle'))
import numpy as np
from bsp import Face


def ifloor(p): return tuple(int(round(v)) for v in p)


def convex(ids, IP):
    P = np.array([IP[i] for i in ids], float); nn = np.zeros(3)
    for k in range(len(P)): nn += np.cross(P[k], P[(k + 1) % len(P)])
    if np.linalg.norm(nn) < 1e-9: return False
    for k in range(len(P)):
        e1, e2 = P[k] - P[k - 1], P[(k + 1) % len(P)] - P[k]
        if np.linalg.norm(e1) < 0.5 or np.linalg.norm(e2) < 0.5: return False
        if float(np.dot(np.cross(e1, e2), nn)) < 0: return False
    return True


def tjfix(sp, faces, tol=0.8):
    """insert the (rounded) vertices that lie on a face edge into that face: tree splits of non-planar faces
    leave T-junctions that open as slits once FA rounds the vertices (F6F_9 inner wing)"""
    IP = {i: np.array(ifloor(sp.V[i]), float) for f in faces for i in f.ids}
    allv = list(IP); n = 0
    for f in faces:
        ids = f.ids; new = []
        for k in range(len(ids)):
            a_, b_ = ids[k], ids[(k + 1) % len(ids)]; new.append(a_)
            A, B = IP[a_], IP[b_]; e = B - A; L2 = float(e @ e)
            if L2 < 1: continue
            ins = []
            for c in allv:
                if c in ids: continue
                C = IP[c]; t = float((C - A) @ e) / L2
                if t <= 0.01 or t >= 0.99: continue
                if np.linalg.norm(A + t * e - C) < tol and not any((IP[c] == IP[x]).all() for _, x in ins):
                    if (C == A).all() or (C == B).all(): continue
                    ins.append((t, c))
            for t, c in sorted(ins): new.append(c)
        if len(new) > len(ids) and convex(new, IP):   # never make a concave polygon (FA filler crash, F6F_9)
            n += len(new) - len(ids); f.ids = new
    return n


def tjfix_tree(sp, tree, tol=0.8):
    """F6F_15: like tjfix, but a face whose T-junction insertion would round to a concave polygon is replaced by
    a fan of triangles (apex chosen so every triangle keeps the face winding) instead of being left with a slit."""
    lists = []
    def w(t):
        if t[0] == 'list': lists.append(t[1]); return
        if t[0] == 'leaf': return
        lists.append(t[5]); lists.append(t[6]); w(t[3]); w(t[4])
    w(tree)
    faces = [e for l in lists for e in l if isinstance(e, Face)]
    IP = {i: np.array(ifloor(sp.V[i]), float) for f in faces for i in f.ids}
    allv = list(IP); n_ins = n_fan = 0
    def tri_ok(tr, nn):
        P = np.array([IP[i] for i in tr]); c = np.cross(P[1] - P[0], P[2] - P[0])
        return float(c @ nn) > 0.25
    for l in lists:
        out = []
        for f in l:
            if not isinstance(f, Face): out.append(f); continue
            ids = f.ids; new = []
            for k in range(len(ids)):
                a_, b_ = ids[k], ids[(k + 1) % len(ids)]; new.append(a_)
                A, B = IP[a_], IP[b_]; e = B - A; L2 = float(e @ e)
                if L2 < 1: continue
                ins = []
                for c in allv:
                    if c in ids: continue
                    C = IP[c]; t = float((C - A) @ e) / L2
                    if t <= 0.01 or t >= 0.99: continue
                    if np.linalg.norm(A + t * e - C) < tol and not any((IP[c] == IP[x]).all() for _, x in ins):
                        if (C == A).all() or (C == B).all(): continue
                        ins.append((t, c))
                for t, c in sorted(ins): new.append(c)
            # A6M2B: drop collinear / back-tracking corners after rounding (zero-area spikes read as concave)
            ch = True
            while ch and len(new) > 3:
                ch = False
                for k in range(len(new)):
                    A, B, C = IP[new[k - 1]], IP[new[k]], IP[new[(k + 1) % len(new)]]
                    if np.linalg.norm(np.cross(B - A, C - B)) < 1e-6 and float((B - A) @ (C - B)) <= 0:
                        new = new[:k] + new[k + 1:]; ch = True; break
            if len(new) == len(ids) and convex(new, IP): out.append(f); continue      # A6M2B: concave without insertion -> fan too
            if len(new) < len(ids) and convex(new, IP): f.ids = new; out.append(f); continue
            if convex(new, IP): f.ids = new; n_ins += len(new) - len(ids); out.append(f); continue
            P = np.array([IP[i] for i in new]); nn = np.zeros(3)
            for k in range(len(P)): nn += np.cross(P[k], P[(k + 1) % len(P)])
            done = False
            for ap in range(len(new)):
                m = len(new); tris = [[new[ap], new[(ap + k) % m], new[(ap + k + 1) % m]] for k in range(1, m - 1)]
                if all(tri_ok(tr, nn) for tr in tris):
                    for tr in tris:
                        g = Face(tr, [sp.V[i] for i in tr], f.col, nrm=f.n)
                        g.n = f.n; g.d = float(np.dot(g.n, g.P.mean(0)))    # parent's plane: same flat shading
                        out.append(g)
                    n_fan += 1; done = True; break
            if not done: out.append(f)
        l[:] = out
    return n_ins, n_fan


CRACK_ANG = float(os.environ.get('Z21_CRACK_ANG', '40'))     # max angle between the two open edges (deg)
CRACK_GAP = float(os.environ.get('Z21_CRACK_GAP', '3.0'))    # max distance between their far ends (units)


def open_edges(faces, IP):
    """edges (face index, k, a, b) not covered by opposite-direction edges of other faces on the same line
    (1D interval cover on rounded positions, so T-junctions count as closed)"""
    from collections import defaultdict
    lines = defaultdict(list)
    for fi, f in enumerate(faces):
        ids = f.ids
        for k in range(len(ids)):
            A, B = IP[ids[k]], IP[ids[(k + 1) % len(ids)]]; e = B - A; L = float(np.linalg.norm(e))
            if L < 1e-9: continue
            u = e / L; s_ = next(v for v in u if abs(v) > 1e-9)
            if s_ < 0: u = -u
            p0 = A - (A @ u) * u
            key = (tuple(np.round(u, 4)), tuple(np.round(p0, 2)))
            lines[key].append((float(A @ u), float(B @ u), fi, k))
    out = []
    for segs in lines.values():
        for ta, tb, fi, k in segs:
            lo, hi, dn = min(ta, tb), max(ta, tb), ta < tb
            cov = sorted((min(a, b), max(a, b)) for a, b, fj, _ in segs if (a < b) != dn and fj != fi and max(a, b) > lo and min(a, b) < hi)
            x = lo; gap = 0.0
            for l, h in cov:
                if l > x + 0.05: gap += min(l, hi) - x
                x = max(x, h)
                if x >= hi: break
            if x < hi - 0.05: gap += hi - x
            if gap >= 0.3: out.append((fi, k))
    return out


def crackfill_tree(sp, tree, rounds=4, ang=None, gap=None):
    """ZERO21 (Kuoyi: "many broken triangles on the fuselage"): the KIN -> Zero morph and the tree splits round
    vertices to whole units, so two neighbouring faces often end on different points and leave a thin triangular
    slit (s, a, b): face A has edge s->a, face B has edge b->s, a != b. Fill each such slit with the triangle
    (a, s, b) [or (s, a, b)] using A's record (same paint / texture map), drawn right after A in A's list."""
    ang_max = CRACK_ANG if ang is None else ang; gap_max = CRACK_GAP if gap is None else gap
    lists = []
    def w(t):
        if t[0] == 'list': lists.append(t[1]); return
        if t[0] == 'leaf': return
        lists.append(t[5]); lists.append(t[6]); w(t[3]); w(t[4])
    w(tree)
    total = 0
    for _ in range(rounds):
        where = [(l, f) for l in lists for f in l if isinstance(f, Face)]
        faces = [f for _, f in where]
        IP = {i: np.array(ifloor(sp.V[i]), float) for f in faces for i in f.ids}
        oe = open_edges(faces, IP)
        byS = {}
        for fi, k in oe:
            ids = faces[fi].ids; a_, b_ = ids[k], ids[(k + 1) % len(ids)]
            byS.setdefault(tuple(IP[a_]), []).append(('out', fi, a_, b_))     # edge leaves s
            byS.setdefault(tuple(IP[b_]), []).append(('in', fi, a_, b_))      # edge arrives at s
        used = set(); add = []
        for s_, L in byS.items():
            S_ = np.array(s_)
            for d1, fi, a1, b1 in L:
                if d1 != 'out' or (fi, a1, b1) in used: continue
                Af = IP[b1]                                                       # A: s -> Af
                best = None
                for d2, fj, a2, b2 in L:
                    if d2 != 'in' or fj == fi or (fj, a2, b2) in used: continue
                    Bf = IP[a2]                                                   # B: Bf -> s
                    if (Bf == Af).all(): continue
                    u1, u2 = Af - S_, Bf - S_
                    cs = float(u1 @ u2) / (np.linalg.norm(u1) * np.linalg.norm(u2))
                    ang = math.degrees(math.acos(max(-1, min(1, cs))))
                    gap = float(np.linalg.norm(Af - Bf))
                    if ang > ang_max or gap > gap_max: continue
                    if best is None or ang < best[0]: best = (ang, fj, a2, b2)
                if best is None: continue
                _, fj, a2, b2 = best
                tri = [b1, a1, a2]                                                 # Af -> s -> Bf (reverses both open edges)
                P = np.array([IP[i] for i in tri]); c = np.cross(P[1] - P[0], P[2] - P[0])
                if np.linalg.norm(c) < 0.4: continue
                fa, fb = faces[fi], faces[fj]
                nn = fa.n + fb.n
                if float(c @ nn) <= 0: continue                                      # would face inward
                used.add((fi, a1, b1)); used.add((fj, a2, b2))
                g = Face(tri, [sp.V[i] for i in tri], fa.col, nrm=fa.n)
                g.n = fa.n; g.d = float(np.dot(g.n, g.P.mean(0)))
                add.append((where[fi][0], fa, g))
        if not add: break
        for l, fa, g in add:
            l.insert(l.index(fa) + 1, g)
        total += len(add)
    return total
