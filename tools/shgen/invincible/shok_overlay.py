#!/usr/bin/env python3
"""疊圖：Kuoyi 的 shipbucket 翔鶴三視圖（1100x500，艦艏朝右；側視水線 y 131，平面中線 y 327.7，K = 0.624 vu/px）
上畫 新 SH（紅）與 舊 SH（藍，WASP 容器原形）的側視、平面外形。
用法：python3 shok_overlay.py 新.SH 舊.SH 三視圖.png 輸出.png"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_view import load, run
import numpy as np
from PIL import Image, ImageDraw
S = 3; K = 0.624
side = lambda p: ((548 + p[1] / K) * S, (131 - p[2] / K) * S)
plan = lambda p: ((548 + p[1] / K) * S, (327.7 + p[0] / K) * S)
def mask(path, W, H, proj, eye):
    c = load(path); F = run(c, eye, 0x7c)
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for P, *_ in F: d.polygon([proj(np.array(p)) for p in P], fill=255)
    return np.array(m) > 0
def edge(m): return m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
ref = Image.open(sys.argv[3]).convert('RGB'); ref = ref.resize((ref.width * S, ref.height * S), Image.LANCZOS)
W, H = ref.size
out = np.array(ref).astype(float) * 0.7 + 255 * 0.3
for path, col in [(sys.argv[2], (30, 60, 255)), (sys.argv[1], (230, 0, 0))]:
    e = edge(mask(path, W, H, side, (3000, 0, 40))) | edge(mask(path, W, H, plan, (0, 0, 3000)))
    e = e | np.roll(e, 1, 0) | np.roll(e, 1, 1)
    out[e] = col
Image.fromarray(out.astype(np.uint8)).save(sys.argv[4])
