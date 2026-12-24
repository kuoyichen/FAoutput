"""A6 morph final pass: F2 bbox/radius, CE tips, 6C eye-fwd/up, BSP planes refit (gear part code left)."""
import sys,json,math,struct,numpy as np
sys.path.insert(0,'/tmp/a7/s')
from shlib import load,h
import morph_a7 as MO
src,dst,oldf_json,newf_json=sys.argv[1:5]
dS,roS,vsS,cS,opsS=load('/tmp/a7/A7.SH')
d,ro,vs,c,ops=load(src)
w16=lambda p,v: struct.pack_into('<h',c,p,int(round(v)))
w32=lambda p,v: struct.pack_into('<i',c,p,int(round(v)))
rep={}
NF={f['o']:f for f in json.load(open(newf_json))}
P=np.array([q for f in NF.values() if f['lod']==0 for q in f['P']],float)
mn,mx=P.min(0),P.max(0)    # x,fwd,up
f2=0x0E+4+h(c,0x10)
R=float(np.sqrt((np.abs(P)**2).sum(1)).max())
w32(f2,max(struct.unpack_from('<i',cS,f2)[0],R*256))
for i,v in enumerate([mn[0],mx[0],mn[2],mx[2],mn[1],mx[1]]): w16(f2+4+2*i,math.floor(v) if i%2==0 else math.ceil(v))
rep['bbox']=[int(v) for v in (mn[0],mx[0],mn[2],mx[2],mn[1],mx[1])]
# CE wing-tip points (x, up, fwd) int32*256 at 0x22 + 12k
for k in range(2):
    p=0x22+12*k; x,up,fw=[struct.unpack_from('<i',cS,p+4*i)[0]/256 for i in range(3)]
    q=MO.F([x,fw,up]); w32(p,q[0]*256); w32(p+4,q[2]*256); w32(p+8,q[1]*256); rep.setdefault('CE',[]).append([round(v) for v in q])
for p,o in ops.items():
    if o!='6C': continue
    var,val=h(cS,p+2),h(cS,p+4)
    if var==10: w16(p+4,MO.g(val))
    elif var==6: w16(p+4,(1 if val>=0 else -1)*MO.wx(abs(val)) if abs(val)>7.5 else val*MO.kx(0))
    elif var==8: w16(p+4,MO.vz(0,val))
    rep.setdefault('6Cv',[]).append((var,val,h(c,p+4)))
    rep['6C']=rep.get('6C',0)+1
OF=json.load(open(oldf_json))
def plane(Pp):
    Pp=np.array(Pp,float); n=np.zeros(3)
    for i in range(len(Pp)): n+=np.cross(Pp[i],Pp[(i+1)%len(Pp)])
    L=np.linalg.norm(n)
    if L<1e-6: return None
    return n/L,Pp.mean(0)
pairs=[]
for f in OF:
    if f['o'] not in NF or f['buf'] in (1,2,3,4): continue
    a=plane(f['P']); b=plane(NF[f['o']]['P'])
    if a and b: pairs.append((a,b))
LOCAL=(0x3ac7,0x4096)
F3=lambda q: np.array(MO.F([q[0],q[1],q[2]]))
for p,o in ops.items():
    if o not in ('06','0C','0E','10') or LOCAL[0]<=p<LOCAL[1]: continue
    if o=='06': n=[h(cS,p+2+4*i) for i in range(3)]; dd=[h(cS,p+4+4*i) for i in range(3)]
    else:
        a=[h(cS,p+2+2*i) for i in range(4)]; ax={'0C':(1,2),'0E':(0,2),'10':(0,1)}[o]
        n=[0,0,0]; dd=[0,0,0]; n[ax[0]]=a[0]; dd[ax[0]]=a[1]; n[ax[1]]=a[2]; dd[ax[1]]=a[3]
    nu=np.array([n[0],n[2],n[1]],float)
    if np.linalg.norm(nu)==0: continue
    nu/=np.linalg.norm(nu); P0=-np.array([dd[0],dd[2],dd[1]],float)
    best=None
    for (fn,fc),(gn,gc) in pairs:
        dot=nu@fn
        if abs(dot)<0.985: continue
        dist=abs(nu@(fc-P0))
        if dist<1.0 and (best is None or dist<best[0]): best=(dist,dot,gn,gc)
    if best:
        _,dot,gn,gc=best; N=gn*(1 if dot>0 else -1); A=F3(P0); pt=A-(N@(A-gc))*N; rep['face']=rep.get('face',0)+1
    else:
        t1=np.cross(nu,[0,0,1] if abs(nu[2])<0.9 else [1,0,0]); t1/=np.linalg.norm(t1); t2=np.cross(nu,t1)
        A=F3(P0); B=F3(P0+6*t1); C=F3(P0+6*t2); N=np.cross(B-A,C-A); N/=np.linalg.norm(N)
        if N@nu<0: N=-N
        pt=A; rep['frame']=rep.get('frame',0)+1
    Nf=[N[0],N[2],N[1]]; pf=[pt[0],pt[2],pt[1]]
    if o=='06':
        for i in range(3): w16(p+2+4*i,Nf[i]*32767); w16(p+4+4*i,-pf[i])
    else:
        ax={'0C':(1,2),'0E':(0,2),'10':(0,1)}[o]; v=[Nf[ax[0]],Nf[ax[1]]]; L=math.hypot(*v) or 1
        w16(p+2,v[0]/L*32767); w16(p+4,-pf[ax[0]]); w16(p+6,v[1]/L*32767); w16(p+8,-pf[ax[1]])
d[ro:ro+vs]=c; open(dst,'wb').write(d); print(rep)
