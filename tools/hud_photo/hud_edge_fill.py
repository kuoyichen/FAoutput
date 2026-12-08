# Post step for hud_gpt.py: continue the cockpit side edge (the vanishing line) down to the canopy ring.
# Below the line: transparent gaps are filled by copying the wall along the line direction.
# Above the line: leftover spikes are cut. Canopy ring pixels (outside the inner-ring ellipse) are kept.
# usage: python hud_edge_fill.py cfg.json   (cfg: "edge_l": [[x,y],[x,y]], "edge_r": [[x,y],[x,y]]
#        two points on each clean part of the edge, canvas coords; "ring_ell": [cx,cy,A,B,ang] canvas)
import sys,json,numpy as np,cv2
cfg=json.load(open(sys.argv[1]));idx=np.load('idx.npy');op=np.load('op.npy');H,W=op.shape
e=cfg["ring_ell"];m=np.zeros((H,W),np.uint8);cv2.ellipse(m,((e[0],e[1]),(e[2],e[3]),e[4]),255,-1);inside=m>0
yy,xx=np.mgrid[0:H,0:W]
for key,side in (("edge_l",-1),("edge_r",1)):
  (x0,y0),(x1,y1)=cfg[key];k=(y1-y0)/(x1-x0)
  xo=min(x0,x1) if side<0 else max(x0,x1)          # outer end of the clean edge
  yl=y0+k*(xx-x0)                                  # edge line y at each column
  zone=inside&((xx<xo) if side<0 else (xx>xo))
  above=zone&(yy<yl-0.5);op[above]=False           # cut spikes
  need=zone&(yy>=yl-0.5)&~op                       # gaps below the line
  d=np.array([x1-x0,y1-y0],float);d/=np.hypot(*d)
  if side<0 and d[0]>0: d=-d
  if side>0 and d[0]<0: d=-d                       # d points outward
  ys,xs=np.nonzero(need)
  for y,x in zip(ys,xs):
    for t in range(1,400):
      sx=int(round(x-d[0]*t));sy=int(round(y-d[1]*t))
      if 0<=sx<W and 0<=sy<H and op[sy,sx] and inside[sy,sx] and not need[sy,sx]:
        idx[y,x]=idx[sy,sx];op[y,x]=True;break
  print(key,'cut',int(above.sum()),'filled',int(len(ys)))
np.save('idx.npy',idx);np.save('op.npy',op)
pal6=np.load('pal6.npy');rgb=(np.round(pal6.astype(float)*255/63).astype(np.uint8))[idx];rgb[~op]=(255,0,255)
cv2.imwrite('out/F15CS_preview.png',rgb[...,::-1])
