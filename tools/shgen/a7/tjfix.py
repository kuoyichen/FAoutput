"""keep stock T-junctions: a vertex lying on another face's edge in stock is put back on that edge (same t) after the morph."""
import json,sys,numpy as np
m=json.load(open(sys.argv[1])); F=json.load(open(sys.argv[2])); mp=json.load(open(sys.argv[3]))
P={v['id']:np.array(v['p'],float) for v in m['verts']}
lod={v['id']:[b['lod'] for b in m['bufs'] if b['id']==v['buf']][0] for v in m['verts']}
mp={int(k):v for k,v in mp.items()}
edges=set()
for f in F:
    ids=f['vids']
    for i in range(len(ids)): a,b=ids[i],ids[(i+1)%len(ids)]; edges.add((min(a,b),max(a,b)))
# collapse duplicate vertices by position per lod for the test
fix={}
for (a,b) in edges:
    if a not in mp or b not in mp: continue
    A,B=P[a],P[b]; d=B-A; L2=d@d
    if L2<4: continue
    for v,q in P.items():
        if v in (a,b) or v not in mp or lod[v]!=lod[a]: continue
        t=(q-A)@d/L2
        if not 0.03<t<0.97: continue
        if np.linalg.norm(A+t*d-q)>0.6: continue
        if np.allclose(q,A) or np.allclose(q,B): continue
        new=np.array(mp[a])+t*(np.array(mp[b])-np.array(mp[a]))
        fix.setdefault(v,[]).append((new,np.array(mp[a],float),np.array(mp[b],float)))
for v,L in fix.items():
    n=np.mean([e[0] for e in L],0); old=mp[v]
    def dist(q):
        r=0
        for _,a,b in L:
            d=b-a; tt=(q-a)@d/(d@d); r=max(r,np.linalg.norm(a+tt*d-q))
        return r
    base=np.round(n); best=None
    for dx in (-1,0,1):
      for dy in (-1,0,1):
        for dz in (-1,0,1):
          q=base+[dx,dy,dz]; s=dist(q)+0.05*np.linalg.norm(q-n)
          if best is None or s<best[0]: best=(s,q)
    mp[v]=[int(c) for c in best[1]]
    if old!=mp[v]: print('tj',v,P[v].tolist(),old,'->',mp[v],file=sys.stderr)
json.dump({str(k):v for k,v in mp.items()},open(sys.argv[3],'w')); print(len(fix),'T-junction verts')
