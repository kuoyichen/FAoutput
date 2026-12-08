# Step 4: MFD frame ~xxx_P.PIC recoloured into the new palette. usage: donor_P.PIC donor_art.PIC new_pal(.npy|.PIC) out.PIC keep_index(-1=none)
import os,sys;D=os.path.dirname(os.path.abspath(__file__));R=os.path.abspath(os.path.join(D,"..",".."))
import numpy as np,sys,cv2
sys.path.insert(0,D);from pic import load
src,srcart,dstpal,out=sys.argv[1:5];keep=int(sys.argv[5])
d=bytearray(open(src,'rb').read());a=np.frombuffer(bytes(d),np.uint8,81*80,0x40).copy()
sp=np.array(load(srcart)['pal'],np.float32)
dp6=np.load(dstpal) if dstpal.endswith('.npy') else None
if dp6 is None:
  dp=np.array(load(dstpal)['pal'],np.float32)
else: dp=np.round(dp6.astype(np.float32)*255/63)
b=a.copy()
for i in np.unique(a):
  if i==keep: continue
  dd=((dp[:39]-sp[i])**2).sum(1);b[a==i]=dd.argmin()
d[0x40:0x40+81*80]=b.tobytes();open(out,'wb').write(d)
img=np.hstack([sp[a].reshape(80,81,3),np.zeros((80,4,3)),dp[b].reshape(80,81,3)]).astype(np.uint8)
cv2.imwrite(out+'.png',cv2.resize(img,None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST)[...,::-1])
print(out,np.unique(b))
