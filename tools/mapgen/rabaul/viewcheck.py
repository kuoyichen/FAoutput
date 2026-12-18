# v6 view check (Kuoyi 2026-12-18: "放物件時要用真實視野看一下"): what FA draws around each key area, 40 ft per pixel:
# ground tile texels (DAY2 palette), FA sea where a texel is transparent or a sea cell has no tile, plain-ground land
# cells, and every object's real SH top-view footprint (footprints.json) at its MM position/heading.
# Also counts footprint points of every object on the wrong surface (must be 0). out dir = argv[1]
import numpy as np, json, sys, math, os
from PIL import Image, ImageDraw
exec(open('geo.py').read()); exec(open('drawn.py').read())
exec(open('../pearl/declutter.py').read().split('NUDGE_N=')[0])
pal=np.array(json.load(open('../../mb_assets/ground/pal_DAY2.json')),np.uint8).reshape(-1,3)
dc=json.load(open('objects_dc.json')); out=sys.argv[1]; os.makedirs(out,exist_ok=True)
bad=[]
for k,v in dc.items():
    for rec in v:
        t,lo,la,h=rec[:4]; X,Z=ll2ft(lo,la); c=world_cells(t,X,Z,h,0); px,pz=(c[:,0]+0.5)*R,(c[:,1]+0.5)*R
        if k=='S': f=1-np.mean(is_drawn_sea(px,pz))
        elif t=='DOCK1.OT': f=1-np.mean(is_drawn_land(px,pz)|is_drawn_sea(px,pz))
        else: f=1-np.mean(is_drawn_land(px,pz))
        if f>0: bad.append((t,rec[4],round(f*100,1)))
print('objects on the wrong surface:',bad)
AREAS={'rabaul':(152.10,-4.36,152.30,-4.16),'lae':(146.93,-6.79,147.07,-6.68),'salamaua':(146.99,-7.10,147.10,-7.00),
       'moresby':(147.08,-9.53,147.30,-9.34),'milnebay':(150.25,-10.40,150.50,-10.25),'gona':(148.20,-8.70,148.45,-8.55),
       'gasmata':(150.26,-6.31,150.40,-6.23)}
COL={'A':(250,250,60),'B':(255,140,0),'G':(255,30,30),'U':(255,0,255),'S':(255,255,255)}
for nm,(lo0,la0,lo1,la1) in AREAS.items():
    X0,Z0=ll2ft(lo0,la0); X1,Z1=ll2ft(lo1,la1); S=40.0
    W=int((X1-X0)/S); Hh=int((Z1-Z0)/S)
    xs=X0+(np.arange(W)+0.5)*S; zs=Z1-(np.arange(Hh)+0.5)*S; XX,ZZ=np.meshgrid(xs,zs)
    t=texel(XX,ZZ).reshape(XX.shape); lcm=landcell_at(XX,ZZ).reshape(XX.shape)
    rgb=pal[np.clip(t,0,255)].astype(np.uint8)
    rgb[(t==255)|((t<0)&~lcm)]=(38,70,120)            # FA sea
    rgb[(t<0)&lcm]=(70,110,60)
    I=Image.fromarray(rgb); D=ImageDraw.Draw(I)
    for k,v in dc.items():
        for rec in v:
            ty,lo,la,h=rec[:4]
            if not(lo0<=lo<=lo1 and la0<=la<=la1): continue
            X,Z=ll2ft(lo,la); c=world_cells(ty,X,Z,h,0)
            for cx,cz in c:
                u=((cx+0.5)*R-X0)/S; w=(Z1-(cz+0.5)*R)/S; D.point((u,w),fill=COL[k])
    I=I.resize((I.width*2,I.height*2),Image.NEAREST) if I.width<900 else I
    I.save('%s/%s.png'%(out,nm)); print(nm,I.size)
