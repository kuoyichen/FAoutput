#!/usr/bin/env python3
"""Overlay check for the Curtiss R3C (Kuoyi's overlay method): the 3-view Kuoyi supplied, scaled to the model
(10 SH units per metre), behind the red outline of R3C.SH in side, top and front view.
Reference registration (pixels of the 546 x 366 3-view): side s = (px - 52) / 41.9, z = (150 - py) / 41.9;
top s = (px - 278.3) / 41.0, x = (176.7 - py) / 41.0; front x = (px - 158) / 39.9, z = 1.46 + (293 - py) / 39.9
(s = m aft of the spinner tip, z = m above the float keel).
Usage: r3c_overlay.py R3C.SH REF3VIEW.png OUT.png   (needs ../f6f/emu.py, unicorn)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'f6f'), os.path.join(HERE, '..', 'shuttle')]
import numpy as np, emu, hdr
from PIL import Image, ImageDraw, ImageFilter

U, K = 10.0, 70                      # SH units per m, output px per m
S0, Z0 = 1.80, 1.50                  # model origin as r3c.py
REF = {'side': dict(box=(0, 5, 312, 165), f=lambda px, py: ((px - 52) / 41.9, (150 - py) / 41.9)),
       'top': dict(box=(236, 25, 546, 330), f=lambda px, py: ((px - 278.3) / 41.0, (176.7 - py) / 41.0)),
       'front': dict(box=(10, 215, 306, 366), f=lambda px, py: ((px - 158) / 39.9, 1.46 + (293 - py) / 39.9))}
RANGE = {'side': ((-1.0, 6.3), (-0.3, 3.5)), 'top': ((-1.0, 6.3), (-3.6, 3.6)), 'front': ((-3.6, 3.6), (-0.3, 3.5))}


def polys(sh, start, eye):
    def _go(s, e, frame):
        s.eye = np.array([e[0], e[2], e[1]], float); s.slots = {}; s.frame = frame
        s.exec(start, (np.zeros(3), np.eye(3)))
    emu.SH._go = _go
    return sh.run(eye, dict(speed=0, thrust=0, vars={'_PLgearDown': 1, '_PLgearPos': 0}), runs=60)


def view(sh, start, name):
    eye = {'side': (-4000, 0, 0), 'top': (0, 0, 4000), 'front': (0, 4000, 0)}[name]
    def to2(q):
        x, f, z = q[0] / U, q[1] / U, q[2] / U
        s = S0 - f; zz = z + Z0
        return {'side': (s, zz), 'top': (s, x), 'front': (x, zz)}[name]
    return [[to2(v) for v in p['P']] for p in polys(sh, start, eye) if not (p['uv'] and 320 <= min(v for u, v in p['uv']) < 384)]


def panel(pts, name, ref):
    (x0, x1), (y0, y1) = RANGE[name]
    W, H = int((x1 - x0) * K), int((y1 - y0) * K)
    X = lambda a, b: ((a - x0) * K, (y1 - b) * K)
    # reference: map each output pixel back through the registration (inverse of the linear f)
    r = REF[name]; f = r['f']
    bx = r['box']; sub = ref.crop(bx)
    (a0, b0), (a1, b1) = f(bx[0], bx[1]), f(bx[2], bx[3])
    im = Image.new('RGB', (W, H), 'white')
    p0, p1 = X(a0, b0), X(a1, b1)
    w, h = int(round(p1[0] - p0[0])), int(round(p1[1] - p0[1]))
    sub = sub.resize((abs(w), abs(h)), Image.LANCZOS)
    if w < 0: sub = sub.transpose(Image.FLIP_LEFT_RIGHT)
    if h < 0: sub = sub.transpose(Image.FLIP_TOP_BOTTOM)
    sub = Image.blend(sub, Image.new('RGB', sub.size, 'white'), 0.35)
    im.paste(sub, (int(round(min(p0[0], p1[0]))), int(round(min(p0[1], p1[1])))))
    m = Image.new('L', (W, H), 0); dm = ImageDraw.Draw(m)
    for q in pts:
        if len(q) >= 3: dm.polygon([X(*p) for p in q], fill=255)
    edge = m.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 0 else 0).filter(ImageFilter.MaxFilter(3))
    d = ImageDraw.Draw(im)
    for g in np.arange(np.ceil(x0), x1, 1.0): d.line([X(g, y0), X(g, y1)], fill=(215, 215, 215))
    for g in np.arange(np.ceil(y0), y1, 1.0): d.line([X(x0, g), X(x1, g)], fill=(215, 215, 215))
    im.paste((230, 20, 20), mask=edge)
    d.text((6, 4), name + ': 3-view (faded) vs R3C.SH (red outline), grid 1 m', fill=(0, 0, 0))
    return im


def main(path, refp, out):
    sh = emu.SH(path); start = hdr.parse(path)[0]['e2']; ref = Image.open(refp).convert('RGB')
    ims = [panel(view(sh, start, v), v, ref) for v in ('side', 'top', 'front')]
    W = max(i.width for i in ims); H = sum(i.height for i in ims) + 10 * len(ims)
    O = Image.new('RGB', (W, H), 'white'); y = 0
    for i in ims: O.paste(i, (0, y)); y += i.height + 10
    O.save(out); print('wrote', out)


if __name__ == '__main__':
    main(*sys.argv[1:])
