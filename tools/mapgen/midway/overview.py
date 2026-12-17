# whole-theater overview: python3 overview.py out.png (cells, atolls, fleets with names)
import json, sys, numpy as np
from PIL import Image, ImageDraw
exec(open('geo.py').read())
lc = np.load('/tmp/mw/landcell.npy')
S = 4; im = np.zeros((256*S, 256*S, 3), np.uint8); im[:] = (20, 40, 90)
m = np.kron(lc[::-1], np.ones((S, S), bool)); im[m] = (90, 200, 210)
I = Image.fromarray(im); d = ImageDraw.Draw(I)
for k in range(0, 257, 16): d.line([(k*S, 0), (k*S, 256*S)], fill=(40, 60, 110)); d.line([(0, k*S), (256*S, k*S)], fill=(40, 60, 110))
D = json.load(open('objects_dc.json'))
for r in D['S']:
    X, Z = ll2ft(r[1], r[2]); x = X/CELL_FT*S; y = (256-Z/CELL_FT)*S
    c = (255, 90, 90) if r[5] else (120, 255, 120)
    d.ellipse([x-2, y-2, x+2, y+2], fill=c)
    if r[0] in ('AKAG.NT', 'SORY.NT', 'HIRY.NT', 'SHOK.NT', 'YORK.NT', 'BALAO.NT'): d.text((x+5, y-5), r[4], fill=c)
for n, lo, la in [('Midway', -177.37, 28.21), ('Kure', -178.33, 28.42), ('Pearl & Hermes', -175.85, 27.85)]:
    X, Z = ll2ft(lo, la); d.text((X/CELL_FT*S+8, (256-Z/CELL_FT)*S+4), n, fill=(255, 255, 255))
d.text((6, 6), 'MDW  256 x 256 cells (8192 ft), true scale; grid = 16 cells (40 km)', fill=(255, 255, 255))
I.save(sys.argv[1])
