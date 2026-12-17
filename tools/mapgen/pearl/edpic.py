import numpy as np
from PIL import Image
exec(open('geo.py').read()); exec(open('dem.py').read())
b=open('/home/user/FAoutput/MAP/KURIL.PIC','rb').read()
pal=np.frombuffer(b[643264:643264+384],np.uint8).reshape(128,3).astype(int)*4
wc_load(4)
N=800; c=(np.arange(N)+0.5)*(256*CELL_FT/N)
X,Z=np.meshgrid(c,c[::-1]); lon,lat=ft2ll(X,Z)
land=is_land(lc(lon,lat))
lon0,lat0=ft2ll(0,0); lon1,lat1=ft2ll(256*CELL_FT,256*CELL_FT)
M,o=mosaic(10,lon0,lat0,lon1,lat1)
e=sample(M,o,lon,lat).astype(float); e[~land]=0
gy,gx=np.gradient(e); shade=np.clip(1-(gx-gy)*0.004,0.6,1.3)
stops=[(0,(120,170,90)),(300,(170,190,110)),(800,(230,210,140)),(1800,(200,150,90)),(3000,(150,110,80)),(4300,(240,240,240))]
rgb=np.zeros(e.shape+(3,))
for k in range(3):
    rgb[...,k]=np.interp(e,[s[0] for s in stops],[s[1][k] for s in stops])
rgb=rgb*shade[...,None]
img=np.full((N,N),95,np.uint8)
cand=np.array([i for i in range(128) if i not in (95,113,121)])
flat=rgb[land]; d=((flat[:,None,:]-pal[cand][None])**2).sum(-1); img[land]=cand[d.argmin(1)]
open('/tmp/ph/out/PEARL.PIC','wb').write(b[:64]+img.tobytes()+b[64+640000:])
P=np.zeros((256,3),np.uint8); P[:128]=pal.clip(0,255); Image.fromarray(P[img]).save('pearl_editor.png')
