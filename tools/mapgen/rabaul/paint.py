# Ground tiles for RAB (numbered tiles RAB0..RABn.PIC, at most 300; tmap X Y TILE ROT).
#  - unique tiles painted from ESA WorldCover 10 m (read at 40 m) around the 1942 key areas (Rabaul, Lae, Salamaua,
#    Port Moresby, Milne Bay, Buna-Gona, Gasmata, Wau/Bulolo, Kokoda ...), inland water + beaches painted,
#    modern built-up outside the 1942 towns -> grass/plantation;
#  - generic all-land tiles (rainforest, kunai grass savanna, mixed, swamp) reused with random rotation;
#  - coast tiles elsewhere = one tile per 4x4 land/sea cell pattern (shared through the 4 rotations), smooth shore.
# Rotation rule (skill/FA_map.MD): a tile PIC (row 0 north) placed with ROT r covers the cell grid (row 0 south) as
# np.rot90(np.flipud(img), r).
import numpy as np, json, os
from scipy import ndimage
exec(open('geo.py').read())
OUT='/tmp/rb/out'; os.makedirs(OUT+'/tiles', exist_ok=True)
wc_load(4)
NT=NC//4
def rd(n):
    b=open('/tmp/fa1/%s.PIC'%n,'rb').read(); return np.frombuffer(b[64:64+65536],np.uint8).reshape(256,256)
def remap(a,lut): return np.array(lut,np.uint8)[np.clip(a.astype(int)-192,0,len(lut)-1)]
# DAY2.LAY ramp: 192-197 greens light->dark, 198 white, 199-207 sand->dark brown, 208-216 teal, 217-223 blue-teal
MAT={'forest':remap(rd('WTA33'),[193,194,195,196,197,197]),      # tropical rainforest: dark greens
     'shrub':remap(rd('WTA32'),[193,193,194,195,196,197]),
     'grass':remap(rd('WTA30'),[192,192,192,192,193,194]),       # kunai grass / savanna: light greens
     'crop':remap(rd('WTA51'),[193,193,194,194,195,195,195,195,194,194,194,194,194,194,194,194]),  # coconut plantations
     'wet':remap(rd('WTA30'),[195,196,196,197,197,197]),         # mangrove / swamp forest
     'bare':remap(rd('WTA31'),[201,201,202,202,203,203])}
_c=np.arange(256,dtype=np.uint8); _c[196:208]=[195,196,200,200,201,201,202,202,203,203,204,204]
MAT['city']=_c[rd('WTA1')]
# 1942 settlements (lon, lat, radius km); modern built-up elsewhere becomes grass
ZONES=[(152.163,-4.199,1.2),(152.27,-4.35,0.5),(147.005,-6.735,0.5),(147.065,-7.040,0.3),(147.150,-9.477,0.9),
       (145.80,-5.22,0.5),(146.72,-7.335,0.4),(146.65,-7.205,0.4),(150.66,-10.61,0.3)]
def landcover(lon,lat):
    c=lc(lon,lat); urb=c==50
    if urb.any():
        keep=np.zeros_like(urb)
        for lo,la,r in ZONES: keep|=np.sqrt(((lon-lo)*MLON/1000)**2+((lat-la)*MLAT/1000)**2)<r
        c[urb&~keep]=30
    return c
landcell=np.load('/tmp/rb/landcell.npy'); L=np.load('/tmp/rb/lc_coarse.npy'); S=8
rng=np.random.default_rng(11)
def world_grid(tx,ty):
    gy=(NC*64-1-(ty*256+np.arange(256)))%256; gx=(tx*256+np.arange(256))%256
    return np.meshgrid(gy,gx,indexing='ij')
# ---------------------------------------------------------------- classify tiles
SITES=[(152.17,-4.25,3.0),(147.00,-6.73,2.0),(147.05,-7.05,1.2),(147.20,-9.42,2.5),(150.40,-10.33,2.0),(148.35,-8.65,1.5),
       (150.33,-6.27,1.0),(146.70,-7.28,1.2),(147.73,-8.88,0.8),(146.89,-9.04,0.8),(147.85,-6.57,1.0),(145.80,-5.22,1.0),
       (148.45,-5.45,0.8)]
tiles={}
pri=[]
for ty in range(NT):
    for tx in range(NT):
        cells=landcell[ty*4:ty*4+4,tx*4:tx*4+4]
        blk=L[ty*32:(ty+1)*32,tx*32:(tx+1)*32]
        if not cells.any() and not is_land(blk).any(): continue
        if not cells.any(): continue          # a few land pixels in sea cells: nothing to draw on
        Xc,Zc=(tx*4+2)*CELL_FT,(ty*4+2)*CELL_FT; lo,la=ft2ll(Xc,Zc)
        d=min(np.hypot((lo-a)*MLON,(la-b)*MLAT)/10000/r for a,b,r in SITES)
        tiles[(tx,ty)]=cells
        pri.append((d,tx,ty))
pri.sort()
BUDGET=int(os.environ.get("RAB_TILES","298"))   # tile count budget (<=300)
GEN=['forest','forest2','grass','mix','wet']
def pattern_key(c):
    return min(np.rot90(c,r).tobytes() for r in range(4))
def need(U):
    pats=set()
    for (tx,ty),c in tiles.items():
        if (tx,ty) in U or c.all(): continue
        pats.add(pattern_key(c))
    return len(GEN)+len(U)+len(pats)
U=set(); 
for d,tx,ty in pri:
    U2=U|{(tx,ty)}
    n2=need(U2)
    if n2>BUDGET: continue
    U=U2
    if n2==BUDGET: break
print('unique',len(U),'total tiles',need(U))
# ---------------------------------------------------------------- paint
def paint_unique(tx,ty):
    j=np.arange(256); i=np.arange(256)
    Xp=tx*4*CELL_FT+(j+0.5)*128.0; Zp=ty*4*CELL_FT+(255-i+0.5)*128.0
    XX,ZZ=np.meshgrid(Xp,Zp); lo,la=ft2ll(XX,ZZ)
    cl=landcover(lo,la); land=is_land(cl)
    vals=np.array([10,20,30,40,50,60,90,95,100]); cnt=np.stack([ndimage.uniform_filter((cl==v).astype(float),3) for v in vals])
    cl=np.where(land,vals[cnt.argmax(0)],0).astype(np.uint8)
    GY,GX=world_grid(tx,ty); img=np.full((256,256),255,np.uint8)
    def put(mask,mat,dx=0,dy=0):
        m=MAT[mat]; img[mask]=m[(GY[mask]+dy)%256,(GX[mask]+dx)%256]
    put(land&(cl==10),'forest'); put(land&(cl==20),'shrub',37,91); put(land&((cl==30)|(cl==100)),'grass',101,13)
    put(land&(cl==40),'crop'); put(land&(cl==50),'city'); put(land&(cl==60),'bare',55,77); put(land&((cl==90)|(cl==95)),'wet',3,140)
    cellrow=ty*4+(255-i)//64; cellcol=tx*4+j//64
    CR,CC=np.meshgrid(cellrow,cellcol,indexing='ij'); lc_=landcell[CR,CC]
    water=~land
    img[water&lc_]=rng.choice([249,250,250,250,251],size=(water&lc_).sum())
    near=water&lc_&ndimage.binary_dilation(land,iterations=2)
    img[near]=rng.choice([248,249,249,250],size=near.sum())
    ring=land&ndimage.binary_dilation(water)&(cl!=50)&(cl!=90)&(cl!=95)
    img[ring]=rng.choice([199,199,200,200,201],size=ring.sum())
    return img
def blotch(seed,scale,frac):
    r=np.random.default_rng(seed); n=ndimage.gaussian_filter(r.random((256,256)),scale,mode='wrap')
    return n>np.quantile(n,1-frac)
def generic(kind):
    GY,GX=np.meshgrid(np.arange(256),np.arange(256),indexing='ij')
    f=MAT['forest']; g=MAT['grass']
    if kind=='forest': return f.copy()
    if kind=='forest2': m=blotch(1,10,0.15); return np.where(m,MAT['shrub'],f)
    if kind=='grass': m=blotch(2,8,0.25); return np.where(m,f,g)
    if kind=='mix': m=blotch(3,12,0.5); return np.where(m,f,g)
    if kind=='wet': m=blotch(4,6,0.35); return np.where(m,f,MAT['wet'])
def pattern_img(C):
    # C = 4x4 land cells, row 0 south. Image row 0 north -> cell mask flipud(C).
    m=np.flipud(C).astype(float)
    big=np.kron(m,np.ones((64,64)))
    pad=np.pad(big,48,mode='edge'); s=ndimage.gaussian_filter(pad,22)[48:-48,48:-48]
    land=s>0.5
    img=np.where(land,MAT['forest'],255).astype(np.uint8)
    seacell=big<0.5
    img[(~land)&(~seacell)]=250
    ring=land&ndimage.binary_dilation(~land,iterations=2)
    img[ring]=rng.choice([199,199,200,200,201],size=ring.sum())
    return img
IM=[]; tmap=[]
gidx={}
for k in GEN: gidx[k]=len(IM); IM.append(generic(k))
pidx={}
def gen_kind(tx,ty):
    b=L[ty*32:(ty+1)*32,tx*32:(tx+1)*32]; b=b[is_land(b)]
    if not len(b): return 'forest'
    fo=(b==10).mean(); gr=np.isin(b,[20,30,40,50,60,100]).mean(); we=np.isin(b,[90,95]).mean()
    if we>0.35: return 'wet'
    if fo>0.8: return 'forest' if (tx*7+ty*3)%3 else 'forest2'
    if gr>0.6: return 'grass'
    return 'mix'
for (tx,ty),c in sorted(tiles.items()):
    if (tx,ty) in U:
        tmap.append((tx*4,ty*4,len(IM),0)); IM.append(paint_unique(tx,ty))
    elif c.all():
        tmap.append((tx*4,ty*4,gidx[gen_kind(tx,ty)],int(rng.integers(4))))
    else:
        key=pattern_key(c)
        if key not in pidx:
            C=c.copy(); pidx[key]=(len(IM),C); IM.append(pattern_img(C))
        i,C=pidx[key]
        r=[r for r in range(4) if (np.rot90(C,r)==c).all()][0]
        tmap.append((tx*4,ty*4,i,r))
print('tiles',len(IM),'tmap',len(tmap))
np.save('/tmp/rb/tiles.npy',np.array(IM)); json.dump(tmap,open('/tmp/rb/tmap.json','w'))
json.dump(sorted([list(t) for t in U]),open('/tmp/rb/unique.json','w'))
