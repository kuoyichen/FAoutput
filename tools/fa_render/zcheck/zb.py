import sys,json,math,numpy as np
import os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));import fa_render as fr
def basis(ang):
    h,p=[a*2*math.pi/65536 for a in ang[:2]]
    p = p if p<math.pi else p-2*math.pi
    d=np.array([math.sin(h)*math.cos(p),math.sin(p),math.cos(h)*math.cos(p)])
    r=np.array([math.cos(h),0,-math.sin(h)])
    u=np.cross(d,r)*-1  # up
    u=np.cross(d,r)
    return r,u,d
def zbuf(F,cam,ang,W,H,f):
    r,u,d=basis(ang);cam=np.array(cam,float)
    Z=np.full((H,W),np.inf);ID=np.full((H,W),-1)
    for k,fc in enumerate(F):
        P=np.array([[q[0],q[2],q[1]] for q in fc['p'] if q],float)-cam
        if len(P)<3: continue
        X=P@r;Y=P@u;D=P@d
        if (D<1).any(): continue
        sx=W/2+f*X/D; sy=H/2-f*Y/D
        for t in range(1,len(P)-1):
            tri=[0,t,t+1];xs=sx[tri];ys=sy[tri];ds=D[tri]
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
            w=m&(dep<sub);sub[w]=dep[w];sid[w]=k
    return Z,ID
