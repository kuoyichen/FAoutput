"""painter_check.py SH [az el ...]: FA draw order (flowdump, dist 3000) vs a z-buffer with the SAME a6m/view.py camera;
prints wrong pixels per view (2026-12-14, B5N/P38 canopy hidden by the wing). PIC images: painter_img.py."""
import sys,os,json,subprocess,tempfile,collections
import numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'a6m')); import view
FD=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'flowdump.cjs')
W,H=480,360
def faces(sh,state,az,el,dist=3000):
    t=tempfile.mktemp(suffix='.json'); subprocess.run(['node',FD,sh,t,state,str(az),str(el),str(dist)],check=True,capture_output=True)
    d=json.load(open(t)); os.remove(t); E=np.array(d['eye'],float); out=[]
    for f in d['faces']:
        if not(f['P'] and all(p for p in f['P'])): continue
        n=np.array(f['n'],float)[[0,2,1]]; c=np.mean(f['P'],0)
        if np.dot(n,E-c)<=0: continue
        out.append(f)
    return out
def ids(fs,az,el,S):
    d,r,u=view.cam(az,el); pid=np.full((H,W),-1); zid=np.full((H,W),-1); zb=np.full((H,W),-1e9); pz=np.full((H,W),-1e9)
    for i,p in enumerate(fs):
        q=np.array(p['P'],float); X=q@r*S+W/2; Y=-(q@u)*S+H/2; Z=q@d
        for k in range(1,len(q)-1):
            tri=[0,k,k+1]; x_,y_,z_=X[tri],Y[tri],Z[tri]
            x0=int(max(0,np.floor(x_.min()))); x1=int(min(W-1,np.ceil(x_.max()))); y0=int(max(0,np.floor(y_.min()))); y1=int(min(H-1,np.ceil(y_.max())))
            if x1<x0 or y1<y0: continue
            den=(y_[1]-y_[2])*(x_[0]-x_[2])+(x_[2]-x_[1])*(y_[0]-y_[2])
            if abs(den)<1e-9: continue
            gx,gy=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
            a=((y_[1]-y_[2])*(gx-x_[2])+(x_[2]-x_[1])*(gy-y_[2]))/den; b=((y_[2]-y_[0])*(gx-x_[2])+(x_[0]-x_[2])*(gy-y_[2]))/den; c=1-a-b
            m=(a>=0)&(b>=0)&(c>=0); z=a*z_[0]+b*z_[1]+c*z_[2]
            sp=pid[y0:y1+1,x0:x1+1]; spz=pz[y0:y1+1,x0:x1+1]; sp[m]=i; spz[m]=z[m]
            sz=zb[y0:y1+1,x0:x1+1]; si=zid[y0:y1+1,x0:x1+1]; mm=m&(z>sz); sz[mm]=z[mm]; si[mm]=i
    return pid,pz,zid,zb
def check(sh,az,el,state='parked'):
    fs=faces(sh,state,az,el); R=max(np.abs(np.array(p['P'],float)).max() for p in fs); S=170/R
    pid,pz,zid,zb=ids(fs,az,el,S); bad=(pid>=0)&(pid!=zid)&(pz<zb-1.0)
    return fs,pid,zid,bad
if __name__=='__main__':
    sh=sys.argv[1]; a=[float(x) for x in sys.argv[2:]]
    vs=list(zip(a[::2],a[1::2])) if a else [(az,el) for el in (-45,-20,10,25,45,70) for az in range(-165,180,30)]
    tot=0; rows=[]
    for az,el in vs:
        fs,pid,zid,bad=check(sh,az,el); n=int(bad.sum()); tot+=n
        c=collections.Counter(zip(pid[bad],zid[bad])); rows.append((n,az,el,[(fs[x]['P'][0],fs[y]['P'][0],k) for (x,y),k in c.most_common(2)]))
    rows.sort(key=lambda r:-r[0]); print(os.path.basename(os.path.dirname(sh)) ,os.path.basename(sh),'total',tot,'worst',[(r[0],r[1],r[2]) for r in rows[:4]])
    if os.environ.get('V'): 
        for r in rows[:3]: print(r)
