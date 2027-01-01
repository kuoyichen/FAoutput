import sys, struct, numpy as np
sys.path.insert(0,'/tmp/aw')
from rt import *
from skin import face_parts
def faces(sh):
    hg,pe,secs,hco,hc=hokut(); d=open(sh,'rb').read(); _,_,co,c=code_of(d); ops,end=disasm(c,hc[R1:R1+64])
    buf=ops[0]['raw']; n=struct.unpack_from('<H',buf,2)[0]; V=np.array([struct.unpack_from('<3h',buf,6+6*k) for k in range(n)],float)
    out=[]; inpart=False
    for j,o in enumerate(ops):
        if o['kind']=='parthdr': inpart=True
        if o['kind']!='face' or inpart: continue
        fl,col,cp,k,ids=face_parts(o['raw'])
        if max(ids)>=n: continue
        P=V[list(ids)]; nv=-sum(np.cross(P[i],P[(i+1)%k]) for i in range(k))
        out.append(dict(j=j,at=o.get('at'),fl=fl,col=col,ids=ids,P=P,c=P.mean(0),n=nv/max(np.linalg.norm(nv),1e-9)))
    return out,V
