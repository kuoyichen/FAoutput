"""swatch.py IN.SH faces.json PIC OUT.SH OUT.PIC : fuselage + black faces -> one-colour swatches (facet-flat chrome like f10a,
straight-edged black).  Runs after f101_paint2 (which picked the colours)."""
import sys, json, struct, numpy as np
sys.path.insert(0, '/home/user/FAoutput/tools/shgen'); sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from f18m import pic_load, pic_save
from PIL import Image, ImageDraw
import f101_paint2 as P2
sh, fj, pic, osh, opic = sys.argv[1:6]
faces = json.load(open(fj)); pb, offs, tex = pic_load(pic); H, W = tex.shape
used = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(used)
for f in faces:
    if f['uv']: dr.polygon([tuple(map(float, x)) for x in f['uv']], fill=1, outline=1)
U = np.array(used).astype(bool) | (tex != 255) & False
cols = sorted(set(c for _, c in P2.BANDS)) + [159]
S = 4; spots = {}
for v0 in range(0, H - S, S):
    for u0 in range(0, W - S, S):
        if len(spots) == len(cols): break
        if not U[max(0,v0-1):v0 + S+1, max(0,u0-1):u0 + S+1].any():
            c = cols[len(spots)]; spots[c] = (u0, v0); tex[v0:v0 + S, u0:u0 + S] = c; U[v0:v0+S,u0:u0+S] = True
assert len(spots) == len(cols), spots
print('swatches', spots)
b = bytearray(open(sh, 'rb').read()); ro = struct.unpack_from('<I', b, b.find(b'CODE') + 20)[0]; n = 0
for f in faces:
    if not f['uv'] or f['col'] in (0, 158, 159, 160) or f['buf'] in (1, 2, 3, 13): continue
    Pn = np.array(f['P'], float); nn = P2.normal(Pn); c = Pn.mean(0)
    if P2.black_face(c, nn): col = 159
    elif P2.kind(c) == 'fus': col = P2.chrome(np.degrees(np.arccos(np.clip(nn[2], -1, 1))))
    else: continue
    o = ro + f['o']; fl = struct.unpack_from('<H', b, o + 1)[0]; u0, v0 = spots[col]; at = ro + f['uvAt']
    corner = [(1, 1), (2, 1), (2, 2), (1, 2)]
    for i in range(len(f['uv'])):
        du, dv = corner[i % 4]
        if fl & 0x100: b[at + 2 * i] = u0 + du; b[at + 2 * i + 1] = v0 + dv
        else: struct.pack_into('<HH', b, at + 4 * i, u0 + du, v0 + dv)
    n += 1
print('faces -> swatch', n); open(osh, 'wb').write(b); pic_save(pb, offs, tex, opic)
