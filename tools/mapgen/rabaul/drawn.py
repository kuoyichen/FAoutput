# What FA actually draws at a world point (X east, Z north, ft): the ground tile texel, or the bare cell.
# texel(X,Z) -> colour index; 255 = transparent (FA sea shows), -1 = no tile (land cell: plain ground, sea cell: sea).
# is_drawn_land / is_drawn_sea use it (v6, Kuoyi 2026-12-18: check objects against the real in-game view).
import numpy as np, json
_IM=np.load('/tmp/rb/tiles.npy'); _TM=json.load(open('/tmp/rb/tmap.json')); _LC=np.load('/tmp/rb/landcell.npy')
_T={}
for x,y,t,r in _TM: _T[(x//4,y//4)]=(t,r)
_G={}
def _grid(k):
    if k not in _G:
        t,r=_T[k]; _G[k]=np.rot90(np.flipud(_IM[t]),r)
    return _G[k]
WATER=set(range(248,256))
def texel(X,Z):
    X=np.asarray(X,float).ravel(); Z=np.asarray(Z,float).ravel(); out=np.full(X.shape,-1,int)
    px=np.floor(X/128).astype(int); pz=np.floor(Z/128).astype(int)
    tx=px//256; tz=pz//256
    for k in set(zip(tx.tolist(),tz.tolist())):
        if k not in _T: continue
        m=(tx==k[0])&(tz==k[1]); G=_grid(k)
        out[m]=G[pz[m]-k[1]*256, px[m]-k[0]*256]
    return out
def landcell_at(X,Z):
    X=np.asarray(X,float).ravel(); Z=np.asarray(Z,float).ravel()
    n=_LC.shape[0]; cx=np.clip((X//8192).astype(int),0,n-1); cz=np.clip((Z//8192).astype(int),0,n-1)
    return _LC[cz,cx]
def is_drawn_land(X,Z):
    t=texel(X,Z); lcell=landcell_at(X,Z)
    return np.where(t<0, lcell, (t<248))
def is_drawn_sea(X,Z):          # FA's own sea: a sea cell with no tile texel or a transparent texel over it
    t=texel(X,Z); lcell=landcell_at(X,Z)
    return (~lcell)&((t<0)|(t==255))
