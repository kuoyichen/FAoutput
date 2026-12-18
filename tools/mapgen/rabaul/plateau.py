# Airfield plateaus (Kuoyi 2026-12-18: "放機場時要考慮升高為一個台地 ... 要有一小塊同一高度的平面"): T2 heights sit on cell
# corners (H[r,c] = SW corner of cell r,c) and FA interpolates between them, so a field on one flattened cell still sloped
# (Salamaua tent 1,000 ft in the air). For every airfield: all cells touched by the runway footprint and by the objects
# within 12,000 ft of it, and ALL their corner vertices, get one height: 0 if any of those vertices belongs to a
# sea cell (coastal strips are at sea level), else the median. Writes /tmp/rb/plateau.json for `t2.py final`.
import json, math, numpy as np
exec(open('geo.py').read())
exec(open('../pearl/declutter.py').read().split('NUDGE_N=')[0])   # world_cells
from scipy import ndimage
dc=json.load(open('objects_dc.json')); H=np.load('/tmp/rb/H.npy'); LC=np.load('/tmp/rb/landcell_paint.npy')
sea=~LC; seanear=ndimage.binary_dilation(sea,np.ones((3,3),bool))
out=[]
for t,lo,la,h,n,nat in dc['A']:
    X0,Z0=ll2ft(lo,la); cells=set()
    def add(t2,lo2,la2,h2):
        X,Z=ll2ft(lo2,la2); c=world_cells(t2,X,Z,h2,0)
        for x,z in np.unique(np.floor(np.stack([(c[:,0]+0.5)*R/CELL_FT,(c[:,1]+0.5)*R/CELL_FT],1)).astype(int),axis=0): cells.add((int(z),int(x)))
    add(t,lo,la,h)
    for k in ('B','G','U'):
        for r in dc[k]:
            X,Z=ll2ft(r[1],r[2])
            if math.hypot(X-X0,Z-Z0)<12000: add(r[0],r[1],r[2],r[3])
    m=np.zeros(LC.shape,bool)
    for z,x in cells: m[z,x]=True
    # (no extra ring: the corner vertices already give a flat border around the objects)
    v=m|np.roll(m,1,0)|np.roll(m,1,1)|np.roll(np.roll(m,1,0),1,1)       # corner vertices of those cells
    coastal=bool((v&sea).any())                                     # a vertex owned by a sea cell is 0
    hh=0 if coastal else int(np.median(H[v]))
    out.append({'name':n,'h':hh,'v':[[int(a),int(b)] for a,b in zip(*np.nonzero(v))]})
    print('%-28s %s h=%3d steps (%5d ft) cells=%d'%(n,'coast' if coastal else 'inland',hh,hh*256,int(v.sum())))
json.dump(out,open('/tmp/rb/plateau.json','w'))
