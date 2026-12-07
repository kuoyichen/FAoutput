#!/usr/bin/env python3
"""疊圖：三視圖（放大 4 倍）上畫 新 SH（紅）與 舊 SH（藍）的平面/側面外形輪廓。
用法：python3 inv_overlay.py 新.SH 舊.SH 參考圖.png 輸出.png [舊SH的 vu 縮放]"""
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from sh_view import load, run
import numpy as np
from PIL import Image, ImageDraw
VU, S = 1.204, 4
def mask(path, proj, W, H, k=1.0):
    c = load(path); F = run(c, (0, -3000, 800), 0x7c)
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for P, *_ in F: d.polygon([proj(np.array(p) * k) for p in P], fill=255)
    return np.array(m) > 0
def edge(m): return m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
ref = Image.open(sys.argv[3]).convert('RGB'); ref = ref.resize((ref.width * S, ref.height * S), Image.LANCZOS)
W, H = ref.size
plan = lambda p: ((228 + p[1] / VU) * S, (210.5 + p[0] / VU) * S)
side = lambda p: ((228 + p[1] / VU) * S, (141 - p[2] / VU) * S)
out = np.array(ref).astype(float) * 0.6 + 255 * 0.4
k_old = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
for path, col, k in [(sys.argv[2], (30, 60, 255), k_old), (sys.argv[1], (230, 0, 0), 1.0)]:
    for proj, y0, y1 in [(plan, 163 * S, 262 * S), (side, 20 * S, 160 * S)]:
        e = edge(mask(path, proj, W, H, k)); e[:y0] = False; e[y1:] = False
        e = e | np.roll(e, 1, 0) | np.roll(e, 1, 1)
        out[e] = col
Image.fromarray(out.astype(np.uint8)).crop((0, 20 * S, 460 * S, 262 * S)).save(sys.argv[4])
