import numpy as np, struct, collections
from scipy import ndimage
exec(open('geo.py').read()); exec(open('objects.py').read())
landcell=np.load('landcell.npy'); frac=np.load('frac2.npy'); Hm=np.load('dem_vert.npy')
H=np.clip(np.round(Hm/78.03),0,255).astype(int)
H[~landcell]=0
H[frac<0.7]=np.minimum(H[frac<0.7],1)          # coastal / harbor cells stay low
H[frac<0.4]=0
# flatten 4x4 cells under every airfield / building cluster to one height
flat={}
def cell(lon,lat):
    X,Z=ll2ft(lon,lat); return int(X//CELL_FT), int(Z//CELL_FT)
pts=[(lo,la) for ot,lo,la,h,n in AIRFIELDS]+[(lo,la) for ot,lo,la,h,n in BUILD]
for lo,la in pts:
    cx,cz=cell(lo,la); key=(cx,cz)
    sl=H[cz-1:cz+3,cx-1:cx+3]; h=int(np.median(sl)); H[cz-1:cz+3,cx-1:cx+3]=h; flat[key]=h
# ramp: limit slope next to flattened pads to <=6 steps per cell (iterate)
for it in range(20):
    mx=ndimage.minimum_filter(H,3)+6
    H=np.minimum(H,np.maximum(mx,0))
np.save('H.npy',H)
def objalt(lo,la):
    cx,cz=cell(lo,la); return int(H[cz,cx])*256
# cover type per cell from landcover (coarse)
L=np.load('lc_coarse.npy'); S=8
typ=np.zeros((256,256),np.uint8); col=np.full((256,256),255,np.uint8)
col[landcell]=210
for r in range(256):
    for c in range(256):
        if not landcell[r,c]: continue
        blk=L[r*S:(r+1)*S,c*S:(c+1)*S].ravel(); blk=blk[(blk!=0)&(blk!=80)]
        if not len(blk): continue
        v=collections.Counter(blk.tolist()).most_common(1)[0][0]
        rnd=(r*7+c*13)%3
        if v==10: typ[r,c]=13+rnd%2
        elif v in (20,30) and H[r,c]<=4: typ[r,c]=10+rnd
sea=~landcell
typ[sea]=1
typ[sea&ndimage.binary_dilation(landcell)]=0
for (cx,cz) in flat: typ[cz-1:cz+3,cx-1:cx+3][landcell[cz-1:cz+3,cx-1:cx+3]]=0
hdr=bytearray(open('/home/user/FAoutput/MAP/KURILE.T2','rb').read()[:149])
hdr[4:0x54]=b'Pearl Harbor'.ljust(80,b'\0'); hdr[0x54:0x61]=b'pearl.PIC'.ljust(13,b'\0')
g=np.stack([col,typ,H.astype(np.uint8)],-1)
bt=bytearray()
for br in range(32):
    for bc in range(32):
        b=g[br*8:(br+1)*8,bc*8:(bc+1)*8]
        t=collections.Counter(b[:,:,1].ravel().tolist()).most_common(1)[0][0]
        bt+=bytes([b[0,0,0],t,0])
out=bytes(hdr)+g.tobytes()+bytes(bt)
assert len(out)==199829
open('/tmp/ph/out/PEARL.T2','wb').write(out)
print('max H',H.max(),'land cells',landcell.sum(),'flat pads',len(flat))
import json; json.dump({'%d,%d'%k:v for k,v in flat.items()},open('flat.json','w'))
