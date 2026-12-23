# transfer LOD0 edits (factory -> current) onto LOD1/LOD2 main buffers by IDW of displacements
import json,sys,numpy as np
vf=json.load(open(sys.argv[1]))['verts']; vn=json.load(open(sys.argv[2]))['verts']; out=sys.argv[3]
base=json.load(open(sys.argv[4])) if len(sys.argv)>4 else {}
A=np.array([v['p'] for v in vf if v['buf']==0],float); B=np.array([v['p'] for v in vn if v['buf']==0],float)
# include current (repo) positions for my glove fix in the target B by applying base map
ids0=[v['id'] for v in vn if v['buf']==0]
for k,i in enumerate(ids0):
    if str(i) in base: B[k]=base[str(i)]
D=B-A
res=dict(base)
for v,vo in zip(vn,vf):
    if v['buf'] not in (12,14,15): continue
    p=np.array(vo['p'],float)
    d=np.linalg.norm(A-p,axis=1)
    if d.min()<0.5:
        dd=D[d<0.5].mean(0)
    else:
        idx=np.argsort(d)[:6]; w=1/(d[idx]**2); dd=(D[idx]*w[:,None]).sum(0)/w.sum()
    q=np.round(p+dd).astype(int).tolist()
    if q!=v['p']: res[str(v['id'])]=q
# LOD1 gear (buf 13): nose (x==0) factory +12 fwd, mains +5
for v,vo in zip(vn,vf):
    if v['buf']==13: res[str(v['id'])]=[vo['p'][0],vo['p'][1]+(12 if vo['p'][0]==0 else 5),vo['p'][2]]
json.dump(res,open(out,'w')); print(len(res)-len(base),'LOD1/2 verts moved')
