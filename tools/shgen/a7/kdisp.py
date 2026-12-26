"""displacement field stock A7 -> Kuoyi's A7_edited (LOD0 bufs 0,3,7,9 = what he moved)."""
import json,numpy as np
_a=json.load(open('/tmp/a7/v.json')); _b=json.load(open('/tmp/a7/vk.json'))
_B={x['id']:x for x in _a['bufs']}
SRC=np.array([u['p'] for u,v in zip(_a['verts'],_b['verts']) if _B[u['buf']]['lod']==0 and u['buf'] in (0,3,7,9)],float)
DST=np.array([v['p'] for u,v in zip(_a['verts'],_b['verts']) if _B[u['buf']]['lod']==0 and u['buf'] in (0,3,7,9)],float)
def disp(p):
    p=np.asarray(p,float); d=np.linalg.norm(SRC-p,axis=1); i=int(d.argmin())
    if d[i]<0.01: return DST[i]-SRC[i]
    w=1/(d+1e-3)**4; k=np.argsort(d)[:3]
    return (w[k,None]*(DST[k]-SRC[k])).sum(0)/w[k].sum()
def F(p,buf=0): return list(np.asarray(p,float)+disp(p))
