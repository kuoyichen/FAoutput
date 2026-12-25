"""bspfit.py IN.SH OUT.SH [--dry]: refit main-LOD draw-order planes (06 / 0C / 0E / 10 / 6C) so that the faces drawn
in branch A lie on the negative side and branch B on the positive side (eye >= 0 -> A then B), LP with slack."""
import os
import sys,struct,math,numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
import sh_bsp
from scipy.optimize import linprog
MARGIN=0.35
def pts_of(items,out):
    for x in items:
        if x[0]=='face': out.append(x[2])
        elif x[0]=='node': pts_of(x[5],out); pts_of(x[6],out)
        elif x[0]=='call': pts_of(x[2],out)
    return out
def nodes(items,out):
    for x in items:
        if x[0]=='node': out.append(x); nodes(x[5],out); nodes(x[6],out)
        elif x[0]=='call': nodes(x[2],out)
    return out
def plane_of(x):
    op=x[2]
    if op==0x6C:
        var,val=x[4]; ax={6:0,8:1,10:2}[var]; n=np.zeros(3); n[ax]=1; return n,-val,ax
    n=np.array(x[3],float); d=np.array(x[4],float); return n/32767,float(n@d)/32767,None
def viol(n,c,A,B,eps=0.01):
    bad=0;cost=0
    for P in A:
        s=(np.array(P,float)@n+c).max()
        if s>eps: bad+=1; cost+=s
    for P in B:
        s=-(np.array(P,float)@n+c).min()
        if s>eps: bad+=1; cost+=s
    return bad,cost
def fit(n0,c0,A,B,mask):
    # variables: n (3, masked), c, slacks per point
    PA=np.array([p for P in A for p in P],float); PB=np.array([p for P in B for p in P],float)
    na,nb=len(PA),len(PB); idx=[i for i in range(3) if mask[i]]
    nv=len(idx)+1+na+nb
    cobj=np.zeros(nv); cobj[len(idx)+1:]=1
    rows=[];rhs=[]
    for k,p in enumerate(PA):   # n.p + c + M <= s  ->  n.p + c - s <= -M
        r=np.zeros(nv); r[:len(idx)]=p[idx]; r[len(idx)]=1; r[len(idx)+1+k]=-1; rows.append(r); rhs.append(-MARGIN)
    for k,p in enumerate(PB):   # n.p + c >= M - s -> -n.p - c - s <= -M
        r=np.zeros(nv); r[:len(idx)]=-p[idx]; r[len(idx)]=-1; r[len(idx)+1+na+k]=-1; rows.append(r); rhs.append(-MARGIN)
    # normalisation n.n0 = 1
    eq=np.zeros(nv); eq[:len(idx)]=n0[idx]
    bounds=[(-1.5,1.5)]*len(idx)+[(None,None)]+[(0,None)]*(na+nb)
    r=linprog(cobj,A_ub=np.array(rows),b_ub=np.array(rhs),A_eq=eq[None],b_eq=[np.dot(n0[idx],n0[idx])],bounds=bounds,method='highs')
    if not r.success: return None
    n=np.zeros(3); n[idx]=r.x[:len(idx)]; c=r.x[len(idx)]; L=np.linalg.norm(n); return n/L,c/L
def encode(c,x,n,cc):
    p=x[1]; op=x[2]
    if op==0x6C:
        var,val=x[4]; struct.pack_into('<h',c,p+4,int(math.floor(-cc)) if True else 0); return
    ni=np.round(n*32767).astype(int); nr=ni/32767.
    # integer point d with nr.d ~= cc (offset) : start at -cc*nr (point on plane is -d)
    q=-cc*nr/np.dot(nr,nr); d=np.round(q).astype(int)
    k=int(np.argmax(np.abs(nr)))
    best=None
    for dk in range(-3,4):
        dd=d.copy(); dd[k]+=dk; e=abs(nr@dd-cc)
        if best is None or e<best[0]: best=(e,dd)
    d=best[1]
    if op==0x06:
        for i in range(3): struct.pack_into('<hh',c,p+2+4*i,int(ni[i]),int(d[i]))
    else:
        ax={0x0C:(1,2),0x0E:(0,2),0x10:(0,1)}[op]
        struct.pack_into('<hhhh',c,p+2,int(ni[ax[0]]),int(d[ax[0]]),int(ni[ax[1]]),int(d[ax[1]]))
def main():
    src,dst=sys.argv[1],sys.argv[2]; dry='--dry' in sys.argv
    d=bytearray(open(src,'rb').read()); ro=struct.unpack_from('<I',d,d.find(b'CODE')+20)[0]
    vs=struct.unpack_from('<I',d,d.find(b'CODE')+8)[0]
    c=d[ro:ro+vs]; root,t=sh_bsp.parse(bytes(c))
    N=nodes(t,[]); tot0=tot1=0; changed=0
    for x in N:
        A=pts_of(x[5],[]); B=pts_of(x[6],[])
        if not A or not B: continue
        n,cc,ax=plane_of(x); b0,c0=viol(n,cc,A,B); tot0+=b0
        if b0==0: continue
        if x[2]==0x6C:
            # axis plane: v = e[ax] - val ; B where >= ; choose val minimising violations
            vals=sorted(set([math.floor(p[ax]) for P in A+B for p in P]+[math.ceil(p[ax]) for P in A+B for p in P]))
            best=(b0,c0,None)
            for v in vals:
                nn=np.zeros(3); nn[ax]=1; b,cost=viol(nn,-v,A,B)
                if (b,cost)<best[:2]: best=(b,cost,v)
            if best[2] is not None:
                struct.pack_into('<h',c,x[1]+4,int(best[2])); changed+=1
                print('6C %#x var %d val %d -> %d  viol %d -> %d'%(x[1],x[4][0],x[4][1],best[2],b0,best[0])); tot1+=best[0]
            else: tot1+=b0
            continue
        mask=[1,1,1] if x[2]==0x06 else [i in {0x0C:(1,2),0x0E:(0,2),0x10:(0,1)}[x[2]] for i in range(3)]
        r=fit(n,cc,A,B,mask)
        if r is None: tot1+=b0; print('fail %#x'%x[1]); continue
        n1,c1=r
        cbuf=bytearray(c); encode(cbuf,x,n1,c1)
        # re-read encoded plane
        xx=list(x); 
        if x[2]==0x06: xx[3]=tuple(struct.unpack_from('<h',cbuf,x[1]+2+4*i)[0] for i in range(3)); xx[4]=tuple(struct.unpack_from('<h',cbuf,x[1]+4+4*i)[0] for i in range(3))
        else:
            axs={0x0C:(1,2),0x0E:(0,2),0x10:(0,1)}[x[2]]; nn=[0,0,0]; dd=[0,0,0]
            nn[axs[0]],dd[axs[0]],nn[axs[1]],dd[axs[1]]=struct.unpack_from('<hhhh',cbuf,x[1]+2); xx[3]=tuple(nn); xx[4]=tuple(dd)
        ne,ce,_=plane_of(xx); b1,cst1=viol(ne,ce,A,B)
        if (b1,cst1)<(b0,c0):
            c[:]=cbuf; changed+=1; tot1+=b1
            print('%02X %#x faces A %d B %d viol %d (%.1f) -> %d (%.1f)  n %s -> %s'%(x[2],x[1],len(A),len(B),b0,c0,b1,cst1,np.round(n,2),np.round(ne,2)))
        else: tot1+=b0
    print('nodes',len(N),'changed',changed,'violating faces',tot0,'->',tot1)
    if not dry: d[ro:ro+vs]=c; open(dst,'wb').write(d)
if __name__=="__main__": main()
