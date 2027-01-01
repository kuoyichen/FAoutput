"""F101A natural-metal livery on the BUC texture (back-projection like a6a_paint.py): skin texels repainted from their world
position on the morphed mesh; markings/numbers dropped; black radome + anti-glare panel; rear pilot erased (single seat).
No painted national insignia (FA factory E0 insignia slots stay).  usage: f101_paint.py IN.SH faces.json STOCK.PIC OUT.PIC OUT.SH"""
import sys, json, struct, numpy as np
sys.path.insert(0, '/home/user/FAoutput/tools/shgen')
from f18m import pic_load, pic_save
from PIL import Image, ImageDraw
METAL, BLACK, DARK = 148, 159, 152
def normal(P):
    n = np.zeros(3)
    for k in range(len(P)): n -= np.cross(P[k], P[(k + 1) % len(P)])
    L = np.linalg.norm(n); return n / L if L > 1e-9 else n
def colour(p, n):
    x, f, z = p; up = -n[2] if False else n[2]
    if f > 89: return BLACK                                    # radome
    if 79 < f <= 89 and z > 2.5 and abs(x) < 4.5: return BLACK # anti-glare panel ahead of the windscreen
    return METAL
def texels(uv, shape):
    im = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([tuple(map(float, x)) for x in uv], fill=1, outline=1)
    v, u = np.nonzero(np.array(im)); return u, v
def world(f, u, v):
    UV = np.array(f['uv'], float); A = np.c_[UV, np.ones(len(UV))]
    Mx, *_ = np.linalg.lstsq(A, np.array(f['P'], float), rcond=None)
    return np.c_[u + .5, v + .5, np.ones(len(u))] @ Mx
def main(sh, fj, pic, opic, osh):
    faces = json.load(open(fj))
    pb, offs, tex = pic_load(pic); stock = tex.copy(); H, Wd = tex.shape
    want = {}
    for f in faces:
        if not f['uv'] or f['col'] in (0, 158, 159, 160) or f['buf'] in (1, 2, 3, 13): continue
        P = np.array(f['P'], float); n = normal(P)
        u, v = texels(f['uv'], tex.shape); Wp = world(f, u, v)
        for uu, vv, w in zip(u, v, Wp):
            if vv >= H or uu >= Wd: continue
            d = want.setdefault((vv, uu), {}); c = colour(w, n); d[c] = d.get(c, 0) + (2 if f['lod'] == 0 else 1)
    for (v, u), d in want.items():
        c = max(d.items(), key=lambda t: t[1])[0]; s0 = int(stock[v, u])
        if c == BLACK: tex[v, u] = 159; continue
        dd = s0 - 148 if 144 <= s0 <= 157 else 0               # keep the stock panel shading, drop colours/numbers
        if dd > 5: dd = 0
        tex[v, u] = int(np.clip(148 + np.clip(dd, -3, 3), 145, 152))
    # single seat: rear pilot of the pilot billboard (u 58..101, v 116..148) transparent
    tex[116:149, 58:102] = 255
    print('texels', len(want)); pic_save(pb, offs, tex, opic)
    b = bytearray(open(sh, 'rb').read())
    ro = struct.unpack_from('<I', b, b.find(b'CODE') + 20)[0]; nrec = 0
    for f in faces:
        if f['uv'] or f['buf'] in (1, 2, 3, 13) or f['lod'] > 1: continue
        P = np.array(f['P'], float)
        if colour(P.mean(0), normal(P)) == BLACK and f['col'] not in (0, 158, 159, 160):
            o = ro + f['o']; assert b[o] == 0xFC
            b[o + 1] &= ~0x02; b[o + 3] = 160; nrec += 1
    k = 0
    for pat in (b'_buc.PIC', b'_BUC.PIC'):
        i = b.find(pat)
        while i >= 0:
            b[i:i + 10] = b'_f101a.PIC'; k += 1; i = b.find(pat, i + 1)
    print('texture names', k, 'flat recoloured', nrec); open(osh, 'wb').write(b)
if __name__ == '__main__': main(*sys.argv[1:6])
