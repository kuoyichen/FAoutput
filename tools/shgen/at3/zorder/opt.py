"""opt.py IN OUT [iters]: greedy refit of draw-order node planes against the z-buffer (zo.py), views at 60 and 150 units"""
import os
import sys,os,struct,re,collections,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import zo, lca
from bspfit import fit, plane_of
import sh_bsp
VIEWS=[(a,e,D) for D in (60,150) for (a,e) in zo.views_default()]
def score(SH):
    per,pairs=zo.run(SH,VIEWS); return sum(p[2] for p in per),pairs
def nodes_by_addr(c):
    root,t=sh_bsp.parse(bytes(c)); out={}
    def go(items):
        for x in items:
            if x[0]=='node': out[x[1]]=x; go(x[5]); go(x[6])
            elif x[0]=='call': go(x[2])
    go(t); return out
def faces_in(items,o):
    for x in items:
        if x[0]=='face': o[x[1]]=x[2]
        elif x[0]=='node': faces_in(x[5],o); faces_in(x[6],o)
        elif x[0]=='call': faces_in(x[2],o)
    return o
AX={0x0C:(1,2),0x0E:(0,2),0x10:(0,1)}
def write_plane(d,ro,x,n,pt):
    p=ro+x[1]; op=x[2]; n=np.array(n,float)
    if op!=0x06:
        m=np.zeros(3); m[list(AX[op])]=1; n=n*m
    L=np.linalg.norm(n)
    if L<1e-6: return False
    n=n/L; ni=np.round(n*32767).astype(int); dd=-np.round(pt).astype(int)
    if op==0x06:
        for i in range(3): struct.pack_into('<hh',d,p+2+4*i,int(ni[i]),int(dd[i]))
    else:
        a,b=AX[op]; struct.pack_into('<hhhh',d,p+2,int(ni[a]),int(dd[a]),int(ni[b]),int(dd[b]))
    return True
def main():
    src,dst=sys.argv[1],sys.argv[2]; iters=int(sys.argv[3]) if len(sys.argv)>3 else 12
    d=bytearray(open(src,'rb').read()); ro=struct.unpack_from('<I',d,d.find(b'CODE')+20)[0]
    tmp=dst+'.tmp'; open(tmp,'wb').write(d)
    best,pairs=score(tmp); print('start',best,flush=True); tried=set()
    for it in range(iters):
        P=lca.paths(tmp); agg=collections.Counter(); inv=collections.defaultdict(list)
        for (a,b),n in pairs.items():
            L=lca.lca(P,a,b)
            if L and L[0]=='node': agg[L[1]]+=n; inv[L[1]].append((a,b,n))
        N=nodes_by_addr(d[ro:ro+0x5e4a])
        cand_nodes=[k for k,_ in agg.most_common() if k not in tried and k in N and N[k][2]!=0x6C]
        if not cand_nodes: break
        k=cand_nodes[0]; tried.add(k); x=N[k]
        FA=faces_in(x[5],{}); FB=faces_in(x[6],{})
        inv_f=set([a for a,b,n in inv[k]]+[b for a,b,n in inv[k]])
        cands=[]
        for fo in inv_f:
            fl=struct.unpack_from('<H',d,ro+fo+1)[0]
            if not fl&0x60: continue
            n=np.array(struct.unpack_from('<3h',d,ro+fo+5),float)/32767; pt=np.array(struct.unpack_from('<3b' if fl&0x200 else '<3h',d,ro+fo+11),float)
            cands+= [(n,pt),(-n,pt)]
        A=[FA[f] for f in inv_f if f in FA]; B=[FB[f] for f in inv_f if f in FB]
        n0,c0,_=plane_of(x)
        if A and B:
            r=fit(n0,c0,A,B,[1,1,1] if x[2]==6 else [i in AX[x[2]] for i in range(3)])
            if r: n1,c1=r; cands.append((n1,-c1*n1))
        orig=bytes(d); res=[]
        for n,pt in cands:
            dd=bytearray(orig)
            if not write_plane(dd,ro,x,n,pt): continue
            open(tmp,'wb').write(dd); s,pp=score(tmp); res.append((s,bytes(dd),pp))
        res.sort(key=lambda r:r[0])
        if res and res[0][0]<best*0.995:
            best=res[0][0]; d=bytearray(res[0][1]); pairs=res[0][2]; print('node %#x err %d -> total %d (%d cands)'%(k,agg[k],best,len(res)),flush=True)
        else:
            print('node %#x err %d: no gain (best cand %s)'%(k,agg[k],res[0][0] if res else None),flush=True)
        open(tmp,'wb').write(d)
    open(dst,'wb').write(d); print('final',best)
main()
