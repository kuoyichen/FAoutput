import json,sys,numpy as np
from PIL import Image
sys.path.insert(0,'/home/user/FAoutput/tools/shgen/a6m')
PAL=open('/home/user/FAoutput/PIC/PALETTE.PAL','rb').read()[:768]
if max(PAL)<64: PAL=bytes(min(255,x*4) for x in PAL)
PAL=np.array(list(PAL),dtype=np.uint8).reshape(256,3)
def loadpic(fn):
    import struct
    d=open(fn,'rb').read(); w,h=struct.unpack_from('<II',d,2); ro=struct.unpack_from('<I',d,0x22)[0]
    px=np.zeros((h,w),np.uint8)
    for y in range(h):
        s=struct.unpack_from('<I',d,ro+4*y)[0]; px[h-1-y]=np.frombuffer(d[s:s+w],np.uint8)
    return px
VIEWS={ # returns (screen x, screen y(down), depth toward viewer)
 'side':lambda x,y,z:(-y,-z,-x),   # nose left, viewed from left side (x<0 side visible?) 
 'sideR':lambda x,y,z:(y,-z,x),
 'top':lambda x,y,z:(-x if False else y, x, z),   # nose right, left wing on top? 
 'bottom':lambda x,y,z:(-y,x,-z),
 'front':lambda x,y,z:(-x,-z,y),
 'iso':None}
def iso(x,y,z,yaw=-35,pitch=25):
    a=np.radians(yaw);b=np.radians(pitch)
    X=x*np.cos(a)-y*np.sin(a); Y=x*np.sin(a)+y*np.cos(a)
    # Y depth away
    sx=X; sy=-(z*np.cos(b)-Y*np.sin(b)); d=-(Y*np.cos(b)+z*np.sin(b))
    return sx,sy,d
def render(polys,pic,view,S=8,W=None,H=None,origin=None,light=True,bg=(255,255,255),yaw=-35,pitch=25,edges=False):
    fn=VIEWS.get(view)
    if view=='iso': fn=lambda x,y,z:iso(x,y,z,yaw,pitch)
    pts=[]
    for p in polys:
        q=np.array(p['P'],float); sx,sy,d=fn(q[:,0],q[:,1],q[:,2]); pts.append((np.array(sx)*S,np.array(sy)*S,np.array(d)))
    allx=np.concatenate([a[0] for a in pts]); ally=np.concatenate([a[1] for a in pts])
    if origin is None: origin=(-allx.min()+10,-ally.min()+10)
    if W is None: W=int(allx.max()-allx.min()+20); H=int(ally.max()-ally.min()+20)
    img=np.zeros((H,W,3),np.uint8); img[:]=bg; zb=np.full((H,W),-1e9)
    for p,(sx,sy,d) in zip(polys,pts):
        sx=sx+origin[0]; sy=sy+origin[1]
        q=np.array(p['P'],float)
        # lighting
        sh=1.0
        if len(q)>=3:
            n=np.cross(q[1]-q[0],q[2]-q[0]); 
            for k in range(3,len(q)): n=n+np.cross(q[k-1]-q[0],q[k]-q[0])
            L=np.linalg.norm(n)
            if L>0: n=n/L; sh=0.55+0.45*abs(n@np.array([0.3,0.4,0.85])/np.linalg.norm([0.3,0.4,0.85]))
        uv=p['uv']; col=PAL[p['col']].astype(float)
        for k in range(1,len(q)-1):
            tri=[0,k,k+1]
            X=sx[tri];Y=sy[tri];Z=d[tri]
            x0=int(max(0,np.floor(X.min())));x1=int(min(W-1,np.ceil(X.max())));y0=int(max(0,np.floor(Y.min())));y1=int(min(H-1,np.ceil(Y.max())))
            if x1<x0 or y1<y0: continue
            den=(Y[1]-Y[2])*(X[0]-X[2])+(X[2]-X[1])*(Y[0]-Y[2])
            if abs(den)<1e-9: continue
            gx,gy=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
            a=((Y[1]-Y[2])*(gx-X[2])+(X[2]-X[1])*(gy-Y[2]))/den
            b=((Y[2]-Y[0])*(gx-X[2])+(X[0]-X[2])*(gy-Y[2]))/den
            c=1-a-b; m=(a>=-1e-3)&(b>=-1e-3)&(c>=-1e-3)
            z=a*Z[0]+b*Z[1]+c*Z[2]
            sub=zb[y0:y1+1,x0:x1+1]; m&=z>=sub-1e-6
            if not m.any(): continue
            cl=np.empty(gx.shape+(3,)); cl[:]=col
            if uv:
                U=np.array([uv[i][0] for i in tri],float);V=np.array([uv[i][1] for i in tri],float)
                u=np.clip((a*U[0]+b*U[1]+c*U[2]).astype(int),0,pic.shape[1]-1); v=np.clip((a*V[0]+b*V[1]+c*V[2]).astype(int),0,pic.shape[0]-1)
                t=pic[v,u]; tm=t!=255
                cl[tm]=PAL[t[tm]]
                if p['col']==0: m&=tm
            if light: cl=cl*sh
            sub[m]=z[m]; img[y0:y1+1,x0:x1+1][m]=np.clip(cl[m],0,255)
    im=Image.fromarray(img)
    if edges:
        from PIL import ImageDraw
        dr=ImageDraw.Draw(im)
        for (sx,sy,d) in pts: dr.polygon(list(zip(sx+origin[0],sy+origin[1])),outline=(0,0,0))
    return im,origin
if __name__=='__main__':
    polys=json.load(open(sys.argv[1])); pic=loadpic(sys.argv[2])
    ims=[render(polys,pic,v,S=6)[0] for v in sys.argv[4].split(',')]
    W=sum(i.width for i in ims)+10*len(ims); H=max(i.height for i in ims)
    out=Image.new('RGB',(W,H),'white'); x=0
    for i in ims: out.paste(i,(x,0)); x+=i.width+10
    out.save(sys.argv[3])
