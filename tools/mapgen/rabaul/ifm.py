# In-flight map IFMRAB.PIC: NC x NC, 1 px per T2 cell, row 0 = north. Same layout as the stock IFM PICs, whose size
# follows the map (IFMEGY 200x200, IFMWTA 256x256): header (w, h, pixel/palette/row-table offsets), pixels, row table
# (u32 row, u16 w-1, u32 row offset; ffff terminator), 192-byte palette copied from IFMWTA.
import numpy as np, sys, struct
from scipy import ndimage
t2, stock, out = sys.argv[1:4]
d=open(t2,'rb').read(); W,Hh=struct.unpack('<2I',d[0x89:0x91])
g=np.frombuffer(d[149:149+W*Hh*3],np.uint8).reshape(Hh,W,3)[::-1]
H=g[:,:,2].astype(float); sea=(g[:,:,1]==1)|(g[:,:,0]==255); land=~sea
I=np.full((Hh,W),138,np.uint8)
I[ndimage.binary_dilation(land,iterations=2)&sea]=139
hm=max(48.0,float(H.max()))
lv=111-np.clip(np.round(np.sqrt(np.minimum(H,hm)/hm)*10),0,10)
I[land]=lv[land].astype(np.uint8)
s=open(stock,'rb').read(); pal=s[-192:]
npx=W*Hh; rt=64+npx; rts=Hh*10+10; po=rt+rts
hdr=bytearray(64); struct.pack_into('<H8I',hdr,0,1,W,Hh,64,npx,po,192,rt,rts)
rows=b''.join(struct.pack('<IHI',r,W-1,r*W) for r in range(Hh))+b'\xff\xff'+b'\0'*8
open(out,'wb').write(bytes(hdr)+I.tobytes()+rows+pal)
