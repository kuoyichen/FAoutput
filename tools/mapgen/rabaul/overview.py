# overview picture: tile mosaic (DAY2 palette), sea blue, hillshade from T2, objects; args: out.png [lon0 lat0 lon1 lat1 px]
import numpy as np, json, sys
from PIL import Image, ImageDraw
exec(open('geo.py').read())
pal=np.array(json.load(open('../../mb_assets/ground/pal_DAY2.json')),np.uint8).reshape(-1,3) if True else None
IM=np.load('/tmp/rb/tiles.npy'); TM=json.load(open('/tmp/rb/tmap.json')); H=np.load('/tmp/rb/H.npy')
args=sys.argv[1:]; out=args[0]
if len(args)>1: lon0,lat0,lon1,lat1,px=map(float,args[1:6])
else: lon0,lat0=ft2ll(0,0); lon1,lat1=ft2ll(NC*CELL_FT,NC*CELL_FT); px=1600
X0,Z0=ll2ft(lon0,lat0); X1,Z1=ll2ft(lon1,lat1)
W=int(px); Hh=int(px*(Z1-Z0)/(X1-X0))
xs=X0+(np.arange(W)+0.5)*(X1-X0)/W; zs=Z1-(np.arange(Hh)+0.5)*(Z1-Z0)/Hh
XX,ZZ=np.meshgrid(xs,zs)
idx=np.full(XX.shape,255,np.uint8)
grid={}
for x,y,t,r in TM: grid[(x//4,y//4)]=(t,r)
TX=(XX//(4*CELL_FT)).astype(int); TY=(ZZ//(4*CELL_FT)).astype(int)
for (tx,ty),(t,r) in grid.items():
    m=(TX==tx)&(TY==ty)
    if not m.any(): continue
    g=np.rot90(np.flipud(IM[t]),r)            # row 0 south
    u=((XX[m]-tx*4*CELL_FT)/128).astype(int).clip(0,255); v=((ZZ[m]-ty*4*CELL_FT)/128).astype(int).clip(0,255)
    idx[m]=g[v,u]
rgb=pal[idx].astype(float) if pal.shape[0]>=256 else None
sea=idx==255; rgb[sea]=(40,80,140)
cx=(XX//CELL_FT).astype(int).clip(0,NC-1); cz=(ZZ//CELL_FT).astype(int).clip(0,NC-1)
Hf=H.astype(float); gy,gx=np.gradient(Hf); sh=np.clip(1-(gx-gy)*0.08,0.55,1.35)
rgb*=sh[cz,cx][...,None]
I=Image.fromarray(rgb.clip(0,255).astype(np.uint8)); D=ImageDraw.Draw(I)
try:
    dc=json.load(open('objects_dc.json'))
    col={'A':(255,255,0),'B':(255,120,0),'G':(255,0,0),'U':(255,0,255),'S':(255,255,255)}
    for k,v in dc.items():
        for rec in v:
            x,z=ll2ft(rec[1],rec[2]); u=(x-X0)/(X1-X0)*W; w=(Z1-z)/(Z1-Z0)*Hh
            s=1 if W/((X1-X0)/1000)<3 else 2
            D.rectangle([u-s,w-s,u+s,w+s],fill=col[k])
except Exception as e: print(e)
I.save(out)
