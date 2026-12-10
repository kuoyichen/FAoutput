# ChatGPT-painted cockpit -> FA large HUD art (step 1 of the GPT route, see skill/FA_HUD_photo.MD sec 6).
# usage (in a work dir with out/):  python hud_gpt.py cfg.json
# cfg: {"img": "gpt.png",            magenta (255,0,255) background, grey-blue mirror glass
#       "posts": [x_in_left, x_in_right],   inner edges of the HUD posts in the image
#       "hud_y": 280,                 image y of the HUD centre (midway glass top / glareshield)
#       "glass": [x0,x1,y0,y1],       box between the posts: drop glass tint + symbology
#       "ay": 350, "ch": 963,         canvas anchor y and height (raise both if the arch top is cut)
#       "inner_ring": true,           GPT drew a wrong second canopy ring: remove it
#       "ring_c": [975,760],
#       "name": "F15C"}               preview name
#  no HUD (F-35): give "K" (scale) and "hud_x" (image x of HUD centre) instead of "posts", and no "glass"          rough arch centre in the image (for the ring fit)
# writes idx.npy op.npy pal6.npy mirmasks.npy out/F15CS_preview.png  -> then hud_photo_pic.py etc.
import os,sys,json,struct,cv2,numpy as np
from scipy import ndimage
D=os.path.dirname(os.path.abspath(__file__));R=os.path.abspath(os.path.join(D,"..",".."))
cfg=json.load(open(sys.argv[1]))
a=cv2.imread(cfg["img"])[...,::-1].astype(np.int32);r,g,b=a[...,0],a[...,1],a[...,2];H,W=r.shape
trans=(np.minimum(r,b)-g)>30
# Small enclosed purple/magenta blobs are painted details (F35A: a purple icon above the left MFD showed the
# world through it in game, Kuoyi 2026-12-10), not windows: keep only border-connected or big (> min_hole px) holes.
_l,_n=ndimage.label(trans);_s=ndimage.sum(trans,_l,range(1,_n+1));_b=set(np.unique(np.r_[_l[0],_l[-1],_l[:,0],_l[:,-1]]))-{0}
_small=[i+1 for i,s_ in enumerate(_s) if i+1 not in _b and s_<=cfg.get("min_hole",2000)]
if _small: print("opaque small holes:",len(_small),"px",int(sum(_s[i-1] for i in _small)));trans&=~np.isin(_l,_small)
def em(e,grow):
  m=np.zeros((H,W),np.uint8);cv2.ellipse(m,((e[0],e[1]),(e[2]+2*grow,e[3]+2*grow),e[4]),255,-1);return m>0
if cfg.get("inner_ring"):
  C=cfg.get("ring_c",[W/2,H-50])
  lab,n=ndimage.label(trans);sz=ndimage.sum(trans,lab,range(1,n+1))
  border=set(np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]))-{0}
  comps=sorted([(s,i+1) for i,s in enumerate(sz) if i+1 not in border and s>2000],reverse=True)
  win=comps[0][1];slots=[i for s,i in comps[1:4]]
  def fit(ids,outer,skip=None):
    pts=[]
    for i in ids:
      ys,xs=np.nonzero(lab==i);ang=np.round(np.degrees(np.arctan2(ys-C[1],xs-C[0])));rad=np.hypot(xs-C[0],ys-C[1])
      for t in np.unique(ang):
        m=ang==t;k=np.argmax(rad[m]);x,y=xs[m][k],ys[m][k]
        if skip and skip(x,y): continue
        pts.append((x,y))
    (cx,cy),(A,B),an=cv2.fitEllipse(np.array(pts,np.float32));return (cx,cy,A,B,an)
  E1=fit(slots,True)                                   # outer ring inner edge (slot outer sides)
  gx0,gx1,gy0,gy1=cfg["glass"]
  E2=fit([win],True,lambda x,y:(gx0-50<x<gx1+50) or y>H*0.7)   # inner ring inner edge (window top)
  rm=em(E1,8)&~em(E2,-25)
  hud=np.zeros((H,W),bool);hud[gy0:,gx0-25:gx1+27]=True
  trans|=rm&~hud
  op_=~trans&em(E1,-4);l2,_=ndimage.label(op_);c=l2[int(H*0.75),int(sum(cfg["posts"])/2)]
  trans|=op_&(l2!=c)
# HUD glass + symbology: keep only neutral grey frame parts, drop small leftovers
if "glass" in cfg:      # no glass (F-35: no HUD, symbology floats) -> leave out "glass"
  x0g,x1g,y0g,y1g=cfg["glass"]
  sat=a.max(2)-a.min(2);rect=np.zeros_like(trans);rect[y0g:y1g,x0g:x1g+1]=True
  trans|=rect&((sat>35)|(b-np.maximum(r,g)>22))   # saturated symbology + bluish/lavender glass tint
  keep=rect&~trans;kl,kn=ndimage.label(keep);ks=ndimage.sum(keep,kl,range(1,kn+1))
  trans|=np.isin(kl,[i+1 for i,v in enumerate(ks) if v<400])
# "clear": image boxes [x0,x1,y0,y1] made transparent (ZERO21: the reflector gunsight glass + crosshair, so FA's
# own symbology floats on the sight like the F-35 no-HUD mode)
for x0c,x1c,y0c,y1c in cfg.get("clear",[]): trans[y0c:y1c,x0c:x1c]=True
# mirrors: light grey-blue glass, 3 biggest blobs, ordered L C R
if cfg.get("mirror_grey"):   # ZERO21 GPT image: neutral lavender-grey glass (about 170,170,192), not grey-blue
  mir=(b>178)&(b-r>=12)&(b-r<40)&(b-g>=12)&(b-g<40)&(r>145)
else:
  mir=(b>165)&(b-r>25)&(b-r<70)&(b-g>15)&(b-g<50)&(r>110)
lab,n=ndimage.label(mir);sz=ndimage.sum(mir,lab,range(1,n+1))
mirs=[ndimage.binary_fill_holes(lab==i+1) for i in np.argsort(sz)[::-1][:3]]
mirs.sort(key=lambda m:np.nonzero(m)[1].mean())
_,ind=ndimage.distance_transform_edt(trans,return_indices=True);fill=a[ind[0],ind[1]].astype(np.uint8)
# scale: post inner gap -> 261 px (F15C v10, Kuoyi-approved), HUD centre -> (1100, ay)
if "posts" in cfg: p0,p1=cfg["posts"];K=261.0/(p1-p0);HCX=(p0+p1)/2
else: K=cfg["K"];HCX=cfg["hud_x"]          # no HUD posts: explicit scale + HUD centre x
HCY=cfg["hud_y"];AX,AY=1100,cfg["ay"];CW,CH=2201,cfg["ch"]
KX=cfg.get("Kx",K)   # optional x scale (ZERO21 v3: Kuoyi's GPT image was ~11 % too wide, round gauges came out oval)
M=np.float32([[KX,0,AX-HCX*KX],[0,K,AY-HCY*K]])
can=cv2.warpAffine(fill,M,(CW,CH),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
op=cv2.warpAffine((~trans).astype(np.float32),M,(CW,CH),flags=cv2.INTER_LINEAR,borderValue=0)>0.5
mm=[cv2.warpAffine(m.astype(np.float32),M,(CW,CH),flags=cv2.INTER_LINEAR,borderValue=0)>0.5 for m in mirs]
for m in mm: op|=m
mirall=np.any(mm,0);np.save('mirmasks.npy',np.array(mm))
# palette: 0-38 kmeans (0 black, 15/16/23/24 white fixed), 39 mirror glass, 40-63 reserved (factory ~F14S)
FILL=np.array([118,160,206],np.float32)
Z=can[op&~mirall].reshape(-1,3).astype(np.float32)
sel=Z[np.random.default_rng(1).choice(len(Z),min(250000,len(Z)),replace=False)]
# Fixed slots (2026-12-09): idx 15 white is what the target-cam bar uses (.HUD bytes 0x4A8-0x4AA = 15,15,15,
# set by hud_photo_hud.cjs); 0/16/23/24 kept fixed too (harmless). kmeans fills the other 34 slots of 0-38
FIXED={0:(0,0,0),15:(255,255,255),16:(255,255,255),23:(255,255,255),24:(255,255,255)}
FREE=[i for i in range(39) if i not in FIXED]
_,_,c34=cv2.kmeans(np.round(sel/255*63),len(FREE),None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,40,0.3),4,cv2.KMEANS_PP_CENTERS)
cent=np.zeros((39,3),np.float32);cent[FREE]=c34*255/63
for i,c in FIXED.items(): cent[i]=c
d=open(os.path.join(R,'HUD','~F14S.PIC'),'rb').read();q=struct.unpack_from('<I',d,0x12)[0]
FIX=np.frombuffer(d,np.uint8,192,q).reshape(64,3)[40:].astype(np.float32)*255/63
pal6=np.clip(np.round(np.vstack([cent,FILL[None],FIX])/255*63),0,63).astype(np.uint8);pal8=np.round(pal6.astype(np.float32)*255/63)
flat=can.reshape(-1,3).astype(np.float32);idx=np.zeros(len(flat),np.uint8)
for i in range(0,len(flat),200000):
  idx[i:i+200000]=((flat[i:i+200000,None,:]-pal8[None,:39,:])**2).sum(2).argmin(1)
idx=idx.reshape(CH,CW);idx[mirall]=39
np.save('idx.npy',idx);np.save('op.npy',op);np.save('pal6.npy',pal6)
rgb=pal8.astype(np.uint8)[idx];rgb[~op]=(255,0,255);cv2.imwrite('out/'+cfg.get('name','F15C')+'S_preview.png',rgb[...,::-1])
print('K',K,'mirrors',len(mm))
