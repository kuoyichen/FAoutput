#!/usr/bin/env python3
"""ship + island together (island at the EXE spawn point on the deck):
python3 nimz_full_preview.py NIMZ.SH _NIMZ.PIC NIMZT.SH _NIMZT.PIC out.png"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import cv_view, sh_view
from sh_view import load, load_tex, load_pal
from PIL import Image
import nimz_geom as G
_REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
cs, ci = load(sys.argv[1]), load(sys.argv[3])
ts, ti = load_tex(sys.argv[2]), load_tex(sys.argv[4])
pal = load_pal(_REPO + '/PIC/PALETTE.PAL')
OFF = np.array([90, -48.75, G.ZD], float)
run0 = cv_view.run
def both(c, eye, start):
    a = [f + (0,) for f in run0(cs, eye, start)]
    b = run0(ci, tuple(np.array(eye) - OFF), start)
    out = []
    for P, col, nrm, pt, fl, uv in b:
        out.append((P + OFF, col, nrm, (pt[0] + OFF[0], pt[1] + OFF[2], pt[2] + OFF[1]) if pt is not None else None, fl, uv, 1))
    return a, out
def render(eye, tgt, W=1000, H=560):
    a, b = both(None, eye, 0x7c)
    # painter: ship first, then island (it stands on the deck; from below-deck views the hull would cover it)
    ims = []
    for faces, tex in ((a, ts), (b, ti)):
        sh_view.run = lambda c, e, s, F=faces: [f[:6] for f in F]
        ims.append(sh_view.render(None, tex, pal, eye, tgt, W=W, H=H, fov=0.9))
    A, B = np.array(ims[0]), np.array(ims[1])
    bg = np.array([40, 70, 110], np.uint8)
    m = (B != bg).any(2)
    A[m] = B[m]
    return Image.fromarray(A)
V = [((900, -500, 300), (0, -120, 60)), ((-800, 300, 350), (0, -60, 40)), ((300, -1100, 220), (0, -40, 60)),
     ((260, 120, 110), (80, -120, 70))]
g = Image.new('RGB', (2000, 1120))
for k, (e, t) in enumerate(V): g.paste(render(e, t), ((k % 2) * 1000, (k // 2) * 560))
g.save(sys.argv[5]); print(sys.argv[5])
