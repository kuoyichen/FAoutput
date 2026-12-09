# Step 2: write S art PIC, mirror masks, H/low set, pos.json
import os,sys;D=os.path.dirname(os.path.abspath(__file__));R=os.path.abspath(os.path.join(D,"..",".."))
import numpy as np,cv2,struct,sys
sys.path.insert(0,D);import pic
AY=int(sys.argv[1]) if len(sys.argv)>1 else 360   # canvas anchor y (ay_s)
N=sys.argv[2].upper() if len(sys.argv)>2 else 'F15C'   # PIC base name (<=5 chars incl. ~ for 8.3)
idx=np.load('idx.npy');op=np.load('op.npy');pal6=np.load('pal6.npy');mm=np.load('mirmasks.npy')
pal8=np.round(pal6.astype(np.float32)*255/63)
tmpl=open(os.path.join(R,'HUD','~F18S.PIC'),'rb').read()
def art_pic(idx,m):
    H,W=idx.shape;pix=bytearray();runs=bytearray()
    for y in range(H):
        e=np.diff(np.r_[0,m[y].astype(np.int8),0]);st=np.nonzero(e==1)[0];en=np.nonzero(e==-1)[0]-1
        for a,b in zip(st,en): runs+=struct.pack('<hhhI',y,a,b,len(pix));pix+=idx[y,a:b+1].tobytes()
    nr=len(runs)//10;po=0x40;ro=po+len(pix);qo=ro+len(runs)+2
    hdr=bytearray(tmpl[:0x40]);struct.pack_into('<HII',hdr,0,1,W,H);struct.pack_into('<IIIIII',hdr,0xA,po,len(pix),qo,192,ro,nr*10+10)
    return bytes(hdr)+bytes(pix)+bytes(runs)+b'\xff\xff'+pal6.astype(np.uint8).tobytes()
def mask_pic(m):
    h,w=m.shape;pix=bytearray();runs=bytearray()
    for y in range(h):
        e=np.diff(np.r_[0,m[y].astype(np.int8),0]);st=np.nonzero(e==1)[0];en=np.nonzero(e==-1)[0]-1
        for a,b in zip(st,en): runs+=struct.pack('<hhhI',y,a,b,len(pix));pix+=bytes(b-a+1)
    runs+=b'\xff\xff'+bytes(8);ro=(0x40+len(pix)+15)//16*16
    hdr=bytearray(0x40);struct.pack_into('<HIIII',hdr,0,1,w,h,0x40,len(pix));struct.pack_into('<II',hdr,0x1A,ro,len(runs))
    out=bytes(hdr)+bytes(pix);return out+bytes(ro-len(out))+bytes(runs)
def bbox(m):
    ys,xs=np.nonzero(m)
    if len(ys)==0: return 0,0,2,2      # mirror outside this set's view (ZERO21 tall canvas: centre mirror above the H crop): empty 2x2 mask
    return xs.min(),ys.min(),xs.max()+1,ys.max()+1
out={};pos={}
# S set
open('out/~'+N+'S.PIC','wb').write(art_pic(idx,op))
for k,m in zip('LCR',mm):
    x0,y0,x1,y1=bbox(m);open('out/~'+N+'_%sS.PIC'%k,'wb').write(mask_pic(m[y0:y1,x0:x1]));pos['s'+k]=(x0-1100,y0-AY)
# H set: factory region x300..1900, y0..612 scaled 0.8
rgb=pal8.astype(np.uint8)[idx];reg=rgb[AY-300:AY+313,300:1901];ro=op[AY-300:AY+313,300:1901].astype(np.uint8)
HW,HH=1281,490
hr=cv2.resize(reg,(HW,HH),interpolation=cv2.INTER_AREA).astype(np.float32);hm=cv2.resize(ro*255,(HW,HH),interpolation=cv2.INTER_AREA)>127
d=((hr.reshape(-1,1,3)-pal8[None,:39])**2).sum(2);hi=d.argmin(1).astype(np.uint8).reshape(HH,HW)
hmm=[cv2.resize(m[AY-300:AY+313,300:1901].astype(np.uint8)*255,(HW,HH),interpolation=cv2.INTER_AREA)>160 for m in mm]
for m in hmm: hi[m]=39;hm|=m
open('out/~'+N+'H.PIC','wb').write(art_pic(hi,hm));open('out/~'+N+'.PIC','wb').write(art_pic(hi,hm))
for k,m in zip('LCR',hmm):
    x0,y0,x1,y1=bbox(m);b=mask_pic(m[y0:y1,x0:x1]);open('out/~'+N+'_%sH.PIC'%k,'wb').write(b);open('out/~'+N+'_%s.PIC'%k,'wb').write(b);pos['h'+k]=(x0-640,y0-240)
print(pos)
import json;json.dump({k:[int(v[0]),int(v[1])] for k,v in pos.items()},open('pos.json','w'))
rgbh=pal8.astype(np.uint8)[hi];rgbh[~hm]=(255,0,255);cv2.imwrite('out/'+N+'H_preview.png',rgbh[...,::-1])
