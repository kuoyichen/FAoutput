#!/usr/bin/env python3
"""F-15C two-tone top camouflage (Kuoyi 2026-12-24, after F15_12 was rejected: face colours made triangle-shaped patches).

Patches are painted only into the PIC texels, so their edges are the irregular edges of his 3-view
(ref/F15C_modeagle.png, Afterburner Decals sheet: FS 36176 patches over FS 36251).
  - top view: the 2 wing patches and the 2 stabilator patches (F15_18: nose / spine stripe and nacelle stripes dropped);
    side view: the near fin's patch, on the outer side of both fins (inner sides keep the original paint).  Every patch is scaled to 90 % about its centre.
  - image -> model mapping = f15c_camo's calibrated views (TOP_LAND / TOP_CY / TOP_K, fin outline FIN_M -> FIN_R)
  - every texel of an upward-facing (or fin) textured LOD0 body face (colour 151/149) whose 3D point falls in a patch
    -> CAMO where the texel is plain 0xFF (the face's grey); panel lines, vents and markings stay.  Other side faces,
    the underside and the leading-edge slats (SLAT_UV) are not painted; underside faces that share texels with a
    painted face get their own copy of the original picture (f15i_look.own_pictures).
  - colours by environment: F15C_CAMO, F15C_BASE / F15C_BASE149 (uniform body colour: every 151 / 149 face and F6
    record), F15C_LINES (panel-line texels 156 when the body goes darker).
    F15 (light): base 151, camo 53, F15C_NOSE=155 (nose cone 0x9b).  F15G Gold Eagle (dark, in-game noon match): base 157, 149 -> 156, camo 159 (fins 158), lines 158.
usage: f15c_camo2.py IN.SH IN.PIC OUT.SH OUT.PIC
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, '..', 'f15e'))
from f15i_look import CODE, node, read_pic, newell, fnormal, own_pictures, write_pic, f6_records, TOP_NUP
from f15c_camo import REF, REFDARK, REFLIGHT, TOP_CY, TOP_K, TOP_LAND, SIDE_NX

BODY = (151, 149)
CAMO = int(os.environ.get('F15C_CAMO', '78'))     # patch colour
CAMO_FIN = int(os.environ.get('F15C_CAMO_FIN', CAMO))  # fin patch colour (side faces are lit darker)
BASE = os.environ.get('F15C_BASE')                # body colour for face/F6 colour 151; None = keep
BASE149 = os.environ.get('F15C_BASE149')          # body colour for face/F6 colour 149 (default BASE - 2)
NOSE = os.environ.get('F15C_NOSE')                # nose cone (faces with every point fwd >= 113, all LODs) colour, flat
LINE_TO = os.environ.get('F15C_LINES')            # panel-line texels 156 in body pictures -> this colour; None = keep
SLAT_UV = (94, 118, 243, 135)   # texel box of the 4 leading-edge slat faces (0x404a/0x40cf R, 0x4425/0x44b6 L; fexp misses L)
PATCH_SCALE = 0.9              # Kuoyi: wing / stabilator / fin patches 90 % of the drawing's size
WING_SCALE, WING_DX = 0.8, 8    # Kuoyi (F15_21): wing patches another 80 %, 8 ref px (~3 units) aft
STAB_DX = 4                    # Kuoyi (F15_21): stabilator patches 4 ref px (~2 units) aft of centre
FIN_SCALE = 0.9                # Kuoyi (F15_19): fin patch another 90 %
STAB_ROOT_PX = 52              # ref rows from the centre line beyond which the stabilator silhouette is measured
STAB_COL = 400                 # stabilator patches lie right of this ref column (nacelle stripes start at 322)
FIN_M = dict(h=33, le=(-28, -55), te=(-61, -63))                # model fin (fwd at root / tip, height): face 0x1470
FIN_R = dict(row=(594, 527), le=(385, 428), te=(450, 452))     # the same outline in the ref side view (root / tip)
FIN_BOX = (380, 515, 452, 592) # ref box (col0, row0, col1, row1) of the near fin in the side view (fin root ~ row 592)


def _shrink(m, k):
    """component mask m scaled by k about its centre"""
    ys, xs = np.nonzero(m); cy, cx = ys.mean(), xs.mean()
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    sy = np.clip(np.round(cy + (yy - cy) / k).astype(int), 0, m.shape[0] - 1)
    sx = np.clip(np.round(cx + (xx - cx) / k).astype(int), 0, m.shape[1] - 1)
    return m[sy, sx]


def _shift_cols(m, dx):
    """mask moved dx ref columns (+ = towards the tail in both views)"""
    dx = int(round(dx)); out = np.zeros_like(m)
    if dx >= 0: out[:, dx:] = m[:, :m.shape[1] - dx]
    else: out[:, :dx] = m[:, -dx:]
    return out


def _poly_centroid(P):
    P = np.array(P, float); x, y = P[:, 0], P[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1)
    c = x * y1 - x1 * y; A = c.sum() / 2
    return ((x + x1) * c).sum() / (6 * A), ((y + y1) * c).sum() / (6 * A)


def patch_mask():
    """bool images (ref pixels): top-view patches (2 wings, 2 stabilators) and the fin patch of the side view"""
    from scipy import ndimage
    a = np.array(Image.open(REF).convert('RGB')).astype(int)
    dd = np.linalg.norm(a - REFDARK, axis=2); dl = np.linalg.norm(a - REFLIGHT, axis=2)
    dark0 = (dd < 30) & (dd < dl)
    top = np.zeros_like(dark0); side = np.zeros_like(dark0)
    dark = dark0.copy(); dark[330:] = False                           # top view
    dark = ndimage.binary_opening(ndimage.binary_closing(dark, iterations=2), iterations=1)
    lab, n = ndimage.label(dark)
    for i in range(1, n + 1):
        m = lab == i
        ys, xs = np.nonzero(m)
        if len(xs) > 6000: top |= _shift_cols(_shrink(m, PATCH_SCALE * WING_SCALE), WING_DX)   # wing (Kuoyi F15_21: smaller, aft)
        elif len(xs) > 1000 and xs.min() > STAB_COL:                  # stabilator: centred along the chord (Kuoyi)
            m = _shrink(m, PATCH_SCALE)
            cy = ys.mean(); far = np.abs(np.arange(a.shape[0]) - TOP_CY)[:, None] > STAB_ROOT_PX
            near = np.abs(np.arange(a.shape[0]) - cy)[:, None] < 60
            sil = (np.minimum(dd, dl) < 30) & far & near & (np.arange(a.shape[1]) > STAB_COL)[None]
            sil = ndimage.binary_opening(sil, iterations=1)
            top |= _shift_cols(m, np.nonzero(sil)[1].mean() - np.nonzero(m)[1].mean() + STAB_DX)
        # dropped (Kuoyi): nose + stripe behind the cockpit, nacelle stripes, specks
    dark = dark0.copy(); dark[:FIN_BOX[1]] = False; dark[FIN_BOX[3]:] = False
    dark[:, :FIN_BOX[0]] = False; dark[:, FIN_BOX[2]:] = False         # side view: the near fin only
    dark = ndimage.binary_opening(ndimage.binary_closing(dark, iterations=2), iterations=1)
    lab, n = ndimage.label(dark)
    big = max(range(1, n + 1), key=lambda i: (lab == i).sum())
    m = _shrink(lab == big, PATCH_SCALE * FIN_SCALE)                    # fin: smaller and centred along the chord (Kuoyi)
    R = FIN_R; cx, cy = _poly_centroid([(R['le'][0], R['row'][0]), (R['le'][1], R['row'][1]), (R['te'][1], R['row'][1]),
                                        (R['te'][0], R['row'][0])])
    side |= _shift_cols(m, cx - np.nonzero(m)[1].mean())
    return top, side


class Mask:
    def __init__(s):
        s.top, s.side = patch_mask()
        f = np.array([a for a, b in TOP_LAND], float); px = np.array([b for a, b in TOP_LAND], float)
        s.lf, s.lt = f, (px - TOP_LAND[0][1]) / (TOP_LAND[-1][1] - TOP_LAND[0][1])

    def _pick(s, m, X, Y):
        h, w = m.shape
        return m[np.clip(np.round(Y).astype(int), 0, h - 1), np.clip(np.round(X).astype(int), 0, w - 1)]

    def __call__(s, x, fwd, z=None, fin=False):
        if fin:                       # side view, fin-local: height fraction h, chord fraction c (0 = LE, 1 = TE)
            fwd = np.asarray(fwd, float); h = np.clip(np.asarray(z, float) / FIN_M['h'], 0, 1)
            le = FIN_M['le'][0] + (FIN_M['le'][1] - FIN_M['le'][0]) * h
            te = FIN_M['te'][0] + (FIN_M['te'][1] - FIN_M['te'][0]) * h
            c = (le - fwd) / (le - te)
            Y = FIN_R['row'][0] + (FIN_R['row'][1] - FIN_R['row'][0]) * h
            lc = FIN_R['le'][0] + (FIN_R['le'][1] - FIN_R['le'][0]) * h
            tc = FIN_R['te'][0] + (FIN_R['te'][1] - FIN_R['te'][0]) * h
            return s._pick(s.side, lc + c * (tc - lc), Y)
        t = np.interp(fwd, s.lf, s.lt)
        X = TOP_LAND[0][1] + t * (TOP_LAND[-1][1] - TOP_LAND[0][1]); Y = TOP_CY - np.asarray(x) * TOP_K
        return s._pick(s.top, X, Y)


def main(src, psrc, dst, pdst):
    d = bytearray(open(src, 'rb').read())
    pb = bytearray(open(psrc, 'rb').read()); W, Hh, rows = read_pic(pb)
    NF = node('fexp.cjs', src)
    body = [f for f in NF if f['col'] in BODY]
    M = Mask()
    img = np.array([np.frombuffer(bytes(pb[rows[Hh-1-v]:rows[Hh-1-v] + W]), np.uint8) for v in range(Hh)])
    img0 = img.copy()
    other = Image.new('L', (W, Hh), 0)
    for f in NF:
        if f['uv'] and f['col'] not in BODY:
            ImageDraw.Draw(other).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
    other = np.array(other) > 0
    u0, v0, u1, v1 = SLAT_UV; other[v0:v1 + 1, u0:u1 + 1] = True        # wing slats stay plain grey
    painted = np.zeros((Hh, W), bool); done = np.zeros((Hh, W), bool); shared = []; nt = 0

    def fin_side(f):                  # 'out' / 'in' for the fin faces (fin plane at |x| ~ 21), else None
        P = np.array(f['P']); n = fnormal(d, f)
        if not (abs(n[0]) > SIDE_NX and P[:, 2].max() >= 15 and P[:, 1].max() < -20): return None
        return 'out' if n[0] * P[:, 0].mean() > 0 else 'in'

    def is_fin(f): return fin_side(f) == 'out'       # Kuoyi (F15_22): inner fin faces keep the original paint

    def lower(f):
        if fin_side(f) == 'in': return True           # own copy of the original picture when it shares painted texels
        n = fnormal(d, f)
        return n[2] <= TOP_NUP
    for f in sorted(body, key=lower):
        if f['lod'] != 0 or not f['uv'] or len(f['P']) < 3: continue
        m = Image.new('L', (W, Hh), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
        m = np.array(m) > 0
        fin = is_fin(f)
        if lower(f) or (abs(fnormal(d, f)[0]) > SIDE_NX and not fin):   # underside / other side faces: not painted
            if lower(f) and (painted & m).sum() > 3: shared.append(f)
            continue
        P = np.array(f['P'], float); n = newell(P)
        if not n.any(): continue
        o = P.mean(0)
        e1 = max((P[i] - P[0] for i in range(1, len(P))), key=np.linalg.norm); e1 = e1 - n * (e1 @ n) / (n @ n)
        if np.linalg.norm(e1) < 1e-6: continue
        e1 /= np.linalg.norm(e1); e2 = np.cross(n / np.linalg.norm(n), e1)
        Q = np.c_[(P - o) @ e1, (P - o) @ e2]
        T = np.linalg.lstsq(np.c_[Q, np.ones(len(Q))], np.array(f['uv'], float), rcond=None)[0]
        A = T[:2].T
        if abs(np.linalg.det(A)) < 1e-6: continue
        vv, uu = np.nonzero(m & ~other & ~done)
        if not len(uu): continue
        q2d = (np.c_[uu, vv] - T[2]) @ np.linalg.inv(A).T
        X = o + q2d[:, :1] * e1 + q2d[:, 1:] * e2
        K = M(X[:, 0], X[:, 1], X[:, 2], fin)
        for tu, tv, k in zip(uu, vv, K):
            if k and img[tv, tu] == 0xFF: img[tv, tu] = CAMO_FIN if fin else CAMO; nt += 1
        done[vv, uu] = True; painted[vv[K], uu[K]] = True
    img, nmove, nclr, add = own_pictures(d, img, img0, NF, shared)
    if LINE_TO is not None:                                           # panel lines darker than a darker body colour
        import tempfile
        tmp = tempfile.mktemp(suffix='.SH'); open(tmp, 'wb').write(d); NF2 = node('fexp.cjs', tmp); os.unlink(tmp)   # UVs after own_pictures
        bm = Image.new('L', (img.shape[1], img.shape[0]), 0)
        for f in NF2:
            if f['uv'] and f['col'] in BODY: ImageDraw.Draw(bm).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
        bm = np.array(bm) > 0; bm[:other.shape[0]] &= ~other
        img[bm & (img == 156)] = int(LINE_TO)
    nb = 0
    if BASE is not None:                                              # body colour (uniform: every 151 / 149 face + F6)
        B = int(BASE); rec = {151: B, 149: int(BASE149) if BASE149 else B - 2}
        for f in NF:
            if f['col'] in rec: d[CODE + f['o'] + 3] = rec[f['col']]; nb += 1
        NV = node('vexp.cjs', src)
        for q, lod, p, nn, vid in f6_records(d, NV['bufs'], NV['verts']):
            if d[q] in rec: d[q] = rec[d[q]]; nb += 1
    nn = 0
    if NOSE is not None:                                              # Kuoyi (F15_23): nose cone 0x9b
        import struct
        for f in NF:
            if min(p[1] for p in f['P']) >= 113 and not f['uv']:
                o = CODE + f['o']; assert d[o] == 0xFC
                d[o + 3] = int(NOSE); fl = struct.unpack_from('<H', d, o + 1)[0]
                struct.pack_into('<H', d, o + 1, (fl & ~2) | 1); nn += 1   # flat: no Gouraud blend with the body vertices
        print(f'nose cone: {nn} faces -> {NOSE}')
    open(dst, 'wb').write(d); open(pdst, 'wb').write(write_pic(bytes(pb), img))
    print(f'{pdst}: {nt} texels camo {CAMO}, {nmove} underside faces own picture (+{add} rows), {nclr} -> plain; '
          f'base {BASE}: {nb} face/F6 colours')


if __name__ == '__main__':
    main(*sys.argv[1:5])
