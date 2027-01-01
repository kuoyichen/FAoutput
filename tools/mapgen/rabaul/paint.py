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
        if not cells.any() and is_land(blk).mean()<0.01: continue
        Xc,Zc=(tx*4+2)*CELL_FT,(ty*4+2)*CELL_FT; lo,la=ft2ll(Xc,Zc)
        d=min(np.hypot((lo-a)*MLON,(la-b)*MLAT)/10000/r for a,b,r in SITES)
        tiles[(tx,ty)]=cells
        pri.append((d,tx,ty))
pri.sort()
BUDGET=int(os.environ.get("RAB_TILES","298"))   # tile count budget (<=300)
GEN=['forest','forest2','grass','mix','wet']
_P=np.pad(landcell,1)
def key6(tx,ty):
    # v6: 4x4 land cells + the neighbour land cells next to a sea edge cell (a 255 texel must never touch a land
    # cell, also across tile borders). Neighbours of land edge cells and the corners do not matter -> 0.
    c6=_P[ty*4:ty*4+6,tx*4:tx*4+6].copy(); own=c6[1:5,1:5]
    for k in range(4):
        if own[k,0]: c6[k+1,0]=0
        if own[k,3]: c6[k+1,5]=0
        if own[0,k]: c6[0,k+1]=0
        if own[3,k]: c6[5,k+1]=0
    for a in (0,5):
        for b in (0,5): c6[a,b]=0
    return c6
def pattern_key(c6):
    return min(np.rot90(c6,r).tobytes() for r in range(4))
def need(U):
    pats=set()
    for (tx,ty),c in tiles.items():
        if (tx,ty) in U or c.all() or not c.any(): continue
        pats.add(pattern_key(key6(tx,ty)))
    return len(GEN)+len(U)+len(pats)
U=set(); 
for d,tx,ty in pri:
    U2=U|{(tx,ty)}
    n2=need(U2)
    if n2>BUDGET: continue
    U=U2
    if n2==BUDGET: break
# v6: inside unique tiles, a cell with open-sea water in it (> 2 %) becomes a SEA cell, so the real shoreline is drawn
# on sea cells over FA's own sea (stock rule) and no sea water is ever painted inside a land cell (harbours, bays).
# t2.py final rewrites the T2 with this land mask.
_ns=dict(globals()); exec(open('objects.py').read().split('BUILD')[0],_ns); FIELDS=_ns['FIELDS']
def fine(tx,ty):
    j=np.arange(256); i=np.arange(256)
    Xp=tx*4*CELL_FT+(j+0.5)*128.0; Zp=ty*4*CELL_FT+(255-i+0.5)*128.0
    XX,ZZ=np.meshgrid(Xp,Zp); lo,la=ft2ll(XX,ZZ)
    cl=landcover(lo,la); return cl,is_land(cl)
def seawater(water,seapx):     # water connected to the tile border or to a sea cell (not an inland lake)
    wl,_=ndimage.label(water); e=np.zeros_like(water); e[0,:]=e[-1,:]=e[:,0]=e[:,-1]=True
    sc=np.unique(wl[water&(e|seapx)]); return np.isin(wl,sc[sc>0])
_FINE={}; SW=np.zeros(landcell.shape)
for tx,ty in U:
    cl,land=fine(tx,ty); _FINE[(tx,ty)]=(cl,land)
    i=np.arange(256); cr=ty*4+(255-i)//64; cc=tx*4+i//64; seapx=~landcell[cr[:,None],cc[None,:]]
    sw=seawater(~land,seapx)
    frac_sw=np.flipud(sw).reshape(4,64,4,64).mean((1,3))          # row 0 south
    sl=(slice(ty*4,ty*4+4),slice(tx*4,tx*4+4))
    landcell[sl]&=(frac_sw<=0.02); SW[sl]=frac_sw
# each airfield needs a land cell within 2,000 ft (declutter slides the strip onto it): if none, the near cell with
# the least sea water stays land (its bits of sea are painted as shore)
for f in FIELDS:
    X,Z=ll2ft(f[1],f[2]); bz=slice(int((Z-2000)//CELL_FT),int((Z+2000)//CELL_FT)+1); bx=slice(int((X-2000)//CELL_FT),int((X+2000)//CELL_FT)+1)
    if landcell[bz,bx].any(): continue
    sw=SW[bz,bx]; k=np.unravel_index(np.argmin(sw),sw.shape); landcell[bz.start+k[0],bx.start+k[1]]=True
    print('kept land cell for',f[0],'sea water %.0f%%'%(sw[k]*100))
_P=np.pad(landcell,1)
while need(U)>BUDGET:
    far=max(U,key=lambda t:[p for p in pri if (p[1],p[2])==t][0][0]); U.discard(far)
np.save('/tmp/rb/landcell.npy',landcell); np.save('/tmp/rb/landcell_paint.npy',landcell)
print('unique',len(U),'total tiles',need(U),'land cells',landcell.sum())
# ---------------------------------------------------------------- paint
def blobn(gx,gy,f,ph):        # smooth noise -1..1 (world or tile pixel coords), no per-pixel random (MDW lesson)
    return (np.sin(gx*f+ph)*np.cos(gy*f*1.3+2*ph)+np.sin((gx+gy)*f*0.7+3*ph)*0.6+np.cos((gx-gy)*f*1.7+ph)*0.4)/2.0
def sand(gx,gy): return np.where(blobn(gx,gy,0.11,1.7)>0.3,200,199).astype(np.uint8)
def lake(gx,gy): return np.where(blobn(gx,gy,0.05,0.3)>0.3,249,250).astype(np.uint8)
def paint_unique(tx,ty):
    j=np.arange(256); i=np.arange(256)
    Xp=tx*4*CELL_FT+(j+0.5)*128.0; Zp=ty*4*CELL_FT+(255-i+0.5)*128.0
    cl,land=_FINE[(tx,ty)] if (tx,ty) in _FINE else fine(tx,ty)
    vals=np.array([10,20,30,40,50,60,90,95,100]); cnt=np.stack([ndimage.uniform_filter((cl==v).astype(float),3) for v in vals])
    cl=np.where(land,vals[cnt.argmax(0)],0).astype(np.uint8)
    GY,GX=world_grid(tx,ty); img=np.full((256,256),255,np.uint8)
    def put(mask,mat,dx=0,dy=0):
        m=MAT[mat]; img[mask]=m[(GY[mask]+dy)%256,(GX[mask]+dx)%256]
    put(land&(cl==10),'forest'); put(land&(cl==20),'shrub',37,91); put(land&((cl==30)|(cl==100)),'grass',101,13)
    put(land&(cl==40),'crop'); put(land&(cl==50),'city'); put(land&(cl==60),'bare',55,77); put(land&((cl==90)|(cl==95)),'wet',3,140)
    cellrow=ty*4+(255-i)//64; cellcol=tx*4+j//64
    CR,CC=np.meshgrid(cellrow,cellcol,indexing='ij'); lc_=landcell[CR,CC]
    # land cells of the neighbour tiles, for the no-255-next-to-land rule across tile borders
    ii=np.arange(-8,264); cr2=np.clip(ty*4+(255-ii)//64,0,NC-1); cc2=np.clip(tx*4+ii//64,0,NC-1)
    LCB=landcell[cr2[:,None],cc2[None,:]]
    nearland=ndimage.binary_dilation(LCB,iterations=2)[8:264,8:264]
    # v6 (stock rule, see t2.py): land cells are all land; water drawn only on sea cells as 255 = FA's own sea.
    WX=(tx*256+j)[None,:]*np.ones((256,1)); WY=(NC*64-1-(ty*256+i))[:,None]*np.ones((1,256))
    water=~land
    seapx=~lc_
    seaw=seawater(water,seapx)
    sh=water&lc_&seaw                         # sea water reaching into a land cell: shore sand
    lk=water&lc_&~seaw                        # inland lakes / rivers (stock WTA7/8 keep 249-251 inside land)
    ring=land&ndimage.binary_dilation(water)&(cl!=50)&(cl!=90)&(cl!=95)
    img[ring]=sand(WX,WY)[ring]
    if sh.any():                              # sea bits left in a land cell: continue the nearest land texture
        _,(ri,rj)=ndimage.distance_transform_edt(~(land&~ring),return_indices=True)
        img[sh]=img[ri[sh],rj[sh]]
    img[lk]=lake(WX,WY)[lk]
    w=water&seapx
    w&=~nearland                              # never a 255 texel next to a land cell (white edge lesson)
    img[water&seapx&~w]=sand(WX,WY)[water&seapx&~w]
    img[w]=255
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
def pattern_img(C6):
    # C6 = 6x6 land cells (own 4x4 + neighbour ring), row 0 south. Image row 0 north -> cell mask flipud(C6).
    m=np.flipud(C6).astype(float)
    big6=np.kron(m,np.ones((64,64)))
    s=ndimage.gaussian_filter(big6,22)[64:320,64:320]
    nb=ndimage.binary_dilation(big6>0.5,iterations=3)[64:320,64:320]
    big=big6[64:320,64:320]
    seacell=big<0.5
    land=(~seacell)|(s>0.33)|nb                # shore inside the sea cells, 3 px land next to every land cell
    img=np.where(land,MAT['forest'],255).astype(np.uint8)
    ring=land&ndimage.binary_dilation(~land,iterations=3)
    GY,GX=np.meshgrid(np.arange(256),np.arange(256),indexing='ij')
    img[ring]=sand(GX,GY)[ring]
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
    elif not c.any():
        continue
    elif c.all():
        tmap.append((tx*4,ty*4,gidx[gen_kind(tx,ty)],int(rng.integers(4))))
    else:
        c6=key6(tx,ty); key=pattern_key(c6)
        if key not in pidx:
            pidx[key]=(len(IM),c6); IM.append(pattern_img(c6))
        i,C=pidx[key]
        r=[r for r in range(4) if (np.rot90(C,r)==c6).all()][0]
        tmap.append((tx*4,ty*4,i,r))
print('tiles',len(IM),'tmap',len(tmap))
np.save('/tmp/rb/tiles.npy',np.array(IM)); json.dump(tmap,open('/tmp/rb/tmap.json','w'))
json.dump(sorted([list(t) for t in U]),open('/tmp/rb/unique.json','w'))
