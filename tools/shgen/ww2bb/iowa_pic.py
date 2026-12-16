#!/usr/bin/env python3
"""_IOWA.PIC（256x256）：0-63 = 1944 甲板藍（Ms21/22 deck blue 20-B）木板，64-127 = 柚木（--teak 用）。
用法：python3 iowa_pic.py OUT.PIC [png]"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [os.path.join(HERE, '..', 'ww2cv')]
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


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0]
    img = np.full((256, 256), 0xFF, np.uint8)
    rng = np.random.default_rng(1944)
    planks(img, 0, 0x49, 0x48, 0x4a, rng)
    planks(img, 64, 0x58, 0x57, 0x59, rng)
    if '--wreck' in sys.argv:                                          # 殘骸：燒焦的甲板（黑灰斑塊）
        yy, xx = np.mgrid[0:128, 0:128]
        burn = np.zeros((128, 128))
        for _ in range(14):
            cx, cy, r = rng.uniform(0, 128), rng.uniform(0, 128), rng.uniform(10, 34)
            burn = np.maximum(burn, 1 - np.hypot((xx - cx) / 1.0, (yy - cy) / 1.6) / r)
        burn += rng.uniform(-0.15, 0.15, burn.shape)
        t = img[:128, :128]
        t[burn > 0.55] = 0x9e
        t[(burn > 0.25) & (burn <= 0.55)] = np.where(rng.random(((burn > 0.25) & (burn <= 0.55)).sum()) < 0.5, 0x9c, 0x9d)
    cv_pic.write_pic(os.path.join(REPO, 'PIC', '_TICON.PIC'), out, img)
    if len(args) > 1: cv_pic.save_png(img, args[1])
    print(out)


if __name__ == '__main__':
    main()
