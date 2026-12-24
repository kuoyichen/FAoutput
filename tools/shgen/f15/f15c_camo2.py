#!/usr/bin/env python3
"""F-15C light-blue top camouflage, second try (Kuoyi 2026-12-24: "我想再試一次 _F15.PIC 的迷彩…現在先做機身上面，尾翼和機頭都不動，
比對我給你的三視圖頂視部分，用淺藍（F23那種藍）畫出機翼兩片，駕駛艙後一條，引擎艙上兩條，水平尾翼上兩小片迷彩").

F15_12 (f15c_camo.py) was rejected because face colours / Gouraud vertex colours made patches that follow the face
triangles.  Here NO face or vertex colour changes: the patches are painted only into the PIC texels, so their edges
are the irregular edges of the drawing.
  - patch shapes = the dark FS 36176 areas of the top view of ref/F15C_modeagle.png (same Afterburner Decals sheet as
    Kuoyi's upload), cleaned (closing/opening) and split into connected areas; kept: 2 wing patches, the stripe behind
    the cockpit (the nose part of that area, ahead of the canopy rear, is dropped), 2 nacelle stripes, 2 stabilator
    patches.  Vertical fins, nose, canopy and underside are not touched.
  - image -> model mapping = f15c_camo's calibrated top view (TOP_LAND, TOP_CY, TOP_K)
  - every texel of an upward-facing textured LOD0 body face (colour 151/149) whose 3D point falls in a patch -> BLUE
    (78 = the YF-23's light blue) where the texel is plain 0xFF (the face's grey); panel lines, vents and
    other details stay.  Underside faces that share texels with a painted
    top face get their own copy of the original picture (f15i_look.own_pictures).
  - the spine between the intakes is drawn with untextured (Gouraud) triangles, which cannot carry texels; f15_spine.py
    (run at the end of build.sh) re-draws them as textured faces mapped onto a new top-view spine block in the PIC; this
    script paints that block (SPINE_BLOCK) with the same patch mask.
usage: f15c_camo2.py IN.SH IN.PIC OUT.SH OUT.PIC
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, '..', 'f15e'))
from f15i_look import CODE, node, read_pic, newell, fnormal, own_pictures, write_pic, f6_records, TOP_NUP
from f15c_camo import REF, REFDARK, REFLIGHT, TOP_CY, TOP_K, TOP_LAND

BODY = (151, 149)
CAMO = int(os.environ.get('F15C_CAMO', '78'))     # patch colour
BASE = os.environ.get('F15C_BASE')                # body colour for face/F6 colour 151; None = keep
BASE149 = os.environ.get('F15C_BASE149')          # body colour for face/F6 colour 149 (default BASE - 2)
LINE_TO = os.environ.get('F15C_LINES')            # panel-line texels 156 in body pictures -> this colour; None = keep
SLAT_UV = (94, 118, 243, 135)   # texel box of the 4 leading-edge slat faces (0x404a/0x40cf R, 0x4425/0x44b6 L; fexp misses L)
WING_SCALE = 0.9               # Kuoyi: wing patches 90 % of the drawing's size
NOSE_COL = 100                 # the nose / spine-stripe area starts at the nose tip (col 3); wing patches start at col 136


def patch_mask():
    """bool image (ref pixels): the 7 patches"""
    from scipy import ndimage
    a = np.array(Image.open(REF).convert('RGB')).astype(int)
    top = np.zeros(a.shape[:2], bool); top[:330] = True               # top view only
    dd = np.linalg.norm(a - REFDARK, axis=2); dl = np.linalg.norm(a - REFLIGHT, axis=2)
    dark = (dd < 30) & (dd < dl) & top
    dark = ndimage.binary_opening(ndimage.binary_closing(dark, iterations=2), iterations=1)
    lab, n = ndimage.label(dark)
    keep = np.zeros_like(dark)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    for i in range(1, n + 1):
        m = lab == i
        ys, xs = np.nonzero(m)
        if len(xs) < 500 or xs.max() < 140: continue                  # legend boxes / specks
        if xs.min() < NOSE_COL: continue                              # nose + stripe behind the cockpit: not painted
        if len(xs) > 6000:                                            # wing patch: shrink about its centre
            cy, cx = ys.mean(), xs.mean()
            sy = np.clip(np.round(cy + (yy - cy) / WING_SCALE).astype(int), 0, a.shape[0] - 1)
            sx = np.clip(np.round(cx + (xx - cx) / WING_SCALE).astype(int), 0, a.shape[1] - 1)
            m = m[sy, sx]
        keep |= m
    return keep


class Mask:
    def __init__(s):
        s.m = patch_mask()
        f = np.array([a for a, b in TOP_LAND], float); px = np.array([b for a, b in TOP_LAND], float)
        s.lf, s.lt = f, (px - TOP_LAND[0][1]) / (TOP_LAND[-1][1] - TOP_LAND[0][1])

    def __call__(s, x, fwd):
        t = np.interp(fwd, s.lf, s.lt)
        X = TOP_LAND[0][1] + t * (TOP_LAND[-1][1] - TOP_LAND[0][1]); Y = TOP_CY - np.asarray(x) * TOP_K
        h, w = s.m.shape
        return s.m[np.clip(np.round(Y).astype(int), 0, h - 1), np.clip(np.round(X).astype(int), 0, w - 1)]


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

    def lower(f):
        n = fnormal(d, f)
        return n[2] <= TOP_NUP
    for f in sorted(body, key=lower):
        if f['lod'] != 0 or not f['uv'] or len(f['P']) < 3: continue
        m = Image.new('L', (W, Hh), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
        m = np.array(m) > 0
        if lower(f):
            if (painted & m).sum() > 3: shared.append(f)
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
        K = M(X[:, 0], X[:, 1])
        for tu, tv, k in zip(uu, vv, K):
            if k and img[tv, tu] == 0xFF: img[tv, tu] = CAMO; nt += 1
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
    open(dst, 'wb').write(d); open(pdst, 'wb').write(write_pic(bytes(pb), img))
    print(f'{pdst}: {nt} texels camo {CAMO}, {nmove} underside faces own picture (+{add} rows), {nclr} -> plain; '
          f'base {BASE}: {nb} face/F6 colours')


if __name__ == '__main__':
    main(*sys.argv[1:5])
