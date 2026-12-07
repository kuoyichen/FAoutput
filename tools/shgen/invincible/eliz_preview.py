#!/usr/bin/env python3
"""ELIZ 預覽：python3 eliz_preview.py ELIZ.SH _ELIZ.PIC out.png"""
import sys, os
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_view import load, load_tex, load_pal, render
from PIL import Image
c = load(sys.argv[1]); tex = load_tex(sys.argv[2]); pal = load_pal(_REPO + '/PIC/PALETTE.PAL')
V = [((-430, 560, 200), (0, 80, 40)),      # 左前上：滑跳甲板
     ((560, 60, 110), (0, 0, 60)),         # 右舷：雙艦島
     ((-300, -640, 220), (0, -40, 40)),    # 左後上
     ((-26, -520, 62), (-26, 250, 56)),    # 艉部跑道看前（飛行員視角）
     ((-130, 140, 75), (-10, 300, 60)),    # 滑跳甲板近看
     ((300, 260, 170), (60, 20, 90))]      # 右前上：艦島
ims = [render(c, tex, pal, e, t, W=1000, H=560, fov=0.9, start=0x7c) for e, t in V]
g = Image.new('RGB', (2000, 1680))
for k, im in enumerate(ims): g.paste(im, ((k % 2) * 1000, (k // 2) * 560))
g.save(sys.argv[3])
