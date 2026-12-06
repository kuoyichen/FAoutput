"""A6M2b repaint of the (morphed) KIN texture by world position: silver-grey everywhere, black cowling,
hinomaru on the wings (upper + lower) and fuselage sides. Shared texels whose classes conflict -> the minority
faces move to solid 16x16 patches (F6F method)."""
import json,sys,struct,numpy as np
sys.path.insert(0,'/tmp/a6m')
import render as R
picf,facesf,outpic,allf,patchf=sys.argv[1:6]
F=json.load(open(facesf))
d=bytearray(open(picf,'rb').read()); w,h=struct.unpack_from('<II',d,2); ro=struct.unpack_from('<I',d,0x22)[0]
px=R.loadpic(picf).copy(); ORIG=px.copy()
COWL_REAR=19.0
WING_HINO=(46.3,9.0,0.0); FUS_HINO=(-12.4,0.6,0.0)   # hinomaru drawn by hino.py on planar blocks
def klass(p,n,f):
    x,y,z=p
    if y>COWL_REAR and y<31.2 and not (y>30.0 and np.hypot(x,z-2)<2.6): return 'B'
    if y>31.2 and np.hypot(x,z-2)<3: return 'S'                       # spinner
    cx,cy,r=WING_HINO
    if abs(x)>30 and abs(n[2])>0.6 and np.hypot(abs(x)-cx,y-cy)<r: return 'R'
    cy,cz,r=FUS_HINO
    if abs(x)>1.5 and abs(n[0])>0.4 and np.hypot(y-cy,z-cz)<r: return 'R'
    return 'G'
PAL=R.PAL.astype(int)
def lum(o): return int(PAL[o].mean())
GREYS=list(range(144,156))
def near(ramp,L): return min(ramp,key=lambda k:abs(lum(k)-L))
def colour(k,o):
    L=lum(o)
    if k=='G':
        if 144<=o<=159 or o in (160,0): return o
        return near(GREYS,L)
    if k=='S': return near(GREYS,L)
    if k=='B':
        return 157 if L>200 else 158 if L>140 else 159
    if k=='R': return 179 if L>140 else 178
DARK={0,59,60,157,158,159,160,69,68,67,66,72,58,57,56}
def texels(f):
    P=np.array(f['P'],float); UV=np.array(f['uv'],float)
    n=np.cross(P[1]-P[0],P[2]-P[0])
    for k in range(3,len(P)): n+=np.cross(P[k-1]-P[0],P[k]-P[0])
    n=-n/(np.linalg.norm(n)+1e-9)
    for k in range(1,len(P)-1):
        tri=[0,k,k+1]; U=UV[tri]; Q=P[tri]
        u0,v0=np.floor(U.min(0)).astype(int); u1,v1=np.ceil(U.max(0)).astype(int)
        den=(U[1,1]-U[2,1])*(U[0,0]-U[2,0])+(U[2,0]-U[1,0])*(U[0,1]-U[2,1])
        for vv in range(max(0,v0),min(h,v1+1)):
            for uu in range(max(0,u0),min(w,u1+1)):
                gx,gy=uu+0.5,vv+0.5
                if abs(den)<1e-9: a,b=1/3,1/3
                else:
                    a=((U[1,1]-U[2,1])*(gx-U[2,0])+(U[2,0]-U[1,0])*(gy-U[2,1]))/den
                    b=((U[2,1]-U[0,1])*(gx-U[2,0])+(U[0,0]-U[2,0])*(gy-U[2,1]))/den
                c=1-a-b
                if min(a,b,c)<-0.25: continue
                a,b,c=[max(0,t) for t in (a,b,c)]; s=a+b+c; a,b,c=a/s,b/s,c/s
                yield vv,uu,klass(a*Q[0]+b*Q[1]+c*Q[2],n,f)
body=[f for f in F if f['uv'] and f['col']!=0 and f['lod']==0]
cls={}; ft={}
for f in body:
    L=list(texels(f)); ft[f['o']]=L
    for vv,uu,k in L: cls.setdefault((vv,uu),{}).setdefault(k,0); cls[(vv,uu)][k]+=1
from collections import Counter
reuv={}
for f in body:
    L=ft[f['o']]
    if not L: continue
    conf=[t for t in L if len(cls[(t[0],t[1])])>1]
    if len(conf)<0.05*len(L): continue
    mine=Counter(k for _,_,k in L).most_common(1)[0][0]
    if mine=='R': continue                  # keep insignia faces on their texels
    tot=Counter()
    for vv,uu,_ in conf: tot.update(cls[(vv,uu)])
    if tot.most_common(1)[0][0]!=mine: reuv[f['o']]=mine
# paint: per texel the class drawn by the faces that keep it (R wins over G)
win={}
for f in body:
    if f['o'] in reuv: continue
    for vv,uu,k in ft[f['o']]:
        cur=win.get((vv,uu))
        if cur is None or (k=='R') or (k=='B' and cur=='G'): win[(vv,uu)]=k
for (vv,uu),k in win.items(): px[vv,uu]=colour(k,int(ORIG[vv,uu]))
# leftover stock markings (red/yellow/brown) anywhere outside the cockpit/pilot/glass blocks -> silver
keep=np.zeros_like(px,bool)
for f in json.load(open(allf)):
    if f['uv'] and f['col']==0:
        U=np.array(f['uv']); keep[max(0,U[:,1].min()):U[:,1].max()+1, max(0,U[:,0].min()):U[:,0].max()+1]=True
keep[168:242,0:70]=True
sat=(PAL.max(1)-PAL.min(1))>40
for (vv,uu) in zip(*np.nonzero(~keep)):
    o=int(px[vv,uu])
    if o!=255 and sat[o] and o not in (178,179): px[vv,uu]=near(GREYS,lum(o))
used=np.zeros_like(px,bool)
for f in json.load(open(allf)):
    if f['uv']:
        U=np.array(f['uv']); used[max(0,U[:,1].min()-1):U[:,1].max()+2, max(0,U[:,0].min()-1):U[:,0].max()+2]=True
patches={}
for name in ('G','B'):
    done=False
    for v in range(0,h-16,4):
        for u in range(0,w-16,4):
            if not used[v:v+16,u:u+16].any() and (ORIG[v:v+16,u:u+16]==255).all():
                patches[name]=(u,v); used[v:v+16,u:u+16]=True; done=True; break
        if done: break
rng=np.random.default_rng(1)
PC={'G':(148,147),'B':(159,158),'R':(179,179),'S':(147,146)}
for name,(u,v) in patches.items():
    a,b=PC[name]; px[v:v+16,u:u+16]=np.where(rng.random((16,16))<0.85,a,b)
# radial engine (Sakae 12, 14 cyl. two rows) on the cowl front uv circle (centre 34.5,205.5 r 34)
cx,cy=34.5,205.5
for vv in range(168,242):
    for uu in range(0,70):
        r=np.hypot(uu+0.5-cx,vv+0.5-cy)
        if r>35: continue
        if r>29: col=159 if r>31 else 158
        elif r<8: col=154 if r<6 else 156
        else:
            best=min(np.hypot(uu+0.5-(cx+19*np.cos(t)),vv+0.5-(cy+19*np.sin(t))) for t in np.arange(7)*2*np.pi/7+0.2)
            if best<6: col=153 if best<2.5 else (155 if int(r)%2 else 154)
            elif r<12: col=157
            else: col=159
        px[vv,uu]=col
# 3-blade prop blur frames (stock disc UV centres (16,75) and (50,75), r 15): aluminium, red tip bands
for fi,(cx,cy) in enumerate([(16,75.5),(50,75.5)]):
    for vv in range(59,93):
        for uu in range(int(cx)-17,int(cx)+17):
            if not (0<=uu<w): continue
            r=np.hypot(uu+0.5-cx,vv+0.5-cy)
            if r>16.5: continue
            a=np.degrees(np.arctan2(vv+0.5-cy,uu+0.5-cx))+fi*60
            da=min(abs(((a-k*120)+180)%360-180) for k in range(3))
            col=255
            if r<3.2: col=150 if r<2 else 152
            elif da<(12 if r<12 else 9):
                col=(179 if r>13.2 else 151) if (uu+vv+fi)%3 else 255
            px[vv,uu]=col
json.dump({'patch':patches['G'],'patches':patches,'reuv':{str(k):v for k,v in reuv.items()}},open(patchf,'w'))
print('patches',patches,'reuv',len(reuv),Counter(reuv.values()))
for y in range(h):
    s0=struct.unpack_from('<I',d,ro+4*y)[0]; d[s0:s0+w]=px[h-1-y].tobytes()
open(outpic,'wb').write(d)
