import sys,numpy as np
sys.path.insert(0,'/home/user/FAoutput/tools/fa_render/zcheck'); from zb import fr
from PIL import Image
import os; GD=int(os.environ.get('GD','0'))
import json; VV=json.loads(os.environ.get('VV','{}'))
A,B=sys.argv[1],sys.argv[2]; W,H=640,480; D=150; TGT=(0,0,0)
R=fr.FARender(width=W,height=H); R.set_weather('DAY1.LAY')
res=[]
for el in (-45,-20,-8,-3,3,8,20,45):
    for az in range(0,360,15):
        cam=fr.orbit(az,el,D,TGT); ang=fr.look_at(cam,TGT); o=[]
        for S in (A,B):
            cv=R.load_sh(S,vars=VV); R.clear(0); R.draw([dict(code=cv)],cam_pos=cam,cam_ang=ang); o.append((R.frame().copy(),R.rgb().copy()))
        m=o[0][0]!=o[1][0]; res.append((int(m.sum()),az,el,o))
res.sort(key=lambda r:-r[0])
print([(r[0],r[1],r[2]) for r in res[:12]])
rows=[]
for n,az,el,o in res[:int(sys.argv[4]) if len(sys.argv)>4 else 6]:
    m=o[0][0]!=o[1][0]; d=o[1][1].copy(); d[m]=[255,0,255]
    t=[Image.fromarray(x) for x in (o[0][1],o[1][1],d)]
    r=Image.new('RGB',(W*3,H+14)); [r.paste(t[i],(W*i,14)) for i in range(3)]; fr._label(r,'az %d el %d  %s | %s | diff %d'%(az,el,A.split('/')[-1],B.split('/')[-1],n)); rows.append(r)
S=Image.new('RGB',(W*3,sum(r.height for r in rows))); y=0
for r in rows: S.paste(r,(0,y)); y+=r.height
S.save(sys.argv[3])
