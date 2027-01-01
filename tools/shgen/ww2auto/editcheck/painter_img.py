"""painter_img.py OUT.png az el SH PIC [SH PIC ...]: one row per SH, left = FA draw order, right = z-buffer (same camera)."""
import sys;import os;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);sys.path.insert(0,os.path.join(H,'..','..','a6m'))
import painter_check as pz,view,numpy as np,os
from render import loadpic
from PIL import Image,ImageDraw
out,az,el=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); items=sys.argv[4:]
ims=[]
for k in range(0,len(items),2):
  sh,pic=items[k],items[k+1]; P=loadpic(pic)
  fs=pz.faces(sh,os.environ.get('ST','parked'),az,el,int(os.environ.get('DIST','3000'))); R=max(np.abs(np.array(p['P'],float)).max() for p in fs)
  for zb in (False,True):
    im=view.draw(fs,P,az,el,S=300/R,W=700,H=380,zbuf=zb); ImageDraw.Draw(im).text((4,4),sh+(' ZBUF' if zb else ' FA order'),fill=(0,0,0)); ims.append(im)
S=Image.new('RGB',(1400,380*(len(ims)//2)),'white');[S.paste(im,((k%2)*700,(k//2)*380)) for k,im in enumerate(ims)];S.save(out)
