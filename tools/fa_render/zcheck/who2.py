import sys,json,subprocess,numpy as np,collections
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import chk;from chk import *
SLOT={'7970':'BRL','7a32':'BRR','7af4':'BFL','7bb6':'BFR','7c78':'TL','7d3a':'TR','7dfc':'GL','7ebe':'GR','7f80':'SL','8042':'SR','8126':'pyGL','8104':'pyGR'}
def slot(cs):
    for c in reversed(cs):
        if c[0]=='F' and c[1:].split('>')[0] in SLOT: return SLOT[c[1:].split('>')[0]]
    return '?'
SH=sys.argv[1];views=[tuple(map(float,v.split(':'))) for v in sys.argv[2].split(',')]
R=fr.FARender(width=W,height=H);R.set_weather('DAY1.LAY')
tot=collections.Counter();per={}
for az,el in views:
    cam=fr.orbit(az,el,D,tgt);ang=fr.look_at(cam,tgt);fr_=[]
    for st in (ST,{}):
        cv=R.load_sh(SH,vars={'_PLgearDown':0});R.set_object(stations=st);R.clear(0);R.draw([dict(code=cv)],cam_pos=cam,cam_ang=ang);fr_.append(R.frame().copy())
    SA=fr_[0]!=fr_[1]
    F=json.loads(subprocess.check_output(['node',os.path.join(os.path.dirname(os.path.abspath(__file__)),'faces_tr.cjs'),SH,STJ,json.dumps([round(c) for c in cam])]))
    Z,ID=zbuf(F,cam,ang,W,H,F_);isS=np.array([fc['s'] for fc in F]+[0])[ID]
    body=er((ID>=0)&(isS==0))
    S=[fc for fc in F if fc['s']];Zs,IDs=zbuf(S,cam,ang,W,H,F_)
    bad=SA&body&(IDs>=0)
    c=collections.Counter(slot(S[IDs[y,x]]['cs']) for y,x in zip(*np.nonzero(bad)))
    if len(sys.argv)>3:
        cb=collections.Counter(hex(F[ID[y,x]]['o']) for y,x in zip(*np.nonzero(bad)) if slot(S[IDs[y,x]]['cs']).startswith('py'))
        print('   py under',cb.most_common(8))
    per[(az,el)]=c;tot+=c
    print(az,el,dict(c.most_common(5)),flush=True)
print('TOTAL',dict(tot.most_common()))
