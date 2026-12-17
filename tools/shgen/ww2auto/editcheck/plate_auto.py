#!/usr/bin/env python3
"""plate_auto.py specs/NAME.py IN.SH OUT.SH [deg]   (Kuoyi 2026-12-17: flaps the B-17 way, main wing unchanged)

Builds the flap_plate.py config for a ww2auto plane from its spec: flap span = FLAP x0 .. x1 (default AIL_X[0]) over
the WING stations in between; per station the trailing edge (ring point 5) and lower hinge (ring point 6) of
wing_ring(), snapped to the nearest drawn vertex of IN within SNAP units (his hand edits win); hook face found by
hookfind_flap.cjs in boxes around the flap span: one hook for eyes above the hinge level, one for below.  Then runs flap_plate.py."""
import json, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WA = os.path.dirname(HERE)
sys.path.insert(0, WA)
spec, src, dst = sys.argv[1:4]
argv = sys.argv; sys.argv = ['ww2auto']
import ww2auto as W
W.load_spec(spec); sys.argv = argv
SNAP = float(os.environ.get('PA_SNAP', '2.0'))
FL = W.FLAP or {}
x0 = FL.get('x0', W.WING[0][0]); x1 = FL.get('x1', W.AIL_X[0] if W.AIL_X[1] > W.AIL_X[0] else W.WING[-1][0])
deg = float(sys.argv[4]) if len(sys.argv) > 4 else FL.get('deg', 40)
xs = [x0] + [w[0] for w in W.WING if x0 + 1e-6 < w[0] < x1 - 1e-6] + [x1]
tmp = tempfile.mkdtemp()
fj = os.path.join(tmp, 'faces.json')
subprocess.run(['node', os.path.join(HERE, 'dumpall.cjs'), src, fj, 'flight'], check=True, capture_output=True)
FJ = json.load(open(fj))
V = np.array(sorted({tuple(p) for f in FJ['faces'] for p in f['P'] if p}), float)
def snap(p):
    d = np.sqrt(((V - np.array(p)) ** 2).sum(1)); i = int(d.argmin())
    return ([int(round(c)) for c in V[i]], float(d[i])) if d[i] <= SNAP else ([int(round(c)) for c in p], float(d[i]))
sides = {}; boxes = []; worst = 0
for sd, sx in (('R', 1), ('L', -1)):
    st = []; le = []
    for x in xs:
        r = [(sx * p[0], p[1], p[2]) for p in W.wing_ring(x)]
        (t, dt), (l, dl) = snap(r[5]), snap(r[6])
        worst = max(worst, dt, dl); st.append([t, l]); le.append(r[0][1])
    sides[sd] = st
    P = np.array([p for s in st for p in s], float)
    boxes.append([P[:, 0].min() - 1, P[:, 0].max() + 1, P[:, 1].min() - 2, max(le) + 1 if os.environ.get('PA_FULL') else P[:, 1].max() + float(os.environ.get('PA_FWD', '6')), P[:, 2].min() - 3, P[:, 2].max() + 6])
hooks = []; hs = {}
for sd, bx in zip(('R', 'L'), boxes):         # per side: the other wing never overlaps this plate the wrong way
    bj = os.path.join(tmp, 'box.json'); json.dump([bx], open(bj, 'w'))
    h = json.loads(subprocess.check_output(['node', os.path.join(HERE, 'hookfind_flap.cjs'), src, bj]))
    hooks += [[h['above'], 'above', sd], [h['below'], 'below', sd]]; hs[sd] = h
h = hs
lv = float(np.mean([l[2] for st in sides.values() for t, l in st]))
conf = dict(deg=deg, hooks=hooks, level=lv, col=int(os.environ.get('PA_COL', 151)), sides=sides)
cj = os.path.join(tmp, 'conf.json'); json.dump(conf, open(cj, 'w'))
print(f'stations {xs} deg {deg} snap max {worst:.2f} hook {h}')
r = subprocess.run([sys.executable, os.path.join(HERE, 'flap_plate.py'), src, dst, cj, fj], capture_output=True, text=True)
print(r.stdout.strip().splitlines()[-1] if r.returncode == 0 else 'FAIL ' + (r.stderr.strip().splitlines() or ['?'])[-1])
if os.environ.get('PA_CONF'): json.dump(conf, open(os.environ['PA_CONF'], 'w'))
