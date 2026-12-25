"""zview.py SH out.png az:el,... [target x,y,z] [dist]: z-buffer shaded render (true occlusion) with face offsets labelled"""
import os
import sys,json,subprocess,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import zo
from zo import fr,basis
from PIL import Image,ImageDraw
SH,out=sys.argv[1],sys.argv[2];views=[tuple(map(float,v.split(':'))) for v in sys.argv[3].split(',')]
tgt=tuple(map(float,sys.argv[4].split(','))) if len(sys.argv)>4 else (0,0,0); D=float(sys.argv[5]) if len(sys.argv)>5 else 60
zo.W,zo.H=800,600;zo.F_=(zo.W/2)/(11952/32768)
cams=[fr.orbit(a,e,D,tgt) for a,e in views]
FF=json.loads(subprocess.check_output(['node',os.path.join(os.path.dirname(os.path.abspath(__file__)),'faces2.cjs'),SH,json.dumps([[round(c) for c in cam] for cam in cams])]))
tiles=[]
for (a,e),cam,F in zip(views,cams,FF):
    ang=fr.look_at(cam,tgt);F=[f for f in F if any(f['p'])]
    ID,Z=zo.raster(F,cam,ang,False)
    r,u,d=basis(ang)
    sh=np.zeros(len(F)+1)
    for k,f in enumerate(F):
        P=np.array([[q[0],q[2],q[1]] for q in f['p'] if q],float)
        n=np.zeros(3)
        for i in range(len(P)): n+=np.cross(P[i],P[(i+1)%len(P)])
        L=np.linalg.norm(n); n=n/L if L else n
        sh[k]=0.35+0.65*abs(n@np.array([0.4,0.8,0.3]))
    img=(np.where(ID>=0,sh[ID],0.1)*200).astype(np.uint8)
    # edges
    edge=(ID!=np.roll(ID,1,0))|(ID!=np.roll(ID,1,1)); img[edge]=30
    im=Image.fromarray(img).convert('RGB');dr=ImageDraw.Draw(im)
    for k in set(ID.flatten())-{-1}:
        ys,xs=np.nonzero(ID==k)
        if len(xs)>150: dr.text((xs.mean()-14,ys.mean()-5),'%x'%F[k]['o'],fill=(255,0,0))
    dr.text((5,5),'az %g el %g'%(a,e),fill=(0,0,255));tiles.append(im)
c=min(2,len(tiles));S=Image.new('RGB',(800*c,600*((len(tiles)+c-1)//c)))
for i,t in enumerate(tiles):S.paste(t,((i%c)*800,(i//c)*600))
S.save(out)
