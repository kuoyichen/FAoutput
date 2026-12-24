import struct,sys,math
H=__import__('os').path.dirname(__import__('os').path.abspath(__file__)); sys.path[:0]=[H,H+'/../a6m',H+'/..']
import sh_scale2 as SS
from sh_subdivide import pe_sections
def code_of(d):
    pe,opt,secs=pe_sections(d);code=next(s for s in secs if s['name']=='CODE');return code['ro'],code['vs']
def h(c,p): return struct.unpack_from('<h',c,p)[0]
def H(c,p): return struct.unpack_from('<H',c,p)[0]
LOD1,LOD2=0x3121,0x4158
def region(p): return 0 if p<LOD1 else 1 if p<LOD2 else 2
def slots(c,ops):
    T={0:{},1:{},2:{}}
    for p,o in ops.items():
        if o=='82':
            n,t=H(c,p+2),H(c,p+4)//8
            for i in range(n): T[region(p)][t+i]=(h(c,p+6+6*i),h(c,p+8+6*i),h(c,p+10+6*i))
    return T
def face(c,p):
    fl=H(c,p+1); q=p+5; F=dict(p=p,fl=fl,col=c[p+3])
    if fl&0x60:
        F['nAt']=q; F['n']=struct.unpack_from('<3h',c,q); q+=6; F['ptAt']=q; F['small']=bool(fl&0x200)
        F['pt']=struct.unpack_from('<3b' if fl&0x200 else '<3h',c,q); q+=3 if fl&0x200 else 6
    k=c[q]; q+=1; F['k']=k; F['idxAt']=q
    F['idx']=list(struct.unpack_from('<%dH'%k,c,q)) if fl&0x400 else list(c[q:q+k]); q+=2*k if fl&0x400 else k
    if fl&4: F['uvAt']=q; F['uv8']=bool(fl&0x100); q+=k*(2 if fl&0x100 else 4)
    F['end']=q; return F
def normal(P):
    N=[0,0,0]
    for i in range(len(P)):
        a=P[i];b=P[(i+1)%len(P)]
        N[0]+=a[1]*b[2]-a[2]*b[1]; N[1]+=a[2]*b[0]-a[0]*b[2]; N[2]+=a[0]*b[1]-a[1]*b[0]
    L=math.sqrt(sum(x*x for x in N))
    if L<1e-6: return None
    return (-N[0]/L,-N[2]/L,-N[1]/L)   # (x,up,fwd) outward
def load(path):
    d=bytearray(open(path,'rb').read()); ro,vs=code_of(d); c=d[ro:ro+vs]
    ops=SS.walk(bytes(c))[0]; return d,ro,vs,c,ops
