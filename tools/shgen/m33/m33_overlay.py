#!/usr/bin/env python3
"""Overlay check for the Macchi M.33 (Kuoyi's overlay method, red = new shape).  No public 3-view could be fetched
here, so blue = the published overall dimensions (Wikipedia "Macchi M.33": length 8.55 m, span 9.74 m, height
2.68 m) drawn as the reference box in each view, at 10 SH units per metre.  If Kuoyi supplies a real 3-view it goes
behind the outlines with the same scale.
Usage: m33_overlay.py M33.SH OUT.png   (needs tools/shgen/f6f/emu.py, unicorn)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'f6f'), os.path.join(HERE, '..', 'shuttle')]
import numpy as np, emu, hdr
from PIL import Image, ImageDraw, ImageFilter

U, K = 10.0, 60                      # SH units per m, output px per m
LEN, SPAN, HGT = 8.55, 9.74, 2.68
S0, Z0 = 2.9, 1.0                    # model origin (m from the bow / above the keel), as m33.py


def polys(sh, start, eye):
    def _go(s, e, frame):
        s.eye = np.array([e[0], e[2], e[1]], float); s.slots = {}; s.frame = frame
        s.exec(start, (np.zeros(3), np.eye(3)))
    emu.SH._go = _go
    return sh.run(eye, dict(speed=0, thrust=0), runs=2)


def view(sh, start, name):
    eye = {'side': (-4000, 0, 0), 'top': (0, 0, 4000), 'front': (0, 4000, 0)}[name]
    P = polys(sh, start, eye)
    def to2(q):                       # q (x, fwd, up) units -> metres in the view
        x, f, z = q[0] / U, q[1] / U, q[2] / U
        s = S0 - f; zz = z + Z0
        return {'side': (s, zz), 'top': (s, x), 'front': (-x, zz)}[name]
    pts = [[to2(v) for v in p['P']] for p in P if not (p['uv'] and 320 <= min(v for u, v in p['uv']) < 384)]
    return pts


def panel(pts, name):
    if name == 'side': xr, yr = (-0.6, 9.3), (-0.4, 3.4)
    elif name == 'top': xr, yr = (-0.6, 9.3), (-5.4, 5.4)
    else: xr, yr = (-5.4, 5.4), (-0.4, 3.4)
    W, H = int((xr[1] - xr[0]) * K), int((yr[1] - yr[0]) * K)
    X = lambda a, b: ((a - xr[0]) * K, (yr[1] - b) * K)
    m = Image.new('L', (W, H), 0); dm = ImageDraw.Draw(m)
    for q in pts:
        if len(q) >= 3: dm.polygon([X(*p) for p in q], fill=255)
    edge = m.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 0 else 0).filter(ImageFilter.MaxFilter(3))
    im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im)
    for g in np.arange(np.ceil(xr[0]), xr[1], 1.0): d.line([X(g, yr[0]), X(g, yr[1])], fill=(225, 225, 225))
    for g in np.arange(np.ceil(yr[0]), yr[1], 1.0): d.line([X(xr[0], g), X(xr[1], g)], fill=(225, 225, 225))
    im.paste((255, 225, 225), mask=m.point(lambda v: 90 if v else 0))
    blue = (40, 80, 230)
    if name == 'side':
        d.rectangle([X(0, HGT), X(LEN, 0)], outline=blue, width=2); lab = f'side: length {LEN} m x height {HGT} m'
    elif name == 'top':
        d.rectangle([X(0, SPAN / 2), X(LEN, -SPAN / 2)], outline=blue, width=2); lab = f'top: length {LEN} m x span {SPAN} m'
    else:
        d.rectangle([X(-SPAN / 2, HGT), X(SPAN / 2, 0)], outline=blue, width=2); lab = f'front: span {SPAN} m x height {HGT} m'
    im.paste((220, 20, 20), mask=edge)
    d.text((6, 4), lab + '   (blue = published size, red = M33.SH, grid 1 m)', fill=(0, 0, 0))
    return im


def main(path, out):
    sh = emu.SH(path); start = hdr.parse(path)[0]['e2']
    ims = [panel(view(sh, start, v), v) for v in ('side', 'top', 'front')]
    W = max(i.width for i in ims); H = sum(i.height for i in ims) + 10 * len(ims)
    O = Image.new('RGB', (W, H), 'white'); y = 0
    for i in ims: O.paste(i, (0, y)); y += i.height + 10
    O.save(out); print('wrote', out)


if __name__ == '__main__':
    main(*sys.argv[1:])
