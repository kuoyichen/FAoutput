#!/usr/bin/env python3
"""F101A_3 paint: back to the F101A_1 grey skin (Kuoyi 2026-12-25 20:40 "取消鋁原色貼圖，改回原先灰色貼圖"), keeping the
straight-edged black radome / anti-glare panel of F101A_2.
= f101_paint.py (v1 grey, stock panel shading) but black is decided per FACE (f101_paint2.black_face), then black faces and the
grey faces whose texels touch black get one-colour 4x4 swatches (straight edges).  Black flat faces: colour 160, flags &~0x22|1.
usage: f101_grey.py IN.SH faces.json STOCK_BUC.PIC OUT.PIC OUT.SH"""
import os, sys, json, struct, numpy as np
H0 = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H0, os.path.join(H0, '..'), os.path.join(H0, '../..'), '/home/user/FAoutput/tools/shgen', os.path.join(H0, '../v2'), os.path.join(H0, '..')]
from f18m import pic_load, pic_save
from f101_paint import normal, texels, world
from f101_paint2 import black_face
from PIL import Image, ImageDraw
SKIP_BUF = (1, 2, 3, 13)
def main(sh, fj, pic, opic, osh):
    faces = json.load(open(fj)); pb, offs, tex = pic_load(pic); stock = tex.copy(); H, W = tex.shape
    want = {}; isblack = {}
    for f in faces:
        if not f['uv'] or f['col'] in (0, 158, 159, 160) or f['buf'] in SKIP_BUF: continue
        P = np.array(f['P'], float); n = normal(P); bk = black_face(P.mean(0), n); isblack[f['o']] = bk
        u, v = texels(f['uv'], tex.shape)
        for uu, vv in zip(u, v):
            if vv >= H or uu >= W: continue
            d = want.setdefault((vv, uu), {}); d[bk] = d.get(bk, 0) + (2 if f['lod'] == 0 else 1)
    for (v, u), d in want.items():
        if max(d.items(), key=lambda t: t[1])[0]: tex[v, u] = 159; continue
        s0 = int(stock[v, u]); dd = s0 - 148 if 144 <= s0 <= 157 else 0
        if dd > 5: dd = 0
        tex[v, u] = int(np.clip(148 + np.clip(dd, -3, 3), 145, 152))
    tex[116:149, 58:102] = 255                       # single seat: rear pilot erased
    # swatches in texels no face uses
    used = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(used)
    for f in faces:
        if f['uv']: dr.polygon([tuple(map(float, x)) for x in f['uv']], fill=1, outline=1)
    U = np.array(used).astype(bool); spots = {}
    for c in (159, 148):
        for v0 in range(0, H - 4, 4):
            if c in spots: break
            for u0 in range(0, W - 4, 4):
                if not U[max(0, v0 - 1):v0 + 5, max(0, u0 - 1):u0 + 5].any():
                    spots[c] = (u0, v0); tex[v0:v0 + 4, u0:u0 + 4] = c; U[v0:v0 + 4, u0:u0 + 4] = True; break
    print('swatches', spots)
    b = bytearray(open(sh, 'rb').read()); ro = struct.unpack_from('<I', b, b.find(b'CODE') + 20)[0]; ns = nf = 0
    for f in faces:
        o = ro + f['o']
        if f['buf'] in SKIP_BUF or f['col'] in (0, 158, 159, 160): continue
        if not f['uv']:
            if f['lod'] > 1: continue
            P = np.array(f['P'], float)
            if black_face(P.mean(0), normal(P)):
                fl = struct.unpack_from('<H', b, o + 1)[0]; struct.pack_into('<H', b, o + 1, (fl & ~0x22) | 1); b[o + 3] = 160; nf += 1
            continue
        if isblack.get(f['o']): col = 159
        else:
            u, v = texels(f['uv'], tex.shape); ok = (v < H) & (u < W)
            if not (tex[v[ok], u[ok]] == 159).any(): continue
            col = 148
        fl = struct.unpack_from('<H', b, o + 1)[0]; u0, v0 = spots[col]; at = ro + f['uvAt']
        if col == 159: struct.pack_into('<H', b, o + 1, fl & ~0x20)      # black textured: no lighting (0x7DE style)
        for i in range(len(f['uv'])):
            du, dv = [(1, 1), (2, 1), (2, 2), (1, 2)][i % 4]
            if fl & 0x100: b[at + 2 * i] = u0 + du; b[at + 2 * i + 1] = v0 + dv
            else: struct.pack_into('<HH', b, at + 4 * i, u0 + du, v0 + dv)
        ns += 1
    k = 0
    for pat in (b'_buc.PIC', b'_BUC.PIC'):
        i = b.find(pat)
        while i >= 0: b[i:i + 10] = b'_f101a.PIC'; k += 1; i = b.find(pat, i + 1)
    print(f'texels {len(want)}, swatch faces {ns}, black flat {nf}, texture names {k}')
    open(osh, 'wb').write(b); pic_save(pb, offs, tex, opic)
if __name__ == '__main__': main(*sys.argv[1:6])
