import json,sys
from PIL import Image, ImageDraw
exec(open('geo.py').read()); exec(open('objects.py').read()); exec(open('declutter.py').read())
wc_load(2)
lo0,lo1,la0,la1=-158.005,-157.925,21.325,21.395
W=1000; H=int(W*(la1-la0)/(lo1-lo0)*FT_LAT/FT_LON)
X0,Z0=ll2ft(lo0,la0); X1,Z1=ll2ft(lo1,la1); s=W/(X1-X0)
xs=np.linspace(lo0,lo1,W); ys=np.linspace(la1,la0,H)
LO,LA=np.meshgrid(xs,ys); land=is_land(lc(LO.ravel(),LA.ravel())).reshape(H,W)
im=Image.fromarray(np.where(land,200,90).astype(np.uint8)).convert('RGB'); dr=ImageDraw.Draw(im)
col={'A':(240,200,120),'B':(200,60,60),'S':(40,40,40)}
for kind,L in (('A',AIRFIELDS),('B',BUILD),('S',SHIPS)):
    for t,lo,la,h,n in L:
        X,Z=ll2ft(lo,la); c=world_cells(t,X,Z,h,0)
        for cx,cz in c:
            px=(cx*R-X0)*s; pz=H-(cz*R-Z0)*s
            if -5<px<W+5 and -5<pz<H+5: dr.rectangle((px,pz-R*s,px+R*s,pz),fill=col[kind])
        if kind=='S' and n:
            px=(X-X0)*s; pz=H-(Z-Z0)*s; dr.text((px+4,pz),n,fill=(255,255,0))
im.save(sys.argv[1])
