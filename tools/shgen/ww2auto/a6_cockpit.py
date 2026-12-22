#!/usr/bin/env python3
"""a6_cockpit.py [A6.SH] [OUT.json]: the stock A-6E (SH/A6.SH) side-by-side canopy + two crew as a ww2auto block donor
(CK donor='A6'; Kuoyi rule 2026-12-05: reuse the donor's own transparent canopy, cockpit and pilots).
Main-LOD faces FA draws (stable_part/flow.cjs) inside the canopy box |x| <= 9, fwd 16.5..44.5, up >= 7.5 (A6 units =
0.1 m, (x, fwd, up)); the refuelling probe (x 0, fwd 44..56) and the E0 nose-art face are outside it.
glass = canopy / windscreen panes; pilot = the two crew billboards (uv u >= 177, v >= 138) and the cockpit tub (0x3cd).
UVs are _A6.PIC (v counted from the picture's bottom row, like ww2auto readpic)."""
import json, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, '..', '..', '..')
sh = sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, 'SH', 'A6.SH')
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(H, 'a6_cockpit.json')
tmp = '/tmp/a6_cockpit_flow.json'
subprocess.run(['node', os.path.join(H, '..', 'e2c', 'flow_faces.cjs'), sh, tmp], check=True)
F = json.load(open(tmp))['faces']
recs = []
for f in F:
    if f['inst'] != 0: continue
    P = f['pts']
    if not all(abs(x) <= 9 and 16.5 <= y <= 44.5 and z >= 7.5 for x, y, z in P): continue
    if not f['uv'] or not (f['fl'] & 4): continue
    pilot = (min(u for u, v in f['uv']) >= 177 and min(v for u, v in f['uv']) >= 138) or f['fl'] == 0x3cd
    recs.append(dict(fl=f['fl'], col=f['col'], pts=P, uv=f['uv'], glass=not pilot))
json.dump(recs, open(out, 'w'), indent=0)
us = [u for r in recs for u, v in r['uv']]; vs = [v for r in recs for u, v in r['uv']]
print(len(recs), 'faces,', sum(r['glass'] for r in recs), 'glass; uv', min(us), min(vs), max(us), max(vs), '->', out)
