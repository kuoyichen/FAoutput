#!/usr/bin/env python3
"""KUZN 預覽：python3 kuzn_preview.py KUZN.SH _KUZN.PIC out.png"""
import sys, os
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_view import load, load_tex, load_pal, render
from PIL import Image
c = load(sys.argv[1]); tex = load_tex(sys.argv[2]); pal = load_pal(_REPO + '/PIC/PALETTE.PAL')
V = [((-520, 620, 260), (0, 60, 40)),      # 左前上
     ((560, -60, 120), (0, -60, 70)),      # 右舷：艦島
     ((380, -760, 300), (0, -20, 40)),     # 右後上
     ((-10, -560, 66), (-30, 250, 50)),    # 艉部看前（降落進場）
     ((0, 0, 1100), (0, 1, 0)),            # 正上方
     ((210, 40, 150), (67, -80, 90))]      # 右前近看艦島
ims = [render(c, tex, pal, e, t, W=1000, H=560, fov=0.9, start=0x7c) for e, t in V]
g = Image.new('RGB', (2000, 1680))
for k, im in enumerate(ims): g.paste(im, ((k % 2) * 1000, (k // 2) * 560))
g.save(sys.argv[3])
