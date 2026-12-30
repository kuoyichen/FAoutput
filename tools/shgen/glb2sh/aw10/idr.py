import sys, numpy as np, math
sys.path.insert(0,'/tmp/aw')
from flist import faces
from tview import load_pic
from PIL import Image, ImageDraw
def idrender(sh, pic, yaw, pitch, dist, size, scale, crop=None, out='id.png', label=None):
    F,V=faces(sh); T,pal=load_pic(pic)
    y,pt=math.radians(yaw),math.radians(pitch)
    fw=np.array([math.sin(y)*math.cos(pt),math.sin(pt),math.cos(y)*math.cos(pt)]); eye=dist*fw
    bz=-fw; up=np.array([0,1.,0]); bx=np.cross(up,bz); bx/=np.linalg.norm(bx); by=np.cross(bz,bx)
    Z=np.full((size,size),1e9); ID=np.full((size,size),-1); f=size*0.9/2/scale*dist
    proj=lambda P:(lambda R:(size/2+f*(R@bx)/(R@bz), size/2-f*(R@by)/(R@bz), R@bz))(P-eye)
    for fi,fc in enumerate(F):
        P=fc['P'][:,[0,2,1]]; nn=fc['n'][[0,2,1]]
        if (eye-P.mean(0))@nn<0: continue
        sx,sy,z=proj(P)
        for t in range(1,len(P)-1):
            tri=[0,t,t+1]; X=sx[tri];Y=sy[tri];ZZ=z[tri]
            x0,x1=int(max(0,X.min())),int(min(size-1,X.max()))+1; y0,y1=int(max(0,Y.min())),int(min(size-1,Y.max()))+1
            if x1<=x0 or y1<=y0: continue
            gx,gy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
            den=(Y[1]-Y[2])*(X[0]-X[2])+(X[2]-X[1])*(Y[0]-Y[2])
            if abs(den)<1e-9: continue
            a=((Y[1]-Y[2])*(gx-X[2])+(X[2]-X[1])*(gy-Y[2]))/den; b=((Y[2]-Y[0])*(gx-X[2])+(X[0]-X[2])*(gy-Y[2]))/den; cc=1-a-b
            ins=(a>=0)&(b>=0)&(cc>=0); zz=a*ZZ[0]+b*ZZ[1]+cc*ZZ[2]
            sub=Z[y0:y1,x0:x1]; upd=ins&(zz<sub); sub[upd]=zz[upd]; ID[y0:y1,x0:x1][upd]=fi
    rng=np.random.RandomState(1); C=rng.randint(40,255,(len(F)+1,3)); img=C[ID]; img[ID<0]=255
    im=Image.fromarray(img.astype(np.uint8)); dr=ImageDraw.Draw(im)
    for fi in np.unique(ID[ID>=0]):
        ys,xs=np.nonzero(ID==fi)
        if len(xs)<40: continue
        if label and not label(F[fi]): continue
        dr.text((xs.mean()-8,ys.mean()-5),hex(F[fi]['at']),fill=(0,0,0))
    im.save(out); return F,ID
