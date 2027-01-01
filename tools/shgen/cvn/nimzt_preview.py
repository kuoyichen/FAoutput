#!/usr/bin/env python3
"""island preview: python3 nimzt_preview.py NIMZT.SH _NIMZT.PIC out.png [hdg48 hdg49]"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cv_view
from sh_view import load, load_tex, load_pal, render
from PIL import Image
_REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
c = load(sys.argv[1]); tex = load_tex(sys.argv[2]); pal = load_pal(_REPO + '/PIC/PALETTE.PAL')
c4s = [o for o in range(0x8c, len(c) - 16) if c[o] == 0xC4 and c[o + 1] == 0 and c[o - 2:o] == b'\x00\x00' or False]
if len(sys.argv) > 5:
    import re
    offs = [m.start() for m in re.finditer(b'\xc4\x00', c)]
    print('c4 at', [hex(o) for o in offs])
V = [((-160, 120, 60), (0, -10, 30)), ((160, 80, 40), (0, -10, 30)), ((-120, -170, 90), (0, -20, 30)),
     ((60, 200, 140), (0, -20, 40)), ((0, -40, 300), (0, -30, 0)), ((-60, -10, 70), (-20, -59, 55))]
ims = [render(c, tex, pal, e, t, W=800, H=560, fov=0.9, start=0x7c) for e, t in V]
g = Image.new('RGB', (1600, 1680))
for k, im in enumerate(ims): g.paste(im, ((k % 2) * 800, (k // 2) * 560))
g.save(sys.argv[3]); print(sys.argv[3])
