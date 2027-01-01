#!/usr/bin/env python3
"""_IOWA.PIC（256x256）v2：v 0-191 = 整艘主甲板俯視圖（3 條，每條 256x64，bb_build.deck_uv），
從 TZoli 三視圖俯視圖取樣（柚木板、繫纜樁、錨鏈區），1990 年的艉部直升機甲板改畫成 1944 柚木；
v 192-255 = 甲板藍 / 柚木板（舊 tile，保留）。--wreck = 燒焦版。
用法：python3 iowa_pic.py OUT.PIC [png] [--ref IOWA.png]"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'ww2cv')]
import cv_pic


def planks(img, u0, base, seam, alt, rng):
    for v in range(128):
        row = v // 4
        for u in range(u0, u0 + 64):
            c = base
            if v % 4 == 3: c = seam                                   # 板縫（沿船長方向）
            elif (u - u0 + row * 13) % 32 == 0: c = seam              # 板頭接縫（交錯）
            elif rng.random() < 0.08: c = alt
            img[v, u] = c


# 三視圖俯視圖（5000x2000 原圖）：艉 x=75、艏 x=4831（270.2 m），中線 y=1505，右舷 = y 增加
REF_X0, REF_X1, REF_YC = 75.0, 4831.0, 1505.0
WOOD = list(range(0x52, 0x5f))
PALSET = WOOD + list(range(0x90, 0xa0)) + [0x40, 0x41, 0x42, 0x43, 0x44]


def wood(u, v, f, x, rng, G):
    """1944 柚木（俯視圖風格）：每行一條板、交錯板頭、舷邊排水溝、零星繫纜樁"""
    hd = G.hd(f)
    if abs(x) > hd - 0.6: return 0x9c                                    # 舷邊鋼條（排水溝）
    if abs(x) > hd - 1.4 and (int(f * 1.0) % 9 == 0): return 0x9d        # 舷邊繫纜樁 / 導纜孔
    if (v + (u // 23)) % 2 == 0 and (u + v * 7) % 23 == 0: return 0x5b   # 板頭接縫
    c = 0x57 if (v * 5 + u // 23) % 3 else 0x58
    if v % 2 == 1: c = 0x59                                               # 板縫
    if rng.random() < 0.015: c = 0x5a
    return c


def wall_paint(img, rng):
    """上層結構側牆（bb_build WALLTEX）：v = 192 + (z-5.1)*2.9，u = (f+58)*2.9"""
    import iowa_geom as G
    K = 2.9
    img[192:256, :] = 0x99
    for z in (5.1, G.Z01, G.Z02, G.Z03, 15.1, 17.6, 20.1):
        v = int(round((z - 5.1) * K))
        if 0 <= v < 64: img[192 + v, :] = 0x9b                                 # 甲板邊（層線）
        vp = v + 4                                                             # 舷窗列（約 1.4 m 高）
        if 0 <= vp < 64: img[192 + vp, ::3] = 0x9e
        for u in range(int(rng.integers(3, 12)), 256, int(rng.integers(20, 34))):   # 水密門
            for dv in range(1, 6):
                if 0 <= v + dv < 64: img[192 + v + dv, u:u + 2] = 0x9c
    img[192:256, :][rng.random((64, 256)) < 0.02] = 0x9a


def deck_paint(img, ref, rng):
    import bb_build as B, iowa_geom as G
    from PIL import Image
    R = np.asarray(Image.open(ref).convert('RGB')).astype(float)
    pal = np.frombuffer(open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768], np.uint8).reshape(256, 3).astype(float) * 4
    P = pal[PALSET]
    pxm = (REF_X1 - REF_X0) / (G.F_STEM_DK - G.F_STERN_DK)
    L = (G.F_STEM_DK - G.F_STERN_DK) / B.DECK_NS
    F_GREY = -71.5                                   # 1990 直升機甲板後緣：其後改用 68..104 m 的乾淨柚木
    for k in range(B.DECK_NS):
        for v in range(64):
            x = (v / 63) * 2 * B.DECK_X - B.DECK_X
            for u in range(256):
                f = G.F_STERN_DK + k * L + u / 255 * L
                fs, xs = f, x
                if f < F_GREY or (66.5 < f < 89.0 and abs(x) < 4.8):   # 1990 直升機甲板 / 一號砲塔砲管的俯視投影 → 畫柚木
                    img[64 * k + v, u] = wood(u, v, f, x, rng, G)
                    continue
                rx = REF_X0 + (fs - G.F_STERN_DK) * pxm; ry = REF_YC + xs * pxm
                y0, x0 = int(ry), int(rx)
                c = R[y0 - 2:y0 + 3, x0 - 3:x0 + 4].reshape(-1, 3).mean(0)   # 0.35 x 0.5 m 一格的平均
                if c.sum() > 700: c = np.array([200, 156, 100.])           # 船外白底 → 柚木（只在邊緣）
                img[64 * k + v, u] = PALSET[int(((P - c) ** 2).sum(1).argmin())]
    return img


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0]
    img = np.full((256, 256), 0x9b, np.uint8)
    rng = np.random.default_rng(1944)
    tile = np.zeros((256, 256), np.uint8)
    planks(tile, 0, 0x49, 0x48, 0x4a, rng)
    planks(tile, 64, 0x58, 0x57, 0x59, rng)
    wall_paint(img, rng)
    ref = sys.argv[sys.argv.index('--ref') + 1] if '--ref' in sys.argv else '/mnt/project-files/ww2ship/ref/IOWA.png'
    deck_paint(img, ref, rng)
    if '--wreck' in sys.argv:                                          # 殘骸：燒焦的甲板（黑灰斑塊）
        H_ = 256                                                      # 甲板 + 側牆都燒
        yy, xx = np.mgrid[0:H_, 0:256]
        burn = np.zeros((H_, 256))
        for _ in range(55):
            cx, cy, r = rng.uniform(0, 256), rng.uniform(0, H_), rng.uniform(8, 30)
            burn = np.maximum(burn, 1 - np.hypot((xx - cx) / 1.6, (yy - cy) / 1.0) / r)
        burn += rng.uniform(-0.15, 0.15, burn.shape)
        t = img[:H_, :]
        t[burn > 0.55] = 0x9e
        t[(burn > 0.25) & (burn <= 0.55)] = np.where(rng.random(((burn > 0.25) & (burn <= 0.55)).sum()) < 0.5, 0x9c, 0x9d)
    cv_pic.write_pic(os.path.join(REPO, 'PIC', '_TICON.PIC'), out, img)
    if len(args) > 1: cv_pic.save_png(img, args[1])
    print(out)


if __name__ == '__main__':
    main()
