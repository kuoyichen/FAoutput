#!/usr/bin/env python3
"""_INVINC.PIC：HMS Invincible R05 貼圖（256x256，FA 全域調色盤）。
深灰止滑甲板、左舷跑道帶（白色中心虛線）、艦尾字母 N、直升機起降圈、淺灰船身+黑色水線帶、艦島門窗、R05 舷號、艦橋窗、1022 雷達。
用法：python3 inv_pic.py 樣板.PIC 輸出.PIC [預覽.png]"""
import sys, os, struct
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
import numpy as np

# (u0, u1, v0, v1)：v 往下 = 世界往下（影像列）；甲板 tile：u 沿 fwd（64 px = 36 vu），v 沿 x（左舷 → 右舷）
TILES = {
    'DECK':  (0, 63, 0, 127),
    'DECKN': (64, 127, 0, 127),
    'SPOT':  (128, 191, 0, 127),
    'RAMP':  (192, 255, 0, 127),
    'HULL':  (0, 63, 128, 175),
    'HULL2': (64, 127, 128, 175),
    'ISL':   (128, 191, 128, 159),
    'ISLR':  (192, 255, 128, 159),
    'BRIDGE': (128, 191, 160, 175),
    'ISL2':  (192, 255, 160, 175),
    'GALLERY': (0, 63, 176, 191),
    'RADAR': (64, 95, 176, 207),
    'FUNNEL': (96, 127, 176, 207),
}
DECK_X0, DECK_X1 = -42.7, 42.7
PXV = 128 / (DECK_X1 - DECK_X0)
RUN_X0, RUN_X1, RUN_C = -40.0, -8.0, -24.0          # 跑道帶
DK = [0x9b, 0x9c, 0x9c, 0x9c, 0x9d]                 # 甲板灰
RW = [0x9c, 0x9d, 0x9d, 0x9d, 0x9e]                 # 跑道帶（較深）
WHITE, YEL = 0x91, 0x50
HL, H, HD, HDD, BLK = 0x94, 0x96, 0x98, 0x9a, 0x9f   # 船身/艦島淺灰


def xv(X): return (X - DECK_X0) * PXV


FONT = {   # 5x7
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '5': ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
}


def deck(rng, ramp=False):
    a = np.array(DK, np.uint8)[rng.integers(0, len(DK), (128, 64))]
    v0, v1 = int(round(xv(RUN_X0))), int(round(xv(RUN_X1)))
    a[v0:v1] = np.array(RW, np.uint8)[rng.integers(0, len(RW), (v1 - v0, 64))]
    a[v0, :] = 0x99; a[v1 - 1, :] = 0x99                      # 跑道邊線（淡）
    vc = int(round(xv(RUN_C)))
    for u in range(0, 64, 32): a[vc - 1:vc + 1, u + 4:u + 22] = WHITE   # 中心虛線
    a[0, :] = 0x9a; a[127, :] = 0x9a
    if ramp:                                                   # 滑跳甲板：白色導引箭頭
        for k in range(10):
            a[vc - 1 - k:vc + 1 - k, 40 + k] = WHITE; a[vc - 1 + k:vc + 1 + k, 40 + k] = WHITE
    return a


def glyph(a, ch, u0, v0, s, up_u=True):
    """字的「上」沿 -u（從艦尾看向艦艏讀：字頂朝艦艏 = +u）。up_u=True：字頂朝 +u"""
    g = FONT[ch]
    for r in range(7):
        for c in range(5):
            if g[r][c] == '1':
                uu = u0 + (6 - r) * s if up_u else u0 + r * s
                vv = v0 + c * s
                a[vv:vv + s, uu:uu + s] = WHITE


def side_glyph(a, ch, u0, v0, s, col):
    g = FONT[ch]
    for r in range(7):
        for c in range(5):
            if g[r][c] == '1': a[v0 + r * s:v0 + (r + 1) * s, u0 + c * s:u0 + (c + 1) * s] = col


def hull(rng, kind):
    a = np.full((48, 64), H, np.uint8)
    a[34:, :] = BLK                                   # 水線黑帶（z -3..+9.6，三視圖 y 133..141）
    a[33, :] = HD
    a[0:2, :] = HL
    a[12, :] = HD; a[24, :] = HD                      # 鋼板線
    for u in range(0, 64, 16): a[2:33, u] = np.where(rng.random(31) < .5, HD, a[2:33, u])
    if kind == 1:
        for u in range(5, 64, 9): a[9:11, u:u + 2] = BLK   # 舷窗
    else:
        a[6:14, 20:40] = HDD; a[7:13, 21:39] = HD          # 舷側開口
    return a


def isl(kind):
    a = np.full((32, 64), H, np.uint8)
    a[0, :] = HL; a[31, :] = HD
    for u in range(3, 64, 10): a[6:8, u:u + 3] = BLK      # 小窗
    for u0 in (12, 44): a[14:31, u0:u0 + 6] = HDD; a[15:31, u0 + 1:u0 + 5] = HD   # 門
    if kind == 'ISLR':
        a[14:31, 12:18] = H; a[14:31, 44:50] = H
        for k, ch in enumerate('R05'): side_glyph(a, ch, 14 + k * 13, 12, 2, 0x9e)
    return a


def bridge():
    a = np.full((16, 64), H, np.uint8)
    a[0:2, :] = HL
    for u in range(1, 64, 4): a[4:10, u:u + 3] = 0x9e
    a[12, :] = HD
    return a


def isl2():
    a = np.full((16, 64), H, np.uint8)
    a[0, :] = HL; a[15, :] = HD
    for u in range(4, 64, 8): a[5:7, u:u + 2] = BLK
    return a


def gallery():
    a = np.full((16, 64), H, np.uint8)
    a[0:2, :] = HL; a[2:4, :] = 0x9b
    for u in range(0, 64, 3): a[4:7, u] = HD          # 欄杆
    a[12:, :] = HD
    return a


def radar():
    a = np.full((32, 32), 0x9d, np.uint8)
    for k in range(0, 32, 3): a[k, :] = 0x9b
    for k in range(0, 32, 4): a[:, k] = 0x9e
    a[0:2, :] = 0x9a; a[30:, :] = 0x9a
    return a


def funnel():
    a = np.full((32, 32), H, np.uint8)
    a[0:3, :] = BLK
    for v in range(8, 30, 6): a[v, 4:28] = HD           # 百葉
    return a


def build_img():
    rng = np.random.default_rng(5)
    img = np.full((256, 256), H, np.uint8)

    def put(name, arr):
        u0, u1, v0, v1 = TILES[name]
        assert arr.shape == (v1 - v0 + 1, u1 - u0 + 1), (name, arr.shape)
        img[v0:v1 + 1, u0:u1 + 1] = arr
    put('DECK', deck(rng))
    n = deck(rng); vc = int(round(xv(RUN_C)))
    glyph(n, 'N', 8, vc - 15, 6); put('DECKN', n)                     # 大 N：字頂朝艦艏（從艦尾進場看得正）
    s = deck(rng)
    yy, xx = np.mgrid[0:128, 0:64]
    vs = xv(18.0); r = (yy - vs) ** 2 + ((xx - 32) * 1.0) ** 2
    s[(r < 15 ** 2) & (r >= 13 ** 2)] = WHITE; s[(abs(yy - vs) < 1) & (abs(xx - 32) < 13)] = WHITE
    put('SPOT', s)
    put('RAMP', deck(rng, ramp=True))
    put('HULL', hull(rng, 1)); put('HULL2', hull(rng, 2))
    put('ISL', isl('ISL')); put('ISLR', isl('ISLR')); put('BRIDGE', bridge()); put('ISL2', isl2())
    put('GALLERY', gallery()); put('RADAR', radar()); put('FUNNEL', funnel())
    return img


def write_pic(tmpl, out, img):
    d = bytearray(open(tmpl, 'rb').read())
    w, h = struct.unpack_from('<II', d, 2); po = struct.unpack_from('<I', d, 10)[0]
    assert (w, h) == (256, 256), (w, h)
    d[po:po + 65536] = img[::-1].tobytes()
    open(out, 'wb').write(d)


if __name__ == '__main__':
    img = build_img()
    write_pic(sys.argv[1], sys.argv[2], img)
    if len(sys.argv) > 3:
        from PIL import Image
        pal = np.frombuffer(open(_REPO + '/PIC/PALETTE.PAL', 'rb').read()[:768], np.uint8).reshape(256, 3).astype(int) * 4
        pal = np.clip(pal, 0, 255).astype(np.uint8); pal[0xFF] = (255, 0, 255)
        Image.fromarray(pal[img]).resize((768, 768), Image.NEAREST).save(sys.argv[3])
