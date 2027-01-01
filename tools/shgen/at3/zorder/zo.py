"""zo.py SH [views] : FA painter order (sh_flow order + stored-normal culling) vs z-buffer; prints wrong pairs"""
import os
import sys,json,math,subprocess,struct,collections,numpy as np
_T=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..');sys.path.insert(0,os.path.join(_T,'fa_render','zcheck'));sys.path.insert(0,os.path.join(_T,'fa_render'))
from zb import basis
import fa_render as fr
W,H=480,360;F_=(W/2)/(11952/32768);D=float(__import__('os').environ.get('DIST',150));tgt=(0,0,0)
def views_default(): return [(a,e) for e in (-60,-35,-15,0,15,35,60) for a in range(0,360,30)]
def raster(F,cam,ang,painter):
    r,u,d=basis(ang);cam=np.array(cam,float)
    Z=np.full((H,W),np.inf);ID=np.full((H,W),-1)
    for k,fc in enumerate(F):
        P=np.array([[q[0],q[2],q[1]] for q in fc['p'] if q],float)-cam
        if len(P)<3: continue
        X=P@r;Y=P@u;Dd=P@d
        if (Dd<1).any(): continue
        sx=W/2+F_*X/Dd; sy=H/2-F_*Y/Dd
        for t in range(1,len(P)-1):
            tri=[0,t,t+1];xs=sx[tri];ys=sy[tri];ds=Dd[tri]
            x0,x1=max(int(xs.min()),0),min(int(xs.max())+1,W-1);y0,y1=max(int(ys.min()),0),min(int(ys.max())+1,H-1)
            if x0>x1 or y0>y1: continue
            gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
            (ax,bx,cx),(ay,by,cy)=xs,ys
            den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(den)<1e-9: continue
            l1=((by-cy)*(gx-cx)+(cx-bx)*(gy-cy))/den;l2=((cy-ay)*(gx-cx)+(ax-cx)*(gy-cy))/den;l3=1-l1-l2
            m=(l1>=0)&(l2>=0)&(l3>=0)
            iz=l1/ds[0]+l2/ds[1]+l3/ds[2]; dep=1/np.where(m,iz,1e-9)
            sub=Z[y0:y1+1,x0:x1+1];sid=ID[y0:y1+1,x0:x1+1]
            w=m if painter else m&(dep<sub)
            sub[w]=dep[w];sid[w]=k
    return ID,Z
def er(m):
    b=m.copy()
    for dy in(-1,0,1):
        for dx in(-1,0,1): b&=np.roll(np.roll(m,dy,0),dx,1)
    return b
INFO={}
def run(SH,views):
    b=open(SH,'rb').read();ro=struct.unpack_from('<I',b,b.find(b'CODE')+20)[0]
    cams=[fr.orbit(v[0],v[1],v[2] if len(v)>2 else D,tgt) for v in views]
    FF=json.loads(subprocess.check_output(['node',os.path.join(os.path.dirname(os.path.abspath(__file__)),'faces2.cjs'),SH,json.dumps([[round(c) for c in cam] for cam in cams])]))
    pairs=collections.Counter();per=[]
    for v,cam,F in zip(views,cams,FF):
        a,e=v[0],v[1]
        ang=fr.look_at(cam,tgt);vis=[]
        for f in F:
            if f['n'] and any(f['p']):
                o=f['o'];fl=f['fl'];q=ro+o+11
                pp=struct.unpack_from('<3b',b,q) if fl&0x200 else struct.unpack_from('<3h',b,q)
                n=f['n']; ev=(cam[0]-pp[0])*n[0]+(cam[1]-pp[1])*n[1]+(cam[2]-pp[2])*n[2]
                if ev<=0: continue
            vis.append(f)
        P,PZ=raster(vis,cam,ang,True);Z,ZZ=raster(vis,cam,ang,False)
        bad=(P!=Z)&(P>=0)&(Z>=0)&(PZ-ZZ>0.6)
        # erode by requiring the region not be a 1px edge
        bad&=er(bad)
        per.append((a,e,int(bad.sum())))
        for pi,zi in zip(P[bad],Z[bad]):
            pairs[(vis[pi]['o'],vis[zi]['o'])]+=1; INFO[vis[pi]['o']]=vis[pi]; INFO[vis[zi]['o']]=vis[zi]
    return per,pairs
def desc(f):
    P=np.array([q for q in f['p'] if q],float);c=P.mean(0);return '[c %d,%d,%d n %s]'%(c[0],c[1],c[2],','.join('%.1f'%(x/32767) for x in f['n']) if f['n'] else '-')
if __name__=='__main__':
    SH=sys.argv[1];views=[tuple(map(float,v.split(':'))) for v in sys.argv[2].split(',')] if len(sys.argv)>2 else views_default()
    per,pairs=run(SH,views)
    print('TOTAL bad px',sum(p[2] for p in per))
    for p in sorted(per,key=lambda x:-x[2])[:12]: print('view',*p)
    for (pt,zt),n in pairs.most_common(int(__import__("os").environ.get("NP",40))): print('painted %#x %s over %#x %s : %d'%(pt,desc(INFO[pt]),zt,desc(INFO[zt]),n))
