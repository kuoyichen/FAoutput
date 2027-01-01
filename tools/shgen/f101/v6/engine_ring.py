#!/usr/bin/env python3
"""F101A_6: black engine ring just ahead of each afterburner nozzle (Kuoyi 2026-12-25 22:39 "檢查後燃器面前一小段，加上黑色環圈，
如同實機 模擬引擎露出部分").  PIC-only: the nacelle skin (fwd 6/8 -> -36) is one texture strip, u 0 (front) .. 93 (nozzle
ring at fwd -36), v 150..191, linear in fwd -> painting texel columns u >= U0 black gives a straight ring edge at
fwd ~ -28 (8 units long).  Only texels inside those nacelle faces and not used by any other face are painted.
usage: engine_ring.py faces.json IN.PIC OUT.PIC [U0]"""
import os, sys, json, numpy as np
sys.path[:0] = ['/home/user/FAoutput/tools/shgen', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')]
from f18m import pic_load, pic_save
from PIL import Image, ImageDraw
fj, pic, opic = sys.argv[1:4]; U0 = int(sys.argv[4]) if len(sys.argv) > 4 else 76
faces = json.load(open(fj)); pb, offs, tex = pic_load(pic); H, W = tex.shape
def nacelle(f):
    if not f['uv'] or f['lod'] != 0 or f['buf'] != 0: return False
    us = [u for u, v in f['uv']]; vs = [v for u, v in f['uv']]
    return min(us) >= 0 and max(us) <= 93 and min(vs) >= 150 and max(vs) <= 191 and min(p[1] for p in f['P']) == -36
mine = Image.new('L', (W, H), 0); other = Image.new('L', (W, H), 0)
for f in faces:
    if not f['uv']: continue
    ImageDraw.Draw(mine if nacelle(f) else other).polygon([tuple(map(float, x)) for x in f['uv']], fill=1, outline=1)
M = np.array(mine).astype(bool) & ~np.array(other).astype(bool)
M[:, :U0] = False; M[:, 94:] = False
tex[M] = 159; print('nacelle faces', sum(nacelle(f) for f in faces), 'texels black', int(M.sum()))
pic_save(pb, offs, tex, opic)
