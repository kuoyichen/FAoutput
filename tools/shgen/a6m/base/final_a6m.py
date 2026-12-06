"""Final pass on the morphed SH: face normals/plane points, BSP planes, colours, canopy cover, deletions, E2 rename, gear C4."""
import sys,json,math,struct,numpy as np
sys.path.insert(0,'/tmp/a6m')
from shlib import *
import morph_a6m as MO
from morph_a6m import pl
src,dst,patchf=sys.argv[1:4]
OPT=json.loads(sys.argv[4]) if len(sys.argv)>4 else {}
d0,ro0,vs0,c0,ops0=load('/tmp/a6m/KIN.SH'); T0=slots(c0,ops0)
d,ro,vs,c,ops=load(src); T=slots(c,ops)
assert set(ops)==set(ops0)
PJ=json.load(open(patchf)); PATCH=PJ['patch']; PATCHES=PJ['patches']; REUV=PJ['reuv']
w16=lambda p,v: struct.pack_into('<h',c,p,int(v))
cl=lambda v,a,b:max(a,min(b,v))
rep=dict(faces=0,keep=0,nodes_face=0,nodes_frame=0,recol=0,f6=0,deleted=0,cover=0)
# ---------- class colours ----------
GREY,BLACK=148,159
NAVY=GREY
def klass(p,n):
    x,y,z=p
    if 19.0<y<31.2 and not (y>30 and (x*x+(z-2)**2)<7): return BLACK
    return GREY
# ---------- faces ----------
COVER=set()
DELETE={0x107c,0x1097,0xf69,0x1723,0x1746}
faceinfo={}
for p,o in sorted(ops.items()):
    if o!='FC': continue
    F=face(c,p); F0=face(c0,p); R=region(p)
    P=[T[R].get(i) for i in F['idx']]; P0=[T0[R].get(i) for i in F0['idx']]
    faceinfo[p]=(F,P,P0)
    if p in DELETE:
        c[p]=0x38; w16(p+1,F['end']-(p+3))
        for k in range(p+3,F['end']): c[k]=0x1E
        rep['deleted']+=1; continue
    if 'n' not in F or None in P: continue
    N=normal(P); N0=normal(P0)
    custom = N0 is None or sum(a*b/32767 for a,b in zip(N0,F0['n']))<0.9
    if N and not custom:
        for j in range(3): w16(F['nAt']+2*j,round(N[j]*32767))
        rep['faces']+=1
    else: rep['keep']+=1
    # plane point: same vertex as original if it was one, else centroid  (x,up,fwd)
    k=next((i for i,q in enumerate(P0) if (q[0],q[2],q[1])==tuple(F0['pt'])),None)
    pt=(P[k][0],P[k][2],P[k][1]) if k is not None else tuple(round(sum(q[j] for q in P)/len(P)) for j in (0,2,1))
    if F['small'] and any(abs(v)>127 for v in pt):
        pt=tuple(round(sum(q[j] for q in P)/len(P)) for j in (0,2,1))
        assert all(abs(v)<=127 for v in pt),(hex(p),pt)
    for j in range(3):
        if F['small']: struct.pack_into('<b',c,F['ptAt']+j,pt[j])
        else: w16(F['ptAt']+2*j,pt[j])
    # colours
    cen=[sum(q[j] for q in P)/len(P) for j in range(3)]
    Nn=N if N else (F['n'][0]/32767,F['n'][1]/32767,F['n'][2]/32767)
    if p in COVER:
        u,v=PATCH; cor=[(u+2,v+2),(u+13,v+2),(u+13,v+13),(u+2,v+13)]
        for j in range(F['k']):
            uu,vv=cor[j%4]
            if F['uv8']: c[F['uvAt']+2*j]=uu; c[F['uvAt']+2*j+1]=vv
            else: struct.pack_into('<HH',c,F['uvAt']+4*j,uu,vv)
        c[p+3]=NAVY; rep['cover']+=1
    elif str(p) in REUV:
        u,v=PATCHES[REUV[str(p)]]; cor=[(u+2,v+2),(u+13,v+2),(u+13,v+13),(u+2,v+13)]
        for j in range(F['k']):
            uu,vv=cor[j%4]
            if F['uv8']: c[F['uvAt']+2*j]=uu; c[F['uvAt']+2*j+1]=vv
            else: struct.pack_into('<HH',c,F['uvAt']+4*j,uu,vv)
        rep['reuv']=rep.get('reuv',0)+1
    elif not (F['fl']&4) and F['col'] in (148,) :
        c[p+3]=klass(cen,Nn); struct.pack_into('<H',c,p+1,(F['fl']&~0x02)|0x01); rep['recol']+=1
# ---------- F6 vertex colours ----------
for p,o in ops.items():
    if o!='F6': continue
    R=region(p); q=T[R].get(H(c,p+1))
    if q is None: continue
    n=(struct.unpack_from('<3b',c,p+4)); L=math.sqrt(sum(x*x for x in n)) or 1
    c[p+3]=klass(q,(n[0]/L,n[1]/L,n[2]/L)); rep['f6']+=1
# ---------- BSP planes ----------
def plane_from_face(P):
    N=normal(P)
    if not N: return None
    pt=(sum(q[0] for q in P)/len(P),sum(q[2] for q in P)/len(P),sum(q[1] for q in P)/len(P))
    return N,pt
oldfaces=[]
for p,(F,P,P0) in faceinfo.items():
    if None in P0 or None in P: continue
    pf=plane_from_face(P0)
    if pf: oldfaces.append((p,pf,P))
def Fx(pt):  # morph a point given in (x,up,fwd)
    q=MO.F([pt[0],pt[2],pt[1]]); return (q[0],q[2],q[1])
for p,o in ops.items():
    if o not in ('06','0C','0E','10'): continue
    if o=='06': n=[h(c0,p+2+4*i) for i in range(3)]; dd=[h(c0,p+4+4*i) for i in range(3)]
    else:
        a=[h(c0,p+2+2*i) for i in range(4)]; ax={'0C':(1,2),'0E':(0,2),'10':(0,1)}[o]
        n=[0,0,0]; dd=[0,0,0]; n[ax[0]]=a[0]; dd[ax[0]]=a[1]; n[ax[1]]=a[2]; dd[ax[1]]=a[3]
    L=math.sqrt(sum(x*x for x in n)) or 1; nu=[x/L for x in n]; P0=[-x for x in dd]
    best=None
    for fp,(fn,fpt),Pn in oldfaces:
        if region(fp)!=region(p): continue
        dot=sum(a*b for a,b in zip(nu,fn))
        if abs(dot)<0.985: continue
        dist=abs(sum(nu[i]*(fpt[i]-P0[i]) for i in range(3)))
        if dist<1.0 and (best is None or dist<best[0]): best=(dist,fp,dot,Pn)
    if best and plane_from_face(best[3]) is None: best=None
    if best:
        N,pt=plane_from_face(best[3]); sgn=1 if best[2]>0 else -1; N=[sgn*x for x in N]; rep['nodes_face']+=1
    else:
        # frame morph: plane point + two tangents
        t1=np.cross(nu,[0,1,0] if abs(nu[1])<0.9 else [1,0,0]); t1/=np.linalg.norm(t1); t2=np.cross(nu,t1)
        A=Fx(P0); B=Fx(tuple(np.array(P0)+6*t1)); C=Fx(tuple(np.array(P0)+6*t2))
        N=np.cross(np.array(B)-A,np.array(C)-A); N/=np.linalg.norm(N)
        if np.dot(N,nu)<0: N=-N
        N=list(N); pt=A; rep['nodes_frame']+=1
    if o=='06':
        for i in range(3): w16(p+2+4*i,round(N[i]*32767)); w16(p+4+4*i,-round(pt[i]))
    else:
        ax={'0C':(1,2),'0E':(0,2),'10':(0,1)}[o]; v=[N[ax[0]],N[ax[1]]]; L=math.hypot(*v) or 1
        w16(p+2,round(v[0]/L*32767)); w16(p+4,-round(pt[ax[0]])); w16(p+6,round(v[1]/L*32767)); w16(p+8,-round(pt[ax[1]]))
# ---------- E2 rename ----------
k=0
while True:
    k=c.find(b'\xe2\x00_kin.PIC',k)
    if k<0: break
    c[k+2:k+16]=b'_a6m2b.PIC'.ljust(14,b'\x00'); k+=16; rep['e2']=rep.get('e2',0)+1
# ---------- gear C4 ----------
for p,o in ops.items():
    if o=='C4':
        x=h(c0,p+2); sx=1 if x>0 else -1
        G=OPT.get('gear',[18,-3,17])
        w16(p+2,sx*G[0]); w16(p+4,G[1]); w16(p+6,G[2])
d[ro:ro+vs]=c; open(dst,'wb').write(d); print(rep)
# ---------- F2 collision box ----------
d=bytearray(open(dst,'rb').read()); ro,vs=code_of(d); c=d[ro:ro+vs]
f2=0x0E+4+h(c,0x10)
B=OPT.get('bbox',[-60,60,-18,19,-55,37])
struct.pack_into('<i',c,f2,OPT.get('rad',61)*256)
for i,v in enumerate(B): struct.pack_into('<h',c,f2+4+2*i,v)
d[ro:ro+vs]=c; open(dst,'wb').write(d); print('F2',B)
