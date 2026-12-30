import struct,sys
import numpy as np
exec(open('/tmp/aw/fs.py').read())
src,dst=sys.argv[1:3]
d=bytearray(open(src,'rb').read()); _,co,c,V=load(src); ro=co['ro']; c=bytearray(c)
V=[list(v) for v in V]
setv={709:(6,-49,8),712:(6,-49,8),633:(16,-49,8),636:(16,-54,9),
      640:(16,-48,7),641:(16,-50,5),642:(16,-53,5),688:(16,-54,7),689:(16,-54,7),638:(16,-56,13),639:(16,-52,12)}
for k,p in setv.items(): V[k]=list(p); struct.pack_into('<3h',c,0x5a+6+6*k,*p)
F={i:(fl,col,ids) for i,fl,col,ids in faces(bytes(c),len(V))}
def face_hdr(at,ids,flip_ref=None):
    P=np.array([V[i] for i in ids],float)
    n=-sum(np.cross(P[k],P[(k+1)%len(P)]) for k in range(len(P))); n/=np.linalg.norm(n)
    nn=[int(round(n[0]*32767)),int(round(n[2]*32767)),int(round(n[1]*32767))]
    cen=P.mean(0); pt=[int(round(cen[0])),int(round(cen[2])),int(round(cen[1]))]
    struct.pack_into('<hhh',c,at+5,*nn); struct.pack_into('<bbb',c,at+11,*pt)
def rewrite(at,ids):
    fl,col,old=F[at]; assert fl==0x671
    end=at+15+2*len(old)
    c[at+14]=len(ids); struct.pack_into('<%dH'%len(ids),c,at+15,*ids)
    p=at+15+2*len(ids)
    if p<end:
        assert end-p>=3; c[p]=0x38; struct.pack_into('<h',c,p+1,end-(p+3))
    face_hdr(at,ids)
# right stab top/bottom: 6-gon -> quad
rewrite(0x3e8d,(709,633,636,710)); rewrite(0x3ea8,(711,636,633,712))
# end plate faces: same ids, new positions -> new normals/points
for a in (0x3e78,0x3ec3,0x4bb5,0x4bca,0x5055,0x506c,0x3b4d,0x3b79): face_hdr(a,F[a][2])
# check orientation kept vs original normals sign
# delete faces at 0x47E0 and 0x4797
for a in (0x47E0,0x4797):
    fl,col,ids=F[a]; end=a+15+2*len(ids)
    c[a]=0x38; struct.pack_into('<h',c,a+1,end-(a+3))
d[ro:ro+len(c)]=c; open(dst,'wb').write(d); print('ok',dst)
