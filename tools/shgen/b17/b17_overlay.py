#!/usr/bin/env python3
"""Overlay check: main-LOD face edges of the new SH (red) and the old SH (blue) over the B-17 three-view,
plan and side views at 10 units/m (0.2073 units per reference pixel).
Usage: python3 b17_overlay.py ref.png new.SH old.SH out.png"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from b17_morph import walk
from sh_subdivide import pe_sections

S = 0.2073; FX = 357; PY = 1120; SY = 276


def edges(path):
    d = open(path, 'rb').read(); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = d[code['ro']:code['ro'] + code['vs']]
    rec = walk(c, [0x80])
    out = []
    for p, r in rec.items():
        if r[0] != 'FC' or r[1] is not None or None in r[2]: continue
        P = [np.array(struct.unpack_from('<3h', c, b + 6 + 6 * k), float) for b, k in r[2]]
        out.append(P)
    return out


def main():
    ref, new, old, outp = sys.argv[1:5]
    im = Image.open(ref).convert('RGB'); im = Image.blend(im, Image.new('RGB', im.size, 'white'), 0.45)
    dr = ImageDraw.Draw(im)
    for path, col in ((old, (40, 80, 255)), (new, (230, 0, 0))):
        for P in edges(path):
            for view in ('plan', 'side'):
                if view == 'plan': pts = [(FX - v[1] / S, PY - v[0] / S) for v in P]
                else: pts = [(FX - v[1] / S, SY - v[2] / S) for v in P]
                dr.line(pts + [pts[0]], fill=col, width=1)
    im.save(outp)


if __name__ == '__main__':
    main()
