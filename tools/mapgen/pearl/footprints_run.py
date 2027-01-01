# build footprints.json for every object type of objects.py (needs node + tools/sh_editor_core.js)
import re,subprocess,json,os
_ROOTS=['/home/user/FAoutput/NT','/home/user/FAoutput/SH','/tmp/fa2']
def _find(name):
    for r in _ROOTS:
        for f in (name, name.upper(), name.lower()):
            p=os.path.join(r,f)
            if os.path.exists(p): return p
exec(open('geo.py').read())
_keep=os.path.exists('objects_dc.json') and os.rename('objects_dc.json','objects_dc.bak')
exec(open('objects.py').read())
if _keep is None: os.rename('objects_dc.bak','objects_dc.json')
ts=sorted(set(r[0] for r in AIRFIELDS+BUILD+SHIPS+AAA)); m={}
for t in ts:
    s=re.search(rb'"([A-Za-z0-9_]+\.SH)"',open(_find(t),'rb').read()).group(1).decode(); m[t]=_find(s)
out=subprocess.run(['node','shfoot.cjs','40']+sorted(set(m.values())),capture_output=True,text=True,check=True)
fp=json.loads(out.stdout); json.dump({t:fp[m[t].split('/')[-1].upper()] for t in ts},open('footprints.json','w'))
print(len(ts),'types')
