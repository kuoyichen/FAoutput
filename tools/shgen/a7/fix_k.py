import json,sys; sys.path.insert(0,'/tmp/a7/s')
import numpy as np, kdisp
m=json.load(open('/tmp/a7/vk.json')); B={b['id']:b for b in m['bufs']}; a=json.load(open('/tmp/a7/v.json'))
out={}; rep={}
for u,v in zip(a['verts'],m['verts']):
    b=B[v['buf']]
    if b['lod']==0 and v['buf'] in (1,2,4,5,6,8,17) or b['lod']==1:
        q=[int(round(c)) for c in kdisp.F(u['p'])]
        if q!=v['p']: out[v['id']]=q; rep[v['buf']]=rep.get(v['buf'],0)+1
json.dump(out,open(sys.argv[1],'w')); print('moved per buf',rep)
