#!/usr/bin/env python3
"""Preview renders of R3C.SH with the F6F emulator (runs the SH bytecode + x86 from the E2 op, like m33_overlay).
Usage: r3c_prev.py R3C.SH _R3C.PIC OUT.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'f6f'), os.path.join(HERE, '..', 'shuttle')]
import numpy as np, emu, view, hdr
from render import loadpic
from PIL import Image, ImageDraw

sh_p, pic_p, out = sys.argv[1:4]
sh = emu.SH(sh_p); start = hdr.parse(sh_p)[0]['e2']
def _go(s, e, frame):
    s.eye = np.array([e[0], e[2], e[1]], float); s.slots = {}; s.frame = frame
    s.exec(start, (np.zeros(3), np.eye(3)))
emu.SH._go = _go
pic = loadpic(pic_p)
FL = dict(vars={'_PLgearDown': 1, '_PLgearPos': 0}, alt=512000, speed=300, thrust=80)
rows = [('flight, prop spinning', FL, [(35, 20), (215, -20)], 2),
        ('parked, prop stopped', dict(vars={'_PLgearDown': 1, '_PLgearPos': 0}, speed=0, thrust=0), [(90, 0), (0, 10)], 60),
        ('roll right + pull + right rudder', dict(FL, player=True, roll=-20000, pitch=20000, vars={'_PLgearDown': 1, '_PLgearPos': 0, '_PLrudder': 1}), [(150, 30), (300, 35)], 2),
        ('top / front', dict(vars={'_PLgearDown': 1, '_PLgearPos': 0}, speed=0, thrust=0), [(0, 89), (180, 0)], 60)]
W, H = 800, 520; O = Image.new('RGB', (W * 2, H * len(rows)), 'white')
for r, (t, st, vs, runs) in enumerate(rows):
    for c, (az, el) in enumerate(vs):
        P = sh.run(view.eye_of(az, el), dict(st), runs=runs)
        im = view.draw(P, pic, az, el, S=7.5, W=W, H=H)
        ImageDraw.Draw(im).text((10, 8), t + '  (az %d el %d)' % (az, el), fill=(0, 0, 0)); O.paste(im, (c * W, r * H))
O.save(out); print('wrote', out)
