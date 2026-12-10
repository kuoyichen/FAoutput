"""WWII aircraft shared geometry (skill/FA_WW2_aircraft.MD).  Works on the shuttle/u2 `Mesh` (M.V vertex list,
M.add(p) -> id, M.F list of (ids, colour/tag, smooth, normal)).  Moved here from tools/shgen/bf109/bf109.py
(BF109F4_3 .. _15); bf109.py imports them, its output is byte-identical.

  fan_plate   zero-thickness two-sided plate (fin / tailplane like F6F, B-17, Kuoyi rule 2)
  fan_lens    thin closed lens (outline + apex above / below)
  slab        even-thickness surface (+-h), flat walls; optional open edge against another surface
  tip_slab    flat wing tip: top / bottom planes + outline walls (straight tips, Kuoyi rule 1)
  drop_flat   remove zero-area faces and back-tracking corners at rounded positions (hand edits)
  triangulate_nonplanar  split twisted polygons (FA culls a face by one normal)
All points are in SH units; outlines are lists of 3D points in order."""
import numpy as np


def fan_plate(M, pts3, c3, nrm, col='BODY'):
    """two-sided fan: triangles (centre, p_k, p_k+1) on both faces; the outline is closed."""
    ids = [M.add(p) for p in pts3]; c = M.add(c3); n = np.array(nrm, float)
    for k in range(len(ids)):
        t = [c, ids[k], ids[(k + 1) % len(ids)]]
        M.F.append((t, col, False, tuple(n))); M.F.append((t[::-1], col, False, tuple(-n)))


def fan_lens(M, pts3, c3, nrm, t=1.0, root_x=None, col='BODY'):
    """thin closed surface: the outline (zero thickness) joined to an apex t units above and below c3.
    root_x: outline edges lying on x = root_x (against the fin) are left open.  Triangles only (never twisted)."""
    ids = [M.add(p) for p in pts3]; n = np.array(nrm, float)
    for sg in (1, -1):
        c = M.add(tuple(np.array(c3, float) + sg * t * n))
        for k in range(len(ids)):
            e = [ids[k], ids[(k + 1) % len(ids)]]
            if root_x is not None and all(abs(M.V[i][0] - root_x) < 1e-6 for i in e): continue
            tri = [c] + e
            P_ = np.array([M.V[i] for i in tri], float)
            g = np.cross(P_[1] - P_[0], P_[2] - P_[0]); g /= (np.linalg.norm(g) or 1)
            if np.dot(g, n) * sg < 0: g = -g
            M.F.append((tri, col, False, tuple(g)))


def slab(M, pts3, c3, nrm, h=1.0, open_edge=None, col='BODY'):
    """even thickness: the outline moved +-h along nrm (top / bottom = fans of flat triangles from c3) closed by flat
    side walls.  open_edge(p, q) -> True leaves that wall out (it sits inside another surface).
    Returns the set of rounded positions used (for caps / snapping)."""
    n = np.array(nrm, float); c = np.array(c3, float)
    P0 = [np.array(p, float) for p in pts3]
    top = [M.add(tuple(p + h * n)) for p in P0]; bot = [M.add(tuple(p - h * n)) for p in P0]
    ct, cb = M.add(tuple(c + h * n)), M.add(tuple(c - h * n))
    pos = {tuple(int(round(x)) for x in M.V[i]) for i in top + bot + [ct, cb]}
    K = len(P0)
    for k in range(K):
        j = (k + 1) % K
        M.F.append(([ct, top[k], top[j]], col, False, tuple(n)))
        M.F.append(([cb, bot[j], bot[k]], col, False, tuple(-n)))
        if open_edge is not None and open_edge(P0[k], P0[j]): continue
        e = P0[j] - P0[k]; w = np.cross(e, n); w /= (np.linalg.norm(w) or 1)
        if np.dot(w, (P0[k] + P0[j]) / 2 - c) < 0: w = -w
        M.F.append(([top[k], bot[k], bot[j], top[j]], col, False, tuple(w)))
    return pos


def tip_slab(M, sx, ring, tip_out, tip_z, n_upper=6, tags=(('proj', 'T'), ('proj', 'B'))):
    """flat wing tip (BF109F4_12): ring = ids of the outermost airfoil ring: LE, upper ..., TE (n_upper points),
    then the lower points from TE back to LE.  tip_out = [(|x|, fwd)] whole-unit tip outline from LE side to TE side,
    tip_z = (top z, bottom z).  Flat top / bottom fans + vertical walls + closing triangles in the ring plane.
    tags = (top tag, bottom tag) for the face records (bf109: planar texture blocks)."""
    zt, zb = tip_z
    le, te = M.V[ring[0]], M.V[ring[n_upper - 1]]
    up = [ring[k] for k in range(n_upper)]
    lo = [ring[0]] + [ring[k] for k in range(len(ring) - 1, n_upper - 1, -1)] + [ring[n_upper - 1]]
    leb = M.add((le[0], le[1], zb)); teb = M.add((te[0], te[1], zb))
    lo[0], lo[-1] = leb, teb
    ot = [M.add((sx * x, f, zt)) for x, f in tip_out]
    ob = [M.add((sx * x, f, zb)) for x, f in tip_out]
    T = [up[0]] + ot + [up[-1]] + up[-2:0:-1]
    B = [lo[0]] + ob + [lo[-1]] + lo[-2:0:-1]
    ctr = np.mean([M.V[i] for i in ot], 0)
    ct = M.add((ctr[0], ctr[1], zt)); cb = M.add((ctr[0], ctr[1], zb))
    for L, c, nz in ((T, ct, 1), (B, cb, -1)):
        for a, b in zip(L, L[1:] + L[:1]):
            f = [c, a, b]
            P_ = np.array([M.V[i] for i in f]); n = np.cross(P_[1] - P_[0], P_[2] - P_[0])
            if np.linalg.norm(n) < 1e-6: continue
            if n[2] * nz < 0: f = f[::-1]
            M.F.append((f, tags[0] if nz > 0 else tags[1], False, (0, 0, nz)))
    wt = [up[0]] + ot + [up[-1]]; wb = [lo[0]] + ob + [lo[-1]]
    for k in range(len(wt) - 1):                             # vertical walls (top colour)
        q = [wt[k], wt[k + 1], wb[k + 1], wb[k]]
        P_ = np.array([M.V[i] for i in q]); e = P_[1] - P_[0]; n = np.array([e[1], -e[0], 0.0]) * sx
        n /= (np.linalg.norm(n) or 1)
        if np.dot(n, P_.mean(0) - np.array([ctr[0], ctr[1], P_[0][2]])) < 0: n = -n
        if np.dot(np.cross(P_[1] - P_[0], P_[2] - P_[0]), n) < 0: q = q[::-1]
        M.F.append((q, tags[0], False, tuple(n)))
    for a, b, c in ((ring[0], leb, ring[-1]), (ring[n_upper - 1], teb, ring[n_upper])):   # closing triangles
        for f in ([a, b, c], [a, c, b]):
            P_ = np.array([M.V[i] for i in f]); n = np.cross(P_[1] - P_[0], P_[2] - P_[0])
            if np.linalg.norm(n) < 1e-6: break
            M.F.append((f, tags[0], False, tuple(n / np.linalg.norm(n))))


def drop_flat(M, verbose=True):
    """faces of zero area at rounded positions and back-tracking corners (v on the line prev-next, reversing):
    FA gets a face with no normal direction from them (BF109F4_15, Kuoyi's hand-edited _14)."""
    out = []
    for f in M.F:
        ids = list(f[0]); changed = True
        while changed and len(ids) > 3:
            changed = False
            for k in range(len(ids)):
                a_, b_, c_ = (np.round(np.array(M.V[ids[(k + j) % len(ids)]], float)) for j in (-1, 0, 1))
                u, w = b_ - a_, c_ - b_
                if np.linalg.norm(np.cross(u, w)) < 1e-6 and np.dot(u, w) < 0:
                    del ids[k]; changed = True; break
        f = (ids,) + tuple(f[1:])
        Pp = np.round(np.array([M.V[i] for i in f[0]], float)); c = Pp[0]
        nn = sum((np.cross(Pp[k] - c, Pp[k + 1] - c) for k in range(1, len(Pp) - 1)), np.zeros(3))
        if np.linalg.norm(nn) > 1e-6: out.append(f)
    if verbose: print('zero-area faces dropped:', len(M.F) - len(out))
    M.F = out


def triangulate_nonplanar(M, tol=0.25, verbose=True):
    """split polygons that are not flat at rounded positions (FA culls a whole face by one normal: a twisted face
    vanishes from some angles)."""
    out, n = [], 0
    for ids, col, sm, nh in M.F:
        if len(ids) > 3:
            Pp = np.round(np.array([M.V[i] for i in ids], float)); c = Pp.mean(0)
            nn = np.zeros(3)
            for k in range(len(ids)): nn += np.cross(Pp[k] - c, Pp[(k + 1) % len(ids)] - c)
            nn /= (np.linalg.norm(nn) or 1)
            if np.abs((Pp - c) @ nn).max() > tol:
                for k in range(1, len(ids) - 1): out.append(([ids[0], ids[k], ids[k + 1]], col, sm, nh))
                n += 1; continue
        out.append((ids, col, sm, nh))
    M.F = out
    if verbose: print('non-planar faces triangulated:', n)
