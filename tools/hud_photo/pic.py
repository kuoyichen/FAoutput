import struct
import numpy as np
def load(p):
    d=open(p,'rb').read()
    fmt=struct.unpack_from('<H',d,0)[0]; w,h=struct.unpack_from('<II',d,2)
    po=struct.unpack_from('<I',d,0xA)[0]; qo,qs=struct.unpack_from('<II',d,0x12)
    pal=[tuple(round(c*255/63) for c in d[qo+i:qo+i+3]) for i in range(0,qs,3)]
    idx=np.zeros((h,w),np.uint8); m=np.zeros((h,w),bool)
    o=struct.unpack_from('<I',d,0x1A)[0]
    while o+10<=len(d):
        y,x1,x2=struct.unpack_from('<hhh',d,o)
        if y==-1: break
        s=struct.unpack_from('<I',d,o+6)[0]
        idx[y,x1:x2+1]=np.frombuffer(d,np.uint8,x2-x1+1,po+s); m[y,x1:x2+1]=True; o+=10
    return dict(fmt=fmt,w=w,h=h,pal=pal,idx=idx,m=m,raw=d)
