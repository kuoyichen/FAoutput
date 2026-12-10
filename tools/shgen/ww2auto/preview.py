#!/usr/bin/env python3
"""preview.py X.SH _X.PIC out.png [state]: FA painter-order render (sh_flow) from 6 eyes, one sheet."""
import sys, os, json, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'a6m'))
import view
from render import loadpic
from PIL import Image, ImageDraw
sh, pic, out = sys.argv[1:4]; state = sys.argv[4] if len(sys.argv) > 4 else 'parked'
P = loadpic(pic)
EYES = [(-60, 18, 'front-left'), (-120, 22, 'rear-left'), (90, 0, 'right side'), (0, 89, 'top'), (60, -30, 'below'), (150, 15, 'rear-right')]
tiles = []
for az, el, nm in EYES:
    tf = tempfile.mktemp(suffix='.json')
    subprocess.run(['node', os.path.join(HERE, 'flowdump.cjs'), sh, tf, state, str(az), str(el)], check=True)
    d = json.load(open(tf)); os.remove(tf)
    import numpy as np
    eye = np.array(d['eye'], float)
    polys = []
    for f in d['faces']:
        if not (f['P'] and all(p for p in f['P'])): continue
        n = np.array(f['n'], float)[[0, 2, 1]]; c = np.mean(f['P'], 0)
        if np.dot(n, eye - c) <= 0: continue          # FA back-face cull (normal x, up, fwd)
        polys.append(f)
    R = max(np.abs(np.array(p['P'], float)).max() for p in polys)
    S = 190 / R
    im = view.draw(polys, P, az, el, S=S, W=600, H=420, center=(0, 0, 0))
    ImageDraw.Draw(im).text((6, 4), nm + (' ERROR ' + d['error'] if d['error'] else ''), fill=(0, 0, 0))
    tiles.append(im)
sheet = Image.new('RGB', (1200, 1260), 'white')
for k, t in enumerate(tiles): sheet.paste(t, ((k % 2) * 600, (k // 2) * 420))
sheet.save(out)
