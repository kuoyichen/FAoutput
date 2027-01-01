#!/usr/bin/env python3
"""任一艘 wgeom 船的預覽（依船長縮放相機）：左右舷、俯視、艦艏/艦艉 3/4、近照，砲塔對海 / 對空。
用法：python3 wprev.py SHIP.SH _SHIP.PIC OUT.png [參考圖]   （需要 bb_build 產生的 .json）"""
import os, sys, struct, math, json
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bb_test as T


def main():
    shp, pic, out = sys.argv[1:4]; ref = sys.argv[4] if len(sys.argv) > 4 else None
    d = open(shp, 'rb').read(); info = json.load(open(shp + '.json'))
    sim = T.Sim(d)
    tex = T.sh_view.load_tex(pic); pal = T.sh_view.load_pal(os.path.join(T.REPO, 'PIC', 'PALETTE.PAL'))
    # 船長：從 MID LOD 的頂點估
    sim.obj(1, 0, 0, 0, 0, tgt=0); sim.now = 1000
    F = T.interp(sim, 0x8c, (900, -1100, 500))
    P = np.concatenate([f[0] for f in F]); L = P[:, 1].max() - P[:, 1].min(); fm = (P[:, 1].max() + P[:, 1].min()) / 2
    ims = []

    def shot(eye, tgt, lab, W=760, H=300, fov=0.7):
        F = T.interp(sim, 0x8c, eye)
        im = T.render_faces(F, tex, pal, eye, tgt, W=W, H=H, fov=fov)
        ImageDraw.Draw(im).text((8, 8), lab, fill=(255, 255, 255)); ims.append(im)
    k = L / 2
    shot((1.15 * L, fm, 0.10 * L), (0, fm, 0.03 * L), 'starboard')
    shot((-1.15 * L, fm, 0.10 * L), (0, fm, 0.03 * L), 'port')
    shot((0.02, fm - 0.01, 1.6 * L), (0, fm, 0), 'top')
    shot((0.55 * L, fm + 0.9 * L, 0.30 * L), (0, fm + 0.15 * L, 0.02 * L), 'bow 3/4')
    shot((-0.55 * L, fm - 0.9 * L, 0.30 * L), (0, fm - 0.15 * L, 0.02 * L), 'stern 3/4')
    shot((0.30 * L, fm + 0.35 * L, 0.12 * L), (0, fm + 0.05 * L, 0.05 * L), 'bridge close')
    # 對海目標 右前 40°
    sim.obj(2, 25000 * math.sin(math.radians(40)), 0, 25000 * math.cos(math.radians(40)), 0, hp=50)
    sim.obj(1, 0, 0, 0, 0, tgt=2)
    for st in range(4 * 30):
        sim.now = 1000 + st * 64; T.interp(sim, 0x8c, (900, -1100, 500))
    shot((0.6 * L, fm + 0.2 * L, 0.25 * L), (0, fm, 0.02 * L), 'surface target stbd 40')
    sim.obj(2, -9000 * math.sin(math.radians(60)), 6000, -9000 * math.cos(math.radians(60)), 0, hp=50)
    for st in range(4 * 30):
        sim.now = 30000 + st * 64; T.interp(sim, 0x8c, (900, -1100, 500))
    shot((-0.6 * L, fm - 0.2 * L, 0.25 * L), (0, fm, 0.02 * L), 'air target port quarter')
    W_, H_ = ims[0].size
    rows = (len(ims) + 1) // 2
    rh = 0; R = None
    if ref:
        R = Image.open(ref).convert('RGB'); R = R.resize((W_ * 2, int(R.height * W_ * 2 / R.width))); rh = R.height
    sheet = Image.new('RGB', (W_ * 2, H_ * rows + rh))
    if R: sheet.paste(R, (0, 0))
    for i, im in enumerate(ims): sheet.paste(im, ((i % 2) * W_, rh + (i // 2) * H_))
    sheet.save(out); print('預覽', out, f'L={L:.0f}')


if __name__ == '__main__':
    main()
