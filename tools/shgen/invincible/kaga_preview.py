#!/usr/bin/env python3
"""KAGA 預覽：python3 kaga_preview.py KAGA.SH _KAGA.PIC out.png"""
import sys, os
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_view import load, load_tex, load_pal, render
from PIL import Image
c = load(sys.argv[1]); tex = load_tex(sys.argv[2]); pal = load_pal(_REPO + '/PIC/PALETTE.PAL')
V = [((-380, 520, 220), (0, 60, 40)),      # 左前上
     ((480, 60, 100), (0, -20, 60)),       # 右舷：艦島
     ((300, -600, 260), (0, -20, 40)),     # 右後上
     ((-22, -480, 54), (-22, 250, 48)),    # 艉部中線看前（飛行員視角）
     ((0, 0, 900), (0, 1, 0)),             # 正上方
     ((200, 160, 120), (47, -30, 70))]     # 右前近看艦島
ims = [render(c, tex, pal, e, t, W=1000, H=560, fov=0.9, start=0x7c) for e, t in V]
g = Image.new('RGB', (2000, 1680))
for k, im in enumerate(ims): g.paste(im, ((k % 2) * 1000, (k // 2) * 560))
g.save(sys.argv[3])
