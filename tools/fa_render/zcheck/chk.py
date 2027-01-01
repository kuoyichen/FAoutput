import sys,json,subprocess,numpy as np
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from zb import *
from PIL import Image
W,H=640,480;D=float(os.environ.get('DIST',170));tgt=(0,-5,15)
VARS={'_PLgearDown':0};SWING=os.environ.get('SW')
if SWING: VARS['_PLswingWing']=int(SWING)
ST={4:('AIM7.JT',4),5:('F250.GAS',2),6:('AIM54C.JT',2),7:('AIM9M.JT',2)}
STJ=json.dumps([None]*4+[[fr._short_name(ST[i][0]),ST[i][1]] for i in range(4,8)])
F_=(W/2)/(11952/32768)
def er(m,n=2):
  for _ in range(n):
    b=m.copy()
    for dy in(-1,0,1):
        for dx in(-1,0,1): b&=np.roll(np.roll(m,dy,0),dx,1)
    m=b
  return m
_cache={}
def truth(SH,cam,ang,ref):
    key=(ref,tuple(round(c,2) for c in cam))
    if key in _cache: return _cache[key]
    F=json.loads(subprocess.check_output(['node',os.path.join(os.path.dirname(os.path.abspath(__file__)),'faces.cjs'),SH,STJ,json.dumps([round(c) for c in cam])]+([SWING] if SWING else [])))
    Z,ID=zbuf(F,cam,ang,W,H,F_)
    isS=np.array([fc['s'] for fc in F]+[0])[ID]
    r=(er((ID>=0)&(isS==0)),er((ID>=0)&(isS==1)));_cache[key]=r;return r
def check(SH,views,ref=None,img=None):
    """ref: SH used for the z-buffer truth (geometry), default SH"""
    ref=ref or SH
    R=fr.FARender(width=W,height=H);R.set_weather('DAY1.LAY');cv=R.load_sh(SH,vars=VARS)
    out=[];tiles=[]
    for az,el in views:
        cam=fr.orbit(az,el,D,tgt);ang=fr.look_at(cam,tgt);fr_=[]
        for st in (ST,{}):
            cv=R.load_sh(SH,vars=VARS);R.set_object(stations=st);R.clear(0);R.draw([dict(code=cv)],cam_pos=cam,cam_ang=ang);fr_.append((R.frame().copy(),R.rgb().copy()))
        SA=fr_[0][0]!=fr_[1][0]
        body,stor=truth(ref,cam,ang,ref)
        thr=SA&body; mis=(~SA)&stor&(fr_[0][0]!=0)
        out.append((az,el,int(thr.sum()),int(mis.sum())))
        if img:
            im=fr_[0][1].copy();im[thr]=[255,0,255];im[mis]=[0,255,255];t=Image.fromarray(im);fr._label(t,'az %g el %g through %d missing %d'%(az,el,thr.sum(),mis.sum()));tiles.append(t)
    if img:
        c=min(len(tiles),4);S=Image.new('RGB',(W*c,H*((len(tiles)+c-1)//c)))
        for i,t in enumerate(tiles):S.paste(t,((i%c)*W,(i//c)*H))
        S.save(img)
    return out
if __name__=='__main__':
    views=[tuple(map(float,v.split(':'))) for v in sys.argv[2].split(',')]
    o=check(sys.argv[1],views,img=sys.argv[3] if len(sys.argv)>3 else None)
    for r in o: print(*r)
    print('TOTAL through',sum(r[2] for r in o),'missing',sum(r[3] for r in o))
