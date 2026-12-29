#!/usr/bin/env python3
"""Kuoyi's spine / CFT pictures (2026-12-29, "F16 Spine Texture.png" / "F16 CFT Texture.png": side views and top views,
nose to the left, baked shading) -> unrolled strips in the free rows 226-255 of the shared _F16.PIC (u8 UVs, nobody's
faces use those rows: F16, F16D, F16XL and the variants checked).

Strip texel (column, row) = surface point at fwd f (column 0 = front of the part) and arc fraction a (spine: base -> top
centre line; CFT: inner base -> outer base) of the RIGHT side rings (f16_spine_cft.py RINGS_OUT).  The point is painted
from the side view where the surface faces sideways (|nx| >= |nup|) and from the top view elsewhere; the picture is fitted
column by column to the part's silhouette (height for the side view, width for the top view), so the strips follow the
drawing.  Both sides use the same strip (the left side is the mirror image on the model).

usage: f16_sc_pic.py IN.PIC OUT.PIC RINGS.json SPINE.png CFT.png [preview.png]"""
import json, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
from f16_twoseat import read_pic, write_pic
import f16_spine_cft as G

PAL = os.path.join(HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL')
GREYS = list(range(144, 160))
LINED = float(os.environ.get('LINED', '28')); LINEN = int(os.environ.get('LINEN', '2')); BLUR = int(os.environ.get('BLUR', '6')); CON = float(os.environ.get('CON', '0.45'))           # FA grey ramp (144 white .. 159 near black)


def views(png):
    """non-black bands of the picture (top to bottom): [(y0, y1, x0, x1, mask)]"""
    a = np.array(Image.open(png).convert('RGB')).astype(float)
    m = a.max(axis=2) > 30
    rows = np.nonzero(m.any(axis=1))[0]
    segs = []; s = p = rows[0]
    for r in rows[1:]:
        if r > p + 3: segs.append((s, p)); s = r
        p = r
    segs.append((s, p))
    out = []
    for y0, y1 in segs:
        cols = np.nonzero(m[y0:y1 + 1].any(axis=0))[0]
        out.append((y0, y1, cols.min(), cols.max()))
    return a.mean(axis=2), m, out


class Part:
    def __init__(s, rings):
        s.R = [np.array(r, float) for r in rings]                     # each ring: points (x, fwd, up), right side
        s.F = [r[0][1] for r in s.R]
    def ring_at(s, f):
        F = s.F
        for i in range(len(F) - 1):
            if F[i] >= f >= F[i + 1]:
                t = (F[i] - f) / (F[i] - F[i + 1]) if F[i] != F[i + 1] else 0
                return s.R[i] * (1 - t) + s.R[i + 1] * t
        return s.R[0] if f > F[0] else s.R[-1]
    def point(s, f, a):
        R = s.ring_at(f)
        seg = np.hypot(np.diff(R[:, 0]), np.diff(R[:, 2])); L = np.concatenate([[0], np.cumsum(seg)])
        t = a * L[-1]; k = min(np.searchsorted(L, t, side='right') - 1, len(R) - 2)
        w = (t - L[k]) / seg[k] if seg[k] else 0
        return R[k] * (1 - w) + R[k + 1] * w


def build(part, reg, img, mask, vside, vtop, top_mode, scale):
    u0, v0, nc, nr, fa, fb = reg
    out = np.zeros((nr, nc), float)
    sy0, sy1, sx0, sx1 = vside; ty0, ty1, tx0, tx1 = vtop
    def uniform_filter(a, k):            # box mean (integral image)
        r = k // 2; P = np.pad(a, r + 1, mode='edge'); S = P.cumsum(0).cumsum(1)
        H, W = a.shape
        return (S[k:k + H, k:k + W] - S[:H, k:k + W] - S[k:k + H, :W] + S[:H, :W]) / (k * k)
    k = 2 * BLUR + 1
    blur = uniform_filter(np.where(mask, img, 0).astype(float), k) / np.maximum(uniform_filter(mask.astype(float), k), 1e-3)
    msd = np.median(img[sy0:sy1 + 1][mask[sy0:sy1 + 1]]); mtp = np.median(img[ty0:ty1 + 1][mask[ty0:ty1 + 1]])
    kside, ktop = 1.0, msd / mtp
    def blurp(y, x, hy, hx):
        return blur[int(max(0, y - hy)):int(y + hy) + 1, int(max(0, x - hx)):int(x + hx) + 1]
    def col_extent(y0, y1, x):
        c = np.nonzero(mask[y0:y1 + 1, int(round(x))])[0]
        return (y0 + c.min(), y0 + c.max()) if len(c) else (None, None)
    # view per ROW (arc position), by the mean surface normal along the part: no patchy side/top switching
    rowside = []
    for r in range(nr):
        a = r / (nr - 1); acc = 0
        for f in np.linspace(fa - 2, fb + 2, 15):
            e = 1e-3
            dA = part.point(f, min(1, a + e)) - part.point(f, max(0, a - e))
            dF = part.point(f - 0.5, a) - part.point(f + 0.5, a)
            n = np.cross(dF, dA); acc += abs(n[0]) / (np.linalg.norm(n) or 1) - abs(n[2]) / (np.linalg.norm(n) or 1)
        rowside.append(acc >= 0)
    for c in range(nc):
        f = fa - c / (nc - 1) * (fa - fb)
        R = part.ring_at(f)
        for r in range(nr):
            a = r / (nr - 1)
            P = part.point(f, a)
            e = 1e-3
            dA = part.point(f, min(1, a + e)) - part.point(f, max(0, a - e))
            dF = part.point(f - 0.5, a) - part.point(f + 0.5, a)
            n = np.cross(dF, dA)                                    # (x, fwd, up)
            side = rowside[r]
            if side:
                x = sx0 + c / (nc - 1) * (sx1 - sx0)
                yt, yb = col_extent(sy0, sy1, x)
                if yt is None: out[r, c] = np.nan; continue
                lo, hi = R[:, 2].min(), R[:, 2].max()
                y = yb - (P[2] - lo) / ((hi - lo) or 1) * (yb - yt)
                sx, sy = (sx1 - sx0) / nc, (yb - yt) / nr
            else:
                x = tx0 + c / (nc - 1) * (tx1 - tx0)
                yt, yb = col_extent(ty0, ty1, x)
                if yt is None: out[r, c] = np.nan; continue
                if top_mode == 'spine':                          # centre line = top of the spine; right side = upper half
                    yc = (yt + yb) / 2; xm = R[:, 0].max() or 1
                    y = yc - P[0] / xm * (yc - yt)
                else:                                            # CFT: inner edge = bottom of the shape, outer = top
                    lo, hi = R[:, 0].min(), R[:, 0].max()
                    y = yb - (P[0] - lo) / ((hi - lo) or 1) * (yb - yt)
                sx, sy = (tx1 - tx0) / nc, (yb - yt) / nr
            hx, hy = max(1, sx / 2), max(1, sy / 2)
            patch = img[int(max(0, y - hy)):int(y + hy) + 1, int(max(0, x - hx)):int(x + hx) + 1]
            pm = mask[int(max(0, y - hy)):int(y + hy) + 1, int(max(0, x - hx)):int(x + hx) + 1]
            if not pm.any(): out[r, c] = np.nan; continue
            # smooth base (the drawing's dither averaged away) + panel lines / rivets kept: a line pixel in the patch
            # (darker than the local blur by LINED) wins
            yy, xx = int(min(max(y, 0), img.shape[0] - 1)), int(min(max(x, 0), img.shape[1] - 1))
            base = blur[yy, xx] * (kside if side else ktop)
            base = msd + (base - msd) * CON              # the drawing's baked shading, softened (FA lights the faces too)
            lp = patch[pm & (patch < blurp(y, x, hy, hx) - LINED)]
            out[r, c] = min(base, lp.mean() * (kside if side else ktop)) if len(lp) >= LINEN else base
    # fill holes from the neighbours along the row
    for r in range(nr):
        row = out[r]; ok = ~np.isnan(row)
        if ok.any(): out[r] = np.interp(np.arange(nc), np.nonzero(ok)[0], row[ok])
    return out * scale


def quant(g):
    p = np.frombuffer(open(PAL, 'rb').read()[:768], np.uint8).reshape(256, 3).astype(float)
    if p.max() < 64: p = p * 255 / 63
    lum = np.array([p[i].mean() for i in GREYS])
    return np.array(GREYS, np.uint8)[np.abs(g[..., None] - lum[None, None, :]).argmin(axis=2)]


def main(src, dst, rings, spng, cpng, prev=None):
    pic = open(src, 'rb').read(); img = read_pic(pic).copy()
    Rj = json.load(open(rings))
    res = {}
    for key, png, reg, mode in (('S', spng, G.SP_REG, 'spine'), ('R', cpng, G.CFT_REG, 'cft')):
        if key not in Rj: continue
        g, m, V = views(png)
        side, top = V[0], V[2]                                     # 1st band = left side view (nose left), 3rd = top
        med = np.median(g[m])
        strip = build(Part(Rj[key]), reg, g, m, side, top, mode, float(os.environ.get('BRIGHT', '149')) / med)
        q = quant(strip)
        u0, v0, nc, nr = reg[:4]
        img[v0:v0 + nr, u0:u0 + nc] = q
        res[key] = q
    open(dst, 'wb').write(write_pic(pic, img))
    if prev:
        p = np.frombuffer(open(PAL, 'rb').read()[:768], np.uint8).reshape(256, 3)
        if p.max() < 64: p = (p.astype(int) * 255 // 63).astype(np.uint8)
        rows = [p[res[k]] for k in res]
        Image.fromarray(np.vstack(rows)).resize((rows[0].shape[1] * 6, sum(r.shape[0] for r in rows) * 6), Image.NEAREST).save(prev)
    print(dst, 'strips', {k: v.shape for k, v in res.items()})


if __name__ == '__main__':
    main(*sys.argv[1:])
