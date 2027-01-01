#!/usr/bin/env python3
"""CVN64 textures = the factory Kitty Hawk PICs (FA_2.LIB, CV-63) with the hull number 63 -> 64.

Kuoyi 2026-12-26: CVN64 Constellation from the stock Kitty Hawk, only the bow-deck and island numbers change.
  * deck number (_KITT.PIC, burnt _KITT_A.PIC: the stock 63 box u5..29, rows 64..84): Kuoyi's strip ref/hull_60_67.png
    (8 cells 60..67, the fifth = 64), flipped top/bottom like his 68..83 strip (cvn70_pic.py): the stock 63 has the 3 on
    top (small rows) and the 6 below, his cells read the other way round.
  * island number (_KITTT.PIC, two 63s: right plate rows 35..58 / cols 151..175, left plate rows 100..124 / cols 92..117,
    whose upper half lies in a pipe's shadow): the '64' of Kuoyi's number sheet (cvn/hullnum.py, white with a dark drop
    shadow), blended over the plate's own grey, darkened where the plate is in shadow. _KITTTD.PIC has no number.
usage: python3 cvn64_pic.py FACTORY_DIR OUT_DIR   (writes _CVN64.PIC _CVN64_A.PIC _CVN64T.PIC _CVN64TD.PIC)"""
import os, sys, shutil
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ww2cv')); sys.path.insert(0, os.path.join(HERE, '..', 'cvn70'))
sys.path.insert(0, os.path.join(HERE, '..', 'cvn'))
import cv_pic, hullnum
from cvn70_pic import Pic, find

STRIP, CELL, NCELL = os.path.join(HERE, 'ref', 'hull_60_67.png'), 4, 8     # cell 0 = 60 -> 4 = 64
DECK = dict(u0=5, u1=29, r0=64, r1=84)                                      # stock 63 in _KITT.PIC (with its grey outline)
# island 63s: (top row, left col, rows, cols, background column)
ISL63 = [(35, 151, 24, 25, 150), (100, 92, 25, 26, 91)]
NUM = 64


def deck_glyph(h, w):
    s = np.array(Image.open(STRIP).convert('RGB')).astype(int)
    cw = s.shape[1] // NCELL
    c = s[:, CELL * cw:(CELL + 1) * cw][::-1]                           # flip top/bottom
    mag = (c[:, :, 0] > 200) & (c[:, :, 2] > 200) & (c[:, :, 1] < 80)   # his magenta specks
    lum = c.sum(2)
    ys, xs = np.nonzero((lum > 400) & ~mag)
    c, mag = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1], mag[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    for y, x in zip(*np.nonzero(mag)):                                  # speck -> a non-speck neighbour
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < c.shape[0] and 0 <= xx < c.shape[1] and not mag[yy, xx]: c[y, x] = c[yy, xx]; break
    ri = ((np.arange(h) + 0.5) * c.shape[0] / h).astype(int); ci = ((np.arange(w) + 0.5) * c.shape[1] / w).astype(int)
    return c[ri][:, ci]


def deck(pics):
    """pics: [Pic]; the first is the factory _KITT.PIC"""
    D = DECK; ref = pics[0].a[D['r0']:D['r1'] + 1, D['u0']:D['u1'] + 1].copy()
    lum = cv_pic.pal()[ref].sum(-1); mask = lum > 380                   # the glyph (white + grey outline)
    for P in pics:
        (_, y, x), = find(P.a, ref, mask, 1, 0.9)
        h, w = ref.shape
        box = P.a[y:y + h, x:x + w]
        near = P.a[y:y + h, x + w + 2:x + w + 24].ravel()               # deck beside the number
        vals, cnt = np.unique(near, return_counts=True)
        keep = vals[np.argsort(-cnt)][:3]
        box[:] = np.random.default_rng(6464).choice(keep, size=box.shape)
        g = deck_glyph(h - 2, w - 2)                                    # 1 px margin like the stock outline
        m = g.sum(2) > 400
        idx = cv_pic.nearest(g[m], allowed=sorted(set(np.unique(ref).tolist())))   # only the stock 63's colours
        sub = box[1:-1, 1:-1]; sub[m] = idx


def inpaint(a, y, x, h, w, pal):
    """the plate under the old number: the number's pixels (white strokes and their dark edge / drop shadow, found by
    the stock glyph pattern = bright or dark against the box border's grey, plus 1 px) are refilled by diffusion from the
    plate pixels around them, so the pipe's diagonal shadow edge carries on through the box"""
    from scipy import ndimage
    m0 = 3
    win = a[y - m0:y + h + m0, x - m0:x + w + m0]; L = pal[win].sum(-1).astype(float)
    hi = L > 600                                                         # white strokes (lit) ...
    rel = L - ndimage.median_filter(L, size=9)
    num = hi | (rel > 70) | (rel < -70)                                  # ... strokes / edges in the shadow
    core = np.zeros_like(num); core[m0:-m0, m0:-m0] = True
    bad = ndimage.binary_dilation(num & core, iterations=1) & core
    col = pal[win].astype(float); col[bad] = np.nan
    for _ in range(400):
        if not np.isnan(col).any(): break
        nb = np.stack([np.roll(col, s, ax) for ax in (0, 1) for s in (1, -1)])
        avg = np.nanmean(nb, 0)
        fill = np.isnan(col) & ~np.isnan(avg)
        col[fill] = avg[fill]
    out = win.copy()
    for r, c in zip(*np.nonzero(bad)):
        out[r, c] = cv_pic.nearest(col[r, c][None], allowed=hullnum.RAMP)[0]
    return out[m0:m0 + h, m0:m0 + w]


def isl(P):
    pal = cv_pic.pal()
    plate = np.median(pal[P.a[35:59, 150]].sum(-1))                     # lit plate brightness
    for y, x, h, w, bc in ISL63:
        blk = P.a[y:y + h, x:x + w]
        assert (pal[blk].sum(-1) > 600).sum() > 40, ('island 63 not found', y, x)
        blk[:] = inpaint(P.a, y, x, h, w, pal)
        bg = blk[:, 0].copy()
        gh = h - 1; gw = min(w - 1, round(gh * hullnum.ASPECT))
        rgb, cov = hullnum.glyph(NUM, gh, gw)
        x0 = (w - gw) // 2
        for yy in range(gh):
            k = min(1.0, pal[blk[yy]].sum(-1).mean() / plate)          # in the pipe's shadow: darker number
            for xx in range(gw):
                c = cov[yy, xx]
                if c < 0.08: continue
                b = pal[blk[yy, x0 + xx]].astype(float)
                m = c * rgb[yy, xx] * k + (1 - c) * b
                blk[yy, x0 + xx] = cv_pic.nearest(m[None], allowed=hullnum.RAMP)[0]


def main(fac, outd):
    os.makedirs(outd, exist_ok=True)
    hull, wreck = Pic(os.path.join(fac, '_KITT.PIC')), Pic(os.path.join(fac, '_KITT_A.PIC'))
    deck([hull, wreck])
    tw = Pic(os.path.join(fac, '_KITTT.PIC'))
    isl(tw)
    for P, n in ((hull, '_CVN64.PIC'), (wreck, '_CVN64_A.PIC'), (tw, '_CVN64T.PIC')):
        P.save(os.path.join(outd, n)); print(os.path.join(outd, n))
    shutil.copy(os.path.join(fac, '_KITTTD.PIC'), os.path.join(outd, '_CVN64TD.PIC'))


if __name__ == '__main__':
    main(*sys.argv[1:3])
