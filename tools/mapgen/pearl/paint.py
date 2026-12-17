import numpy as np, struct, glob, os
from scipy import ndimage
exec(open('geo.py').read())
exec(open('objects.py').read())
OUT='/tmp/ph/out'; os.makedirs(OUT+'/tiles', exist_ok=True)
wc_load(2)
def rd(n):
    b=open('/tmp/fa1/%s.PIC'%n,'rb').read(); return np.frombuffer(b[64:64+65536],np.uint8).reshape(256,256)
MAT={'forest':rd('WTA33'),'grass':rd('WTA30'),'shrub':rd('WTA32'),'crop':np.concatenate([rd('WTA51')[:128],rd('WTA52')[:128]]),'city':rd('WTA1'),'bare':rd('WTA31')}
def sh(a,base): return (base+(a.astype(int)-192)).clip(192,207).astype(np.uint8)
MAT['forest']=sh(MAT['forest'],199); MAT['shrub']=sh(MAT['shrub'],201); MAT['grass']=sh(MAT['grass'],202); MAT['bare']=sh(MAT['bare'],193)
MAT['wet']=sh(rd('WTA30'),200)
MAT['crop']=(196+np.round((MAT['crop'].astype(int)-192)*11/12)).clip(192,207).astype(np.uint8)
# shore index distribution from stock coast tiles
sh=[]
for n in ['WTA10','WTA11','WTA12','WTA13','WTA14','WTA45','WTA46','WTA47','WTA48','WTA49']:
    a=rd(n); sea=a==255; ring=ndimage.binary_dilation(sea)&~sea; sh+=a[ring].tolist()
sh=np.array(sh); print('shore', np.unique(sh,return_counts=True))
SHORE=sh
# 1941 town zones (lon, lat, radius km): modern built-up elsewhere -> cane/pineapple fields
ZONES=[(-157.855,21.305,4.5),(-157.830,21.280,2.0),(-157.945,21.345,2.6),(-157.960,21.364,1.4),(-157.972,21.386,1.0),
       (-158.050,21.490,2.6),(-157.770,21.445,1.5),(-157.740,21.395,1.0),(-155.090,19.720,2.0),(-159.370,21.975,1.5),
       (-156.480,20.890,2.0),(-156.680,20.875,1.0),(-158.050,21.323,0.8)]
def landcover(lon,lat):
    c=lc(lon,lat)
    # modern reef runway / airport fill off Honolulu -> sea
    reef=(lat<21.3140)&(lon>-157.965)&(lon<-157.900)
    c[reef&is_land(c)]=80
    urb=c==50
    if urb.any():
        keep=np.zeros_like(urb)
        nz=0.25*np.sin(lon*2300.0)*np.cos(lat*2700.0)+0.15*np.sin((lon+lat)*5100.0)
        for lo,la,r in ZONES:
            keep|=np.sqrt(((lon-lo)*MLON/1000)**2+((lat-la)*MLAT/1000)**2)<r*(1+nz)
        c[urb&~keep]=40
    return c
frac=np.load('landfrac.npy')
# recompute cell land fraction with the 1941 fixes (reef runway)
S=8; cc=(np.arange(256*S)+0.5)*CELL_FT/S; X,Z=np.meshgrid(cc,cc); lo,la=ft2ll(X,Z)
Lc=landcover(lo,la); frac=is_land(Lc).reshape(256,S,256,S).mean(axis=(1,3))
landcell=frac>=0.5
lab,n=ndimage.label(~landcell)
edge=set(lab[0].tolist())|set(lab[-1].tolist())|set(lab[:,0].tolist())|set(lab[:,-1].tolist())
iso=(~landcell)&~np.isin(lab,list(edge))
print('isolated sea cells -> land:',iso.sum()); landcell|=iso
np.save('landcell.npy',landcell); np.save('frac2.npy',frac)
tiles=[]
rng=np.random.default_rng(7)
for ty in range(64):
    for tx in range(64):
        if not is_land(Lc[ty*32:(ty+1)*32, tx*32:(tx+1)*32]).any(): continue
        # 2x2 supersample landcover per pixel
        j=np.arange(512); i=np.arange(512)
        Xp=tx*4*CELL_FT+(j+0.5)*64.0; Zp=ty*4*CELL_FT+(511-i+0.5)*64.0
        XX,ZZ=np.meshgrid(Xp,Zp); lo,la=ft2ll(XX,ZZ)
        c=landcover(lo,la)
        land2=is_land(c)
        land=land2.reshape(256,2,256,2).mean(axis=(1,3))>=0.5
        # class by majority among land samples
        cls=c.reshape(256,2,256,2).transpose(0,2,1,3).reshape(256,256,4)
        cl=np.zeros((256,256),np.uint8)
        for v in (10,20,30,40,50,60,90,95,100):
            cnt=(cls==v).sum(-1); m=cnt>=2; cl[m]=v
        cl[land&(cl==0)]=30
        # world pixel coords for seamless materials
        gy=(16383-(ty*256+np.arange(256)))%256; gx=(tx*256+np.arange(256))%256
        GY,GX=np.meshgrid(gy,gx,indexing='ij')
        img=np.full((256,256),255,np.uint8)
        def put(mask,mat,dx=0,dy=0):
            m=MAT[mat]; img[mask]=m[(GY[mask]+dy)%256,(GX[mask]+dx)%256]
        put(land&(cl==10),'forest'); put(land&((cl==20)|(cl==95)),'shrub',37,91); put(land&((cl==30)|(cl==100)),'grass',101,13)
        put(land&(cl==40),'crop'); put(land&(cl==50),'city'); put(land&(cl==60),'bare',55,77); put(land&(cl==90),'wet',3,140)
        # water: transparent on sea cells, painted on land cells
        cellrow=ty*4+(255-np.arange(256))//64; cellcol=tx*4+np.arange(256)//64
        CR,CC=np.meshgrid(cellrow,cellcol,indexing='ij')
        lc_=landcell[CR,CC]
        water=~land
        lake=water&lc_
        img[lake]=rng.choice([249,250,250,250,251],size=lake.sum())
        # shore ring on land next to water
        near=water&ndimage.binary_dilation(land,iterations=2)
        img[near]=rng.choice([248,249,249,250],size=near.sum())
        ring=land&ndimage.binary_dilation(water)&(cl!=50)
        img[ring]=rng.choice([217,218,219,220,221,221,222,223],size=ring.sum())
        tiles.append((tx,ty,img))
print('tiles',len(tiles))
np.save('tiles.npy',np.array([t[2] for t in tiles])); np.save('tilepos.npy',np.array([(t[0],t[1]) for t in tiles]))
