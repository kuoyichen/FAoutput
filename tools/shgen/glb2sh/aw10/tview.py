import sys, struct, numpy as np, math
sys.path.insert(0,'/tmp/aw')
from rt import *
from PIL import Image
def load_pic(f):
    p=open(f,'rb').read(); w,h=struct.unpack_from('<II',p,2); rt_=struct.unpack_from('<I',p,0x22)[0]
    rows=[struct.unpack_from('<I',p,rt_+4*r)[0] for r in range(h)]
    T=np.array([list(p[rows[h-1-v]:rows[h-1-v]+w]) for v in range(h)],np.uint8)
    pal=open('/home/user/FAoutput/PIC/PALETTE.PAL','rb').read()[:768]
    if max(pal)<64: pal=bytes(x*4 for x in pal)
    return T,np.array(list(pal)).reshape(256,3)
ROTOR=True
def render(sh,pic,views,out,size=700,scale=60):
    hg,pe,secs,hco,hc=hokut(); d=open(sh,'rb').read(); _,_,co,c=code_of(d); ops,end=disasm(c,hc[R1:R1+64])
    buf=ops[0]['raw']; n=struct.unpack_from('<H',buf,2)[0]; V=np.array([struct.unpack_from('<3h',buf,6+6*k) for k in range(n)],float)
    T,pal=load_pic(pic); F=[]
    V=list(map(tuple,V)); 
    for o in ops:
        if o['kind']=='parthdr': break
        if o['kind']=='pbuf':
            r=o['raw']; m,sl=struct.unpack_from('<HH',r,2); sl//=8
            V+= [(0,0,0)]*max(0,sl+m-len(V))
            for k in range(m): V[sl+k]=struct.unpack_from('<3h',r,6+6*k)
    V=np.array(V,float); n=len(V); seen=set()
    for o in ops:
        if o['kind']=='parthdr': break
        if o['kind']!='face': continue
        r=o['raw']; fl,col=struct.unpack_from('<HH',r,1); cp=14 if fl&0x200 else 17; k=r[cp]
        ids=struct.unpack_from('<%dH'%k,r,cp+1) if fl&0x400 else tuple(r[cp+1:cp+1+k])
        uv=None
        if fl&4: o2=cp+1+(2*k if fl&0x400 else k); uv=[struct.unpack_from('<HH',r,o2+4*j) for j in range(k)]
        if fl&4 and max(i for i in ids)>=n: continue
        if max(ids)>=n: continue
        if uv and col==0 and fl&8 and max(w for _,w in uv)<=134:
            if ROTOR is False: continue
            if min(u for u,_ in uv)>=50 and max(w for _,w in uv)>86 or min(u for u,_ in uv)>=86 and max(w for _,w in uv)<=84: continue   # first blur frame only
        F.append((ids,col,uv))
    ims=[]
    for yaw,pitch,dist in views:
        y,pt=math.radians(yaw),math.radians(pitch)
        fw=np.array([math.sin(y)*math.cos(pt),math.sin(pt),math.cos(y)*math.cos(pt)]); eye=dist*fw
        bz=-fw; up=np.array([0,1.,0]); bx=np.cross(up,bz); bx/=np.linalg.norm(bx); by=np.cross(bz,bx)
        Z=np.full((size,size),1e9); img=np.full((size,size,3),(235,238,242),np.uint8); f=size*0.9/2/scale*dist
        light=np.array([.35,.85,.4]); light/=np.linalg.norm(light)
        for ids,col,uv in F:
            P=V[list(ids)][:,[0,2,1]]   # (x,up,fwd)
            nv=-sum(np.cross(V[ids[i]],V[ids[(i+1)%len(ids)]]) for i in range(len(ids))); nn=nv[[0,2,1]]
            L=np.linalg.norm(nn)
            if L==0: continue
            nn/=L
            if (eye-P.mean(0))@nn<0: continue
            sh=0.6+0.4*abs(nn@light)
            R=P-eye; z=R@bz; sx=size/2+f*(R@bx)/z; sy=size/2-f*(R@by)/z
            for t in range(1,len(ids)-1):
                tri=[0,t,t+1]; X=sx[tri];Y=sy[tri];ZZ=z[tri]
                x0,x1=int(max(0,X.min())),int(min(size-1,X.max()))+1; y0,y1=int(max(0,Y.min())),int(min(size-1,Y.max()))+1
                if x1<=x0 or y1<=y0: continue
                gx,gy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
                den=(Y[1]-Y[2])*(X[0]-X[2])+(X[2]-X[1])*(Y[0]-Y[2])
                if abs(den)<1e-9: continue
                a=((Y[1]-Y[2])*(gx-X[2])+(X[2]-X[1])*(gy-Y[2]))/den; b=((Y[2]-Y[0])*(gx-X[2])+(X[0]-X[2])*(gy-Y[2]))/den; cc=1-a-b
                ins=(a>=0)&(b>=0)&(cc>=0)
                if not ins.any(): continue
                zz=a*ZZ[0]+b*ZZ[1]+cc*ZZ[2]
                sub=Z[y0:y1,x0:x1]; upd=ins&(zz<sub)
                if not upd.any(): continue
                if uv:
                    U=np.array([uv[j][0] for j in tri],float); W=np.array([uv[j][1] for j in tri],float)
                    uu=(a*U[0]+b*U[1]+cc*U[2]).astype(int).clip(0,T.shape[1]-1); vv=(a*W[0]+b*W[1]+cc*W[2]).astype(int).clip(0,T.shape[0]-1)
                    idx=T[vv,uu]; rgb=pal[idx]
                    if col==0: upd=upd&(idx!=255)
                else: rgb=np.broadcast_to(pal[col],(y1-y0,x1-x0,3))
                sub[upd]=zz[upd]; img[y0:y1,x0:x1][upd]=(rgb[upd]*sh).clip(0,255).astype(np.uint8)
        ims.append(Image.fromarray(img))
    W=Image.new('RGB',(size*len(ims),size))
    for i,im in enumerate(ims): W.paste(im,(i*size,0))
    W.save(out)
if __name__=='__main__':
    render(sys.argv[1],sys.argv[2],[(-90,0,170),(-50,30,150),(0,89,170),(0,-89,170)],sys.argv[3],size=600,scale=70)
