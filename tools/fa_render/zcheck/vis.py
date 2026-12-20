import sys,numpy as np
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from chk import *
from PIL import Image
A,B,out=sys.argv[1],sys.argv[2],sys.argv[3];views=[tuple(map(float,v.split(':'))) for v in sys.argv[4].split(',')]
R=fr.FARender(width=W,height=H);R.set_weather('DAY1.LAY');rows=[]
for az,el in views:
    cam=fr.orbit(az,el,D,tgt);ang=fr.look_at(cam,tgt);o=[]
    for S in (A,B):
        cv=R.load_sh(S,vars={'_PLgearDown':0});R.set_object(stations=ST);R.clear(0);R.draw([dict(code=cv)],cam_pos=cam,cam_ang=ang);o.append((R.frame().copy(),R.rgb().copy()))
    m=o[0][0]!=o[1][0];ys,xs=np.nonzero(m)
    if len(xs)==0: continue
    x0,x1,y0,y1=max(xs.min()-60,0),min(xs.max()+60,W),max(ys.min()-60,0),min(ys.max()+60,H)
    d=o[1][1].copy();d[m]=[255,0,255]
    t=[Image.fromarray(o[0][1][y0:y1,x0:x1]),Image.fromarray(o[1][1][y0:y1,x0:x1]),Image.fromarray(d[y0:y1,x0:x1])]
    t=[i.resize((i.width*2,i.height*2),Image.NEAREST) for i in t]
    r=Image.new('RGB',(sum(i.width for i in t)+20,t[0].height+16));x=0
    for i in t: r.paste(i,(x,16));x+=i.width+10
    fr._label(r,'az %g el %g  old | new | changed px'%(az,el));rows.append(r)
S=Image.new('RGB',(max(r.width for r in rows),sum(r.height for r in rows)));y=0
for r in rows:S.paste(r,(0,y));y+=r.height
S.save(out)
