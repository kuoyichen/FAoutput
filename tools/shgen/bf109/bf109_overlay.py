#!/usr/bin/env python3
"""Overlay check (Kuoyi's method): the 3-view scaled to feet, new shape outline red, old F51.SH outline blue.
Usage: bf109_overlay.py NEW.json OLD.json REF_3VIEW.jpg OUT.png
JSON = polys exported by SHCore (sh_editor_core.js polys(), gear down), SH units, x right, y fwd, z up."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

U = 3.06
K = 20                       # output px per ft
# reference 3-view (Bf 109F-2, Wikipedia drawing): image px -> ft
REF = {
    # view: (crop box, (px0 of s=0 or x=0, px per ft along), (px0 of z=0 / x=0, px per ft across), across sign)
    'side': dict(box=(236, 10, 540, 125), s0=246, ks=9.62, z0=63, kz=9.62),
    'top': dict(box=(5, 5, 320, 360), s0=17, ks=9.59, x0=182, kx=1 / 0.0985),
    'front': dict(box=(185, 240, 545, 340), x0=363, kx=10.15, z0=293, kz=9.6),
}
WIN = {'side': ((-1, 31), (-6.5, 5.5)), 'top': ((-1, 31), (-17.5, 17.5)), 'front': ((-17.5, 17.5), (-6.5, 5.5))}


def load(p, nose_align=True):
    J = json.load(open(p)); out = []
    for q in J['polys']:
        P = np.array(q['pts'], float) / U
        if q.get('uv') and min(v for u, v in q['uv']) >= 420: continue          # propeller blur disc
        if np.ptp(P[:, 1]) < 0.05 and np.ptp(P[:, 0]) > 6 and np.ptp(P[:, 2]) > 6: continue
        out.append(P)
    allP = np.concatenate(out)
    tip = allP[np.argmax(allP[:, 1])]
    zoff = tip[2] if nose_align else 0
    return [np.c_[P[:, 0], tip[1] - P[:, 1], P[:, 2] - zoff] for P in out]      # (x, s, z) ft


def to2d(view, P):
    if view == 'side': return np.c_[P[:, 1], P[:, 2]]
    if view == 'top': return np.c_[P[:, 1], P[:, 0]]
    return np.c_[-P[:, 0], P[:, 2]]            # front: looking aft, model right wing on the image left


def ref_img(view, im):
    (a0, a1), (b0, b1) = WIN[view]; r = REF[view]
    W, H = int((a1 - a0) * K), int((b1 - b0) * K)
    out = Image.new('RGB', (W, H), 'white'); src = im.convert('RGB'); px = src.load()
    sw, sh = src.size
    for j in range(H):
        b = b1 - (j + 0.5) / K
        for i in range(W):
            a = a0 + (i + 0.5) / K
            if view == 'side': x, y = r['s0'] + a * r['ks'], r['z0'] - b * r['kz']
            elif view == 'top': x, y = r['s0'] + a * r['ks'], r['x0'] - b * r['kx']
            else: x, y = r['x0'] + a * r['kx'], r['z0'] - b * r['kz']
            bx = r['box']
            if bx[0] <= x < bx[2] and bx[1] <= y < bx[3] and 0 <= x < sw - 1 and 0 <= y < sh - 1:
                out.putpixel((i, j), px[int(x), int(y)])
    g = out.convert('L').point(lambda v: 255 - (255 - v) * 0.55)
    return g.convert('RGB')


def outline(view, polys, size):
    (a0, a1), (b0, b1) = WIN[view]
    m = Image.new('L', size, 0); d = ImageDraw.Draw(m)
    for P in polys:
        Q = to2d(view, P)
        d.polygon([((a - a0) * K, (b1 - b) * K) for a, b in Q], fill=255)
    e = m.filter(ImageFilter.MinFilter(3))
    return np.array(m) > 0, (np.array(m) > 0) & ~(np.array(e) > 0)


def main(new, old, ref, out):
    im = Image.open(ref)
    N, O = load(new), load(old)
    tiles = []
    for view in ('side', 'top', 'front'):
        bg = ref_img(view, im); A = np.array(bg)
        _, eo = outline(view, O, bg.size); _, en = outline(view, N, bg.size)
        for e, c in ((eo, (40, 90, 255)), (en, (230, 0, 0))):
            ee = np.array(Image.fromarray(e.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
            A[ee] = c
        t = Image.fromarray(A); d = ImageDraw.Draw(t)
        d.text((6, 4), view + '  (red = BF109F4 new, blue = F51.SH old, grey = Bf 109F 3-view)', fill=(0, 0, 0))
        tiles.append(t)
    W = max(t.width for t in tiles); H = sum(t.height for t in tiles) + 10 * len(tiles)
    c = Image.new('RGB', (W, H), 'white'); y = 0
    for t in tiles: c.paste(t, (0, y)); y += t.height + 10
    c.save(out); print(out, c.size)


if __name__ == '__main__':
    main(*sys.argv[1:5])
