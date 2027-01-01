#!/usr/bin/env python3
"""wreck_sh.py PLANE.SH _PLANE.PIC BASE OUTDIR --wing XC FWD0 FWD1 --cut FWD [--zmax Z]
Wrecks A..D (same layout as wreck.py) from ANY finished aircraft SH, no ww2auto spec needed (Kuoyi 2026-12-12:
ZERO21 / BF109F4 / F6F / B17 were built by other pipelines).

Input = the SH as FA draws it (tools/sh_flow via flowdump.cjs): high LOD, gear up, props stopped (object at rest in
the air), every face with its own UV / colour.  Units = SH vertex units (x right, fwd, up).
  --wing XC FWD0 FWD1 : left wing cut at x = -XC; faces with x < 0, FWD0 <= fwd <= FWD1 (|z| <= zmax) are wing
  --cut FWD           : C keeps fwd >= FWD (front), D the rest
Breaks get the wreck.py treatment: burnt cap, factory torn-metal / wire band, teeth of the skin they tear out of (the
torn face's own texture or colour extended), hanging wires.  PIC = the plane's PIC + the 64-row factory wreck block
appended at the bottom -> _<BASE>W.PIC (BASE <= 6 chars: BASE_A.SH ... BASE_D.SH, _BASEW.PIC are 8.3)."""
import os, sys, json, subprocess, tempfile, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import wreck as Wk
W = Wk.W; core = W.core
from mesh import Mesh

ROW0 = [0]                    # first row of the wreck block in the output PIC


def uvb(u, v): return (int(round(min(max(u, 0), 255))), int(round(ROW0[0] + min(max(v, 0), 63))))


BLADE = [None]                # (v0, v1): faces textured only in these PIC rows are prop blades (rows now hold the wreck block)
PIC0 = [None]                 # the plane's own PIC (blade colour)


def load_faces(sh):
    tf = tempfile.mktemp(suffix='.json')
    env = dict(os.environ, FD_OBJ=json.dumps(dict(speed=0, thrust=0, agl=0, alt=17)))
    subprocess.run(['node', os.path.join(HERE, 'flowdump.cjs'), sh, tf, 'flight', '-60', '20', '300'], check=True, env=env)
    d = json.load(open(tf)); os.remove(tf)
    M = Mesh(); key = {}; M.blades = set()
    def vid(p):
        k = tuple(round(c, 3) for c in p)
        if k not in key: key[k] = M.add(p)
        return key[k]
    for f in d['faces']:
        if not f['P'] or not all(f['P']) or len(f['P']) < 3: continue
        ids = [vid(p) for p in f['P']]
        if len(set(ids)) != len(ids): continue
        n = np.array(f['n'], float)[[0, 2, 1]]; n = n / (np.linalg.norm(n) or 1)
        col = ('tex', [tuple(t) for t in f['uv']]) if f['uv'] else (f['col'] & 0xFF)
        if f['uv'] and BLADE[0] and all(BLADE[0][0] <= t[1] < BLADE[0][1] for t in f['uv']):
            U_ = [int(t[0]) for t in f['uv']]; V_ = [int(t[1]) for t in f['uv']]
            blk = PIC0[0][min(V_):max(V_) + 1, min(U_):max(U_) + 1].ravel()
            blk = blk[blk != 255]
            col = int(np.bincount(blk).argmax()) if len(blk) else 0
            M.blades.add(len(M.F))
        M.F.append((ids, col, False, tuple(n)))
    return M


def aff_of(P, uv):
    A = np.hstack([np.array(P, float), np.ones((len(P), 1))])
    C, *_ = np.linalg.lstsq(A, np.array(uv, float), rcond=None)
    return C


def cut(M, a, b, select=lambda c, ids=None: True):
    """keep dot(p, a) >= b for the selected faces (others kept whole); segments carry the torn face"""
    F, segs = [], []
    for ids, col, sm, n in M.F:
        P = [np.array(M.V[i], float) for i in ids]
        if not select(np.mean(P, 0), ids): F.append((ids, col, sm, n)); continue
        uv = list(col[1]) if isinstance(col, tuple) else None
        d = [np.dot(p, a) - b for p in P]
        if min(d) >= 0: F.append((ids, col, sm, n)); continue
        if max(d) <= 0: continue
        Q, quv, seg = Wk.clip_poly(P, uv, a, b)
        if len(Q) < 3: continue
        nid = [M.add(tuple(q)) for q in Q]
        F.append((nid, ('tex', [tuple(t) for t in quv]) if uv else col, sm, n))
        if seg is not None: segs.append((seg, col, P, uv, n))
    M.F = F
    return segs


def break_faces(M, segs, axis, out_dir, rng, info):
    e1, e2 = (np.array(e, float) for e in axis); od = np.array(out_dir, float)
    down = np.array([0.0, 0.0, -1.0])
    ncap = 0
    mids = np.array([(s[0][0] + s[0][1]) / 2 for s in segs]) if segs else np.zeros((0, 3))
    for cl in Wk.loops([s[0] for s in segs]):
        c0 = np.mean(cl, 0)
        q = [(float(np.dot(p - c0, e1)), float(np.dot(p - c0, e2))) for p in cl]
        h = Wk.hull2([(round(x, 2), round(y, 2)) for x, y in q])
        if len(h) < 3: continue
        H = np.array(h)
        area = 0.5 * abs(np.dot(H[:, 0], np.roll(H[:, 1], -1)) - np.dot(H[:, 1], np.roll(H[:, 0], -1)))
        if area < 2.0: continue
        hp = [h[0]]
        for p in h[1:]:
            if np.hypot(p[0] - hp[-1][0], p[1] - hp[-1][1]) >= 1.2: hp.append(p)
        if len(hp) < 3: continue
        P3 = [c0 + x * e1 + y * e2 for x, y in hp]
        diam = max(np.ptp(H[:, 0]), np.ptp(H[:, 1]))
        r = max(np.abs(H).max(), 1e-3)
        D = Wk.DISC; du, dv = D[2] / 2 - 2, D[3] / 2 - 2
        uvc = [uvb(D[0] + D[2] / 2 + x / r * du, D[1] + D[3] / 2 - y / r * dv) for x, y in hp]
        ids = [M.add(tuple(p - od * 0.4)) for p in P3]
        M.F.append((ids, ('tex', uvc), False, tuple(od))); ncap += 1
        L = float(np.clip(0.3 * diam, 2.5, 7.0))
        for i in range(len(P3)):
            p, q_ = P3[i], P3[(i + 1) % len(P3)]
            u0, u1, v0, v1 = Wk.STRIP_SEQ[(i + rng.integers(0, 3)) % len(Wk.STRIP_SEQ)]
            Lk = L * rng.uniform(0.7, 1.15)
            quad = [p - od * 0.6, q_ - od * 0.6, q_ + od * Lk, p + od * Lk]
            n = np.cross(q_ - p, od); nn = np.linalg.norm(n)
            if nn < 1e-6: continue
            Wk.plate2(M, quad, n / nn, ('tex', [uvb(u0, v1), uvb(u1, v1), uvb(u1, v0), uvb(u0, v0)]))
        # teeth of the torn skin: the nearest torn face's own texture (its UV map extended) or colour
        for i in range(len(P3)):
            p, q_ = P3[i], P3[(i + 1) % len(P3)]
            el = np.linalg.norm(q_ - p); nt = max(1, int(round(el / 2.2))); tg = (q_ - p) / max(el, 1e-6)
            for j in range(nt):
                b0 = p + (q_ - p) * (j / nt); b1 = p + (q_ - p) * ((j + 1) / nt)
                apex = (b0 + b1) / 2 + od * L * rng.uniform(0.4, 1.7) + tg * rng.uniform(-0.6, 0.6) * el / nt
                no = np.cross(b1 - b0, od); no /= (np.linalg.norm(no) or 1)
                if np.dot(no, (b0 + b1) / 2 - c0) < 0: no = -no
                tri = [b0 - od * 0.3, b1 - od * 0.3, apex]
                k = int(np.argmin(np.linalg.norm(mids - (b0 + b1) / 2, axis=1))) if len(mids) else -1
                col = 157
                if k >= 0:
                    _, c, Pf, uvf, _ = segs[k]
                    if uvf: col = ('tex', [tuple(np.clip(np.append(t, 1.0) @ aff_of(Pf, uvf), 0, 65535)) for t in tri])
                    else: col = c
                ids = [M.add(tuple(x)) for x in tri]
                M.F.append((ids, col, False, tuple(no)))
                M.F.append((ids[::-1], 157, False, tuple(-no)))
        low = sorted(range(len(P3)), key=lambda i: P3[i][2])[:max(2, len(P3) // 3)]
        nw = int(np.clip(diam / 5, 2, 5))
        for i in rng.choice(low, size=min(nw, len(low)), replace=False):
            p = P3[i] + od * 0.3
            t = np.cross(od, down); t = t / (np.linalg.norm(t) or 1)
            hang = 0.55 * od + 0.85 * down + rng.uniform(-0.5, 0.5) * t; hang /= np.linalg.norm(hang)
            Lw = float(np.clip(0.35 * diam, 3.0, 9.0)) * rng.uniform(0.7, 1.2); w = rng.uniform(0.8, 1.6)
            uu = rng.uniform(Wk.PATCH_WIRES[0], Wk.PATCH_WIRES[1] - 18); v0, v1 = Wk.PATCH_WIRES[2], Wk.PATCH_WIRES[3]
            quad = [p - t * w / 2, p + t * w / 2, p + t * w / 2 + hang * Lw, p - t * w / 2 + hang * Lw]
            Wk.plate2(M, quad, np.cross(t, hang), ('tex', [uvb(uu, v1), uvb(uu + 16, v1), uvb(uu + 16, v0), uvb(uu, v0)]))
    info.append('caps %d' % ncap)


def build_piece(sh, base, kind, outdir, a):
    M = load_faces(sh)
    rng = np.random.default_rng(7 + ord(kind)); info = []
    xc, f0, f1 = a.wing
    zlo, zhi = (a.zlo, a.zhi) if getattr(a, 'zlo', None) is not None else (-a.zmax, a.zmax)
    wingc = lambda c: c[0] < 0 and f0 <= c[1] <= f1 and zlo <= c[2] <= zhi
    bl = {tuple(M.F[k][0]) for k in M.blades}
    wingf = lambda c, ids=None: wingc(c) and (ids is None or tuple(ids) not in bl)
    tl = getattr(a, 'tailless', None)          # (xw, fwd range) wing that reaches past the C/D cut stays whole on C
    wingT = (lambda c: abs(c[0]) > tl[0] and tl[1] <= c[1] <= tl[2]) if tl else None
    X = np.array([1.0, 0, 0]); Y = np.array([0, 1.0, 0])
    if kind == 'A':
        segs = cut(M, X, -xc, wingf); break_faces(M, segs, ((0, 1, 0), (0, 0, 1)), (-1, 0, 0), rng, info)
    elif kind == 'B':
        M.F = [f for f in M.F if wingf(np.mean([M.V[i] for i in f[0]], 0), f[0])]
        segs = cut(M, -X, xc); break_faces(M, segs, ((0, 1, 0), (0, 0, 1)), (1, 0, 0), rng, info)
    elif kind == 'C' and wingT:
        segs = cut(M, Y, a.cut, lambda c, ids=None: not wingT(c)); break_faces(M, segs, ((1, 0, 0), (0, 0, 1)), (0, -1, 0), rng, info)
    elif kind == 'D' and wingT:
        M.F = [f for f in M.F if not wingT(np.mean([M.V[i] for i in f[0]], 0))]
        segs = cut(M, -Y, -a.cut); break_faces(M, segs, ((1, 0, 0), (0, 0, 1)), (0, 1, 0), rng, info)
    elif kind == 'C':
        segs = cut(M, Y, a.cut); break_faces(M, segs, ((1, 0, 0), (0, 0, 1)), (0, -1, 0), rng, info)
    else:
        segs = cut(M, -Y, -a.cut); break_faces(M, segs, ((1, 0, 0), (0, 0, 1)), (0, 1, 0), rng, info)
    if kind in 'BD':
        used = sorted(set(i for f in M.F for i in f[0]))
        P = np.array([M.V[i] for i in used]); d = np.round((P.min(0) + P.max(0)) / 2)
        M.V[:] = [tuple(np.array(v) - d) for v in M.V]
    Wk.compact(M, None)
    W.CockpitOrder.pending = None
    P = np.array(M.V)
    print(base, kind, ' | '.join(info), '| verts', len(M.V), 'faces', len(M.F))
    out = os.path.join(outdir, '%s_%s.SH' % (base, kind))
    core.PARTS_FIRST = set(); core.THIN_T = float(os.environ.get('WW2_THIN', W.THIN_TRI))
    import copy
    saved = (copy.deepcopy(M.V), copy.deepcopy(M.F))
    for tramp in (False, True):
        core.TRAMP = tramp; M.V[:], M.F = copy.deepcopy(saved[0]), copy.deepcopy(saved[1])
        try:
            core.build(os.path.join(W.REPO, 'SH', 'F51.SH'), out, M, [], [], pic_name='_%sW.PIC' % base,
                       smooth_ok=lambda c: False, grow=W.GROW, ground=int(np.floor(P[:, 2].min())))
            break
        except AssertionError as e:
            if tramp: raise SystemExit('WRECK %s %s does not fit (%r)' % (base, kind, e.args))
    W.fix_header(out)
    return out


def setup_ready(pic, base, outdir, row0, plane_pic):
    """PIC that already holds the wreck block at rows row0..row0+63 (ww2auto wreck.py: the plane's prop rows)"""
    import shutil
    shutil.copy(pic, os.path.join(outdir, '_%sW.PIC' % base))
    ROW0[0] = row0; BLADE[0] = (row0, row0 + 64); PIC0[0] = W.readpic(plane_pic) if plane_pic else None
    W.LAY.clear(); W.LAY['prop'] = row0
    core.SPIN_TBL_SIZE = 16
    for x in (core.WHEELS, core.CAMBER, core.GROUPS, core.GROUP_PRE, core.GROUP_ZMIN, core.FORCE, W.PARTS): x.clear()


def setup(pic, base, outdir):
    img = W.readpic(pic)
    ROW0[0] = img.shape[0]
    assert ROW0[0] + 64 <= 1024, 'PIC too tall for the wreck block'
    out = np.vstack([img, Wk.wreck_block()])
    W.write_pic(os.path.join(outdir, '_%sW.PIC' % base), out)
    W.LAY.clear(); W.LAY['prop'] = ROW0[0]          # wreck.py's uvb() also reads it
    core.SPIN_TBL_SIZE = 16
    for x in (core.WHEELS, core.CAMBER, core.GROUPS, core.GROUP_PRE, core.GROUP_ZMIN, core.FORCE, W.PARTS): x.clear()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('sh'); ap.add_argument('pic'); ap.add_argument('base'); ap.add_argument('outdir')
    ap.add_argument('--wing', nargs=3, type=float, required=True); ap.add_argument('--cut', type=float, required=True)
    ap.add_argument('--zmax', type=float, default=14.0); ap.add_argument('--kinds', default='ABCD')
    a = ap.parse_args()
    assert len(a.base) <= 6
    os.makedirs(a.outdir, exist_ok=True)
    setup(a.pic, a.base, a.outdir)
    for k in a.kinds: print(build_piece(a.sh, a.base, k, a.outdir, a))
