import sys; sys.path[:0]=['/home/user/FAoutput/tools/shgen/a6m']
import emu, view, numpy as np
sh=emu.SH(sys.argv[1]); seen={}
for st in (dict(vars={'_PLgearDown':0,'_PLgearPos':0,'_PLleftFlap':0,'_PLrightFlap':0},speed=300,thrust=80,player=1),
           dict(vars={'_PLgearDown':1,'_PLgearPos':0,'_PLleftFlap':-1,'_PLrightFlap':-1},speed=0,thrust=0)):
  for az in range(0,360,45):
    for el in (-60,-20,20,60):
      for p in sh.run(view.eye_of(az,el),dict(st),runs=30): seen[(p['o'],tuple(np.round(np.array(p['P']).ravel(),1)))]=p
bad=[]
for k,p in seen.items():
    P=np.array(p['P'],float)
    if len(P)<4: continue
    n=np.zeros(3)
    for i in range(len(P)): n+=np.cross(P[i],P[(i+1)%len(P)])
    if np.linalg.norm(n)<1e-6: bad.append((p['o'],'degen',p['fl'])); continue
    n/=np.linalg.norm(n)
    s=[np.dot(np.cross(P[i]-P[i-1],P[(i+1)%len(P)]-P[i]),n) for i in range(len(P))]
    if min(s) < -0.05: bad.append((hex(p['o']),'concave',hex(p['fl']),len(P)))
print(sys.argv[1],len(seen),'bad',len(bad)); print(bad[:30])
