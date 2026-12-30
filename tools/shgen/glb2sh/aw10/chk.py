import struct,sys,itertools
import numpy as np
exec(open('/tmp/aw/fs.py').read())
d,co,c,V=load(sys.argv[1]); V=np.array(V,float)
FS=[f for f in faces(c,len(V)) if 0x24A0<=f[0]<0x6F00 and max(f[3])<len(V) and not (f[1]&0x04)]
TX=[f for f in faces(c,len(V)) if 0x24A0<=f[0]<0x6F00 and max(f[3])<len(V) and (f[1]&0x04)]
# drop faces that were skipped by a 38 jump at their own start (deleted)
print('faces untextured',len(FS),'textured',len(TX))
def nrm(P):
    n=-sum(np.cross(P[k],P[(k+1)%len(P)]) for k in range(len(P))); L=np.linalg.norm(n); return n/L if L else n
tw=[]
for at,fl,col,ids in FS:
    if len(ids)<4: continue
    P=V[list(ids)]; k=len(P)
    for j in range(k):
        a,b,m=P[j-1],P[(j+1)%k],P[j]
        ab=b-a; L=np.linalg.norm(ab)
        if L==0: continue
        dist=np.linalg.norm(np.cross(m-a,ab))/L
        if dist<2: tw.append((hex(at),ids,j,round(dist,2))); break
print('twisted-risk (corner <2 units off neighbours line):',len(tw))
for t in tw: print('  ',t)
# non-planar
np_=[]
for at,fl,col,ids in FS+TX:
    P=V[list(ids)]
    if len(P)<4: continue
    n=nrm(P); dv=(P-P.mean(0))@n
    if np.abs(dv).max()>1.01: np_.append((hex(at),ids,round(float(np.abs(dv).max()),2)))
print('non-planar faces (>1 unit off plane):',len(np_))
for t in np_: print('  ',t)
# coplanar overlaps (same plane, overlapping area) between different faces of same orientation
def tri(P): return [(P[0],P[i],P[i+1]) for i in range(1,len(P)-1)]
ALL=FS+TX
def seg_tri(p,q,t):
    a,b,c_=t; e1=b-a; e2=c_-a; dvec=q-p; h=np.cross(dvec,e2); det=e1@h
    if abs(det)<1e-9: return False
    f=1/det; s=p-a; u=f*(s@h)
    if u<=1e-6 or u>=1-1e-6: return False
    qq=np.cross(s,e1); v=f*(dvec@qq)
    if v<=1e-6 or u+v>=1-1e-6: return False
    t_=f*(e2@qq); return 1e-3<t_<1-1e-3
pen=[]
info=[(at,ids,V[list(ids)]) for at,fl,col,ids in ALL]
box=[(P.min(0),P.max(0)) for _,_,P in info]
for i in range(len(info)):
    for j in range(len(info)):
        if i==j: continue
        if set(info[i][1])&set(info[j][1]): continue
        if (box[i][1]<box[j][0]).any() or (box[j][1]<box[i][0]).any(): continue
        P=info[i][2]; T=tri(info[j][2])
        if any(seg_tri(P[k],P[(k+1)%len(P)],t) for k in range(len(P)) for t in T):
            pen.append((hex(info[i][0]),hex(info[j][0])))
print('penetrations (edge of A pierces B):',len(pen))
seen=set()
for a,b in pen:
    if (b,a) in seen: continue
    seen.add((a,b)); print('  ',a,b)
