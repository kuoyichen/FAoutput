"""畫家演算法 vs z-buffer 穿透檢查（v2）：12 方位 x 3 目標，畫錯的像素標洋紅，印總數。
用法：python3 bb_zcheck.py IOWA.SH _IOWA.PIC out.png   （需要 scipy）"""
import sys, os, math, numpy as np
ARGS = sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.argv = ['x']
from bb_test import *
def render_z(faces, pal, eye, target, W=900, H=420, fov=0.45):
    eye = np.array(eye, float); tgt = np.array(target, float)
    fwd = tgt - eye; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    F = W / 2 / np.tan(fov / 2)
    img = np.zeros((H, W), np.int32) - 1; zb = np.full((H, W), 1e9); idimg=np.zeros((H,W),np.int32)-1
    pimg = np.zeros((H, W), np.int32) - 1; pd = np.full((H, W), 1e9)
    yy, xx = np.mgrid[0:H, 0:W]
    for fi,(P, col, nrm, pt, fl, uv) in enumerate(faces):
        if fl & 0x40 and nrm is not None and np.dot(nrm, eye - pt) <= 0: continue
        Q = P - eye; z = Q @ fwd
        if (z < 1).any(): continue
        sx = W/2 + (Q @ right)/z*F; sy = H/2 - (Q @ up)/z*F
        for k in range(1, len(P)-1):
            tri=[0,k,k+1]
            x0,x1=int(max(0,np.floor(sx[tri].min()))),int(min(W-1,np.ceil(sx[tri].max())))
            y0,y1=int(max(0,np.floor(sy[tri].min()))),int(min(H-1,np.ceil(sy[tri].max())))
            if x1<x0 or y1<y0: continue
            ax,ay=sx[0],sy[0]; bx,by=sx[k],sy[k]; cx,cy=sx[k+1],sy[k+1]
            den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(den)<1e-9: continue
            X=xx[y0:y1+1,x0:x1+1]+0.5; Y=yy[y0:y1+1,x0:x1+1]+0.5
            w0=((by-cy)*(X-cx)+(cx-bx)*(Y-cy))/den; w1=((cy-ay)*(X-cx)+(ax-cx)*(Y-cy))/den; w2=1-w0-w1
            m=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)
            iz=w0/z[0]+w1/z[k]+w2/z[k+1]; d=1/np.maximum(iz,1e-9)
            pimg[y0:y1+1,x0:x1+1][m]=fi; pd[y0:y1+1,x0:x1+1][m]=d[m]
            reg=zb[y0:y1+1,x0:x1+1]; mm=m&(d<reg-0.3)
            reg[mm]=d[mm]; idimg[y0:y1+1,x0:x1+1][mm]=fi
    global LAST; LAST=(pimg,idimg)
    return pd, zb
def check(path, pic, out, n=12, el=20, dist=900, trained=True):
    d=open(path,'rb').read(); sim=Sim(d)
    tex=sh_view.load_tex(pic); pal=sh_view.load_pal(REPO+'/PIC/PALETTE.PAL')
    sim.obj(1,0,0,0,0,tgt=0); sim.obj(2,0,0,0,0,hp=0); sim.cur=1; sim.now=1000
    if trained:
        sim.obj(2,30000*math.sin(math.radians(-70)),0,30000*math.cos(math.radians(-70)),0,hp=50); sim.obj(1,0,0,0,0,tgt=2)
        for st in range(200): sim.now=2000+st*64; interp(sim,0x8c,(900,-1100,500))
    ims=[]; tot=0
    for k in range(n):
        a=math.radians(360*k/n+10); e=math.radians(el)
        eye=(dist*math.cos(e)*math.sin(a), dist*math.cos(e)*math.cos(a), dist*math.sin(e)+20)
        for tgt in ((0,170,40),(0,0,40),(0,-170,40)):
            F=interp(sim,0x8c,eye)
            p,z=render_z(F,pal,eye,tgt)
            bad=(p>z+3)&(z<1e8)
            # ignore 1-2 px edges
            from scipy.ndimage import binary_opening
            bad=binary_opening(bad,iterations=1)
            nb=bad.sum(); tot+=nb
            im=np.array(render_faces(F,tex,pal,eye,tgt,W=900,H=420,fov=0.45))
            im[bad]=(255,0,255)
            ims.append((nb,Image.fromarray(im),eye,tgt))
    ims.sort(key=lambda t:-t[0])
    W,H=ims[0][1].size; g=Image.new('RGB',(W*2,H*4))
    for k,(nb,im,eye,tgt) in enumerate(ims[:8]):
        ImageDraw.Draw(im).text((8,8),f'{nb}px eye {tuple(int(v) for v in eye)} tgt {tgt}',fill=(255,255,255)); g.paste(im,((k%2)*W,(k//2)*H))
    g.save(out); print('total bad px',tot,[t[0] for t in ims[:12]])
if __name__ == '__main__':
    check(*ARGS[:3])
