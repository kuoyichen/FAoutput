#!/usr/bin/env python3
"""CVN70 textures = the factory Nimitz PICs (FA_2.LIB, really CVN-69 Eisenhower) with the hull number 69 -> 70.

Kuoyi 2026-12-26: CVN70 is the stock Nimitz, only the bow-deck and island numbers change to 70.
  * deck number (_NIMZ.PIC, burnt _NIMZ_A.PIC): Kuoyi's hull-number strip ref/hull_68_83.png (16 cells 68..83, the
    third = 70). His cells are the stock glyph mirrored (his 69 cell = the stock 69 flipped top/bottom), so the cell is
    flipped top/bottom: in the PIC the glyph tops point to small u (= the bow) and the first digit lies at the bottom
    (= port), as the stock 69 reads from astern.
  * island number (_NIMZT.PIC, damaged _NIMZT_A.PIC, two 69s there): v2 = the '70' of Kuoyi's number sheet
    ref/hull_59_80.png (white, black edge), area-scaled to 24 x 24 px and blended over the plate's own grey.
The 69s are found by matching the stock glyphs, so the burnt copies are handled the same way.
usage: python3 cvn70_pic.py FACTORY_DIR OUT_DIR   (writes _CVN70.PIC _CVN70_A.PIC _CVN70T.PIC _CVN70TA.PIC)"""
import os, sys, struct
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ww2cv'))
import cv_pic

STRIP, CELL = os.path.join(HERE, 'ref', 'hull_68_83.png'), 2          # cell 0 = 68 -> 2 = 70
DECK = dict(u0=72, u1=97, r0=552, r1=572)                               # stock 69 in _NIMZ.PIC (with its grey outline)
ISL = dict(u0=134, u1=159, r0=34, r1=58)                                # stock 69 in _NIMZT.PIC (with shadows)


class Pic:
    def __init__(self, path):
        self.b = bytearray(open(path, 'rb').read())
        fmt, self.w, self.h = struct.unpack_from('<HII', self.b, 0)
        assert fmt == 0 and self.w == 256
        ro, rs = struct.unpack_from('<II', self.b, 0x22)
        self.offs = struct.unpack_from('<%dI' % self.h, self.b, ro)
        self.a = np.array([np.frombuffer(bytes(self.b[o:o + 256]), np.uint8) for o in self.offs])

    def save(self, path):
        for y, o in enumerate(self.offs): self.b[o:o + 256] = self.a[y].tobytes()
        open(path, 'wb').write(self.b)


def find(a, t, mask, n, thr=0.8):
    """top-left corners of the n best matches of template t (only where mask) in a"""
    th, tw = t.shape; best = []
    for y in range(a.shape[0] - th + 1):
        for x in range(a.shape[1] - tw + 1):
            s = (a[y:y + th, x:x + tw][mask] == t[mask]).mean()
            if s >= thr: best.append((s, y, x))
    best.sort(reverse=True); out = []
    for s, y, x in best:
        if all(abs(y - yy) > th or abs(x - xx) > tw for _, yy, xx in out): out.append((s, y, x))
        if len(out) == n: break
    assert len(out) == n, (n, out)
    return out


def deck_glyph(h, w):
    s = np.array(Image.open(STRIP).convert('RGB')).astype(int)
    cw = s.shape[1] // 16
    c = s[:, CELL * cw:(CELL + 1) * cw][::-1]                           # flip top/bottom (see the docstring)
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
    """pics: [(Pic, is_template)] ; the first is the factory _NIMZ.PIC"""
    D = DECK; ref = pics[0].a[D['r0']:D['r1'] + 1, D['u0']:D['u1'] + 1].copy()
    lum = cv_pic.pal()[ref].sum(-1); mask = lum > 380                   # the glyph (white + grey outline)
    for P in pics:
        (_, y, x), = find(P.a, ref, mask, 1, 0.9)
        h, w = ref.shape
        box = P.a[y:y + h, x:x + w]
        near = P.a[y:y + h, x + w + 2:x + w + 24].ravel()               # deck beside the number (aft of it)
        vals, cnt = np.unique(near, return_counts=True)
        keep = vals[np.argsort(-cnt)][:3]
        box[:] = np.random.default_rng(7070).choice(keep, size=box.shape)
        g = deck_glyph(h - 2, w - 2)                                    # 1 px margin like the stock outline
        m = g.sum(2) > 400
        idx = cv_pic.nearest(g[m], allowed=sorted(set(np.unique(ref).tolist())))   # only the stock 69's colours
        sub = box[1:-1, 1:-1]; sub[m] = idx


def isl_strokes(h, r0, r1):
    """'70' skeleton on the stock island grid: per digit 13 cols, stroke cols 2..9 (0 = background), rows r0..r1"""
    S = np.zeros((h, 26), bool)
    S[r0, 2:10] = True; S[r0:r1 + 1, 9] = True                          # 7: top bar + right stroke
    o = 13
    S[r0, o + 2:o + 10] = True; S[r1, o + 2:o + 10] = True               # 0: box
    S[r0:r1 + 1, o + 2] = True; S[r0:r1 + 1, o + 9] = True
    return S


# island 69s: (PIC, top row, left col, rows, first/last stroke row, stroke colour, edge colour)
ISL69 = [('T', 34, 134, 25, 1, 20, 0xAF, 0x95),     # _NIMZT.PIC side
         ('A', 34, 193, 25, 1, 20, 0xAF, 0x95),     # _NIMZT_A.PIC, same tile
         ('A', 70, 28, 26, 2, 21, 0x50, 0x96)]      # _NIMZT_A.PIC, 3 rows taller tile, white 0x50


ISLAND_SRC = os.path.join(HERE, '..', 'cvn', 'ref', 'hull_59_80.png')   # Kuoyi 2026-12-26 v3: 軍艦編號貼圖集 (59..80, white, dark drop shadow)
ISLAND_BOX = (1328, 304, 1498, 491)                      # the '70' in it (incl. its drop shadow)
ISLAND_RAMP = list(range(0x90, 0xA0)) + [0xAF]           # FA grey ramp + white


def isl_glyph(h, w):
    """Kuoyi's '70' scaled to h x w: (rgb, coverage) with area averaging, background grey = 0 coverage"""
    im = Image.open(ISLAND_SRC).convert('RGB').crop(ISLAND_BOX)
    a = np.array(im).astype(float); bgc = np.array(Image.open(ISLAND_SRC).convert('RGB').getpixel((10, 10)), float)
    cov = np.clip(np.abs(a - bgc).sum(2) / 60.0, 0, 1)
    big_w, big_h = im.size
    covs = np.array(Image.fromarray((cov * 255).astype(np.uint8)).resize((w, h), Image.BOX)).astype(float) / 255
    prem = np.array(Image.fromarray(np.clip(a * cov[..., None], 0, 255).astype(np.uint8)).resize((w, h), Image.BOX)).astype(float)
    rgb = prem / np.maximum(covs[..., None], 1e-3)
    return rgb, covs


def isl(pics):
    """v2: the island 69s become Kuoyi's '70' (his number sheet), blended over the plate's own grey"""
    ref = pics['T'].a[34:59, 134:160].copy()
    pal = cv_pic.pal()
    for k, y, x, h, r0, r1, col, edge in ISL69:
        blk = pics[k].a[y:y + h, x:x + 26]
        if col == 0xAF: assert (blk[ref == 0xAF] == 0xAF).all(), ('island 69 not found', k, y, x)
        else: assert (blk[r0, 3:9] == col).all() and (blk[r1, 16:22] == col).all(), ('island 69 not found', k, y, x)
        bg = blk[:, 0].copy()
        out = np.repeat(bg[:, None], 26, 1)
        gh, gw = 24, 24
        rgb, cov = isl_glyph(gh, gw)
        y0 = r0 - 1                                                     # glyph top = one row above the old stroke top
        for yy in range(gh):
            for xx in range(gw):
                c = cov[yy, xx]
                if c < 0.08: continue
                b = pal[bg[y0 + yy]].astype(float)
                m = c * rgb[yy, xx] + (1 - c) * b
                out[y0 + yy, 1 + xx] = cv_pic.nearest(m[None], allowed=ISLAND_RAMP)[0]
        blk[:] = out


def main(fac, outd):
    os.makedirs(outd, exist_ok=True)
    hull, wreck = Pic(os.path.join(fac, '_NIMZ.PIC')), Pic(os.path.join(fac, '_NIMZ_A.PIC'))
    deck([hull, wreck])
    tw, ta = Pic(os.path.join(fac, '_NIMZT.PIC')), Pic(os.path.join(fac, '_NIMZT_A.PIC'))
    isl({'T': tw, 'A': ta})
    for P, n in ((hull, '_CVN70.PIC'), (wreck, '_CVN70_A.PIC'), (tw, '_CVN70T.PIC'), (ta, '_CVN70TA.PIC')):
        P.save(os.path.join(outd, n)); print(os.path.join(outd, n))


if __name__ == '__main__':
    main(*sys.argv[1:3])
