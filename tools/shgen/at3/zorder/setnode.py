import sys,struct
src,dst=sys.argv[1],sys.argv[2]; d=bytearray(open(src,'rb').read()); ro=struct.unpack_from('<I',d,d.find(b'CODE')+20)[0]
for spec in sys.argv[3:]:
    a,vals=spec.split('=');a=int(a,16)
    if vals.startswith('face:'):
        fo=int(vals[5:].rstrip('-'),16);q=ro+fo;fl=struct.unpack_from('<H',d,q+1)[0];n=struct.unpack_from('<3h',d,q+5)
        pt=struct.unpack_from('<3b' if fl&0x200 else '<3h',d,q+11);sg=-1 if vals.endswith('-') else 1
        v=[];[v.extend([sg*n[i],-pt[i]]) for i in range(3)]
    else: v=[int(x) for x in vals.split(',')]
    p=ro+a; assert d[p]==6
    for i in range(3): struct.pack_into('<hh',d,p+2+4*i,v[2*i],v[2*i+1])
open(dst,'wb').write(d)
