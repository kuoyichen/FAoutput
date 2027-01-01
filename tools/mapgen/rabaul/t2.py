# RAB.T2: 320x320 cells, real heights (1 step = 256 ft), pads flattened under airfields / building groups, block table.
import numpy as np, struct, collections, json, os, sys
from scipy import ndimage
exec(open('geo.py').read()); exec(open('objects.py').read())
frac=np.load('/tmp/rb/landfrac.npy'); Hm=np.load('/tmp/rb/dem_vert.npy')
# v6: stock rule (WTA.MM vs WTA.T2): land cells are (almost) all land and fully opaque; the shoreline is drawn on SEA
# cells with transparent (255) water so FA's own sea shows. Land cell = land >= RAB_LAND (0.8); airfield pad cells
# with >= 0.5 land stay land (their bits of water are painted as shore).
LANDT=float(os.environ.get('RAB_LAND','0.8'))
landcell=frac>=LANDT
FINAL=len(sys.argv)>1 and sys.argv[1]=='final'     # second pass: land mask refined by paint.py (unique tiles)
_pc=[]
for nm,lo,la,h,L_,nat in FIELDS:
    X,Z=ll2ft(lo,la); cx,cz=int(X//CELL_FT),int(Z//CELL_FT)
    for dz in range(-1,3):
        for dx in range(-1,3):
            if frac[cz+dz,cx+dx]>=0.5: landcell[cz+dz,cx+dx]=True
lab,n=ndimage.label(~landcell)
edge=set(lab[0].tolist())|set(lab[-1].tolist())|set(lab[:,0].tolist())|set(lab[:,-1].tolist())
iso=(~landcell)&~np.isin(lab,list(edge))
print('isolated sea cells -> land:',iso.sum()); landcell|=iso
if FINAL: landcell=np.load('/tmp/rb/landcell_paint.npy')
np.save('/tmp/rb/landcell.npy',landcell)
H=np.clip(np.round(Hm/78.03),0,255).astype(int)
H[~landcell]=0
flat={}
def cell(lon,lat):
    X,Z=ll2ft(lon,lat); return int(X//CELL_FT), int(Z//CELL_FT)
pts=[(lo,la) for nm,lo,la,h,L,nat in FIELDS]+[(152.1650,-4.1990),(147.1520,-9.4780)]
for lo,la in pts:
    cx,cz=cell(lo,la)
    sl=H[cz-1:cz+3,cx-1:cx+3]; h=int(np.median(sl[landcell[cz-1:cz+3,cx-1:cx+3]])) if landcell[cz-1:cz+3,cx-1:cx+3].any() else 0
    H[cz-1:cz+3,cx-1:cx+3]=np.where(landcell[cz-1:cz+3,cx-1:cx+3],h,0); flat['%d,%d'%(cx,cz)]=h
# ramp: slope next to pads <= 6 steps per cell
for it in range(30):
    H=np.minimum(H,ndimage.minimum_filter(H,3)+6)
for k,h in flat.items():
    cx,cz=map(int,k.split(',')); H[cz-1:cz+3,cx-1:cx+3]=np.where(landcell[cz-1:cz+3,cx-1:cx+3],h,0)
# v6 (Kuoyi 2026-12-18: "地形升高四倍"): heights x4 (RAB_HX); land cells touching a sea cell stay <= 2 steps (512 ft).
HX=int(os.environ.get('RAB_HX','4'))
H=H*HX
coast=landcell&ndimage.binary_dilation(~landcell,np.ones((3,3)))
H[coast]=np.minimum(H[coast],2); H[~landcell]=0
for it in range(40): H=np.where(landcell,np.minimum(H,ndimage.minimum_filter(H,3)+12),0)   # <= 12 steps per cell
for k,h in flat.items():
    cx,cz=map(int,k.split(',')); H[cz-1:cz+3,cx-1:cx+3]=np.where(landcell[cz-1:cz+3,cx-1:cx+3],h*HX,0)
flat={k:v*HX for k,v in flat.items()}
H=np.clip(H,0,255)
# v8 (Kuoyi 2026-12-18, Salamaua tent floating): airfield plateaus from plateau.py (after declutter) -- every T2 vertex
# under the runway and the field's objects gets ONE height (0 at the coast); neighbours ramp to it.
PL='/tmp/rb/plateau.json'
if FINAL and os.path.exists(PL):
    pls=json.load(open(PL))
    for it in range(4):
        for p in pls:
            for r,c in p['v']: H[r,c]=p['h']
        for it2 in range(40): H=np.where(landcell,np.minimum(H,ndimage.minimum_filter(H,3)+12),0)
    for p in pls:
        for r,c in p['v']: H[r,c]=p['h']
    print('plateaus',len(pls),'vertices',sum(len(p['v']) for p in pls))
np.save('/tmp/rb/H.npy',H); json.dump(flat,open('/tmp/rb/flat.json','w'))
# ground cover type per cell (coarse WorldCover): forest -> trees 13/14, low grass -> palms 10-12
L=np.load('/tmp/rb/lc_coarse.npy'); S=8
typ=np.zeros((NC,NC),np.uint8); col=np.full((NC,NC),255,np.uint8)
col[landcell]=210
B=L.reshape(NC,S,NC,S).transpose(0,2,1,3).reshape(NC,NC,S*S)
for r in range(NC):
    for c in range(NC):
        if not landcell[r,c]: continue
        blk=B[r,c]; blk=blk[(blk!=0)&(blk!=80)]
        if not len(blk): continue
        v=collections.Counter(blk.tolist()).most_common(1)[0][0]
        rnd=(r*7+c*13)%3
        if v==10: typ[r,c]=13+rnd%2
        elif v in (20,30,95) and H[r,c]<=4: typ[r,c]=10+rnd
sea=~landcell
typ[sea]=1
typ[sea&ndimage.binary_dilation(landcell)]=0
for k in flat:
    cx,cz=map(int,k.split(',')); typ[cz-1:cz+3,cx-1:cx+3][landcell[cz-1:cz+3,cx-1:cx+3]]=0
hdr=bytearray(open('/home/user/FAoutput/MAP/KURILE.T2','rb').read()[:149])
hdr[4:0x54]=b'Rabaul 1942'.ljust(80,b'\0'); hdr[0x54:0x61]=b'rab.PIC'.ljust(13,b'\0')
ext=NC<<21
struct.pack_into('<3i',hdr,0x61,ext,0,ext)
NB=NC//8
struct.pack_into('<5I',hdr,0x7D,NB,NB,149+NC*NC*3,NC,NC)
g=np.stack([col,typ,H.astype(np.uint8)],-1)
bt=bytearray()
for br in range(NB):
    for bc in range(NB):
        b=g[br*8:(br+1)*8,bc*8:(bc+1)*8]
        t=collections.Counter(b[:,:,1].ravel().tolist()).most_common(1)[0][0]
        bt+=bytes([b[0,0,0],t,0])
out=bytes(hdr)+g.tobytes()+bytes(bt)
assert len(out)==149+NC*NC*3+NB*NB*3
open('/tmp/rb/out/RAB.T2','wb').write(out)
print('max H',H.max(),'land cells',landcell.sum(),'pads',len(flat),'bytes',len(out))
