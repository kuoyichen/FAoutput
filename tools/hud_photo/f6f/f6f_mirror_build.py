# F6F: add the top rear-view mirror to Kuoyi's ~F6FS art + mask PICs + H/low F6F sets (one panel, "C")
import sys,os;T='/home/user/FAoutput/tools/hud_photo';sys.path.insert(0,T);from pic import load
import numpy as np,cv2,struct,json,importlib.util
d=load('/home/user/FAoutput/HUD/~F6FS.PIC');src=open('/home/user/FAoutput/HUD/~F6FS.PIC','rb').read()
q=struct.unpack_from('<I',src,0x12)[0];pal6=np.frombuffer(src,np.uint8,192,q).reshape(64,3).copy()
pal6[39]=np.round(np.array([118,160,206])/255*63)
idx=d['idx'].copy();op=d['m']>0;m=np.load('mm.npy');idx[m]=39;op|=m
pal8=np.round(pal6.astype(np.float32)*255/63)
AY=300;N='F6F'
# reuse art_pic/mask_pic from hud_photo_pic.py
code=open(T+'/hud_photo_pic.py').read();ns={}
pre=code.split("out={};pos={}")[0].replace("idx=np.load('idx.npy');op=np.load('op.npy');pal6=np.load('pal6.npy');mm=np.load('mirmasks.npy')","")
pre=pre.replace("AY=int(sys.argv[1]) if len(sys.argv)>1 else 360","").replace("N=sys.argv[2].upper() if len(sys.argv)>2 else 'F15C'","")
ns.update(dict(os=os,R='/home/user/FAoutput',np=np,cv2=cv2,struct=struct,pal6=pal6,AY=AY,N=N,idx=idx,op=op));exec(pre.split("pal8=")[0].split("import pic")[1] if False else "",ns)
exec(pre[pre.index("tmpl="):],ns)
art_pic,mask_pic,bbox=ns['art_pic'],ns['mask_pic'],ns['bbox']
pos={}
open('out/~F6FS.PIC','wb').write(art_pic(idx,op))
x0,y0,x1,y1=bbox(m);open('out/~F6F_CS.PIC','wb').write(mask_pic(m[y0:y1,x0:x1]));pos['s']=(x0-1100,y0-AY)
# H / low set from the S art (region x300..1900, y AY-300..AY+313, x0.8) like hud_photo_pic, colours 0-38 + 47-60 + 39 glass
cand=np.array(list(range(0,39))+list(range(47,61)))
rgb=pal8.astype(np.uint8)[idx];reg=rgb[AY-300:AY+313,300:1901];ro=op[AY-300:AY+313,300:1901].astype(np.uint8)
HW,HH=1281,490
hr=cv2.resize(reg,(HW,HH),interpolation=cv2.INTER_AREA).astype(np.float32);hm=cv2.resize(ro*255,(HW,HH),interpolation=cv2.INTER_AREA)>127
dd=((hr.reshape(-1,1,3)-pal8[None,cand])**2).sum(2);hi=cand[dd.argmin(1)].astype(np.uint8).reshape(HH,HW)
mh=cv2.resize(m[AY-300:AY+313,300:1901].astype(np.uint8)*255,(HW,HH),interpolation=cv2.INTER_AREA)>160
hi[mh]=39;hm|=mh
open('out/~F6FH.PIC','wb').write(art_pic(hi,hm));open('out/~F6F.PIC','wb').write(art_pic(hi,hm))
x0,y0,x1,y1=bbox(mh);b=mask_pic(mh[y0:y1,x0:x1]);open('out/~F6F_CH.PIC','wb').write(b);open('out/~F6F_C.PIC','wb').write(b);pos['h']=(x0-640,y0-240)
json.dump({k:[int(v[0]),int(v[1])] for k,v in pos.items()},open('pos.json','w'));print(pos)
v=rgb.copy();v[~op]=(255,0,255);cv2.imwrite('out/F6FS_preview.png',v[...,::-1])
v=pal8.astype(np.uint8)[hi];v[~hm]=(255,0,255);cv2.imwrite('out/F6FH_preview.png',v[...,::-1])
