#!/usr/bin/env python3
"""NIMZ preview (FA draw order, no z-buffer): python3 nimz_preview.py NIMZ.SH _NIMZ.PIC out.png"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'invincible'))
from sh_view import load, load_tex, load_pal, render
from PIL import Image
c = load(sys.argv[1]); tex = load_tex(sys.argv[2]); pal = load_pal(_REPO + '/PIC/PALETTE.PAL')
V = [((-700, 760, 330), (0, 80, 30)),      # port bow, high
     ((760, -80, 140), (0, -60, 40)),      # starboard beam (island side)
     ((520, -950, 380), (0, -40, 40)),     # starboard quarter, high
     ((-60, -1150, 120), (40, 200, 50)),   # approach from astern (landing view)
     ((0, 0, 1450), (0, 1, 0)),            # top
     ((-260, 300, 80), (-80, 230, 40))]    # close: port bow sponson
ims = [render(c, tex, pal, e, t, W=1000, H=560, fov=0.9, start=0x7c) for e, t in V]
g = Image.new('RGB', (2000, 1680))
for k, im in enumerate(ims): g.paste(im, ((k % 2) * 1000, (k // 2) * 560))
g.save(sys.argv[3]); print(sys.argv[3])
