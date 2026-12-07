#!/usr/bin/env python3
"""_KAGA.PIC：護衛艦加賀（JS Kaga DDH-184，2024 年第二階段改裝後：矩形艦艏）貼圖（256x256，FA 全域調色盤）。
甲板 = _INVINC/_ELIZ 畫法（0x48 底 + 0x9e Bayer 抖色污漬），改成加賀的標線：偏左舷的黃色連續中線、
白色直升機/F-35B 起降點（橫線 + 中線兩側的斜線）、前段黃色橫線、前方中線升降機黑黃框、右舷舷側升降機。
用法：python3 kaga_pic.py 樣板.PIC 輸出.PIC [預覽.png]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import inv_pic as P

# (u0, u1, v0, v1)；甲板 tile：u 沿 fwd，v 沿 x（左舷 → 右舷）
TILES = {
    'DECK':  (0, 63, 0, 127),
    'SPOT':  (64, 127, 0, 127),       # 起降點：u 中央橫線 + 黃線兩側斜線
    'DECKY': (128, 191, 0, 127),      # 黃色橫線（u 中央）
    'LIFTC': (192, 255, 0, 127),      # 前方中線升降機（黑黃虛線框，一格就是整座）
    'WALL':  (0, 63, 128, 175),       # 舷側 z ZD..ZK
    'LIFTE': (64, 127, 128, 175),     # 右舷舷側升降機（上視，u 沿 fwd，v 沿 x）
    'ISL':   (128, 191, 128, 159),
    'ISLN':  (192, 255, 128, 159),    # 艦島側面（加大窗）
    'BRIDGE': (128, 191, 160, 175),
    'ISL2':  (192, 255, 160, 175),
    'HULLL': (0, 63, 176, 207),       # 下船身 z ZK..ZB：灰 + 黑線 + 紅色船底漆
    'HULLN': (64, 127, 176, 207),     # 同上 + 舷號 184
    'FUNNEL': (128, 159, 176, 207),
    'RADAR': (160, 191, 176, 207),    # FCS-3 平面相位陣列（深色方板）
}
DECK_X0, DECK_X1 = -48.0, 48.0
PXV = 128 / (DECK_X1 - DECK_X0)
YEL_X = -22.0                     # 黃色中線（偏左舷，照俯視照片）
BASE, STAIN = P.BASE, P.STAIN     # 0x48 / 0x9e
WHITE, RED, YEL, BLK = 0x91, 0xb1, 0xbc, 0x9f
TEAL = 0x8d
HL, H, HD, HDD = 0x94, 0x96, 0x98, 0x9a


def xv(X): return (X - DECK_X0) * PXV


def deck(kind=''):
    a = np.full((128, 64), BASE, np.uint8)
    f = P.blobs(np.random.default_rng(21), 128, 64, 7, 6, 14) * 0.55
    vc = int(round(xv(YEL_X)))
    tr = np.exp(-((np.arange(128) - vc) / 9.0) ** 2)[:, None]     # 中線附近的胎痕
    f = np.clip(f + 0.25 * tr, 0, 0.95)
    a[f > np.tile(P.BAYER, (32, 16))] = STAIN
    a[1, :] = 0x94; a[126, :] = 0x94                          # 甲板邊白線
    for u in range(2, 64, 8): a[3, u] = 0x92; a[124, u] = 0x92  # 繫留點
    if kind == 'SPOT':
        v0, v1 = int(round(xv(-46))), int(round(xv(0)))
        a[v0:v1, 31:33] = WHITE                               # 橫線
        for k in range(14):                                   # 黃線前方兩側的斜線（從照片的 "V"）
            a[vc - 3 - k:vc - 1 - k, 33 + k] = WHITE; a[vc + 1 + k:vc + 3 + k, 33 + k] = WHITE
    if kind == 'DECKY':
        v0, v1 = int(round(xv(-46))), int(round(xv(0)))
        a[v0:v1, 30:34] = YEL
    a[vc - 1:vc + 2, :] = YEL                                 # 黃色連續中線（3 px ≈ 0.9 m）
    if kind == 'LIFTC':
        l0, l1 = int(round(xv(-6))), int(round(xv(28)))
        dash = lambda n: np.where((np.arange(n) // 3) % 2 == 0, YEL, BLK)
        a[l0:l0 + 2, 4:60] = dash(56); a[l1 - 2:l1, 4:60] = dash(56)
        a[l0:l1, 4:6] = dash(l1 - l0)[:, None]; a[l0:l1, 58:60] = dash(l1 - l0)[:, None]
    return a


def lift_edge():
    a = np.full((48, 64), BASE, np.uint8)
    f = P.blobs(np.random.default_rng(5), 48, 64, 3, 5, 10) * 0.5
    a[f > np.tile(P.BAYER, (12, 16))] = STAIN
    dash = lambda n: np.where((np.arange(n) // 3) % 2 == 0, YEL, BLK)
    a[2:4, 4:60] = dash(56); a[44:46, 4:60] = dash(56)
    a[2:46, 4:6] = dash(44)[:, None]; a[2:46, 58:60] = dash(44)[:, None]
    return a


def wall(rng):
    a = np.full((48, 64), H, np.uint8)
    a[0:2, :] = HL; a[2:4, :] = 0x9b
    for u in range(0, 64, 3): a[4:6, u] = HD
    a[8, :] = HD
    for u in range(0, 64, 16): a[9:47, u] = np.where(rng.random(38) < .5, HD, a[9:47, u])
    for u in range(6, 64, 12): a[18:20, u:u + 3] = BLK
    a[47, :] = HDD
    return a


def hull_low(num=False):
    a = np.full((32, 64), H, np.uint8)       # z ZK(30) .. ZB(-6)：36 vu / 32 px
    zrow = lambda z: int(round((30 - z) * 32 / 36))
    a[zrow(2.5):zrow(0.5), :] = BLK
    a[zrow(0.5):, :] = 0xb0
    a[0, :] = HDD
    if num:
        for k, ch in enumerate('184'): P.side_glyph(a, ch, 12 + k * 14, 4, 2, 0x9f)
    return a


def isl(kind):
    a = np.full((32, 64), H, np.uint8)
    a[0, :] = HL; a[31, :] = HD
    for u in range(3, 64, 10): a[6:8, u:u + 3] = BLK
    if kind == 'ISLN':
        for u in range(2, 64, 8): a[10:13, u:u + 4] = BLK
        a[20:22, :] = HD
    for u0 in (12, 44): a[18:31, u0:u0 + 5] = HDD; a[19:31, u0 + 1:u0 + 4] = HD
    return a


def glass(col):
    a = np.full((16, 64), H, np.uint8)
    a[0:2, :] = HL
    a[3:11, :] = col
    for u in range(0, 64, 6): a[3:11, u] = HD
    a[12, :] = HD
    return a


def radar():
    a = np.full((32, 32), HD, np.uint8)
    a[2:30, 2:30] = 0x9c
    for k in range(4, 30, 4): a[k, 3:29] = 0x9d; a[3:29, k] = 0x9d
    return a


def build_img():
    rng = np.random.default_rng(8)
    P.FONT.setdefault('8', ["01110", "10001", "10001", "01110", "10001", "10001", "01110"])
    P.FONT.setdefault('1', ["00100", "01100", "00100", "00100", "00100", "00100", "01110"])
    P.FONT.setdefault('4', ["00010", "00110", "01010", "10010", "11111", "00010", "00010"])
    img = np.full((256, 256), H, np.uint8)

    def put(name, arr):
        u0, u1, v0, v1 = TILES[name]
        assert arr.shape == (v1 - v0 + 1, u1 - u0 + 1), (name, arr.shape)
        img[v0:v1 + 1, u0:u1 + 1] = arr
    put('DECK', deck()); put('SPOT', deck('SPOT')); put('DECKY', deck('DECKY')); put('LIFTC', deck('LIFTC'))
    put('WALL', wall(rng)); put('LIFTE', lift_edge()); put('HULLL', hull_low()); put('HULLN', hull_low(True))
    put('ISL', isl('ISL')); put('ISLN', isl('ISLN')); put('BRIDGE', glass(TEAL)); put('ISL2', P.isl2())
    put('FUNNEL', P.funnel()); put('RADAR', radar())
    return img


if __name__ == '__main__':
    img = build_img()
    P.write_pic(sys.argv[1], sys.argv[2], img)
    if len(sys.argv) > 3:
        from PIL import Image
        pal = np.frombuffer(open(P._REPO + '/PIC/PALETTE.PAL', 'rb').read()[:768], np.uint8).reshape(256, 3).astype(int) * 4
        pal = np.clip(pal, 0, 255).astype(np.uint8); pal[0xFF] = (255, 0, 255)
        Image.fromarray(pal[img]).resize((768, 768), Image.NEAREST).save(sys.argv[3])
