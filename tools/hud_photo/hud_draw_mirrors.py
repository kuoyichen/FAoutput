# GPT cockpit image without mirrors -> draw 3 rear-view mirrors on the canopy ring (F35A). usage: python hud_draw_mirrors.py in.png out.png
# fits ellipses to the ring inner edge (window) and outer edge (background), mirrors on the mid line at 0 / +-52 deg
import cv2,numpy as np,sys
from scipy import ndimage
a=cv2.imread(sys.argv[1]);rgb=a[...,::-1].astype(int);r,g,b=rgb[...,0],rgb[...,1],rgb[...,2]
t=(np.minimum(r,b)-g)>30;H,W=t.shape
lab,n=ndimage.label(t);border=set(np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]))-{0}
sz=ndimage.sum(t,lab,range(1,n+1));win=max([i+1 for i in range(n) if i+1 not in border],key=lambda i:sz[i-1])
C=(973,560)   # rough ring centre in the image (F35A); change for another image
def edge(mask,inner):
  pts=[]
  for ang in np.arange(-80,81,2):
    th=np.radians(ang);dx,dy=np.sin(th),-np.cos(th)
    rs=np.arange(0,900);xs=(C[0]+dx*rs).astype(int);ys=(C[1]+dy*rs).astype(int)
    ok=(xs>=0)&(xs<W)&(ys>=0)&(ys<H);xs,ys,rs=xs[ok],ys[ok],rs[ok];m=mask[ys,xs]
    if inner: k=np.argmax(~m[np.argmax(m):])+np.argmax(m) if m.any() else None   # first exit of window
    else: k=np.argmax(m) if m.any() else None # first border-transparent
    if k: pts.append((xs[k],ys[k]))
  return np.array(pts,np.float32)
Ein=cv2.fitEllipse(edge(lab==win,True));Eout=cv2.fitEllipse(edge(np.isin(lab,list(border)),False))
E=np.array([[*Ein[0],*Ein[1],Ein[2]],[*Eout[0],*Eout[1],Eout[2]]]);cx=(E[0,0]+E[1,0])/2;cy=(E[0,1]+E[1,1])/2;A=(E[0,2]+E[1,2])/4;B=(E[0,3]+E[1,3])/4
im=a
for d in (-52,0,52):
  th=np.radians(d);x=cx+A*np.sin(th);y=cy-B*np.cos(th);ang=np.degrees(np.arctan2(B*np.sin(th),A*np.cos(th)))
  L,Wd=(150,40) if d==0 else (120,38)
  for (l,w,col) in ((L+10,Wd+10,(38,42,46)),(L,Wd,(205,175,140))):   # BGR: dark frame, grey-blue glass
    box=cv2.boxPoints(((x,y),(l,w),ang)).astype(np.int32);cv2.fillPoly(im,[box],col,lineType=cv2.LINE_AA)
cv2.imwrite(sys.argv[2],im)
