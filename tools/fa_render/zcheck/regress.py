import sys,numpy as np
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from chk import *
A,B=sys.argv[1],sys.argv[2]
views=[(a,e) for e in (-70,-55,-40,-25,-10,10,25,40,55,70) for a in range(0,360,30)]
RA=fr.FARender(width=W,height=H);RA.set_weather('DAY1.LAY');RB=fr.FARender(width=W,height=H);RB.set_weather('DAY1.LAY')
D_=lambda d:int(round(d*65536/360))&0xFFFF
cams=[(fr.orbit(a,e,D,tgt),None) for a,e in views]+[((0,20,60),(D_(h),D_(p),0)) for h,p in ((180,-15),(180,-25),(150,-20),(210,-20),(0,-10),(90,-30),(270,-30))]
diffs=[]
for k,(cam,ang) in enumerate(cams):
    ang=ang or fr.look_at(cam,tgt)
    for st in (ST,{}):
        o=[]
        for R,S in ((RA,A),(RB,B)):
            cv=R.load_sh(S,vars={'_PLgearDown':0});R.set_object(stations=st);R.clear(0)
            try: R.draw([dict(code=cv)],cam_pos=cam,cam_ang=ang);o.append(R.frame().copy())
            except Exception as e: print('CRASH',S,k,cam,ang,'stores' if st else 'clean',str(e)[:90],flush=True);o.append(None)
        if o[0] is None or o[1] is None: continue
        n=int((o[0]!=o[1]).sum())
        if n: diffs.append((views[k] if k<len(views) else ('cockpit',k-len(views)),'stores' if st else 'clean',n))
for d in diffs: print(*d)
print('views with differences',len(diffs),'of',2*len(cams))
