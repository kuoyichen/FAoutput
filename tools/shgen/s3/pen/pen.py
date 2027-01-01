import sys,json,math,subprocess,numpy as np
sys.path.insert(0,'/home/user/FAoutput/tools/fa_render'); sys.path.insert(0,'/home/user/FAoutput/tools/fa_render/zcheck')
import fa_render as fr
from zb import basis
W,H=480,360; F_=(W/2)/(11952/32768)
def raster(P3,cam,r,u,d):
    P=P3-cam; X=P@r;Y=P@u;D=P@d
    if (D<1).any(): return None
    return W/2+F_*X/D, H/2-F_*Y/D, D
def run(SH,views,dist,tgt,vars_,margin=1.5):
    cams=[fr.orbit(az,el,dist,tgt) for az,el in views]
    FF=json.loads(subprocess.check_output(['node',__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'ff.cjs'),SH,json.dumps([[round(c) for c in cam] for cam in cams]),json.dumps(vars_)],maxBuffer=1<<30) if False else subprocess.run(['node',__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'ff.cjs'),SH,json.dumps([[round(c) for c in cam] for cam in cams]),json.dumps(vars_)],capture_output=True,check=True).stdout)
    res=[]
    for (az,el),cam,faces in zip(views,cams,FF):
        ang=fr.look_at(cam,tgt); r,u,d=basis(ang); cam=np.array(cam,float)
        Z=np.full((H,W),np.inf); ZI=np.full((H,W),-1); PI=np.full((H,W),-1); PZ=np.full((H,W),np.inf)
        for k,fc in enumerate(faces):
            P=np.array([[q[0],q[2],q[1]] for q in fc['p'] if q],float)
            if len(P)<3: continue
            n=np.zeros(3)
            for i in range(len(P)): n+=np.cross(P[i],P[(i+1)%len(P)])
            if fc['fl']&0x60 and fc.get('n'):
                N=np.array(fc['n'],float)
                if HDR and N@(cam-P.mean(0))<=0: continue          # FA culls by the header normal
                if not HDR and np.linalg.norm(n)>1e-6 and SIGN*(n@(cam-P.mean(0)))<=0: continue
            R=raster(P,cam,r,u,d)
            if R is None: continue
            sx,sy,ds=R
            for t in range(1,len(P)-1):
                tri=[0,t,t+1];xs=sx[tri];ys=sy[tri];dd=ds[tri]
                x0,x1=max(int(xs.min()),0),min(int(xs.max())+1,W-1);y0,y1=max(int(ys.min()),0),min(int(ys.max())+1,H-1)
                if x0>x1 or y0>y1: continue
                gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
                (ax,bx,cx),(ay,by,cy)=xs,ys; den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
                if abs(den)<1e-9: continue
                l1=((by-cy)*(gx-cx)+(cx-bx)*(gy-cy))/den;l2=((cy-ay)*(gx-cx)+(ax-cx)*(gy-cy))/den;l3=1-l1-l2
                m=(l1>=0)&(l2>=0)&(l3>=0)
                if not m.any(): continue
                dep=1/np.where(m,l1/dd[0]+l2/dd[1]+l3/dd[2],1e-9)
                zs=Z[y0:y1+1,x0:x1+1]; zi=ZI[y0:y1+1,x0:x1+1]; nm=m&(dep<zs); zs[nm]=dep[nm]; zi[nm]=k
                ps=PI[y0:y1+1,x0:x1+1]; pz=PZ[y0:y1+1,x0:x1+1]; ps[m]=k; pz[m]=dep[m]
        bad=(PI>=0)&(ZI>=0)&(PI!=ZI)&(PZ>Z+margin)
        pairs={}
        for a,b in zip(PI[bad],ZI[bad]): pairs[(a,b)]=pairs.get((a,b),0)+1
        res.append(dict(az=az,el=el,bad=int(bad.sum()),faces=faces,pairs=pairs,PI=PI,ZI=ZI,BAD=bad))
    return res
SIGN=1
HDR=1
