#!/usr/bin/env python3
"""rest_same.py OLD.SH NEW.SH [state]   (Kuoyi 2026-12-17, F86F_9 flaps: "the wing bent and cracked")
Every new moving surface (flap, aileron ...) must leave the model at rest EXACTLY as it was before the surface was cut
out: no bent outline, no crack.  Compares the drawn surfaces (union of 10 views, flowdump) as height maps: top/bottom
over (x, fwd) and side over (fwd, up), 0.25-unit cells.  missing = covered before, not now (crack / notch); extra =
new area (bulge); diff = height change > 0.75 unit (bend).  TOTAL 0 = same (tiny BSP split-vertex dents show as a few
side cells).  make.sh runs it for FLAP specs against a WW2_NOFLAP=1 build."""
import sys, json, subprocess, numpy as np
import os
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import tempfile
TMP=tempfile.mktemp(suffix='.json')
def faces(sh, st):
    F={}
    for az,el in [(0,89),(0,-89),(90,0),(270,0),(0,0),(180,0),(45,40),(225,-40),(135,40),(315,-40)]:
        subprocess.run(['node',H+'/flowdump.cjs',sh,TMP,st,str(az),str(el),os.environ.get('RS_DIST','3000')],check=True,capture_output=True)
        for f in json.load(open(TMP))['faces']:
            P=tuple(tuple(p) for p in f['P'])
            if len(set(P))>=3: F[tuple(sorted(P))]=np.array(P,float)
    return list(F.values())
R=4  # cells per unit
LIM=80  # half-size of the grid in units; raised below for big planes (B-29, DC-3 ...)
def hmaps(Fs, ax):  # ax: (a,b,h) indices: grid over a,b, height h
    a,b,h=ax; lo=np.array([-LIM,-LIM]); N=int(2*LIM*R)
    top=np.full((N,N),-1e9); bot=np.full((N,N),1e9)
    for P in Fs:
        for i in range(1,len(P)-1):
            T=np.array([P[0],P[i],P[i+1]])
            A=T[:,[a,b]]; Z=T[:,h]
            mn=np.floor((A.min(0)-lo)*R).astype(int); mx=np.ceil((A.max(0)-lo)*R).astype(int)
            gx,gy=np.meshgrid(np.arange(mn[0],mx[0]+1),np.arange(mn[1],mx[1]+1),indexing='ij')
            px=gx/R+lo[0]; py=gy/R+lo[1]
            d=(A[1,1]-A[2,1])*(A[0,0]-A[2,0])+(A[2,0]-A[1,0])*(A[0,1]-A[2,1])
            if abs(d)<1e-9: continue
            l1=((A[1,1]-A[2,1])*(px-A[2,0])+(A[2,0]-A[1,0])*(py-A[2,1]))/d
            l2=((A[2,1]-A[0,1])*(px-A[2,0])+(A[0,0]-A[2,0])*(py-A[2,1]))/d
            l3=1-l1-l2; m=(l1>=-1e-6)&(l2>=-1e-6)&(l3>=-1e-6)
            z=l1*Z[0]+l2*Z[1]+l3*Z[2]
            gx,gy,z=gx[m],gy[m],z[m]
            np.maximum.at(top,(gx,gy),z); np.minimum.at(bot,(gx,gy),z)
    return top,bot
o,n=sys.argv[1],sys.argv[2]; st=sys.argv[3] if len(sys.argv)>3 else 'flight'
FO,FN=faces(o,st),faces(n,st)
LIM=max(80,int(np.ceil(max(np.abs(P).max() for P in FO+FN)))+2)
tot=0
for nm,ax in (('top/bottom (x,fwd)',(0,1,2)),('side (fwd,up)',(1,2,0))):
    to,bo=hmaps(FO,ax); tn,bn=hmaps(FN,ax)
    co,cn=to>-1e8,tn>-1e8
    hole=co&~cn; extra=cn&~co; both=co&cn
    dt=np.where(both,np.abs(to-tn),0); db=np.where(both,np.abs(bo-bn),0)
    bad=(dt>0.75)|(db>0.75)
    print(f'{nm}: missing {hole.sum()} cells, extra {extra.sum()}, height diff>0.75 {bad.sum()} (max {max(dt.max(),db.max()):.2f})')
    for lab,M in (('missing',hole),('extra',extra),('diff',bad)):
        if M.sum():
            idx=np.argwhere(M)/R-LIM
            print('   ',lab,'cells at a,b ~', [tuple(np.round(p,1)) for p in idx[::max(1,len(idx)//8)][:8]])
    tot+=hole.sum()+extra.sum()+bad.sum()
print('TOTAL', tot)
