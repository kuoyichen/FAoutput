#!/usr/bin/env python3
"""wreck.py SPEC.py OUTDIR [A|B|C|D ...]: destroyed-aircraft SHs NAME_A..D from the current ww2auto model.

Kuoyi 2026-12-12: rebuild every WWII wreck like the factory ones (ALPHA / F26 / MIG29 _A.._D):
  A = whole aircraft with the LEFT wing torn off      B = that wing (recentred, it flies off on its own)
  C = front 2/3 of the aircraft (tail torn off)       D = the torn-off rear 1/3 (recentred)
  (FA spawns A+B or C+D together, so C and D are the two halves of one break, as in every factory set.)
What makes it look broken (copied from the factory method, F26_C decoded): at every cut
  * a cap over the cross-section with the dark burnt 'hole' disc texture (factory F26_C disc),
  * a ragged two-sided band sticking out of the cut, textured with the factory torn-metal / wire strips
    (texel 255 = see-through, so the band edge is jagged),
  * a few loose wire bundles hanging down and back from the lower half of the cut (factory wire strip).
Geometry = the current flight model with every control surface merged at rest, props stopped, gear up,
no x86 (no parts, no stores).  The texture is the aircraft's own PIC with the 64 prop-frame rows (no spinning
disc on a wreck) replaced by the factory wreck block -> one shared _<NAME>W.PIC for all four (8.3 name).
FA finds the wrecks by the PT's shadow name (<name>_s.SH -> NAME_A..D.SH), see wrecks.py."""
import os, sys, json, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import ww2auto as W
core = W.core

LITE = os.environ.get('WW2_WRECK_LITE') == '1'     # big multi-engine planes: one quad per blade, wider teeth
SRC_PIC = os.path.join(W.REPO, 'PIC', '_F26_C.PIC')
# wreck block (64 rows x 256 in the prop-frame rows): rows 0..54 = factory _F26_C rows 8..62 cols 0..226
# (wire bundles, hanging wires, torn metal), cols 170..243 = the burnt hole disc (F26_C rows 104..177, cols 100..185)
PATCH_WIRES = (1, 56, 2, 27)       # (u0, u1, v0, v1) in block rows; v1 = root end
PATCH_DIAG = (60, 118, 0, 21)
PATCH_TORN = (81, 151, 23, 54)
PATCH_TORN2 = (155, 168, 23, 54)
DISC = (170, 0, 74, 64)            # u0, v0, w, h
STRIP_SEQ = [PATCH_TORN, PATCH_TORN, PATCH_DIAG, PATCH_TORN, PATCH_WIRES, PATCH_TORN]


def wreck_block():
    src = W.readpic(SRC_PIC)
    blk = np.full((64, 256), 0xFF, np.uint8)
    blk[0:55, 0:227] = src[8:63, 0:227]
    blk[0:55, 169:256] = 0xFF
    from PIL import Image
    d = src[104:178, 100:186].copy()
    im = Image.fromarray(d, 'L').resize((DISC[2], DISC[3]), Image.NEAREST)
    d = np.array(im)
    yy, xx = np.mgrid[0:DISC[3], 0:DISC[2]]
    inside = ((xx - DISC[2] / 2 + 0.5) / (DISC[2] / 2)) ** 2 + ((yy - DISC[3] / 2 + 0.5) / (DISC[3] / 2)) ** 2 < 0.95
    d[inside & (d == 0xFF)] = 159
    blk[DISC[1]:DISC[1] + DISC[3], DISC[0]:DISC[0] + DISC[2]] = d
    return blk


def uvb(u, v):
    return (int(round(min(max(u, 0), 255))), int(round(W.LAY['prop'] + min(max(v, 0), 63))))


# ------------------------------------------------------------------------------------------------ geometry
def world_mesh():
    """flight model, every C4 part merged at rest, stopped props, fixed gear; cockpit records kept aside"""
    W.layout()
    core.WHEELS.clear(); core.CAMBER.clear(); core.GROUPS.clear(); core.GROUP_PRE.clear(); core.GROUP_ZMIN.clear()
    core.FORCE.clear(); W.PARTS.clear(); core.CAMBER_BAND = 0
    core.SPIN_TBL_SIZE = W.tbl_offsets()[2] + 16
    for k, (r, hw) in W.WHEELS_FT.items(): core.WHEELS[k] = (r * W.U, max(1, int(round(hw * W.U))))
    if W.FOLD:                     # folding wings (F9F): the wreck has the whole wing + the panel extras (tip tanks)
        ex, old = W.FOLD.get('extra'), W.EXTRA
        def _extra(M_):
            if old: old(M_)
            if ex:
                for sx in (1, -1): ex(M_, sx)
        W.FOLD = None; W.EXTRA = _extra
    M = W.body_mesh()
    recs = W.CockpitOrder.pending; W.CockpitOrder.pending = None
    W.make_gears(); W.merge_fixed(M)
    for g in W.ctl_gears():
        (px, pf, pu), h = W.PARTS[g.name]; c, s_ = np.cos(h), np.sin(h)
        ids = [M.add(W.to_world(g.name, v)) for v in g.M.V]
        for f in g.M.F:
            col = f[1]
            if isinstance(col, tuple) and col[0] == 'proj': col = ('proj', col[1])
            n = f[3]
            if n is not None: n = (n[0] * c + n[1] * s_, -n[0] * s_ + n[1] * c, n[2])
            M.F.append(([ids[i] for i in f[0]], col, f[2], n))
    core.GROUPS.clear(); core.GROUP_PRE.clear(); core.GROUP_ZMIN.clear(); core.CAMBER.clear(); core.WHEELS.clear()
    blade_faces = set()
    for pr in W.PROPS:
        hub = np.array(W.P(pr['s'], pr['x'], pr['z']), float)
        if LITE: pr = dict(pr, chord=[(0.18, 0.12), (1.0, 0.09)])
        Bm = W.blades_mesh(pr)
        ids = [M.add(tuple(hub + np.array(v, float))) for v in Bm.V]
        for f in Bm.F:
            blade_faces.add(len(M.F)); M.F.append(([ids[i] for i in f[0]],) + tuple(f[1:]))
    return M, recs, blade_faces


def clip_poly(P, uv, a, b):
    """keep dot(p, a) >= b (Sutherland-Hodgman); returns pts, uvs, cut segment (2 new points) or None"""
    out, ouv, new = [], [], []
    n = len(P)
    for i in range(n):
        p, q = P[i], P[(i + 1) % n]
        dp, dq = np.dot(p, a) - b, np.dot(q, a) - b
        if dp >= 0: out.append(p); ouv.append(uv[i] if uv else None)
        if (dp >= 0) != (dq >= 0):
            t = dp / (dp - dq); x = p + t * (q - p)
            out.append(x); new.append(x)
            ouv.append(tuple(uv[i][k] + t * (uv[(i + 1) % n][k] - uv[i][k]) for k in range(2)) if uv else None)
    seg = (new[0], new[1]) if len(new) == 2 else None
    return out, ouv, seg


def cut(M, recs, a, b, select=lambda k, cen: True, skip=()):
    """keep the half-space dot(p, a) >= b for the selected faces; others are kept whole if their centroid is in it
    (select(k, centroid) False -> face kept whole when keep_unselected).  Returns new faces + cut segments."""
    F, segs = [], []
    for k, (ids, col, sm, n) in enumerate(M.F):
        P = [np.array(M.V[i], float) for i in ids]
        cen = np.mean(P, 0)
        if k in skip or not select(k, cen):
            F.append((ids, col, sm, n)); continue
        uv = list(col[1]) if isinstance(col, tuple) and col[0] == 'tex' else None
        d = [np.dot(p, a) - b for p in P]
        if min(d) >= 0: F.append((ids, col, sm, n)); continue
        if max(d) <= 0: continue
        Q, quv, seg = clip_poly(P, uv, a, b)
        if len(Q) < 3: continue
        nid = [M.add(tuple(q)) for q in Q]
        c2 = ('tex', [tuple(int(round(x)) for x in t) for t in quv]) if uv else col
        F.append((nid, c2, sm, n))
        if seg is not None: segs.append(seg)
    M.F = F
    if recs is not None:
        recs = [r for r in recs if np.dot(np.mean([M.V[i] for i in r['ids']], 0), a) >= b]
    return segs, recs


def drop(M, recs, keep):
    M.F = [f for f in M.F if keep(np.mean([M.V[i] for i in f[0]], 0))]


def hull2(pts):
    pts = sorted(set(map(tuple, pts)))
    if len(pts) < 3: return pts
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def loops(segs, tol=1.6):
    """cluster the cut segments (shared / near end points) -> point sets"""
    pts = [p for s in segs for p in s]
    par = list(range(len(pts)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(0, len(pts), 2): par[f(i)] = f(i + 1)
    P = np.array(pts)
    for i in range(len(pts)):
        d = np.linalg.norm(P - P[i], axis=1)
        for j in np.nonzero(d < tol)[0]: par[f(int(j))] = f(i)
    cl = {}
    for i in range(len(pts)): cl.setdefault(f(i), []).append(P[i])
    return list(cl.values())


def plate2(M, pts, nrm, col):
    ids = [M.add(tuple(p)) for p in pts]
    n = np.array(nrm, float); n /= np.linalg.norm(n)
    c1 = col if not (isinstance(col, tuple) and col[0] == 'tex') else col
    M.F.append((ids, c1, False, tuple(n)))
    c2 = ('tex', col[1][::-1]) if isinstance(col, tuple) and col[0] == 'tex' else col
    M.F.append((ids[::-1], c2, False, tuple(-n)))


def break_faces(M, segs, axis, out_dir, rng, info):
    """caps + ragged band + hanging wires at one cut.  axis: (e1, e2) unit vectors spanning the cut plane,
    out_dir: unit vector from the kept piece into the missing part."""
    e1, e2 = (np.array(e, float) for e in axis); od = np.array(out_dir, float)
    down = np.array([0.0, 0.0, -1.0])
    ncap = 0
    for cl in loops(segs):
        c0 = np.mean(cl, 0)
        q = [(float(np.dot(p - c0, e1)), float(np.dot(p - c0, e2))) for p in cl]
        h = hull2([(round(x, 2), round(y, 2)) for x, y in q])
        if len(h) < 3: continue
        H = np.array(h)
        area = 0.5 * abs(np.dot(H[:, 0], np.roll(H[:, 1], -1)) - np.dot(H[:, 1], np.roll(H[:, 0], -1)))
        if area < 2.0: continue                       # zero-thickness plates (fins, tailplanes) need no cap
        # simplify: drop hull points closer than 1.2 units to the previous one
        hp = [h[0]]
        for p in h[1:]:
            if np.hypot(p[0] - hp[-1][0], p[1] - hp[-1][1]) >= 1.2: hp.append(p)
        if len(hp) < 3: continue
        P3 = [c0 + x * e1 + y * e2 for x, y in hp]
        diam = max(np.ptp(H[:, 0]), np.ptp(H[:, 1]))
        # cap: burnt hole disc, inset a little into the piece so it never pokes out of the skin
        r = max(np.abs(H).max(), 1e-3)
        du, dv = DISC[2] / 2 - 2, DISC[3] / 2 - 2
        uvc = [uvb(DISC[0] + DISC[2] / 2 + x / r * du, DISC[1] + DISC[3] / 2 - y / r * dv) for x, y in hp]
        capP = [p - od * 0.4 for p in P3]
        ids = [M.add(tuple(p)) for p in capP]
        M.F.append((ids, ('tex', uvc), False, tuple(od)))
        ncap += 1
        # ragged band: per hull edge a quad from the cut out into the missing part (both sides)
        L = float(np.clip(0.3 * diam, 2.5, 7.0))
        for i in range(len(P3)):
            p, q_ = P3[i], P3[(i + 1) % len(P3)]
            u0, u1, v0, v1 = STRIP_SEQ[(i + rng.integers(0, 3)) % len(STRIP_SEQ)]
            Lk = L * rng.uniform(0.7, 1.15)
            quad = [p - od * 0.6, q_ - od * 0.6, q_ + od * Lk, p + od * Lk]
            uv = [uvb(u0, v1), uvb(u1, v1), uvb(u1, v0), uvb(u0, v0)]
            n = np.cross(q_ - p, od); nn = np.linalg.norm(n)
            if nn < 1e-6: continue
            plate2(M, quad, n / nn, ('tex', uv))
        # torn skin: jagged teeth of the aircraft's own skin (planar paint) sticking out of the cut, dark inside
        for i in range(len(P3)):
            p, q_ = P3[i], P3[(i + 1) % len(P3)]
            el = np.linalg.norm(q_ - p); nt = max(1, int(round(el / (4.0 if LITE else 2.2))))
            for j in range(nt):
                b0 = p + (q_ - p) * (j / nt); b1 = p + (q_ - p) * ((j + 1) / nt)
                tg = (q_ - p) / el
                apex = (b0 + b1) / 2 + od * L * rng.uniform(0.4, 1.7) + tg * rng.uniform(-0.6, 0.6) * el / nt
                no = np.cross(b1 - b0, od); no /= (np.linalg.norm(no) or 1)
                if np.dot(no, (b0 + b1) / 2 - c0) < 0: no = -no
                tri = [b0 - od * 0.3, b1 - od * 0.3, apex]
                ids = [M.add(tuple(x)) for x in tri]
                M.F.append((ids, 'BODY', False, tuple(no)))
                M.F.append((ids[::-1], 157, False, tuple(-no)))
        # loose wire bundles hanging from the lower half of the cut
        low = sorted(range(len(P3)), key=lambda i: P3[i][2])[:max(2, len(P3) // 3)]
        nw = int(np.clip(diam / 5, 2, 5))
        for i in rng.choice(low, size=min(nw, len(low)), replace=False):
            p = P3[i] + od * 0.3
            t = np.cross(od, down); t = t / (np.linalg.norm(t) or 1)
            ang = rng.uniform(-0.5, 0.5)
            hang = (0.55 * od + 0.85 * down + ang * t); hang /= np.linalg.norm(hang)
            Lw = float(np.clip(0.35 * diam, 3.0, 9.0)) * rng.uniform(0.7, 1.2)
            w = rng.uniform(0.8, 1.6)
            uu = rng.uniform(PATCH_WIRES[0], PATCH_WIRES[1] - 18)
            quad = [p - t * w / 2, p + t * w / 2, p + t * w / 2 + hang * Lw, p - t * w / 2 + hang * Lw]
            uv = [uvb(uu, PATCH_WIRES[3]), uvb(uu + 16, PATCH_WIRES[3]), uvb(uu + 16, PATCH_WIRES[2]), uvb(uu, PATCH_WIRES[2])]
            n = np.cross(t, hang)
            plate2(M, quad, n, ('tex', uv))
    info.append('caps %d' % ncap)


def aff_col(P, uv):
    """explicit UVs -> an affine map of the position (u2_core's BSP splits a face and keeps a 'tex' UV list as is:
    a split face then had more corners than UVs = garbage bytes for FA).  Exact on the face's plane."""
    A = np.hstack([np.array(P, float), np.ones((len(P), 1))])
    C, *_ = np.linalg.lstsq(A, np.array(uv, float), rcond=None)
    return ('aff', tuple(map(tuple, C)))


_face0 = W.TexTree.face


def _face(s, a, f):
    col, flat = f.col
    if isinstance(col, tuple) and col[0] == 'aff':
        C = np.array(col[1]); uv = []
        for i in f.ids:
            u, v = np.array(list(s.V[i]) + [1.0]) @ C
            uv.append((int(round(min(max(u, 0), 255))), int(round(min(max(v, 0), 65535)))))
        a.emit(core.tex_face(f.ids, s.V, f.n, uv)); return
    _face0(s, a, f)


W.TexTree.face = _face


def compact(M, recs):
    used = sorted(set(i for f in M.F for i in f[0]) | set(i for r in (recs or []) for i in r['ids']))
    key, mp, V = {}, {}, []                      # FA vertices are whole units: merge points that round together
    for o in used:
        kk = tuple(int(round(x)) for x in M.V[o])
        if kk not in key: key[kk] = len(V); V.append(M.V[o])
        mp[o] = key[kk]
    M.V[:] = V
    F = []
    for ids, col, sm, n in M.F:          # merged points: drop repeats with their UVs (u2_core keeps the UV list as is)
        ids = [mp[i] for i in ids]
        uv = list(col[1]) if isinstance(col, tuple) and col[0] == 'tex' else None
        keep = [k for k in range(len(ids)) if ids[k] != ids[k - 1]]
        ids = [ids[k] for k in keep]
        if len(set(ids)) < 3 or len(set(ids)) != len(ids): continue
        if uv is not None: col = aff_col([M.V[o] for o in ids], [uv[k] for k in keep])
        F.append((ids, col, sm, n))
    M.F = F
    if recs:
        for r in recs: r['ids'] = [mp[i] for i in r['ids']]
    return recs


def shift(M, d):
    M.V[:] = [tuple(np.array(v) - d) for v in M.V]


def piece(name, kind, outdir, seed=1):
    M, recs, blades = world_mesh()
    U, S0 = W.U, W.S0
    rng = np.random.default_rng(seed + ord(kind))
    info = []
    span = max(w[0] for w in W.WING)
    # canard (J7W1): a TP ahead of the wing is not a tail -> ignore it for the cuts
    TPA = W.TP if (W.TP and min(s for s, x in W.TP['out']) > min(w[1] for w in W.WING)) else None
    if kind in 'AB':
        # left wing (x < 0) torn off outboard of the fuselage / nacelle / boom
        xs = [W.fus_w(s) + 1.0 for s in np.linspace(min(w[1] for w in W.WING), max(w[2] for w in W.WING), 9)]
        for nc in W.NACELLES: xs.append(abs(nc['x']) + nc.get('r', 1.5) + 0.8)
        xc = float(np.clip(max(xs), 0.33 * span, 0.75 * span))
        le = min(w[1] for w in W.WING) - 0.6; te = max(w[2] for w in W.WING) + 0.6
        tp_le = min(s for s, x in TPA['out']) - 0.3 if TPA else 1e9
        zlo = min(w[4] - w[3] for w in W.WING) - 1.0; zhi = max(w[4] + w[3] for w in W.WING) + 1.0
        def wing_face(k, c):
            s = S0 - c[1] / U; z = c[2] / U
            return k not in blades and c[0] < 0 and le <= s <= min(te, tp_le) and zlo <= z <= zhi
        a = np.array([1.0, 0, 0]); b = -xc * U
        if kind == 'A':
            segs, recs = cut(M, recs, a, b, wing_face)
            break_faces(M, segs, ((0, 1, 0), (0, 0, 1)), (-1, 0, 0), rng, info)
        else:
            wf = [k for k, f in enumerate(M.F) if wing_face(k, np.mean([M.V[i] for i in f[0]], 0))]
            M.F = [M.F[k] for k in wf]; recs = None
            segs, _ = cut(M, None, -a, -b)
            break_faces(M, segs, ((0, 1, 0), (0, 0, 1)), (1, 0, 0), rng, info)
        info.append('wing cut |x| %.1f ft (span %.1f)' % (xc, span))
    else:
        L = W.LENGTH
        ck_s = max((S0 - np.mean([M.V[i] for i in r['ids']], 0)[1] / U) for r in recs) if recs else 0
        wing_te = max(w[2] for w in W.WING)
        fin_le = min([min(s for s, z in fn['out']) for fn in W.FINS] + ([min(s for s, x in TPA['out'])] if TPA else []) + [L])
        lo = max(wing_te + 0.8, min(ck_s + 0.5, fin_le - 0.5)); hi = fin_le - 0.5
        sc = float(np.clip(2.0 / 3.0 * L, lo, hi)) if lo <= hi else hi
        a = np.array([0, 1.0, 0]); b = (S0 - sc) * U
        # tailless (Me 163): the wing reaches past the cut -> it stays whole on C, D is fuselage + fin only
        wle = min(w[1] for w in W.WING) - 0.6
        def wingf(c):
            s = S0 - c[1] / U
            return abs(c[0]) / U > W.fus_w(s) + 0.3 and wle <= s <= wing_te + 0.6 and not (TPA and s >= min(t for t, x in TPA['out']) - 0.3)
        if wing_te + 0.3 > sc:
            if kind == 'C': segs, recs = cut(M, recs, a, b, lambda k, c: not wingf(c))
            else:
                M.F = [f for f in M.F if not wingf(np.mean([M.V[i] for i in f[0]], 0))]
                recs = None; segs, _ = cut(M, None, -a, -b)
            od = (0, -1, 0) if kind == 'C' else (0, 1, 0)
            break_faces(M, segs, ((1, 0, 0), (0, 0, 1)), od, rng, info)
        elif kind == 'C':
            segs, recs = cut(M, recs, a, b)
            break_faces(M, segs, ((1, 0, 0), (0, 0, 1)), (0, -1, 0), rng, info)
        else:
            recs = None
            segs, _ = cut(M, None, -a, -b)
            break_faces(M, segs, ((1, 0, 0), (0, 0, 1)), (0, 1, 0), rng, info)
        info.append('fuselage cut s %.1f ft of %.1f (cockpit rear %.1f, wing TE %.1f, tail LE %.1f)' % (sc, L, ck_s, wing_te, fin_le))
    W.classify(M)
    if kind in 'BD':               # recentred piece: planar paint is a function of the WORLD position -> freeze it first
        F = []
        for ids, col, sm, n in M.F:
            if isinstance(col, tuple) and col[0] == 'proj': col = ('tex', [W.uv_of(col[1], M.V[i]) for i in ids])
            F.append((ids, col, sm, n))
        M.F = F
        used = sorted(set(i for f in M.F for i in f[0]))
        P = np.array([M.V[i] for i in used]); d = np.round((P.min(0) + P.max(0)) / 2); shift(M, d)
    recs = compact(M, recs)
    W.CockpitOrder.pending = recs if recs else None
    P = np.array(M.V)
    print(name, kind, ' | '.join(info), '| verts', len(M.V), 'faces', len(M.F))
    out = os.path.join(outdir, '%s_%s.SH' % (W.NAME, kind))
    core.PARTS_FIRST = set()
    core.THIN_T = float(os.environ.get('WW2_THIN', W.THIN_TRI))
    import copy
    saved = (copy.deepcopy(M.V), copy.deepcopy(M.F), copy.deepcopy(recs))
    for tramp in (False, True):
        core.TRAMP = tramp
        M.V[:], M.F, recs = copy.deepcopy(saved[0]), copy.deepcopy(saved[1]), copy.deepcopy(saved[2])
        W.CockpitOrder.pending = recs if recs else None
        try:
            core.build(os.path.join(W.REPO, 'SH', W.DONOR), out, M, [], [], pic_name='_%sW.PIC' % W.NAME,
                       smooth_ok=lambda c: False, grow=W.GROW, ground=int(np.floor(P[:, 2].min())))
            break
        except AssertionError as e:
            if tramp: raise SystemExit('WRECK %s %s does not fit (rel16 %r): lower WW2_KFUS' % (W.NAME, kind, e.args))
            print('rel16 range: retry with node trampolines')
    W.fix_header(out)
    return out


def wreck_pic(outdir):
    """the aircraft's own PIC (current paint) with the prop rows replaced by the wreck block"""
    W.layout()
    tmp = os.path.join(outdir, '_tmp_body.PIC')
    W.paint(tmp)
    img = W.readpic(tmp).copy(); os.remove(tmp)
    img[W.LAY['prop']:W.LAY['prop'] + 64, :] = wreck_block()
    out = os.path.join(outdir, '_%sW.PIC' % W.NAME)
    W.write_pic(out, img)
    return out


if __name__ == '__main__':
    W.load_spec(sys.argv[1])
    # Kuoyi 2026-12-22 (YF-23 crash dump FA.EXE.13888: shot down -> F23_B.SH E0 insignia op): FA picks the E0 insignia
    # from the drawn object's nation, and a wreck piece has no owner object (index 0xF732 -> access violation at
    # 0x4628B0). Factory wrecks never use E0. So no insignia decals, and no smoke / thrust-vectoring x86, in wrecks.
    W.DECALS = []; W.SMOKE = None; W.TV = False
    od = sys.argv[2]; os.makedirs(od, exist_ok=True)
    kinds = sys.argv[3:] or ['PIC', 'A', 'B', 'C', 'D']
    for k in kinds:
        if k == 'PIC': print(wreck_pic(od))
        else: print(piece(W.NAME, k, od))
