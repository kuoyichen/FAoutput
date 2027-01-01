#!/usr/bin/env python3
"""疊圖：Kuoyi 的參考三視圖上畫 新 SH（紅）的側視、平面外形（shok_overlay.py 一般化）。
船規格提供 REF、OV_SIDE(p) / OV_PLAN(p)：SH 點 (x, f, z) vu → 參考圖 px。
用法：python3 cv_overlay.py <ship> X.SH 輸出.png"""
import sys, os, importlib
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_HERE, os.path.join(_HERE, '..', 'invincible')]
from sh_view import load, run
import numpy as np
from PIL import Image, ImageDraw
SC = 2
S = importlib.import_module('ships.' + sys.argv[1].lower())
def mask(path, W, H, proj, eye):
    c = load(path); F = run(c, eye, 0x7c)
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for P, *_ in F: d.polygon([tuple(np.array(proj(np.array(p))) * SC) for p in P], fill=255)
    return np.array(m) > 0
def edge(m): return m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
ref = Image.open(os.path.join('/mnt/project-files/ww2cv/ref', S.REF)).convert('RGB')
ref = ref.resize((ref.width * SC, ref.height * SC), Image.LANCZOS)
W, H = ref.size
out = np.array(ref).astype(float) * 0.7 + 255 * 0.3
e = np.zeros((H, W), bool)
for proj, eye in [(S.OV_SIDE, (3000, 0, 40)), (S.OV_PLAN, (0, 0, 3000))] + ([(S.OV_SIDE2, (-3000, 0, 40))] if hasattr(S, 'OV_SIDE2') else []):
    e |= edge(mask(sys.argv[2], W, H, proj, eye))
e = e | np.roll(e, 1, 0) | np.roll(e, 1, 1)
out[e] = (230, 0, 0)
Image.fromarray(out.astype(np.uint8)).save(sys.argv[3])
