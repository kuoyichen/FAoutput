import sys;sys.path.insert(0,'/home/user/FAoutput/tools/hud_photo');from pic import load
import numpy as np,cv2
from scipy import ndimage
d=load('/home/user/FAoutput/HUD/~F6FS.PIC');p=np.array(d['pal'],np.float32);idx=d['idx'].copy();op=d['m']>0
rgb=p[idx];lum=rgb.mean(2);sat=rgb.max(2)-rgb.min(2)
cx,cy=1110,72
print('centre',rgb[cy,cx],idx[cy,cx])
g=(lum>70)&(lum<128)&(sat<20)&op
box=np.zeros_like(g);box[30:130,950:1275]=True;g&=box
lab,_=ndimage.label(g);m=lab==lab[cy,cx];m=ndimage.binary_fill_holes(m);m=ndimage.binary_opening(m,iterations=1);m=ndimage.binary_closing(m,structure=np.ones((9,9)),iterations=1)&(lum<135)&box;m=ndimage.binary_fill_holes(m)
ys,xs=np.nonzero(m);print('mask',m.sum(),xs.min(),xs.max(),ys.min(),ys.max())
np.save('mm.npy',m)
v=rgb.copy();v[~op]=(255,0,255);v[m]=(118,160,206);cv2.imwrite('chk.png',cv2.resize(v[20:140,930:1290][...,::-1].astype(np.uint8),None,fx=3,fy=3,interpolation=cv2.INTER_NEAREST))
u=np.unique(idx[op]);print('idx39 used',39 in u)
