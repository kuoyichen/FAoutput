#!/usr/bin/env python3
"""Tiger's Claw 6-view textured preview: python3 tc_preview.py TCLAW.SH _TCLAW.PIC out.png"""
import sys, os
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(_HERE, '..', 'invincible'))
from sh_view import load, load_tex, load_pal, render
from PIL import Image
c = load(sys.argv[1]); tex = load_tex(sys.argv[2]); pal = load_pal(_REPO + '/PIC/PALETTE.PAL')
V = [((-700, 900, 420), (0, 40, 0)), ((900, 100, 150), (0, 0, 0)), ((520, -1000, 450), (0, -60, 20)),
     ((0, -520, 160), (0, 100, 20)), ((0, 0, 1500), (0, 1, 0)), ((450, 700, -300), (0, 0, -20))]
ims = [render(c, tex, pal, e, t, W=1000, H=560, fov=0.9, start=0x7c) for e, t in V]
g = Image.new('RGB', (2000, 1680))
for k, im in enumerate(ims): g.paste(im, ((k % 2) * 1000, (k // 2) * 560))
g.save(sys.argv[3])
