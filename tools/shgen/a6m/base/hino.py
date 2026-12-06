"""Hinomaru on planar-projected PIC blocks: the faces under each red disc get new UVs on a fresh block
(3 texels per unit) painted silver with a crisp red disc, instead of the coarse stock wing/fuselage UVs."""
import json,sys,struct,numpy as np
sys.path.insert(0,'/tmp/a6m')
import render as R
from shlib import load,face,code_of
shf,facesf,picf,outsh,outpic=sys.argv[1:6]
D=3.0
F=json.load(open(facesf))
d,ro,vs,c,ops=load(shf)
pd=bytearray(open(picf,'rb').read()); w,h=struct.unpack_from('<II',pd,2); pro=struct.unpack_from('<I',pd,0x22)[0]
px=R.loadpic(picf).copy()
GROW=int(sys.argv[6]) if len(sys.argv)>6 else 48
px=np.vstack([px,np.full((GROW,w),255,np.uint8)]); h=px.shape[0]
def nrm(P):
    n=np.zeros(3)
    for k in range(1,len(P)-1): n+=np.cross(P[k]-P[0],P[k+1]-P[0])
    return -n/(np.linalg.norm(n)+1e-9)
# (name, selector, projection (a,b) from point, disc centre (a,b), radius)
WING=(46.3,9.0,4.6); FUS=(-12.4,0.6,4.3)
def sel_w(P,n): 
    ax=np.abs(P[:,0]); return ax.min()>20 and P[:,2].max()<6 and abs(n[2])>0.6 and ax.min()<WING[0]+WING[2] and ax.max()>WING[0]-WING[2] and P[:,1].min()<WING[1]+WING[2] and P[:,1].max()>WING[1]-WING[2]
def sel_f(P,n):
    ax=np.abs(P[:,0]); return ax.max()<7.5 and ax.max()>1.5 and abs(n[0])>0.4 and P[:,1].min()<FUS[0]+FUS[2] and P[:,1].max()>FUS[0]-FUS[2] and P[:,2].min()<FUS[1]+FUS[2] and P[:,2].max()>FUS[1]-FUS[2]
GROUPS=[('fus',sel_f,lambda p:(-p[1],-p[2]),(-FUS[0],-FUS[1]),FUS[2],2.0,256),
        ('wing',sel_w,lambda p:(abs(p[0]),-p[1]),(WING[0],-WING[1]),WING[2],3.0,9999)]
used=np.zeros((h,w),bool)
for f in F:
    if f['uv']:
        U=np.array(f['uv']); used[max(0,U[:,1].min()-1):U[:,1].max()+2, max(0,U[:,0].min()-1):U[:,0].max()+2]=True
used|=(px!=255)
rep={}
for name,sel,proj,cen,r,D,VMAX in GROUPS:
    fs=[f for f in F if f['uv'] and f['lod']==0 and f['col']!=0 and sel(np.array(f['P'],float),nrm(np.array(f['P'],float)))]
    Q=np.array([proj(p) for f in fs for p in f['P']]); lo=Q.min(0)-0.5; hi=Q.max(0)+0.5
    bw,bh=int(np.ceil((hi[0]-lo[0])*D))+2,int(np.ceil((hi[1]-lo[1])*D))+2
    spot=None
    for v in range(0,min(h,VMAX)-bh,2):
        for u in range(0,w-bw,2):
            if not used[v:v+bh,u:u+bw].any(): spot=(u,v); break
        if spot: break
    assert spot,(name,bw,bh)
    u0,v0=spot; used[v0:v0+bh,u0:u0+bw]=True
    rng=np.random.default_rng(7)
    for vv in range(bh):
        for uu in range(bw):
            a=lo[0]+(uu-0.5)/D; b=lo[1]+(vv-0.5)/D
            rr=np.hypot(a-cen[0],b-cen[1])
            px[v0+vv,u0+uu]=(179 if rr<r-0.25 else 178) if rr<r else (148 if rng.random()<0.85 else 147)
    for f in fs:
        Fc=face(c,f['o']); assert Fc['k']==len(f['P'])
        for j,p in enumerate(f['P']):
            a,b=proj(p); uu=int(round(u0+1+(a-lo[0])*D)); vv=int(round(v0+1+(b-lo[1])*D))
            if Fc['uv8']: assert uu<256 and vv<256; c[Fc['uvAt']+2*j]=uu; c[Fc['uvAt']+2*j+1]=vv
            else: struct.pack_into('<HH',c,Fc['uvAt']+4*j,uu,vv)
        # textured colour stays; drop the face's E0? (none here)
    rep[name]=dict(faces=[hex(f['o']) for f in fs],block=(u0,v0,bw,bh))
d[ro:ro+vs]=c; open(outsh,'wb').write(d)
def write_pic(path,img,ref):
    H,W=img.shape; po=0x40; ps=W*H; rt=po+ps; pal=rt+4*H
    hdr_=bytearray(ref[:0x40]); struct.pack_into('<HIIIIII',hdr_,0,0,W,H,po,ps,0,0); struct.pack_into('<II',hdr_,0x22,rt,4*H)
    body=b''.join(img[H-1-r].tobytes() for r in range(H)); table=b''.join(struct.pack('<I',po+r*W) for r in range(H))
    palb=b''
    open(path,'wb').write(bytes(hdr_)+body+table+palb)
write_pic(outpic,px,bytes(pd)); print(rep, px.shape)
