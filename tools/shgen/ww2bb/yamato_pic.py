#!/usr/bin/env python3
"""_YAMATO.PIC（256x256）：v 0-191 = 整艘主甲板俯視圖（3 條 256x64，bb_build.deck_uv，DECK_X 20 m），從 Kuoyi 的
說明圖俯視圖取樣（艦首/艦艉鋼甲板、艦艉軌道、甲板細節；說明圖的淡木色改畫成木板）；平面圖上一號砲塔砲管、三號砲塔砲管、艦艉的飛機改畫成甲板。
v 192-255 = 上層結構側牆（舷窗、門、層線）。--wreck = 燒焦版（_YAMATOW.PIC）。
用法：python3 yamato_pic.py OUT.PIC [png] [--wreck] [--ref YAMATO.png]"""
import os, sys
import numpy as np
os.environ['BB_GEOM'] = 'yamato_geom'
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'ww2cv')]
import cv_pic
import yamato_geom as G
from iowa_pic import PALSET



def wood(u, v, rng):
    c = 0x55 if (v * 5 + u // 23) % 3 else 0x56
    if v % 2 == 1: c = 0x57
    if (v + (u // 23)) % 2 == 0 and (u + v * 7) % 23 == 0: c = 0x59
    return c


def steel(u, v, rng):
    return 0x9a if rng.random() > 0.03 else 0x9b


def deck_paint(img, ref, rng):
    import bb_build as B
    from PIL import Image
    R = np.asarray(Image.open(ref).convert('RGB')).astype(float)
    pal = np.frombuffer(open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768], np.uint8).reshape(256, 3).astype(float) * 4
    P = pal[PALSET]
    r = G.REF; k = r['k']
    L = (G.F_STEM_DK - G.F_STERN_DK) / B.DECK_NS
    for s in range(B.DECK_NS):
        for v in range(64):
            x = (v / 63) * 2 * B.DECK_X - B.DECK_X
            for u in range(256):
                f = G.F_STERN_DK + s * L + u / 255 * L
                if 56.5 < f < 80.0 and abs(x) < 4.6:                   # 一號砲塔砲管的俯視投影 → 木甲板
                    img[64 * s + v, u] = wood(u, v, rng); continue
                if -96.0 < f < -72.0 and abs(x) < 4.6:                 # 三號砲塔砲管 → 艦艉鋼甲板
                    img[64 * s + v, u] = steel(u, v, rng); continue
                if -129.0 < f < -108.0 and 8.0 < abs(x):               # 艦艉零觀（我們有 3D 的）→ 鋼甲板
                    img[64 * s + v, u] = steel(u, v, rng); continue
                rx = r['bow_x'] + (r['f_bow'] - f) / k; ry = r['yc'] - x / k  # 艦艏在左 → 右舷在上
                y0, x0 = int(round(ry)), int(round(rx))
                c = R[y0 - 1:y0 + 2, x0 - 1:x0 + 2].reshape(-1, 3).mean(0)
                if c.sum() > 700 or (c[0] > c[2] + 25 and c.sum() > 450):   # 木色（或船外白底）→ 畫木板
                    img[64 * s + v, u] = wood(u, v, rng); continue
                img[64 * s + v, u] = PALSET[int(((P - c) ** 2).sum(1).argmin())]


def wall_paint(img, rng):
    K = 2.9
    img[192:256, :] = 0x9a
    for z in (G.WALL_Z0, G.Z01, G.Z02, 17.0, 22.0, 27.0, 31.0):
        v = int(round((z - G.WALL_Z0) * K))
        if 0 <= v < 64: img[192 + v, :] = 0x9c
        vp = v + 4
        if 0 <= vp < 64: img[192 + vp, ::3] = 0x9e
        for u in range(int(rng.integers(3, 12)), 256, int(rng.integers(20, 34))):
            for dv in range(1, 6):
                if 0 <= v + dv < 64: img[192 + v + dv, u:u + 2] = 0x9d
    img[192:256, :][rng.random((64, 256)) < 0.02] = 0x9b


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    ref = sys.argv[sys.argv.index('--ref') + 1] if '--ref' in sys.argv else '/mnt/project-files/ww2ship/ref/YAMATO.png'
    if '--ref' in sys.argv: args.remove(ref)
    out = args[0]
    img = np.full((256, 256), 0x9a, np.uint8)
    rng = np.random.default_rng(1945)
    deck_paint(img, ref, rng)
    wall_paint(img, rng)
    if '--wreck' in sys.argv:
        yy, xx = np.mgrid[0:256, 0:256]
        burn = np.zeros((256, 256))
        for _ in range(55):
            cx, cy, r = rng.uniform(0, 256), rng.uniform(0, 256), rng.uniform(8, 30)
            burn = np.maximum(burn, 1 - np.hypot((xx - cx) / 1.6, (yy - cy) / 1.0) / r)
        burn += rng.uniform(-0.15, 0.15, burn.shape)
        sel = (burn > 0.25) & (burn <= 0.55)
        img[burn > 0.55] = 0x9e
        img[sel] = np.where(rng.random(sel.sum()) < 0.5, 0x9c, 0x9d)
    cv_pic.write_pic(os.path.join(REPO, 'PIC', '_TICON.PIC'), out, img)
    if len(args) > 1: cv_pic.save_png(img, args[1])
    print(out)


if __name__ == '__main__':
    main()
