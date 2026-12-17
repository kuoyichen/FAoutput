# draw Midway Atoll with every placed object's footprint: python3 dcview.py out.png
import json, sys, numpy as np
from PIL import Image, ImageDraw
exec(open('geo.py').read()); atoll_load()
exec(open('../pearl/declutter.py').read().split('NUDGE_N=')[0])
L, B, Rr, T = -177.405, 28.190, -177.315, 28.225; S = 6     # px per 40 ft cell... image res
X0, Z0 = ll2ft(L, B); X1, Z1 = ll2ft(Rr, T)
W = int((X1-X0)/40); H = int((Z1-Z0)/40)
xs = X0+(np.arange(W)+0.5)*40; zs = Z1-(np.arange(H)+0.5)*40
XX, ZZ = np.meshgrid(xs, zs); lo, la = ft2ll(XX, ZZ); c, _ = cls_at(lo, la)
pal = np.array([(20, 30, 70), (30, 70, 140), (60, 200, 210), (255, 255, 255), (230, 210, 160), (60, 140, 60)], np.uint8)
im = pal[c].copy()
col = {'A': (90, 90, 90), 'B': (200, 40, 40), 'G': (255, 255, 0), 'S': (255, 0, 255)}
d = json.load(open('objects_dc.json'))
for k, recs in d.items():
    for r in recs:
        X, Z = ll2ft(r[1], r[2]); cl = world_cells(r[0], X, Z, r[3], 0)
        i = (Z1-(cl[:, 1]+0.5)*R)//40; j = ((cl[:, 0]+0.5)*R-X0)//40
        m = (i >= 0) & (i < H) & (j >= 0) & (j < W); im[i[m].astype(int), j[m].astype(int)] = col[k]
I = Image.fromarray(im).resize((W*3, H*3), Image.NEAREST); dr = ImageDraw.Draw(I)
for k, recs in d.items():
    for r in recs:
        if r[4]:
            X, Z = ll2ft(r[1], r[2]); dr.text(((X-X0)/40*3+4, (Z1-Z)/40*3), r[4], fill=(255, 255, 255))
I.save(sys.argv[1])
