#!/usr/bin/env python3
"""_YAMATO.PIC（256x832，v2）：v 0-767 = 整艘主甲板俯視圖（6 條 256x128，bb_build.deck_uv，DECK_X 20 m），從 Kuoyi 的
說明圖俯視圖：中段最近點取樣再分類（木 → 木板、深色 → 細節線）；艦首 / 艦艉鋼甲板照 v1 的 3x3 平均取樣（Kuoyi 2026-12-16 指定）；平面圖上一號砲塔砲管、三號砲塔砲管、艦艉的飛機改畫成甲板。
v 768-831 = 上層結構側牆（舷窗、門、層線）。--wreck = 燒焦版（_YAMATOW.PIC）。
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
    """柚木：每列一條板（約 0.31 m 寬），板頭接縫每 4 m 交錯"""
    c = (0x55, 0x56, 0x55, 0x57)[(v * 7 + u // 24) % 4]
    if v % 2 == 1 and rng.random() < 0.5: c = 0x57
    if (u + v * 9) % 24 == 0: c = 0x59
    return c


def steel(f, x, rng):
    """鋼甲板：鋼板（約 6 m x 2 m）+ 焊縫線，清楚的線條（v1 從說明圖取樣太糊）"""
    c = 0x9a
    if abs((f * 1.0) % 6.0) < 0.17 or abs((x + 40) % 2.0) < 0.15: c = 0x9b
    if rng.random() < 0.02: c = 0x99
    return c


def classify(c):
    s = c.sum()
    if s > 690: return 'white'
    if c[0] > c[2] + 25 and s > 450: return 'wood'
    if c[0] > c[2] + 30: return 'brown'                         # 艦艉的油布 / 軌道（棕色條）
    if s < 330: return 'dark'
    if c[2] >= c[0] - 5 and max(c) - min(c) <= 50: return 'steel'    # 說明圖的鋼是偏藍的灰 (150,165,180)
    return 'other'


def deck_paint(img, ref, rng):
    import bb_build as B
    from PIL import Image
    R = np.asarray(Image.open(ref).convert('RGB')).astype(float)
    pal = np.frombuffer(open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768], np.uint8).reshape(256, 3).astype(float) * 4
    P = pal[PALSET]
    r = G.REF; k = r['k']
    L = (G.F_STEM_DK - G.F_STERN_DK) / B.DECK_NS
    NR = B.DECK_ROWS
    for s in range(B.DECK_NS):
        for v in range(NR):
            x = (v / (NR - 1)) * 2 * B.DECK_X - B.DECK_X
            for u in range(256):
                f = G.F_STERN_DK + s * L + u / 255 * L
                row = NR * s + v
                if 56.5 < f < 80.0 and abs(x) < 4.6:                   # 一號砲塔砲管的俯視投影 → 木甲板
                    img[row, u] = wood(u, v, rng); continue
                if -96.0 < f < -72.0 and abs(x) < 4.6:                 # 三號砲塔砲管 → 鋼甲板（v1 樣式）
                    img[row, u] = 0x9a if rng.random() > 0.03 else 0x9b; continue
                if -129.0 < f < -108.0 and 8.0 < abs(x):               # 艦艉零觀（我們有 3D 的）→ 鋼甲板（v1 樣式）
                    img[row, u] = 0x9a if rng.random() > 0.03 else 0x9b; continue
                rx = r['bow_x'] + (r['f_bow'] - f) / k; ry = r['yc'] - x / k  # 艦艏在左 → 右舷在上
                if f < -66.5 or f > 87.0:                              # 艦艉 / 艦首鋼甲板：照 v1（Kuoyi v2 後指定改回原來的）
                    y0, x0 = int(round(ry)), int(round(rx))
                    c = R[y0 - 1:y0 + 2, x0 - 1:x0 + 2].reshape(-1, 3).mean(0)
                    if c.sum() > 700 or (c[0] > c[2] + 25 and c.sum() > 450):
                        img[row, u] = wood(u, v, rng)
                    else:
                        img[row, u] = PALSET[int(((P - c) ** 2).sum(1).argmin())]
                    continue
                c = R[int(round(ry)), int(round(rx))]                  # 最近點取樣（不模糊）
                kind = classify(c)
                if kind == 'white' and (f < -66.5 or f > 87.0): kind = 'steel'   # 艦艉 / 艦艏鋼甲板上的白色反光
                if kind in ('white', 'wood'): img[row, u] = wood(u, v, rng)
                elif kind == 'steel': img[row, u] = steel(f, x, rng)
                elif kind == 'brown': img[row, u] = 0x5c if (u + v) % 7 else 0x5d
                elif kind == 'dark': img[row, u] = 0x9e if c.sum() < 200 else 0x9d
                else: img[row, u] = PALSET[int(((P - c) ** 2).sum(1).argmin())]


def wall_paint(img, rng):
    K = 2.9
    W0 = G.WALL_V0
    img[W0:W0 + 64, :] = 0x9a
    for z in (G.WALL_Z0, G.Z01, G.Z02, 15.5, 19.0, 20.0, 24.0, 28.5, 31.8):
        v = int(round((z - G.WALL_Z0) * K))
        if 0 <= v < 64: img[W0 + v, :] = 0x9c
        vp = v + 4
        if 0 <= vp < 64: img[W0 + vp, ::3] = 0x9e
        for u in range(int(rng.integers(3, 12)), 256, int(rng.integers(20, 34))):
            for dv in range(1, 6):
                if 0 <= v + dv < 64: img[W0 + v + dv, u:u + 2] = 0x9d
    img[W0:W0 + 64, :][rng.random((64, 256)) < 0.02] = 0x9b


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    ref = sys.argv[sys.argv.index('--ref') + 1] if '--ref' in sys.argv else '/mnt/project-files/ww2ship/ref/YAMATO.png'
    if '--ref' in sys.argv: args.remove(ref)
    out = args[0]
    img = np.full((G.PIC_H, 256), 0x9a, np.uint8)
    rng = np.random.default_rng(1945)
    deck_paint(img, ref, rng)
    wall_paint(img, rng)
    if '--wreck' in sys.argv:
        H_ = G.PIC_H
        yy, xx = np.mgrid[0:H_, 0:256]
        burn = np.zeros((H_, 256))
        for _ in range(160):
            cx, cy, r = rng.uniform(0, 256), rng.uniform(0, H_), rng.uniform(10, 40)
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
