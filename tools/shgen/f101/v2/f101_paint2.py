"""F101A_2 livery: P-51/P-47 polished aluminium (ww2auto polish: chrome bands by facet angle on the fuselage, LE->TE silver
on flat parts, 152 underneath), black radome + anti-glare panel with straight edges (face-based), rear pilot erased.
usage: f101_paint2.py IN.SH faces.json STOCK.PIC OUT.PIC OUT.SH"""
import sys, json, struct, numpy as np
sys.path.insert(0, '/home/user/FAoutput/tools/shgen')
from f18m import pic_load, pic_save
from PIL import Image, ImageDraw
BANDS = [(18, 78), (34, 130), (50, 48), (64, 129), (82, 131), (98, 151), (118, 154), (140, 79), (160, 149), (181, 48)]
def chrome(th):
    for lim, c in BANDS:
        if th < lim: return c
    return BANDS[-1][1]
def normal(P):
    n = np.zeros(3)
    for k in range(len(P)): n -= np.cross(P[k], P[(k + 1) % len(P)])
    L = np.linalg.norm(n); return n / L if L > 1e-9 else n
def kind(c):
    x, f, z = c; X = abs(x)
    if f < -40 and z > 9 and X < 2: return 'fin'
    if f < -65 and z > 25: return 'stab'
    if X > 19 or (X > 14 and f < 10 and abs(z) < 2.5): return 'wing'
    return 'fus'
def black_face(c, n):
    x, f, z = c
    if f > 89: return True                                     # radome (ring at fwd 88 = straight edge)
    if 78 <= f <= 89 and n[2] > 0.5: return True              # anti-glare: the nose top faces up to the windscreen
    return False
# wing planform (F101A) for the chordwise shade
def pl(t, x): return float(np.interp(x, [a for a, b in t], [b for a, b in t]))
LE = [(12, 28), (19.9, 28), (20, 17.2), (22, 15.3), (60.5, -20.9)]; TE = [(12, -32.2), (20, -27.5), (30, -22), (60.5, -32.5)]
def colour(k, w, n, s0):
    x, f, z = w; up = n[2]
    if k == 'fus':
        th = np.degrees(np.arccos(np.clip(up, -1, 1))); out = chrome(th)
    elif up < -0.3: out = 152
    elif k == 'wing':
        X = abs(x); le, te = pl(LE, X), pl(TE, X); t = (le - f) / max(le - te, 0.1)
        out = 148 if t < 0.18 else 149 if t < 0.4 else 150 if t < 0.75 else 151
    else: out = 150
    if 153 <= s0 <= 157 and out not in (152,): out = 155 if out < 80 or 128 <= out < 140 else min(out + 2, 157)   # stock seams
    return out
def texels(uv, shape):
    im = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([tuple(map(float, x)) for x in uv], fill=1, outline=1)
    v, u = np.nonzero(np.array(im)); return u, v
def world(f, u, v):
    UV = np.array(f['uv'], float); A = np.c_[UV, np.ones(len(UV))]
    Mx, *_ = np.linalg.lstsq(A, np.array(f['P'], float), rcond=None)
    return np.c_[u + .5, v + .5, np.ones(len(u))] @ Mx
def main(sh, fj, pic, opic, osh):
    faces = json.load(open(fj)); pb, offs, tex = pic_load(pic); stock = tex.copy(); H, W = tex.shape
    want = {}
    for f in faces:
        if not f['uv'] or f['col'] in (0, 158, 159, 160) or f['buf'] in (1, 2, 3, 13): continue
        P = np.array(f['P'], float); n = normal(P); c = P.mean(0); k = kind(c); blk = black_face(c, n)
        u, v = texels(f['uv'], tex.shape); Wp = world(f, u, v); wt = 3 if f['lod'] == 0 else 1
        for uu, vv, w in zip(u, v, Wp):
            if vv >= H or uu >= W: continue
            col = 159 if blk else colour(k, w, n, int(stock[vv, uu]))
            d = want.setdefault((vv, uu), {}); d[col] = d.get(col, 0) + wt
    for (v, u), d in want.items(): tex[v, u] = max(d.items(), key=lambda t: t[1])[0]
    tex[116:149, 58:102] = 255                                 # single seat: rear pilot transparent
    print('texels', len(want)); pic_save(pb, offs, tex, opic)
    b = bytearray(open(sh, 'rb').read()); ro = struct.unpack_from('<I', b, b.find(b'CODE') + 20)[0]; nrec = 0
    for f in faces:
        if f['buf'] in (1, 2, 3, 13) or f['col'] in (0, 158): continue
        P = np.array(f['P'], float); n = normal(P); c = P.mean(0); o = ro + f['o']; assert b[o] == 0xFC
        if black_face(c, n):
            if f['uv']:                                        # textured black: 0x7DE-style (no lighting brighten)
                fl = struct.unpack_from('<H', b, o + 1)[0]; struct.pack_into('<H', b, o + 1, fl & ~0x20); nrec += 1
            else:
                fl = struct.unpack_from('<H', b, o + 1)[0]; struct.pack_into('<H', b, o + 1, (fl & ~0x22) | 0x01); b[o + 3] = 160; nrec += 1
        elif not f['uv'] and f['col'] in (146, 147, 148, 149, 150, 151, 153, 154):
            k = kind(c)
            if k == 'fus': b[o + 3] = chrome(np.degrees(np.arccos(np.clip(n[2], -1, 1)))); struct.pack_into('<H', b, o + 1, struct.unpack_from('<H', b, o + 1)[0] & ~0x02); nrec += 1
    for pat in (b'_buc.PIC', b'_BUC.PIC'):
        i = b.find(pat)
        while i >= 0: b[i:i + 10] = b'_f101a.PIC'; i = b.find(pat, i + 1)
    print('faces recoloured', nrec); open(osh, 'wb').write(b)
if __name__ == '__main__': main(*sys.argv[1:6])
