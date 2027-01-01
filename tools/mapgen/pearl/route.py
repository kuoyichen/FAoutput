# Route for one map ship that sails out of the harbor (Kuoyi 2026-12-17): A* on a 40 ft grid where
# blocked = land (WorldCover, 1941 fixes not needed in the harbor) + every other object's footprint
# (declutter.py world_cells), all grown by the ship's half-beam + a safety margin. The path is then
# shortened to straight legs that stay inside the free water (max 8 visible waypoints, FA limit 10).
import json, math, heapq, sys
import numpy as np
from scipy import ndimage
exec(open('geo.py').read()); exec(open('declutter.py').read())
wc_load(2)
SHIP=sys.argv[1] if len(sys.argv)>1 else 'Ward'
GOAL=(-157.9700,21.2850)         # open sea ~2 NM south of the channel mouth
MARGIN=80                         # ft clear water on each side beyond the hull
d=json.load(open('objects_dc.json'))
me=[r for r in d['S'] if r[4]==SHIP][0]
if len(sys.argv)>3: me=[me[0],float(sys.argv[2]),float(sys.argv[3]),me[3],me[4]]   # start point chosen by Kuoyi
lo0,lo1,la0,la1=-158.01,-157.92,21.27,21.40
X0,Z0=ll2ft(lo0,la0); X1,Z1=ll2ft(lo1,la1)
nx=int((X1-X0)//R)+1; nz=int((Z1-Z0)//R)+1
ix0=int(X0//R); iz0=int(Z0//R)
cx=(np.arange(nx)+ix0+0.5)*R; cz=(np.arange(nz)+iz0+0.5)*R
CX,CZ=np.meshgrid(cx,cz); lo,la=ft2ll(CX,CZ)
blocked=is_land(lc(lo.ravel(),la.ravel())).reshape(nz,nx)
for kind in 'ABS':
    for t,lo_,la_,h,n in d[kind]:
        if kind=='S' and n==SHIP: continue
        X,Z=ll2ft(lo_,la_); c=world_cells(t,X,Z,h,0)
        c=c-[ix0,iz0]; m=(c[:,0]>=0)&(c[:,0]<nx)&(c[:,1]>=0)&(c[:,1]<nz); blocked[c[m,1],c[m,0]]=True
half=(_FP[me[0]]['ext'][1][0]-_FP[me[0]]['ext'][0][0])/2
k=int(math.ceil((half+MARGIN)/R))
yy,xx=np.mgrid[-k:k+1,-k:k+1]; disk=xx*xx+yy*yy<=k*k
blk=ndimage.binary_dilation(blocked,structure=disk)
def cell(lon,lat):
    X,Z=ll2ft(lon,lat); return int(X//R)-ix0, int(Z//R)-iz0
s=cell(me[1],me[2]); g=cell(*GOAL)
print('ship',me,'half-beam',half,'grow cells',k,'start free',not blk[s[1],s[0]],'goal free',not blk[g[1],g[0]])
if blk[s[1],s[0]]:          # move the start to the nearest cell with full clearance
    fz,fx=np.nonzero(~blk); i=np.argmin((fx-s[0])**2+(fz-s[1])**2); print('start moved',int(math.hypot(fx[i]-s[0],fz[i]-s[1])*R),'ft'); s=(int(fx[i]),int(fz[i]))
# start may sit inside the grown zone (berth): allow leaving it through cells free of the un-grown obstacles
startzone=ndimage.binary_dilation(np.zeros_like(blk),structure=disk)
# A*
INF=1e18; dist=np.full(blk.shape,INF); prev=-np.ones(blk.shape+(2,),int)
pq=[(0,0,s)]; dist[s[1],s[0]]=0
N8=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)]
near_start=lambda x,z: abs(x-s[0])<=k*3 and abs(z-s[1])<=k*3
while pq:
    f,dd,(x,z)=heapq.heappop(pq)
    if (x,z)==g: break
    if dd>dist[z,x]: continue
    for ddx,ddz,w in N8:
        X2,Z2=x+ddx,z+ddz
        if not(0<=X2<nx and 0<=Z2<nz): continue
        if blk[Z2,X2] and not (near_start(X2,Z2) and not blocked[Z2,X2]): continue
        nd=dd+w
        if nd<dist[Z2,X2]:
            dist[Z2,X2]=nd; prev[Z2,X2]=(x,z); heapq.heappush(pq,(nd+math.hypot(X2-g[0],Z2-g[1]),nd,(X2,Z2)))
assert dist[g[1],g[0]]<INF,'no route'
path=[g]
while path[-1]!=s: x,z=path[-1]; path.append(tuple(prev[z,x]))
path=path[::-1]
def clear(a,b):
    n=int(max(abs(b[0]-a[0]),abs(b[1]-a[1])))+1
    for t in np.linspace(0,1,n*2):
        x=int(round(a[0]+(b[0]-a[0])*t)); z=int(round(a[1]+(b[1]-a[1])*t))
        if blk[z,x] and not (near_start(x,z) and not blocked[z,x]): return False
    return True
pts=[path[0]]; i=0
while i<len(path)-1:
    j=len(path)-1
    while j>i+1 and not clear(path[i],path[j]): j-=1
    pts.append(path[j]); i=j
print('legs',len(pts)-1,'length ft',int(dist[g[1],g[0]]*R))
wp=[ft2ll((x+ix0+0.5)*R,(z+iz0+0.5)*R) for x,z in pts]
json.dump({'ship':SHIP,'alias_name':SHIP,'points':[[float(a),float(b)] for a,b in wp]},open('route.json','w'))
# picture
from PIL import Image, ImageDraw
img=np.where(blocked,200,np.where(blk,150,60)).astype(np.uint8)[::-1]
im=Image.fromarray(img).convert('RGB'); dr=ImageDraw.Draw(im)
dr.line([(x,nz-1-z) for x,z in path],fill=(255,255,0),width=1)
dr.line([(x,nz-1-z) for x,z in pts],fill=(255,0,0),width=3)
for x,z in pts: dr.ellipse((x-6,nz-1-z-6,x+6,nz-1-z+6),outline=(255,0,0),width=2)
im.save('/tmp/ph/route.png'); print(im.size)
