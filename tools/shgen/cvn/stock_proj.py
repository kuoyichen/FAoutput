#!/usr/bin/env python3
"""Project the factory NIMZ.SH textured faces (with the factory _NIMZ.PIC) to orthographic views, so the new NIMZ can
reuse the stock deck and side textures (Kuoyi 2026-12-20: "use the original Nimitz deck and side textures directly").
Writes ref/stock_top.png (rows f -310.. step 0.5, cols X -140.. step 0.5) and ref/stock_stbd.png / stock_port.png
(rows z 66 -> -2 step 0.5, cols f -310.. step 0.5) and <pre>_aft.png (rows z 66 -> -2, cols X -140.. step 0.5, seen from astern) as palette-index PNGs (index 255 = no face).
usage: python3 stock_proj.py ../../../SH/NIMZ.SH"""
import json, sys, os, subprocess, tempfile, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'ww2cv'), HERE]
import nimz_pic as NP
S = NP.stock_fa()
def load_pic_fa(path):
    import struct
    b = open(path, 'rb').read()
    w, h = struct.unpack_from('<II', b, 2); ro, rs = struct.unpack_from('<II', b, 0x22)
    offs = struct.unpack_from('<%dI' % h, b, ro)
    return np.array([np.frombuffer(b[o:o + w], np.uint8) for o in offs])[::-1]
F = None
RF = (-310, 515)
def normal(P):
    P=np.array(P,float); n=np.zeros(3)
    for k in range(len(P)): n+=np.cross(P[k],P[(k+1)%len(P)])
    return n/ (np.linalg.norm(n)+1e-9)
def project(view, res=0.5):
    """view 'top': axes (X,f) looking down; 'stbd': (f,z) looking from +x; 'port': (f,z) from -x"""
    if view=='top': ax=(0,1); dax=2; sgn=1; rng=((-140,130),RF)
    elif view=='stbd': ax=(1,2); dax=0; sgn=1; rng=(RF,(-2,66))
    elif view=='aft': ax=(0,2); dax=1; sgn=-1; rng=((-140,130),(-2,66))
    else: ax=(1,2); dax=0; sgn=-1; rng=(RF,(-2,66))
    W=int((rng[0][1]-rng[0][0])/res); H=int((rng[1][1]-rng[1][0])/res)
    img=np.full((H,W),255,np.uint8); dep=np.full((H,W),-1e9)
    for f in F:
        if not f['uv'] or any(p is None for p in f['pts']): continue
        P=np.array(f['pts'],float); n=normal(P)
        # orientation-agnostic: use face facing toward viewer (either winding)
        if abs(n[dax])<0.25: continue
        UV=np.array(f['uv'],float)
        for t in range(1,len(P)-1):
            tri=P[[0,t,t+1]]; tuv=UV[[0,t,t+1]]
            a=(tri[:,ax[0]]-rng[0][0])/res; b=(tri[:,ax[1]]-rng[1][0])/res
            x0,x1=int(max(0,np.floor(a.min()))),int(min(W-1,np.ceil(a.max()))); y0,y1=int(max(0,np.floor(b.min()))),int(min(H-1,np.ceil(b.max())))
            if x1<x0 or y1<y0: continue
            yy,xx=np.mgrid[y0:y1+1,x0:x1+1]+0.5
            d=(a[1]-a[0])*(b[2]-b[0])-(a[2]-a[0])*(b[1]-b[0])
            if abs(d)<1e-9: continue
            l1=((xx-a[0])*(b[2]-b[0])-(a[2]-a[0])*(yy-b[0]))/d; l2=((a[1]-a[0])*(yy-b[0])-(xx-a[0])*(b[1]-b[0]))/d; l0=1-l1-l2
            m=(l0>=-1e-3)&(l1>=-1e-3)&(l2>=-1e-3)
            if not m.any(): continue
            dd=(l0*tri[0,dax]+l1*tri[1,dax]+l2*tri[2,dax])*sgn
            u=(l0*tuv[0,0]+l1*tuv[1,0]+l2*tuv[2,0]); v=(l0*tuv[0,1]+l1*tuv[1,1]+l2*tuv[2,1])
            yi=(yy[m]-0.5).astype(int); xi=(xx[m]-0.5).astype(int)
            ok=dd[m]>dep[yi,xi]
            yi,xi=yi[ok],xi[ok]
            uu=np.clip(u[m][ok].astype(int),0,255); vv=np.clip(v[m][ok].astype(int),0,S.shape[0]-1)
            img[yi,xi]=S[vv,uu]; dep[yi,xi]=dd[m][ok]
    return img, rng, res
def save_idx(img, path):
    from PIL import Image
    im = Image.fromarray(img, 'P'); im.putpalette(bytes(range(256)) * 3); im.save(path)

def load_idx(path):
    from PIL import Image
    return np.array(Image.open(path))

if __name__ == '__main__':
    # python3 stock_proj.py SH [PIC prefix]   e.g.  ../../../SH/KITT.SH ../../../PIC/_KITT.PIC kitt
    tmp = tempfile.mktemp(suffix='.json')
    subprocess.check_call(['node', os.path.join(HERE, 'stock_faces.cjs'), sys.argv[1], tmp])
    F = json.load(open(tmp)); os.remove(tmp)
    pre = 'stock'
    if len(sys.argv) > 3:
        S = load_pic_fa(sys.argv[2]); pre = sys.argv[3]
    fs_ = [p[1] for f in F if f['uv'] for p in f['pts'] if p]
    RF = (int(min(fs_)) - 3, int(max(fs_)) + 3); print('f range', RF)
    for v in ('top', 'stbd', 'port', 'aft'):
        img, rng, res = project(v)
        if v != 'top': img = img[::-1]
        save_idx(np.ascontiguousarray(img), os.path.join(HERE, 'ref', f'{pre}_{v}.png'))
        print(v, img.shape)
