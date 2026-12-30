import struct,sys
sys.path.insert(0,'/home/user/FAoutput/tools/shgen')
from sh_subdivide import pe_sections
def load(f):
    d=open(f,'rb').read(); pe,opt,secs=pe_sections(d); co=next(s for s in secs if s['name']=='CODE'); c=d[co['ro']:co['ro']+co['vs']]
    n=struct.unpack_from('<H',c,0x5a+2)[0]; return d,co,c,[struct.unpack_from('<3h',c,0x5a+6+6*k) for k in range(n)]
_,_,ca,A=load(sys.argv[1]); _,co,cb,B=load(sys.argv[2])
print('n',len(A),len(B),'code ro',hex(co['ro']))
for k,(a,b) in enumerate(zip(A,B)):
    if a!=b: print(k,a,'->',b)
d=[i for i in range(min(len(ca),len(cb))) if ca[i]!=cb[i] and not (0x5a<=i<0x5a+6+6*len(A))]
print('other code diffs',len(d), [hex(x) for x in d[:40]])
