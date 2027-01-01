import rasterio,numpy as np,sys
from rasterio.windows import from_bounds
from PIL import Image,ImageDraw
def img(L,B,R,T,out,scale=1,step=0.01,marks=()):
    r=rasterio.open('/tmp/ph/wc/N21W159.tif')
    w=from_bounds(L,B,R,T,r.transform); a=r.read(1,window=w)
    col={0:(20,50,120),80:(40,90,200),10:(30,100,30),20:(120,120,40),30:(150,190,90),40:(200,200,80),50:(200,60,60),60:(170,150,120),90:(60,140,140),95:(0,120,100)}
    im=np.zeros(a.shape+(3,),np.uint8)
    for k,v in col.items(): im[a==k]=v
    W,H=int(a.shape[1]*scale),int(a.shape[0]*scale)
    I=Image.fromarray(im).resize((W,H),Image.NEAREST); d=ImageDraw.Draw(I)
    n=int((R-L)/step)+1
    for i in range(n+1):
        lon=L+i*step; x=(lon-L)/(R-L)*W; d.line([(x,0),(x,H)],fill=(255,255,255)); d.text((x+2,2),'%.3f'%-lon,fill='white')
    for i in range(int((T-B)/step)+2):
        lat=B+i*step; y=(T-lat)/(T-B)*H; d.line([(0,y),(W,y)],fill=(255,255,255)); d.text((2,y+2),'%.3f'%lat,fill='white')
    for (lon,lat,lab,c) in marks:
        x=(lon-L)/(R-L)*W; y=(T-lat)/(T-B)*H; d.ellipse([x-4,y-4,x+4,y+4],outline=c,width=2)
        if lab: d.text((x+5,y-5),lab,fill=c)
    I.save(out)
