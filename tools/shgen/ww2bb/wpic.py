#!/usr/bin/env python3
"""通用二戰水面艦 PIC（wgeom 船）：256 x PIC_H
  v 0 .. DECK_NS*DECK_ROWS-1   主甲板俯視（bb_build.deck_uv）：有彩色俯視圖（REF_TOP）就取樣（木 → 重畫木板），
                               沒有就照 DECKZONES 程序畫（木板 / 鋼板 / 油布）；砲塔底下（我們有 3D 的）改畫甲板
  WALL_V0 .. +63               上層結構側牆（舷窗、門、層線）
  HULL_V0 ..                   船身側面（bb_build.hull_uv）：有彩色側視圖（REF_SIDE）就取樣（迷彩、舷號、水線帶），
                               沒有就程序畫（船身色 + 舷窗 + 水線黑帶 + 船底紅）
--wreck：燒焦版。用法：BB_GEOM=wships.xxx python3 wpic.py OUT.PIC [png] [--wreck]"""
import os, sys, importlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'ww2cv')]
import cv_pic

G = importlib.import_module(os.environ.get('BB_GEOM'))
WOOD = [0x55, 0x56, 0x57, 0x58, 0x59, 0x5a, 0x5b, 0x5c, 0x5d]
PALSET = WOOD + list(range(0x90, 0xa0)) + list(range(0x40, 0x46)) + list(range(0x48, 0x50)) + [0x7d, 0xb1, 0xb2]
_pal = np.frombuffer(open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768], np.uint8).reshape(256, 3).astype(float) * 4
P = _pal[PALSET]


def near(c, pal_idx=None):
    idx = PALSET if pal_idx is None else pal_idx
    PP = _pal[idx]
    return idx[int(((PP - c) ** 2).sum(1).argmin())]


def wood(u, v, rng):
    c = (0x55, 0x56, 0x55, 0x57)[(v * 7 + u // 24) % 4]
    if v % 2 == 1 and rng.random() < 0.5: c = 0x57
    if (u + v * 9) % 24 == 0: c = 0x59
    return c


def steel(f, x, rng, base=0x9a, seam=0x9b):
    c = base
    if abs(f % 6.0) < 0.17 or abs((x + 40) % 2.0) < 0.15: c = seam
    if rng.random() < 0.02: c = 0x99
    return c


def load(path):
    from PIL import Image
    return np.asarray(Image.open(path).convert('RGB')).astype(float)


def mount_mask(f, x):
    for name, typ, fm, xm, z0, zr, stow, arc, kind in G.MOUNTS:
        D = G.TYPES[typ]
        r = max(abs(a) for a, b in D['house'])
        if (f - fm) ** 2 + (x - xm) ** 2 < (r * 1.1) ** 2: return True
        if abs(x - xm) < max(1.0, max(abs(g_) for g_ in D['gx']) + 0.6):         # 平面圖上的砲管（我們有 3D 的）
            d = (f - fm) if stow == 0 else (fm - f)
            if 0 < d < r + D['gl'] + 1.0 and stow in (0, 180): return True
    return False


def zone(f):
    for f0, f1, k in getattr(G, 'DECKZONES', [(-999, 999, 'wood' if G.TEAK else 'steel')]):
        if f0 <= f < f1: return k
    return 'steel'


def zone_px(k, f, x, u, v, rng):
    if k == 'wood': return wood(u, v, rng)
    if k == 'lino': return 0x5c if (u // 3 + v // 6) % 5 else 0x5d
    if k == 'blue': return 0x49 if rng.random() > 0.05 else 0x4a
    if k == 'dgrey': return steel(f, x, rng, 0x9c, 0x9d)
    return steel(f, x, rng)


def classify(c):
    s = c.sum()
    if s > 690: return 'white'
    if c[0] > c[2] + 25 and s > 330: return 'wood'
    return 'other'


def deck_paint(img, rng):
    import bb_build as B
    R = load(G.REF_TOP['img']) if hasattr(G, 'REF_TOP') else None
    if R is not None:                                                    # 遮掉的區域（如空中識別旗）：用左鄰像素蓋掉
        R = R.copy()
        for x0, y0, x1, y1 in G.REF_TOP.get('blank', ()):
            for y in range(y0, y1 + 1): R[y, x0:x1 + 1] = R[y, x0 - 3]
    L = (G.F_STEM_DK - G.F_STERN_DK) / B.DECK_NS
    NR = B.DECK_ROWS
    for s in range(B.DECK_NS):
        for v in range(NR):
            x = (v / (NR - 1)) * 2 * B.DECK_X - B.DECK_X
            for u in range(256):
                f = G.F_STERN_DK + s * L + u / 255 * L
                row = NR * s + v
                k = zone(f)
                if R is None or mount_mask(f, x):
                    img[row, u] = zone_px(k, f, x, u, v, rng); continue
                r = G.REF_TOP
                t = (f - G.F_STERN_DK) / (G.F_STEM_DK - G.F_STERN_DK)
                rx = r['stern'] + t * (r['bow'] - r['stern'])
                kk = abs(r['bow'] - r['stern']) / (G.F_STEM_DK - G.F_STERN_DK)
                ry = r['yc'] + (x if r['bow'] > r['stern'] else -x) * kk * r.get('sy', 1.0)
                yi, xi = int(round(ry)), int(round(rx))
                if not (0 <= yi < R.shape[0] and 0 <= xi < R.shape[1]):
                    img[row, u] = zone_px(k, f, x, u, v, rng); continue
                c = R[yi, xi] if r.get('nearest', True) else R[yi - 1:yi + 2, xi - 1:xi + 2].reshape(-1, 3).mean(0)
                kd = classify(c)
                if kd == 'white' or abs(x) > G.hd(f) - 0.05:
                    img[row, u] = zone_px(k, f, x, u, v, rng)
                elif kd == 'wood' and r.get('wood', True):
                    img[row, u] = wood(u, v, rng) if c.sum() > 420 else near(c)
                else:
                    img[row, u] = near(c)


def wall_paint(img, rng):
    K = 2.9
    W0 = G.WALL_V0
    img[W0:W0 + 64, :] = G.HAZE[1]
    for z in getattr(G, 'WALL_LINES', [G.WALL_Z0 + 2.5 * i for i in range(9)]):
        v = int(round((z - G.WALL_Z0) * K))
        if 0 <= v < 64: img[W0 + v, :] = G.HAZE[3] + 1 if G.HAZE[3] < 0x9f else 0x9c
        for u in range(int(rng.integers(3, 12)), 256, int(rng.integers(14, 26))):
            for dv in range(2, 5):
                if 0 <= v + dv < 64: img[W0 + v + dv, u:u + 2] = 0x9d
    img[W0:W0 + 64, :][rng.random((64, 256)) < 0.02] = G.HAZE[2]


def hull_paint(img, rng):
    if not getattr(G, 'HULL_NS', 0): return
    import bb_build as B
    R = load(G.REF_SIDE['img']) if hasattr(G, 'REF_SIDE') else None
    if R is not None:                                                    # 舷號等文字：另一舷會左右顛倒 → 用左鄰像素蓋掉
        R = R.copy()
        for x0, y0, x1, y1 in G.REF_SIDE.get('blank', ()):
            for y in range(y0, y1 + 1): R[y, x0:x1 + 1] = R[y, x0 - 3]
    L = (G.F_STEM_DK - G.F_STERN_DK) / G.HULL_NS
    NR = G.HULL_ROWS
    zt = max(z for f, z in G.ZD)
    for s in range(G.HULL_NS):
        for v in range(NR):
            z = zt - v / (NR - 1) * (zt - G.ZB)
            for u in range(256):
                f = G.F_STERN_DK + s * L + u / 255 * L
                row = G.HULL_V0 + NR * s + v
                zd = G.zd(f)
                c = None
                if R is not None:
                    r = G.REF_SIDE
                    t = (f - G.F_STERN_DK) / (G.F_STEM_DK - G.F_STERN_DK)
                    rx = r['stern'] + t * (r['bow'] - r['stern'])
                    kk = abs(r['bow'] - r['stern']) / (G.F_STEM_DK - G.F_STERN_DK)
                    zz = min(z, zd - 0.35)                                       # 甲板邊緣以上不取（上層結構 / 天空）
                    ry = r['wl'] - zz * kk * r.get('sz', 1.0)
                    yi, xi = int(round(ry)), int(round(rx))
                    if 0 <= yi < R.shape[0] and 0 <= xi < R.shape[1]:
                        c = R[yi, xi] if r.get('nearest', True) else R[max(0, yi - 1):yi + 2, max(0, xi - 1):xi + 2].reshape(-1, 3).mean(0)
                        if c.sum() > 660: c = None                              # 白 / 淺色反鋸齒 = 圖外
                if c is not None:
                    img[row, u] = near(c)
                else:
                    if z < 0.0: img[row, u] = G.HULL_RED if hasattr(G, 'HULL_RED') else 0xb1
                    elif z < 0.5: img[row, u] = 0x9e
                    else:
                        img[row, u] = G.NAVY[1] if z < G.ZN else G.HAZE[1]
                        if abs(z - (zd - 1.6)) < 0.18 and (u * 7 + s * 3) % 19 < 2: img[row, u] = 0x9e   # 舷窗
                if z > zd - 0.12: img[row, u] = G.HAZE[0]                         # 甲板邊緣亮線


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0]
    img = np.full((G.PIC_H, 256), 0x9a, np.uint8)
    rng = np.random.default_rng(1944)
    deck_paint(img, rng)
    wall_paint(img, rng)
    hull_paint(img, rng)
    if '--wreck' in sys.argv:
        H_ = G.PIC_H
        yy, xx = np.mgrid[0:H_, 0:256]
        burn = np.zeros((H_, 256))
        for _ in range(int(160 * H_ / 832)):
            cx, cy, r = rng.uniform(0, 256), rng.uniform(0, H_), rng.uniform(10, 40)
            burn = np.maximum(burn, 1 - np.hypot((xx - cx) / 1.6, (yy - cy) / 1.0) / r)
        burn += rng.uniform(-0.15, 0.15, burn.shape)
        sel = (burn > 0.25) & (burn <= 0.55)
        img[burn > 0.55] = 0x9e
        img[sel] = np.where(rng.random(sel.sum()) < 0.5, 0x9c, 0x9d)
    cv_pic.write_pic(os.path.join(REPO, 'PIC', '_TICON.PIC'), out, img)
    if len(args) > 1: cv_pic.save_png(img, args[1])
    print(out, img.shape)


if __name__ == '__main__':
    main()
