"""E2C final pass: header (world units restored from stock), 6C eye tests, C4 gear positions, BSP planes refit."""
import sys,json,math,struct,numpy as np
sys.path.insert(0,'/tmp/e2c')
from shlib import load,h,H
import morph as MO
src,dst=sys.argv[1:3]
d0,ro0,vs0,c0,ops0=load('/tmp/e2c/s1.SH')     # scaled, pre-morph (vertex units = world)
dS,roS,vsS,cS,opsS=load('/tmp/e2c/E2C.SH')    # stock
d,ro,vs,c,ops=load(src)
w16=lambda p,v: struct.pack_into('<h',c,p,int(round(v)))
w32=lambda p,v: struct.pack_into('<i',c,p,int(round(v)))
rep={}
# ---- header: world units -> stock values, then adjusted for new size
c[4:0x0E]=cS[4:0x0E]; w16(4,h(cS,4)*1.03); w16(6,8)   # v3: keep shift 8 (stock header has 9 -> model was 2x size)
f2=0x0E+4+h(c,0x10); f2s=0x0E+4+h(cS,0x10)
c[f2:f2+16]=cS[f2s:f2s+16]
BB=json.load(open('/tmp/e2c/bbox.json'))   # [xmin,xmax,upmin,upmax,fwdmin,fwdmax]
BB[2]=MO.GROUND                            # v6: shorter gear -> lower rest height
w32(f2,max(abs(BB[0]),abs(BB[1]))*256)
for i,v in enumerate(BB): w16(f2+4+2*i,v)
# CE wing tip points (x,up,fwd) int32*256
c[0x14:0x14+0x26]=cS[0x14:0x14+0x26]
TIP=BB[1]
for k,sx in ((0,-1),(1,1)):
    p=0x14+0xE+12*k
    w32(p,sx*TIP*256); w32(p+4,10*256); w32(p+8,-6*256)
for p,o in ops.items():
    if o in ('7A','78'): c[p:p+(10 if o=='7A' else 12)]=cS[p:p+(10 if o=='7A' else 12)]
    if o=='C8': w16(p+2,round(h(cS,p+2)*1.03))
# ---- 6C eye compare nodes (var 6 x, 8 up, 10 fwd)
for p,o in ops.items():
    if o!='6C': continue
    var,val=h(c0,p+2),h(c0,p+4)
    if var==8 and val==36: nv=MO.P['EDGE']
    elif var==10: nv=MO.Y(val)
    elif var==6: nv=MO.X(val)
    else: nv=val
    w16(p+4,nv); rep['6C']=rep.get('6C',0)+1
# ---- C4 gear positions (x, up, fwd)
for p,o in ops.items():
    if o=='C4':
        x0=h(c0,p+2)
        if abs(x0)>=20: w16(p+2,(1 if x0>0 else -1)*MO.GEAR_X); w16(p+4,MO.MAIN_UP); w16(p+6,h(c0,p+6)+MO.GEAR_DY)
        else: w16(p+6,56)
        rep['C4']=rep.get('C4',0)+1
# ---- BSP planes
OF=json.load(open('/tmp/e2c/s1f.json')); NF={f['o']:f for f in json.load(open('/tmp/e2c/mf.json'))}
def plane(P):
    P=np.array(P,float)
    n=np.zeros(3)
    for i in range(len(P)): n+=np.cross(P[i],P[(i+1)%len(P)])
    L=np.linalg.norm(n)
    if L<1e-6: return None
    n/=L; return n,P.mean(0)
oldf=[]
for f in OF:
    if f['o'] not in NF: continue
    pf=plane(f['P']); pn=plane(NF[f['o']]['P'])
    if pf and pn: oldf.append((pf,pn))
LOCAL=(0x4868,0x4a47)   # gear part bytecode (local coords): leave
def F3(q): return np.array(MO.F([q[0],q[1],q[2]]))
for p,o in ops.items():
    if o not in ('06','0C','0E','10') or LOCAL[0]<=p<LOCAL[1]: continue
    # node in (x,up,fwd); convert to (x,fwd,up)=xyz used by faces
    if o=='06': n=[h(c0,p+2+4*i) for i in range(3)]; dd=[h(c0,p+4+4*i) for i in range(3)]
    else:
        a=[h(c0,p+2+2*i) for i in range(4)]; ax={'0C':(1,2),'0E':(0,2),'10':(0,1)}[o]
        n=[0,0,0]; dd=[0,0,0]; n[ax[0]]=a[0]; dd[ax[0]]=a[1]; n[ax[1]]=a[2]; dd[ax[1]]=a[3]
    nu=np.array([n[0],n[2],n[1]],float); nu/=np.linalg.norm(nu); P0=-np.array([dd[0],dd[2],dd[1]],float)
    best=None
    for (fn,fc),(gn,gc) in oldf:
        dot=nu@fn
        if abs(dot)<0.985: continue
        dist=abs(nu@(fc-P0))
        if dist<1.0 and (best is None or dist<best[0]): best=(dist,dot,gn,gc,fc)
    if best:
        _,dot,gn,gc,fc=best; N=gn*(1 if dot>0 else -1)
        if N@nu<0: N=-N; rep['flipfix']=rep.get('flipfix',0)+1   # v7: a morph never turns a plane >90 deg; the matched face had flipped (root 0x1030 drew the nose first from ahead)
        # keep the node's own point: project old P0 offset along the plane -> use morph of P0 but on the new face plane
        A=F3(P0); pt=A-(N@(A-gc))*N; rep['face']=rep.get('face',0)+1
    else:
        t1=np.cross(nu,[0,0,1] if abs(nu[2])<0.9 else [1,0,0]); t1/=np.linalg.norm(t1); t2=np.cross(nu,t1)
        A=F3(P0); B=F3(P0+6*t1); C=F3(P0+6*t2)
        N=np.cross(B-A,C-A); N/=np.linalg.norm(N)
        if N@nu<0: N=-N
        pt=A; rep['frame']=rep.get('frame',0)+1
    Nf=[N[0],N[2],N[1]]; pf=[pt[0],pt[2],pt[1]]   # (x,up,fwd)
    if o=='06':
        for i in range(3): w16(p+2+4*i,Nf[i]*32767); w16(p+4+4*i,-pf[i])
    else:
        ax={'0C':(1,2),'0E':(0,2),'10':(0,1)}[o]; v=[Nf[ax[0]],Nf[ax[1]]]; L=math.hypot(*v) or 1
        w16(p+2,v[0]/L*32767); w16(p+4,-pf[ax[0]]); w16(p+6,v[1]/L*32767); w16(p+8,-pf[ax[1]])
d[ro:ro+vs]=c; open(dst,'wb').write(d); print(rep)
