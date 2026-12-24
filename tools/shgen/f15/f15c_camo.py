#!/usr/bin/env python3
"""F-15C two-tone grey camouflage (Kuoyi 2026-12-24: "為 F15C.SH 加入圖中的迷彩，原先灰色不動 線條也都保留",
reference = ref/F15C_modeagle.png, Afterburner Decals sheet: FS 36176 dark patches over FS 36251).

Runs on the f15/build.sh shape stage (s2.SH, before stores) with PIC/_F15.PIC.  Only the dark FS 36176 patches are
added; every other colour, the light grey (151 / 149) and all panel lines (156) stay as they are.
  - the reference is projected onto the model: upper surfaces from the top view (nose left), side-facing surfaces
    (|normal x| > 0.55: fins, fuselage sides) from the side view (nose left, used for both sides); underside untouched
  - faces / F6 (Gouraud) vertices with colour 151 / 149 inside a dark patch -> DARK; Gouraud faces whose vertices
    differ -> flat (FA blends the colour index)
  - texels of textured body faces inside a dark patch -> DARK (lines kept); grey underside faces that share their
    picture with a painted upper face get their own copy (f15i_look.own_pictures), so they keep grey + lines
usage: f15c_camo.py IN.SH IN.PIC OUT.SH OUT.PIC
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'f15e'))
from f15i_look import CODE, node, read_pic, newell, fnormal, f6_records, own_pictures, write_pic, SIDE_NX, TOP_NUP

REF = os.path.join(H, 'ref', 'F15C_modeagle.png')
BODY = (151, 149)
DARK = 157                     # FS 36176; under FA lighting 151 -> 210 grey, 157 -> 165 (ref ratio 0.77)
LINES = (156,)
REFDARK, REFLIGHT = (121, 129, 132), (160, 162, 159)
# top view (nose left): centre row, px per unit across, fwd landmarks model fwd -> image column
TOP_CY, TOP_K = 162.5, 162.5 / 68
TOP_LAND = [(-80, 485), (-64, 479), (-17, 350), (135, 3)]
# side view (left side, nose left): image columns for the same length fraction, fin top row
SIDE_X = (474, 2)              # tail end column, nose column (fraction 0 -> 1)
SIDE_TOP, SIDE_K = 515, TOP_K * 472 / 482


class Ref:
    def __init__(self, ext):
        from scipy import ndimage
        a = np.array(Image.open(REF).convert('RGB')).astype(int)
        dd = np.linalg.norm(a - REFDARK, axis=2); dl = np.linalg.norm(a - REFLIGHT, axis=2)
        ok = (np.minimum(dd, dl) < 22)
        cls = dd < dl
        idx = ndimage.distance_transform_edt(~ok, return_indices=True)[1]
        self.dark = cls[idx[0], idx[1]]
        self.ext = ext
        f = np.array([a for a, b in TOP_LAND], float); px = np.array([b for a, b in TOP_LAND], float)
        self.lf, self.lt = f, (px - TOP_LAND[0][1]) / (TOP_LAND[-1][1] - TOP_LAND[0][1])

    def t(self, f):
        return np.interp(f, self.lf, self.lt)

    def __call__(self, p, n):
        p = np.asarray(p, float); n = np.broadcast_to(np.asarray(n, float), p.shape)
        t = self.t(p[..., 1])
        tx = TOP_LAND[0][1] + t * (TOP_LAND[-1][1] - TOP_LAND[0][1]); ty = TOP_CY - p[..., 0] * TOP_K
        sx = SIDE_X[0] + t * (SIDE_X[1] - SIDE_X[0]); sy = SIDE_TOP + (self.ext[2][1] - p[..., 2]) * SIDE_K
        side = np.abs(n[..., 0]) > SIDE_NX
        X = np.where(side, sx, tx); Y = np.where(side, sy, ty)
        h, w = self.dark.shape
        dk = self.dark[np.clip(np.round(Y).astype(int), 0, h - 1), np.clip(np.round(X).astype(int), 0, w - 1)]
        return dk & (side | (n[..., 2] > TOP_NUP))


def main(src, psrc, dst, pdst):
    d = bytearray(open(src, 'rb').read())
    pb = bytearray(open(psrc, 'rb').read()); W, Hh, rows = read_pic(pb)
    NF, NV = node('fexp.cjs', src), node('vexp.cjs', src)
    body = [f for f in NF if f['col'] in BODY]
    P0 = np.array([p for f in NF if f['lod'] == 0 for p in f['P']], float); P0[:, 2] = np.clip(P0[:, 2], -12, None)
    ref = Ref(list(zip(P0.min(0), P0.max(0))))
    dark = lambda p, n: bool(ref(np.asarray(p, float)[None], np.asarray(n, float)[None])[0])
    nf = 0
    for f in body:
        P = np.array(f['P'], float)
        if dark(P.mean(0), fnormal(d, f)):
            assert d[CODE + f['o']] == 0xFC; d[CODE + f['o'] + 3] = DARK; nf += 1
    vcol = {}; n6 = 0
    for q, lod, p, n, vid in f6_records(d, NV['bufs'], NV['verts']):
        if d[q] not in BODY: continue
        if dark(p, n): d[q] = DARK; n6 += 1
        vcol[vid] = d[q]
    ng = 0
    for f in body:
        fl = struct.unpack_from('<H', d, CODE + f['o'] + 1)[0]
        if fl & 2 and len({vcol.get(v, -1) for v in f['vids']}) > 1:
            struct.pack_into('<H', d, CODE + f['o'] + 1, (fl & ~2) | 1)   # 0x01 = solid face colour under the texture (else 0xFF texels draw nothing); ng += 1
    # texels
    img = np.array([np.frombuffer(bytes(pb[rows[Hh-1-v]:rows[Hh-1-v] + W]), np.uint8) for v in range(Hh)])
    img0 = img.copy()
    other = Image.new('L', (W, Hh), 0)
    for f in NF:
        if f['uv'] and f['col'] not in BODY:
            ImageDraw.Draw(other).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
    other = np.array(other) > 0
    painted = np.zeros((Hh, W), bool); done = np.zeros((Hh, W), bool); shared = []; nt = 0

    def lower(f):
        n = fnormal(d, f); return abs(n[0]) <= SIDE_NX and n[2] <= TOP_NUP
    for f in sorted(body, key=lower):
        if f['lod'] != 0 or not f['uv'] or len(f['P']) < 3: continue
        m = Image.new('L', (W, Hh), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
        m = np.array(m) > 0
        if lower(f):
            if (painted & m).sum() > 3: shared.append(f)
            continue
        P = np.array(f['P'], float); n = newell(P)
        if not n.any(): continue
        nout = fnormal(d, f); o = P.mean(0)
        e1 = max((P[i] - P[0] for i in range(1, len(P))), key=np.linalg.norm); e1 = e1 - n * (e1 @ n)
        if np.linalg.norm(e1) < 1e-6: continue
        e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
        Q = np.c_[(P - o) @ e1, (P - o) @ e2]
        T = np.linalg.lstsq(np.c_[Q, np.ones(len(Q))], np.array(f['uv'], float), rcond=None)[0]
        A = T[:2].T
        if abs(np.linalg.det(A)) < 1e-6: continue
        vv, uu = np.nonzero(m & ~other & ~done)
        if not len(uu): continue
        q2d = (np.c_[uu, vv] - T[2]) @ np.linalg.inv(A).T
        X = o + q2d[:, :1] * e1 + q2d[:, 1:] * e2
        K = ref(X, nout)
        for tu, tv, k in zip(uu, vv, K):
            if k and img[tv, tu] not in LINES: img[tv, tu] = DARK; nt += 1
        done[vv, uu] = True; painted[vv[K], uu[K]] = True
    img, nmove, nclr, add = own_pictures(d, img, img0, NF, shared)
    open(dst, 'wb').write(d); open(pdst, 'wb').write(write_pic(bytes(pb), img))
    print(f'{dst}: {nf} faces + {n6} F6 colours -> dark {DARK}, {ng} faces flat; {pdst}: {nt} texels dark, '
          f'{nmove} underside faces own picture (+{add} rows), {nclr} -> plain')


if __name__ == '__main__':
    main(*sys.argv[1:5])
