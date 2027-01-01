#!/usr/bin/env python3
"""overlay: NIMZ.SH + NIMZT.SH (red) on Kuoyi's vector-templates 3-view (side view top, plan view at y 1180).
python3 nimz_overlay.py NIMZ.SH NIMZT.SH out.png"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import cv_view
from sh_view import load
from PIL import Image, ImageDraw
import nimz_geom as G
K = G.K
OFF = np.array([90, -48.75, G.ZD])
def side(p): return (1199 - p[1] * K, 449 - p[2] * K)
def plan(p): return (1199 - p[1] * K, 1180 + 315 - p[0] * K)
ref = Image.open(os.path.join(HERE, 'ref', 'nimitz_3view.png')).convert('RGB')
W, H = ref.size
def faces(eye):
    F = [P for P, *_ in cv_view.run(load(sys.argv[1]), eye, 0x7c)]
    F += [P + OFF for P, *_ in cv_view.run(load(sys.argv[2]), tuple(np.array(eye) - OFF), 0x7c)]
    return F
def mask(proj, eye):
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for P in faces(eye): d.polygon([proj(p) for p in P], fill=255)
    return np.array(m) > 0
def edge(m): return m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
e = edge(mask(side, (-3000, 0, 40))) | edge(mask(plan, (0, 1, 3000)))
e = e | np.roll(e, 1, 0) | np.roll(e, 1, 1)
out = np.array(ref).astype(float) * 0.7 + 255 * 0.3
out[e] = (230, 0, 0)
Image.fromarray(out.astype(np.uint8)).save(sys.argv[3]); print(sys.argv[3])
