# Mission-editor map rab.PIC: 800x800 over the whole T2 extent, hypsometric tint + hillshade, palette of KURIL.PIC
import numpy as np
from PIL import Image
exec(open('geo.py').read()); exec(open('dem.py').read())
b=open('/home/user/FAoutput/MAP/KURIL.PIC','rb').read()
pal=np.frombuffer(b[643264:643264+384],np.uint8).reshape(128,3).astype(int)*4
wc_load(8)
N=800; c=(np.arange(N)+0.5)*(NC*CELL_FT/N)
X,Z=np.meshgrid(c,c[::-1]); lon,lat=ft2ll(X,Z)
land=is_land(lc(lon,lat))
lon0,lat0=ft2ll(0,0); lon1,lat1=ft2ll(NC*CELL_FT,NC*CELL_FT)
M,o=mosaic(10,lon0-0.05,lat0-0.05,lon1+0.05,lat1+0.05)
e=sample(M,o,lon,lat).astype(float); e[~land]=0
gy,gx=np.gradient(e); shade=np.clip(1-(gx-gy)*0.002,0.6,1.3)
stops=[(0,(90,150,80)),(300,(120,170,90)),(900,(190,190,120)),(1800,(190,150,95)),(2800,(150,110,80)),(3800,(230,230,230))]
rgb=np.zeros(e.shape+(3,))
for k in range(3): rgb[...,k]=np.interp(e,[s[0] for s in stops],[s[1][k] for s in stops])
rgb=rgb*shade[...,None]
img=np.full((N,N),95,np.uint8)
cand=np.array([i for i in range(128) if i not in (95,113,121)])
flat=rgb[land]; d=((flat[:,None,:]-pal[cand][None])**2).sum(-1); img[land]=cand[d.argmin(1)]
open('/tmp/rb/out/RAB.PIC','wb').write(b[:64]+img.tobytes()+b[64+640000:])
P=np.zeros((256,3),np.uint8); P[:128]=pal.clip(0,255); Image.fromarray(P[img]).save('/tmp/rb/rab_editor.png')
