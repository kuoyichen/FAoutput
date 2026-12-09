# F6F: free palette 0-38 for the game's MFD elements (target-cam damage bar etc.): copy factory ~F18S 0-38,
# art pixels that used 0-38 -> nearest grey-ramp colour 47-60; rebuild H/low set + ~F6F_P with the new palette.
import sys,struct,json;R='/home/user/FAoutput';T=R+'/tools/hud_photo';sys.path.insert(0,T);from pic import load
import numpy as np,cv2
def pal6(p):
  d=open(p,'rb').read();q=struct.unpack_from('<I',d,0x12)[0];return np.frombuffer(d,np.uint8,192,q).reshape(64,3).copy()
old=pal6(R+'/HUD/~F6FS.PIC');f18=pal6(R+'/factory_HUD/~F18S.PIC')
new=old.copy();new[:39]=f18[:39]      # 39 mirror glass, 40-63 reserved unchanged
o8=old.astype(np.float32)*255/63;n8=new.astype(np.float32)*255/63
grey=np.arange(47,61)
d=load(R+'/HUD/~F6FS.PIC');idx=d['idx'].copy();op=d['m']>0
lut=np.arange(256,dtype=np.uint8)
for i in range(39): lut[i]=grey[((n8[grey]-o8[i])**2).sum(1).argmin()]
print({i:int(lut[i]) for i in np.unique(idx[op]) if i<39})
idx=lut[idx]
code=open(T+'/hud_photo_pic.py').read();pre=code.split("out={};pos={}")[0]
ns=dict(os=__import__('os'),R=R,np=np,cv2=cv2,struct=struct,pal6=new)
exec(pre[pre.index("tmpl="):].replace("pal8=np.round","_x=np.round"),ns)
art_pic=ns['art_pic']
open('out/~F6FS.PIC','wb').write(art_pic(idx,op))
AY=300;cand=np.r_[grey,39]
rgb=n8.astype(np.uint8)[idx];reg=rgb[AY-300:AY+313,300:1901];ro=op[AY-300:AY+313,300:1901].astype(np.uint8)
HW,HH=1281,490
hr=cv2.resize(reg,(HW,HH),interpolation=cv2.INTER_AREA).astype(np.float32);hm=cv2.resize(ro*255,(HW,HH),interpolation=cv2.INTER_AREA)>127
m=(idx==39)
mh=cv2.resize(m[AY-300:AY+313,300:1901].astype(np.uint8)*255,(HW,HH),interpolation=cv2.INTER_AREA)>160
dd=((hr.reshape(-1,1,3)-n8[None,grey])**2).sum(2);hi=grey[dd.argmin(1)].astype(np.uint8).reshape(HH,HW)
hi[mh]=39;hm|=mh
# keep the existing H mirror mask geometry: compare with repo mask
open('out/~F6FH.PIC','wb').write(art_pic(hi,hm));open('out/~F6F.PIC','wb').write(art_pic(hi,hm))
oh=load(R+'/HUD/~F6FH.PIC');print('H opaque same:',(oh['m']>0).sum(),hm.sum(),'mirror px same:',((oh['idx']==39)&(oh['m']>0)).sum(),(hi==39)[hm].sum())
# _P from ~F15C_P, grey ramp only, interior 46 kept
src=open(R+'/HUD/~F15C_P.PIC','rb').read();a=np.frombuffer(src,np.uint8,81*80,0x40).copy();c8=pal6(R+'/HUD/~F15CS.PIC').astype(np.float32)*255/63
b=a.copy()
for i in np.unique(a):
  if i==46: continue
  b[a==i]=grey[((n8[grey]-c8[i])**2).sum(1).argmin()]
out=bytearray(src);out[0x40:0x40+81*80]=b.tobytes();open('out/~F6F_P.PIC','wb').write(out)
img=np.hstack([c8[a].reshape(80,81,3),np.zeros((80,4,3)),n8[b].reshape(80,81,3)]).astype(np.uint8)
cv2.imwrite('out/F6F_P_preview.png',cv2.resize(img,None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST)[...,::-1])
v=rgb.copy();v[~op]=(255,0,255);cv2.imwrite('out/F6FS_preview.png',v[...,::-1])
# visual diff vs old S art
ov=o8.astype(np.uint8)[d['idx']];print('max colour change in art (0-255):',int(np.abs(ov.astype(int)-rgb.astype(int))[op].max()))
