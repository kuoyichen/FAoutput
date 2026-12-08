# Step 1: photo -> stylised 2201xCH art + mirror masks + palette (run from a work dir with out/). See skill/FA_HUD_photo.MD
import os,sys;D=os.path.dirname(os.path.abspath(__file__));R=os.path.abspath(os.path.join(D,"..",".."))
import numpy as np,cv2,struct,sys
sys.path.insert(0,D);import pic
from scipy import ndimage
S=3.3;HC=(267,118);CW,CH=2201,973;AX,AY=1100,360;TOP=60;SHIFT=66
OX,OY=AX-HC[0]*S,AY-HC[1]*S-SHIFT
src=cv2.imread(sys.argv[1] if len(sys.argv)>1 else os.path.join(D,'F15C_src.png'))[...,::-1]
h0,w0=src.shape[:2]
# ---- photo mask (opaque) in photo coords
E=((269.6,322.0),(507.5,577.4),176.7)
def emask(shape,e,grow,scale=1,off=(0,0)):
  m=np.zeros(shape,np.uint8);(c,(A,B),ang)=e
  cv2.ellipse(m,((c[0]*scale+off[0],c[1]*scale+off[1]),((A+2*grow)*scale,(B+2*grow)*scale),ang),255,-1);return m>0
# ---- upscale + stylise
big=cv2.resize(src,(round(w0*S),round(h0*S)),interpolation=cv2.INTER_LANCZOS4)
lab=cv2.cvtColor(big,cv2.COLOR_RGB2LAB);cl=cv2.createCLAHE(clipLimit=2.0,tileGridSize=(8,8));lab[...,0]=cl.apply(lab[...,0]);big=cv2.cvtColor(lab,cv2.COLOR_LAB2RGB)
big=np.clip(255*((big/255.0)**0.75),0,255).astype(np.uint8)
sty=cv2.bilateralFilter(big,9,40,9)
sty=cv2.bilateralFilter(sty,9,30,7)
# unsharp to crisp panel edges
bl=cv2.GaussianBlur(sty,(0,0),2.0);sty=cv2.addWeighted(sty,1.6,bl,-0.6,0)
# dark ink on strong edges
g=cv2.cvtColor(sty,cv2.COLOR_RGB2GRAY);ed=cv2.Canny(g,60,140);ed=cv2.dilate(ed,np.ones((2,2),np.uint8))
sty=sty.astype(np.float32);sty[ed>0]*=0.55;sty=np.clip(sty,0,255).astype(np.uint8)
# ---- canvas
can=np.zeros((CH,CW,3),np.uint8);op=np.zeros((CH,CW),bool)
x0,y0=int(round(OX)),int(round(OY))
bh,bw=sty.shape[:2]
ys0,ys1=max(0,y0),min(CH,y0+bh);xs0,xs1=max(0,x0),min(CW,x0+bw)
can[ys0:ys1,xs0:xs1]=sty[ys0-y0:ys1-y0,xs0-x0:xs1-x0]
# opaque mask in canvas coords
outer=emask((CH,CW),E,1,S,(x0,y0));inner=emask((CH,CW),E,-23,S,(x0,y0))
ring=outer&~inner
P=lambda pts:np.array([(x*S+x0,y*S+y0) for x,y in pts],np.int32)
coam=[(0,600),(0,300),(80,270),(120,250),(132,225),(147,200),(185,185.5),(200,184),(212,172),(325,172),(338,180),(361,185.5),(396,200),(406,207.5),(421,225),(436,250),(476,270),(536,300),(536,600)]
bel=np.zeros((CH,CW),np.uint8);cv2.fillPoly(bel,[P(coam)],255)
hud=np.zeros((CH,CW),np.uint8)
for r in [(216,106,227,172),(306,106,318,172)]:
  cv2.rectangle(hud,tuple(P([r[:2]])[0]),tuple(P([r[2:]])[0]),255,-1)
photo=np.zeros((CH,CW),bool);photo[ys0:ys1,xs0:xs1]=True
op=(ring|(bel>0)|(hud>0))&photo
exec(open(os.path.join(D,'hud_walls.py')).read())
# junction: first row where the coaming (bel) touches the ring's inner edge, per side
belm=bel>0
def junction(side):
  for y in range(300,CH):
    r=np.nonzero(inner[y])[0]
    if len(r)==0: continue
    x=r.min()+3 if side==0 else r.max()-3
    if belm[y,x]:
      o=np.nonzero(outer[y])[0];return y,(int(o.min()) if side==0 else int(o.max()))
  return CH-1,(0 if side==0 else CW-1)
(yl,exl),(yr,exr)=junction(0),junction(1)
print('wall junctions',yl,exl,yr,exr)
op&=outer
op=side_walls(can,op,274,1938,877+18,877+18,K=0.46)
# ---- mirrors on the bow: arcs of the ring, angles measured from the top
(c,(A,B),ang)=E;cx,cy=c[0]*S+x0,c[1]*S+y0;a2,b2=A*S/2,B*S/2;th=np.deg2rad(ang-180)
def ept(t,grow):  # point on ellipse param t (0 = top), grown outward by grow px
  # parametric with rotation
  u=(a2+grow)*np.sin(t);v=-(b2+grow)*np.cos(t)
  return cx+u*np.cos(th)-v*np.sin(th), cy+u*np.sin(th)+v*np.cos(th)
from scipy.optimize import brentq
_mid=-ring_w/2 if 'ring_w' in dir() else -23*S/2
def t_at_x(x): return brentq(lambda t: ept(t,-23*S/2)[0]-x,-1.5,1.5)
tC=t_at_x(AX);xL=ept(tC-np.deg2rad(52),-23*S/2)[0];tL=tC-np.deg2rad(52);tR=t_at_x(2*AX-xL)
print('mirror t (deg)',np.rad2deg([tL,tC,tR]))
MIRR=[(tL,np.deg2rad(13)),(tC,np.deg2rad(11)),(tR,np.deg2rad(13))]
FILL=np.array([118,160,206],np.uint8);EDGE=np.array([28,30,34],np.uint8);HI=np.array([150,156,164],np.uint8)
ring_w=23*S
mir_masks=[]
for tc,half in MIRR:
  ts=np.linspace(tc-half,tc+half,120)
  outer_pts=[ept(t,4) for t in ts];inner_pts=[ept(t,-ring_w-4) for t in ts[::-1]]
  poly=np.array(outer_pts+inner_pts,np.float32)
  m=np.zeros((CH,CW),np.uint8);cv2.fillPoly(m,[poly.astype(np.int32)],255)
  # round the ends
  m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))
  body=m>0
  housing=ndimage.binary_dilation(body,iterations=6)
  glass=ndimage.binary_erosion(body,iterations=4)
  can[housing]=EDGE;can[body&~glass]=HI;can[ndimage.binary_dilation(glass,iterations=1)&~glass]=EDGE
  can[glass]=FILL;op|=housing
  mir_masks.append(glass)
np.save('mirmasks.npy',np.array(mir_masks))
# ---- quantise to 64 colours (FILL kept exact)
px=can[op&~np.any(mir_masks,0)].reshape(-1,1,3).astype(np.float32)
Z=px.reshape(-1,3)
crit=(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,0.5)
sel=Z[np.random.default_rng(1).choice(len(Z),min(200000,len(Z)),replace=False)]
_,_,cent=cv2.kmeans(np.round(sel/255*63),39,None,crit,3,cv2.KMEANS_PP_CENTERS);cent=cent*255/63
import struct as _st
_d=open(os.path.join(R,'HUD','~F14S.PIC'),'rb').read();_q=_st.unpack_from('<I',_d,0x12)[0]
FIX=np.frombuffer(_d,np.uint8,192,_q).reshape(64,3)[40:].astype(np.float32)*255/63
pal=np.vstack([cent,FILL[None].astype(np.float32),FIX])
pal6=np.clip(np.round(pal/255*63),0,63).astype(np.uint8);pal8=np.round(pal6.astype(np.float32)*255/63).astype(np.float32)
flat=can.reshape(-1,3).astype(np.float32);idx=np.zeros(len(flat),np.uint8)
for i in range(0,len(flat),200000):
  d=((flat[i:i+200000,None,:]-pal8[None,:39,:])**2).sum(2);idx[i:i+200000]=d.argmin(1)
idx=idx.reshape(CH,CW);idx[np.any(mir_masks,0)]=39
np.save('idx.npy',idx);np.save('op.npy',op);np.save('pal6.npy',pal6)
rgb=pal8.astype(np.uint8)[idx];rgb[~op]=(255,0,255)
cv2.imwrite('out/F15CS_preview.png',rgb[...,::-1])
print('offset',x0,y0,'pal',len(pal6))
