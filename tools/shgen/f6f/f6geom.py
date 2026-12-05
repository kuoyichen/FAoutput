"""Face records taken from F6F_3 and the clipping helpers (mesh coords: x right, y fwd, z up)."""
import numpy as np, struct

class Rec:
    """What a face keeps from the original: flags, colour, E0 slot, condition, UV per original vertex + affine UV map."""
    def __init__(s, fl, col, uv=None, e0=None, cond=None, nrm=None):
        s.fl, s.col, s.e0, s.cond, s.nrm = fl, col, e0, cond, nrm
        s.uv = uv            # {space vertex id: (u, v)} for the vertices of the original face
        s.aff = None

    def fit(s, P, UV):
        P = np.array(P, float); UV = np.array(UV, float)
        A = np.c_[P, np.ones(len(P))]
        s.aff = np.linalg.lstsq(A, UV, rcond=None)[0]

    def uv_at(s, vid, p):
        if s.uv and vid in s.uv: return s.uv[vid]
        q = np.r_[np.array(p, float), 1.0] @ s.aff
        return (int(round(q[0])), int(round(q[1])))


class Space:
    """A vertex buffer (main tree, or one C4 part in its own frame)."""
    def __init__(s, name):
        s.name = name; s.V = []; s.N = []; s.C = []; s.key = {}

    def add(s, p, n=None, col=150, key=None):
        if key is not None and key in s.key: return s.key[key]
        s.V.append(tuple(float(x) for x in p)); s.N.append(None if n is None else np.array(n, float)); s.C.append(col)
        i = len(s.V) - 1
        if key is not None: s.key[key] = i
        return i

    def interp(s, i, j, t):
        p = (1 - t) * np.array(s.V[i]) + t * np.array(s.V[j])
        n = None
        if s.N[i] is not None and s.N[j] is not None: n = (1 - t) * s.N[i] + t * s.N[j]
        elif s.N[i] is not None: n = s.N[i]
        elif s.N[j] is not None: n = s.N[j]
        return s.add(p, n, s.C[i] if t < 0.5 else s.C[j])


class F:
    """Polygon on a space: ids + Rec."""
    def __init__(s, sp, ids, rec):
        s.sp, s.ids, s.rec = sp, list(ids), rec

    def P(s): return np.array([s.sp.V[i] for i in s.ids], float)


def clip(f, n, d, eps=1e-6):
    """split polygon f by plane n.p = d: (front part n.p >= d, back part)"""
    sp = f.sp; P = f.P(); v = P @ np.array(n, float) - d
    if (v >= -eps).all(): return f, None
    if (v <= eps).all(): return None, f
    fr, bk = [], []
    k = len(f.ids)
    for a in range(k):
        b = (a + 1) % k; ia, ib = f.ids[a], f.ids[b]
        if v[a] >= -eps: fr.append(ia)
        if v[a] <= eps: bk.append(ia)
        if (v[a] > eps and v[b] < -eps) or (v[a] < -eps and v[b] > eps):
            t = v[a] / (v[a] - v[b]); m = sp.interp(ia, ib, t); fr.append(m); bk.append(m)
    mk = lambda l: F(sp, l, f.rec) if len(l) >= 3 else None
    return mk(fr), mk(bk)


def move(f, dst, off, keymap):
    """copy face f into space dst, coordinates p - off (part frame); keymap caches vertices."""
    off = np.array(off, float); ids = []
    for i in f.ids:
        k = (id(f.sp), i)
        if k not in keymap: keymap[k] = dst.add(np.array(f.sp.V[i]) - off, f.sp.N[i], f.sp.C[i])
        ids.append(keymap[k])
    rec = f.rec
    r2 = Rec(rec.fl, rec.col, None, rec.e0, rec.cond, rec.nrm)
    if rec.uv: r2.uv = {keymap[(id(f.sp), i)]: uv for i, uv in rec.uv.items() if (id(f.sp), i) in keymap}
    if rec.aff is not None:
        A = rec.aff.copy(); A[3] = A[3] + off @ A[:3]; r2.aff = A
    return F(dst, ids, r2)
