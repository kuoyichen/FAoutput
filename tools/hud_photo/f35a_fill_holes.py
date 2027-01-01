# F35A: fill small enclosed transparent holes (a purple GPT icon keyed as background) in the repo art PICs.
import sys,struct,numpy as np
sys.path.insert(0,'/home/user/FAoutput/tools/hud_photo'); import pic
from scipy import ndimage
H='/home/user/FAoutput/HUD/'
tmpl=open(H+'~F18S.PIC','rb').read()
def art_pic(idx,m,pal6):
    Hh,W=idx.shape;pix=bytearray();runs=bytearray()
    for y in range(Hh):
        e=np.diff(np.r_[0,m[y].astype(np.int8),0]);st=np.nonzero(e==1)[0];en=np.nonzero(e==-1)[0]-1
        for a,b in zip(st,en): runs+=struct.pack('<hhhI',y,a,b,len(pix));pix+=idx[y,a:b+1].tobytes()
    nr=len(runs)//10;po=0x40;ro=po+len(pix);qo=ro+len(runs)+2
    hdr=bytearray(tmpl[:0x40]);struct.pack_into('<HII',hdr,0,1,W,Hh);struct.pack_into('<IIIIII',hdr,0xA,po,len(pix),qo,192,ro,nr*10+10)
    return bytes(hdr)+bytes(pix)+bytes(runs)+b'\xff\xff'+pal6.tobytes()
for suf in ['S','H','']:
    f=H+f'~F35A{suf}.PIC'; raw=open(f,'rb').read(); o=pic.load(f); n=pic.load(f'/tmp/f35v2/out/~F35A{suf}.PIC')
    q=struct.unpack_from('<I',raw,0x12)[0]; pal6=np.frombuffer(raw,np.uint8,192,q).copy()
    assert art_pic(o['idx'],o['m'],pal6)==raw, 'reencode differs '+suf
    t=~o['m']; l,k=ndimage.label(t); s=ndimage.sum(t,l,range(1,k+1)); b=set(np.unique(np.r_[l[0],l[-1],l[:,0],l[:,-1]]))-{0}
    hole=np.isin(l,[i+1 for i in range(k) if i+1 not in b and s[i]<3000])
    P=np.array(o['pal'],float); NP=np.array(n['pal'],float)
    rgb=NP[n['idx'][hole]]; d=((rgb[:,None,:]-P[None,:39])**2).sum(2); o['idx'][hole]=d.argmin(1)
    o['m'][hole]=True
    open('out/'+f.split('/')[-1],'wb').write(art_pic(o['idx'],o['m'],pal6)); print(suf,hole.sum(),'colours',np.unique(o['idx'][hole]).tolist())
