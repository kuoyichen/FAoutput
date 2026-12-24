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
from f15i_look import CODE, node, read_pic, newell, fnormal, own_pictures, write_pic, TOP_NUP
from f15c_camo import REF, REFDARK, REFLIGHT, TOP_CY, TOP_K, TOP_LAND
import f15_spine

BODY = (151, 149)
BLUE = 78                      # YF-23 light blue (PIC/_F23.PIC)
CANOPY_REAR_COL = 182          # ref column of the canopy rear: the nose part of the spine area is ahead of it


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
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) < 500: continue                                    # legend boxes are left of col 140 / below
        if xs.max() < 140: continue
        m = lab == i
        if xs.min() < CANOPY_REAR_COL:                                # nose + stripe behind the cockpit: keep the stripe
            m &= (np.arange(a.shape[1]) >= CANOPY_REAR_COL)[None]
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
    painted = np.zeros((Hh, W), bool); done = np.zeros((Hh, W), bool); shared = []; nt = 0

    def lower(f):
        return fnormal(d, f)[2] <= TOP_NUP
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
            if k and img[tv, tu] == 0xFF: img[tv, tu] = BLUE; nt += 1
        done[vv, uu] = True; painted[vv[K], uu[K]] = True
    img, nmove, nclr, add = own_pictures(d, img, img0, NF, shared)
    # spine block (f15_spine.py maps the spine triangles onto it): 0xFF = the face's own grey, BLUE in the stripe
    u0, v0, bw, bh = f15_spine.block_rect(img)
    img = np.vstack([img, np.full((bh, img.shape[1]), 0xFF, np.uint8)])
    assert img.shape[0] <= 1024                                       # FA row-pointer table
    for v in range(bh):
        for u in range(bw):
            x, fw = f15_spine.texel_to_model(u, v)
            img[v0 + v, u0 + u] = BLUE if M(x, fw) else 0xFF
    open(dst, 'wb').write(d); open(pdst, 'wb').write(write_pic(bytes(pb), img))
    print(f'{pdst}: {nt} texels blue {BLUE}, {nmove} underside faces own picture (+{add} rows), {nclr} -> plain; '
          f'spine block {bw}x{bh} at ({u0},{v0})')


if __name__ == '__main__':
    main(*sys.argv[1:5])
