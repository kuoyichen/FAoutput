#!/usr/bin/env python3
"""closeup.py X.SH _X.PIC out.png az el S [cx cf cu] [state]: one big FA-order render (back-face culled)."""
import sys, os, json, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'a6m'))
import numpy as np, view
from render import loadpic
sh, pic, out, az, el, S = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
c = tuple(map(float, sys.argv[7:10])) if len(sys.argv) > 9 else (0, 0, 0)
state = sys.argv[10] if len(sys.argv) > 10 else 'parked'
tf = tempfile.mktemp(suffix='.json')
subprocess.run(['node', os.path.join(HERE, 'flowdump.cjs'), sh, tf, state, str(az), str(el)], check=True)
d = json.load(open(tf)); eye = np.array(d['eye'], float); polys = []
for f in d['faces']:
    if not (f['P'] and all(p for p in f['P'])): continue
    n = np.array(f['n'], float)[[0, 2, 1]]; cc = np.mean(f['P'], 0)
    if np.dot(n, eye - cc) <= 0: continue
    polys.append(f)
view.draw(polys, loadpic(pic), az, el, S=S, W=1000, H=700, center=c).save(out)
