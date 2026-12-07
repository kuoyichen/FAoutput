#!/usr/bin/env python3
"""疊圖：Kuoyi 的三視圖（576x324，艦艏朝右）俯視圖上畫 新 SH（紅）與 舊 SH（藍，原版 KUZN.SH）的平面外形，
側視圖上畫新 SH 的側面外形。px = 287.5 + f/1.384，俯視 py = 230.5 + X/1.384，側視 y = 127.5 - z/1.384。
用法：python3 kuzn_overlay.py 新.SH 舊.SH 三視圖.png 輸出.png"""
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import json, os, subprocess
import numpy as np
from PIL import Image, ImageDraw
S = 3; VU = 1.384
plan = lambda p: ((287.5 + p[1] / VU) * S, (230.5 + p[0] / VU) * S)
side = lambda p: ((287.5 + p[1] / VU) * S, (127.5 - p[2] / VU) * S)
TOOLS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
FLOW = """const fs=require('fs');const T=process.argv[1];
function L(f,r){const m={exports:{}};new Function('module','exports','require','self',fs.readFileSync(T+'/'+f,'utf8'))(m,m.exports,r||(x=>{throw new Error(x)}),undefined);return m.exports}
const X=L('sh_x86.js'),F=L('sh_flow.js',()=>X);const R=F.run(fs.readFileSync(process.argv[2]));
process.stdout.write(JSON.stringify(R.faces.map(f=>f.pts)))"""
def faces(path):      # 用 tools/sh_flow.js 像 FA 一樣跑 SH（原版 KUZN.SH 的格式 sh_view 讀不了）
    return json.loads(subprocess.run(['node', '-e', FLOW, TOOLS, path], capture_output=True, check=True).stdout)
def mask(path, W, H, proj, eye):
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for P in faces(path): d.polygon([proj(np.array(p)) for p in P], fill=255)
    return np.array(m) > 0
def edge(m): return m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
ref = Image.open(sys.argv[3]).convert('RGB'); ref = ref.resize((ref.width * S, ref.height * S), Image.LANCZOS)
W, H = ref.size
out = np.array(ref).astype(float) * 0.7 + 255 * 0.3
for path, col, views in [(sys.argv[2], (30, 60, 255), [(plan, (0, -3000, 800))]),
                         (sys.argv[1], (230, 0, 0), [(plan, (0, -3000, 800)), (side, (3000, 0, 100))])]:
    for proj, eye in views:
        m = mask(path, W, H, proj, eye)
        if proj is side: m[int(140 * S):, :] = False
        else: m[:int(150 * S), :] = False
        e = edge(m); e = e | np.roll(e, 1, 0) | np.roll(e, 1, 1)
        out[e] = col
Image.fromarray(out.astype(np.uint8)).save(sys.argv[4])
