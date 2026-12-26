"""painter (FA draw order from sh_flow, culled as FA does) vs z-buffer truth (all front faces). Finds see-through / wrong cover / holes."""
import sys,json,subprocess,math,collections,numpy as np
ZC='/home/user/FAoutput/tools/fa_render/zcheck'; sys.path.insert(0,ZC)
from zb import fr,basis
W,H=480,360; F_=(W/2)/(11952/32768); TGT=(0,0,0); D=float(sys.argv[3]) if len(sys.argv)>3 else 190
def faces(sh,cam):
    return json.loads(subprocess.check_output(['node',ZC+'/faces.cjs',sh,'[]',json.dumps([round(c) for c in cam])]))
def rast(F,cam,ang,depth=True):
    r,u,d=basis(ang);cam=np.array(cam,float); Z=np.full((H,W),np.inf);ID=np.full((H,W),-1)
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
            (ax,bx,cx),(ay,by,cy)=xs,ys; den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(den)<1e-9: continue
            l1=((by-cy)*(gx-cx)+(cx-bx)*(gy-cy))/den;l2=((cy-ay)*(gx-cx)+(ax-cx)*(gy-cy))/den;l3=1-l1-l2
            m=(l1>=0)&(l2>=0)&(l3>=0); dep=1/np.where(m,l1/ds[0]+l2/ds[1]+l3/ds[2],1e-9)
            sub=Z[y0:y1+1,x0:x1+1];sid=ID[y0:y1+1,x0:x1+1]
            w=m&(dep<sub) if depth else m; sub[w]=dep[w];sid[w]=k
    return ID,Z
def er(m,n=1):
    for _ in range(n):
        b=m.copy()
        for dy in(-1,0,1):
            for dx in(-1,0,1): b&=np.roll(np.roll(m,dy,0),dx,1)
        m=b
    return m
def newell(P):
    n=np.zeros(3)
    for i in range(len(P)): n+=np.cross(P[i],P[(i+1)%len(P)])
    return n
VIEWS=[(az,el) for el in (-60,-30,-10,10,30,60) for az in range(0,360,30)]+[(0,89),(0,-89)]
def run(sh):
    allf={}; per={}
    for az,el in VIEWS:
        cam=fr.orbit(az,el,D,TGT); F=faces(sh,cam); per[(az,el)]=(cam,F)
        for f in F: allf.setdefault((f['o'],f['k']),f)
    res=collections.Counter(); ex={}
    for (az,el),(cam,F) in per.items():
        ang=fr.look_at(cam,TGT)
        keys=[(f['o'],f['k']) for f in F]
        idp,zp=rast(F,cam,ang,False)
        # truth: every face seen anywhere, front-facing from this eye (FA-coord points: x,up,fwd -> eye same space)
        T=[];tk=[]
        for kk,f in allf.items():
            P=np.array([q for q in f['p'] if q],float)
            if len(P)<3: continue
            n=newell(P); c=P.mean(0); e=np.array(cam,float)
            T.append(f); tk.append(kk)   # two-sided truth: nearest surface wins (back faces hidden behind front ones anyway)
        idt,zt=rast(T,cam,ang,True)
        kp=np.array(keys+[None],dtype=object)[idp]; kt=np.array(tk+[None],dtype=object)[idt]
        bad=np.zeros((H,W),bool)
        for y,x in zip(*np.nonzero(idt>=0)):
            pass
        same=np.vectorize(lambda a,b: a==b,otypes=[bool])(kp,kt)
        m=er((idt>=0)&((idp<0)|((~same)&(zp-zt>1.5))))
        for y,x in zip(*np.nonzero(m)):
            pair=(kp[y,x],kt[y,x]); res[pair]+=1; ex.setdefault(pair,[]).append((az,el))
    return res,ex
if __name__=='__main__':
    A,_=run(sys.argv[1]); B,exB=run(sys.argv[2])
    print('wrong pixels total: stock-like %d  new %d'%(sum(A.values()),sum(B.values())))
    rows=[]
    for pair,n in B.items():
        a=A.get(pair,0)
        if n>a+40: rows.append((n-a,pair,sorted(set(exB[pair]))[:4]))
    rows.sort(key=lambda r:-r[0])
    for d,(p,t),v in rows[:40]:
        print('+%5d px  drawn %s over/instead of %s  views %s'%(d, hex(p[0]) if p else 'NOTHING(hole)', hex(t[0]) if t else '-', v))
