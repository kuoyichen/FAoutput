"""Island hull numbers from Kuoyi's number sheet ref/hull_59_80.png (2026-12-26 "軍艦編號貼圖集": 59..80, white with a
dark drop shadow on grey, 6 per row). Used for the CVN68 / CVN65 islands (nimzt_build NUM tile) and CVN70 (cvn70_pic).
glyph(n, h, w) -> (rgb, coverage) area-scaled; paste(tile, n, ...) blends it over the tile's own grey (FA grey ramp)."""
import os
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, 'ref', 'hull_59_80.png')
RAMP = list(range(0x90, 0xA0)) + [0xAF]          # FA grey ramp + white
ASPECT = 0.91                                    # width / height of a two-digit number on the sheet (70: 171 x 188 px)


def bbox(n):
    """the number's box on the sheet (incl. its shadow)"""
    k = n - 59; r, c = divmod(k, 6)
    im = np.array(Image.open(SHEET).convert('RGB')).astype(int)
    bg = im[10, 10]
    x0, y0 = 30 + 256 * c, 40 + 255 * r
    win = im[y0:y0 + 245, x0:x0 + 250]
    ys, xs = np.nonzero(np.abs(win - bg).sum(2) > 40)
    return x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1


def glyph(n, h, w):
    img = Image.open(SHEET).convert('RGB')
    bgc = np.array(img.getpixel((10, 10)), float)
    im = img.crop(bbox(n)); a = np.array(im).astype(float)
    cov = np.clip(np.abs(a - bgc).sum(2) / 60.0, 0, 1)
    covs = np.array(Image.fromarray((cov * 255).astype(np.uint8)).resize((w, h), Image.BOX)).astype(float) / 255
    prem = np.array(Image.fromarray(np.clip(a * cov[..., None], 0, 255).astype(np.uint8)).resize((w, h), Image.BOX)).astype(float)
    return prem / np.maximum(covs[..., None], 1e-3), covs


def paste(tile, n, y0, x0, h, w, pal, nearest):
    """blend number n (h x w px) into tile[y0:y0+h, x0:x0+w] over the existing pixels"""
    rgb, cov = glyph(n, h, w)
    for yy in range(h):
        for xx in range(w):
            c = cov[yy, xx]
            if c < 0.08: continue
            b = pal[tile[y0 + yy, x0 + xx]].astype(float)
            tile[y0 + yy, x0 + xx] = nearest((c * rgb[yy, xx] + (1 - c) * b)[None], allowed=RAMP)[0]
