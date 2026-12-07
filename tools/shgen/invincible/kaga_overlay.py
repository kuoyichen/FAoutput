#!/usr/bin/env python3
"""疊圖：俯視照片（艦艏朝上）上畫 新 SH（紅）與 舊 SH（藍，WASP 容器原形）的平面外形。
照片 365x547：甲板 y 68.5（艏）..420（艉）= 620 vu，中線 x 157.5。
用法：python3 kaga_overlay.py 新.SH 舊.SH 照片.png 輸出.png"""
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from sh_view import load, run
import numpy as np
from PIL import Image, ImageDraw
S = 3; K = (420 - 68.5) / 620; CX, CY = 157.5, (420 + 68.5) / 2
plan = lambda p: ((CX + p[0] * K) * S, (CY - p[1] * K) * S)
def mask(path, W, H):
    c = load(path); F = run(c, (0, -3000, 800), 0x7c)
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for P, *_ in F: d.polygon([plan(np.array(p)) for p in P], fill=255)
    return np.array(m) > 0
def edge(m): return m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
ref = Image.open(sys.argv[3]).convert('RGB'); ref = ref.resize((ref.width * S, ref.height * S), Image.LANCZOS)
W, H = ref.size
out = np.array(ref).astype(float) * 0.7 + 255 * 0.3
for path, col in [(sys.argv[2], (30, 60, 255)), (sys.argv[1], (230, 0, 0))]:
    e = edge(mask(path, W, H)); e = e | np.roll(e, 1, 0) | np.roll(e, 1, 1)
    out[e] = col
Image.fromarray(out.astype(np.uint8)).save(sys.argv[4])
