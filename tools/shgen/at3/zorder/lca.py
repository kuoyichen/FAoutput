import os
import sys,struct,re,collections
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));import sh_bsp
def paths(SH):
    d=open(SH,'rb').read();ro=struct.unpack_from('<I',d,d.find(b'CODE')+20)[0];vs=struct.unpack_from('<I',d,d.find(b'CODE')+8)[0]
    c=d[ro:ro+vs];root,t=sh_bsp.parse(c);P={}
    def go(items,path):
        for i,x in enumerate(items):
            if x[0]=='face': P.setdefault(x[1],path+[('s',i)])
            elif x[0]=='node': go(x[5],path+[('s',i),(x[1],'A')]); go(x[6],path+[('s',i),(x[1],'B')])
            elif x[0]=='call': go(x[2],path+[('s',i),('call',x[1])])
    go(t,[]);return P
def lca(P,a,b):
    pa,pb=P.get(a),P.get(b)
    if pa is None or pb is None: return None
    for i,(x,y) in enumerate(zip(pa,pb)):
        if x!=y:
            if x[0]=='s': return ('seq',pa[i-1] if i else 'root',x[1],y[1])
            return ('node',x[0])
    return ('same',)
if __name__=='__main__':
    P=paths(sys.argv[1]); agg=collections.Counter()
    for line in open(sys.argv[2]):
        m=re.match(r'painted (0x[0-9a-f]+) .* over (0x[0-9a-f]+) .*: (\d+)',line)
        if not m: continue
        a,b,n=int(m[1],16),int(m[2],16),int(m[3]); L=lca(P,a,b)
        k=('node %#x'%L[1]) if L and L[0]=='node' else str(L)
        agg[k]+=n
    for k,n in agg.most_common(30): print(n,k)
