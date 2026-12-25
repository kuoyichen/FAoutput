"""geocheck.py faces.json [vertex ids ...]: twisted (non-planar) faces, penetrations and coplanar overlaps (LOD0, main + body subs)."""
import json,sys,numpy as np
from itertools import combinations
F=[f for f in json.load(open(sys.argv[1])) if f['lod']==0 and f['buf'] not in (1,2,3,13)]
ids=set(int(a) for a in sys.argv[2:])
seen=set(); FF=[]
for f in F:
    k=tuple(sorted(f['vids']))
    if k in seen: continue      # double-sided twin
    seen.add(k); FF.append(f)
def plane(P):
    P=np.array(P,float); c=P.mean(0); u,s,vt=np.linalg.svd(P-c); n=vt[2]; return n,c,np.abs((P-c)@n).max()
def tris(P): return [(P[0],P[i],P[i+1]) for i in range(1,len(P)-1)]
def seg_tri(p,q,t,eps=1e-7):
    a,b,c=[np.array(x,float) for x in t]; p=np.array(p,float); q=np.array(q,float)
    n=np.cross(b-a,c-a); dp=(p-a)@n; dq=(q-a)@n
    if dp*dq>=-eps*np.linalg.norm(n) or abs(dp-dq)<1e-9: return False
    x=p+(q-p)*(dp/(dp-dq))
    for u,v in ((a,b),(b,c),(c,a)):
        if np.cross(v-u,x-u)@n< -1e-6*np.linalg.norm(n): return False
    # strictly inside (not on an edge)
    return True
rep=[]
sel=[f for f in FF if not ids or set(f['vids'])&ids]
print('faces checked',len(sel),'of',len(FF))
for f in sel:
    if len(f['P'])>3:
        n,c,d=plane(f['P'])
        if d>0.35: rep.append(('TWIST',f['o'],round(d,2),f['P']))
def key(p): return tuple(np.round(p,3))
for f in sel:
    Pf=[np.array(p,float) for p in f['P']]; Sf={key(p) for p in Pf}
    for g in FF:
        if g is f: continue
        Pg=[np.array(p,float) for p in g['P']]
        if Sf & {key(p) for p in Pg}: continue
        hit=False
        for t in tris(Pg):
            for i in range(len(Pf)):
                if seg_tri(Pf[i],Pf[(i+1)%len(Pf)],t): hit=True;break
            if hit: break
        if not hit:
            for t in tris(Pf):
                for i in range(len(Pg)):
                    if seg_tri(Pg[i],Pg[(i+1)%len(Pg)],t): hit=True;break
                if hit: break
        if hit: rep.append(('PIERCE',f['o'],g['o'],[list(map(int,p)) for p in f['P']],[list(map(int,p)) for p in g['P']]))
        # coplanar overlap
        nf,cf,_=plane(Pf); ng,cg,_=plane(Pg)
        if abs(nf@ng)>0.995 and abs((cg-cf)@nf)<0.3:
            from matplotlib.path import Path
            ax=np.argmax(np.abs(nf)); keep=[i for i in range(3) if i!=ax]
            A=Path(np.array(Pf)[:,keep]); B=Path(np.array(Pg)[:,keep])
            cA=np.array(Pf)[:,keep].mean(0); cB=np.array(Pg)[:,keep].mean(0)
            if A.contains_point(cB) or B.contains_point(cA): rep.append(('COVER',f['o'],g['o'],hex(f['fl']),hex(g['fl'])))
done=set()
for r in rep:
    k=(r[0],)+tuple(sorted(r[1:3])) if r[0]!='TWIST' else r[:2]
    if k in done: continue
    done.add(k); print(*r)
