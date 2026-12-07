#!/usr/bin/env python3
"""預覽：python3 inv_preview.py X.SH _X.PIC out.png"""
import sys, os
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from sh_view import load, load_tex, load_pal, render
from PIL import Image
c = load(sys.argv[1]); tex = load_tex(sys.argv[2]); pal = load_pal(_REPO + '/PIC/PALETTE.PAL')
V = [((-330, 420, 150), (0, 60, 30)),      # 左前上：看滑跳甲板
     ((420, 120, 80), (0, 0, 45)),         # 右舷
     ((-200, -480, 160), (0, -40, 30)),    # 左後上
     ((-60, -420, 60), (-25, 160, 40)),    # 艉部跑道看前（飛行員視角）
     ((-95, 300, 75), (-25, 150, 40)),     # 滑跳甲板近看
     ((260, 330, 110), (20, 40, 60))]      # 右前上：艦島
ims = [render(c, tex, pal, e, t, W=1000, H=560, fov=0.9, start=0x7c) for e, t in V]
g = Image.new('RGB', (2000, 1680))
for k, im in enumerate(ims): g.paste(im, ((k % 2) * 1000, (k // 2) * 560))
g.save(sys.argv[3])
