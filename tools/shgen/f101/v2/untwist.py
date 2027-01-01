"""untwist.py v.json faces.json out_map.json TOL ids...: for each twisted face (>TOL) find a +-1 move of one corner (not in the protected
edited set if possible) that makes every face using that vertex planar within TOL."""
import json,sys,numpy as np,itertools
m=json.load(open(sys.argv[1])); F=[f for f in json.load(open(sys.argv[2])) if f['lod']==0]
TOL=float(sys.argv[4]); prot=set(int(a) for a in sys.argv[5:])
P={v['id']:np.array(v['p'],float) for v in m['verts']}
pos2ids={}
for v in m['verts']: pos2ids.setdefault((v['buf'],tuple(v['p'])),[]).append(v['id'])
def dev(ids):
    Q=np.array([P[i] for i in ids]); c=Q.mean(0); n=np.linalg.svd(Q-c)[2][2]; return np.abs((Q-c)@n).max()
faces=[f['vids'] for f in F if len(f['vids'])>3]
def worst(): return max(((dev(v),tuple(v)) for v in faces),default=(0,()))
out={}
for it in range(20):
    bad=[v for v in faces if dev(v)>TOL]
    if not bad: break
    v=bad[0]; best=None
    for vid in sorted(v,key=lambda i:(i in prot)):
        same=[i for i in pos2ids[(m['verts'][vid]['buf'],tuple(map(int,P[vid])))]]
        for ax,dl in itertools.product(range(3),(-1,1)):
            old={i:P[i].copy() for i in same}
            for i in same: P[i][ax]+=dl
            users=[w for w in faces if set(w)&set(same)]
            sc=max(dev(w) for w in users)
            if sc<=TOL and (best is None or (vid in prot, sc)<(best[0] in prot, best[3])): best=(vid,same,(ax,dl),sc)
            for i in same: P[i]=old[i]
        if best and best[0] not in prot: break
    if not best: print('no fix for',v,round(dev(v),2)); faces.remove(v); continue
    vid,same,(ax,dl),sc=best
    for i in same: P[i][ax]+=dl; out[i]=[int(c) for c in P[i]]
    print('face',v,'dev',round(dev(v),2) ,'fix: verts',same,'axis',ax,dl,'->',out[same[0]],'max',round(sc,2))
json.dump(out,open(sys.argv[3],'w'))
