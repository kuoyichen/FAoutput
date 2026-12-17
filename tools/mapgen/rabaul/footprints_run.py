# footprints.json for every object type of objects.py (top view of the SH, 40 ft cells), via ../pearl/shfoot.cjs
import re, subprocess, json, os
R = '/home/user/FAoutput/'
def _find(d, name):
    for f in (name, name.upper(), name.lower()):
        p = os.path.join(R, d, f)
        if os.path.exists(p): return p
exec(open('objects.py').read())
ts = sorted(set(r[0] for r in AIRFIELDS+BUILD+GUNS+SHIPS+UNITS)); m = {}
for t in ts:
    s = re.search(rb'"([A-Za-z0-9_]+\.SH)"', open(_find('NT' if t.endswith('.NT') else 'OT', t), 'rb').read()).group(1).decode()
    m[t] = _find('SH', s)
out = subprocess.run(['node', '../pearl/shfoot.cjs', '40']+sorted(set(m.values())), capture_output=True, text=True, check=True)
fp = json.loads(out.stdout); json.dump({t: fp[m[t].split('/')[-1].upper()] for t in ts}, open('footprints.json', 'w'))
print(len(ts), 'types')
