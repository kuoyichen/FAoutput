# In-flight map IFMPHA.PIC (FA loads IFM<map>.PIC when a mission starts).
# 256x256, 1 px per T2 cell, row 0 = north; header/spans/dummy palette copied from stock IFMWTA.PIC (FA_1.LIB).
# Colours as in IFMWTA: sea 138, sea near land 139, land 111 (low) .. 101 (high).
import numpy as np, sys
from scipy import ndimage
t2, stock, out = sys.argv[1:4]   # PHA.T2 IFMWTA.PIC IFMPHA.PIC
d=open(t2,'rb').read()
g=np.frombuffer(d[149:149+196608],np.uint8).reshape(256,256,3)[::-1]
H=g[:,:,2].astype(float); sea=(g[:,:,1]==1)|(g[:,:,0]==255); land=~sea
I=np.full((256,256),138,np.uint8)
I[ndimage.binary_dilation(land,iterations=2)&sea]=139
lv=111-np.clip(np.round(np.sqrt(np.minimum(H,45)/45)*10),0,10)
I[land]=lv[land].astype(np.uint8)
b=bytearray(open(stock,'rb').read()); b[0x40:0x40+65536]=I.tobytes()
open(out,'wb').write(b)
