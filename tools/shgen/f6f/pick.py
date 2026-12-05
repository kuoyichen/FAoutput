import sys; sys.path.insert(0,'/tmp/f6f/v4'); sys.path.insert(0,'/tmp/f6f')
import emu, view, json, os, numpy as np
def inside(poly,pt):
    x,y=pt;c=False;n=len(poly)
    for i in range(n):
        x1,y1=poly[i];x2,y2=poly[(i+1)%n]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
f,az,el=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); pts=json.loads(sys.argv[4])
sh=emu.SH(f); st=json.loads(os.environ.get("ST","{\"alt\":512000,\"speed\":300,\"thrust\":80}")); st["stations"]={int(k):v for k,v in st.get("stations",{}).items()}; P=sh.run(view.eye_of(az,el),st,runs=int(os.environ.get("RUNS","2")))
d,r,u=view.cam(az,el); S,W,H=7,900,600
for px,py in pts:
    print('pixel',px,py)
    for i,p in enumerate(P):
        q=np.array(p['P']); X=q@r*S+W/2; Y=-(q@u)*S+H/2
        if inside(list(zip(X,Y)),(px,py)):
            print('  #%d off %x col %d fl %x z %.1f cen %s'%(i,p['o'],p['col'],p['fl'],(q@d).mean(),q.mean(0).round(1)))
