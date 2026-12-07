#!/usr/bin/env python3
"""_ESSEX.PIC：Essex 航艦貼圖（256x256，用 FA 全域調色盤）。
木甲板（橫向木板）、攔截索、中心虛線、升降機框、艦號 9、船身海軍藍（Measure 21）、機庫開口、艦橋窗、SK 雷達網。
用法：python3 essex_pic.py 樣板.PIC 輸出.PIC [預覽.png]"""
import sys, os, struct
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
import numpy as np

# (u0, u1, v0, v1)：v 往下 = 世界往下（影像列）
TILES = {
    'WOOD':  (0, 63, 0, 127),
    'WIRE':  (64, 127, 0, 127),
    'NUM9A': (128, 191, 0, 127),
    'NUM9B': (192, 255, 0, 127),
    'ELEV':  (0, 63, 128, 255),
    'HULL':  (64, 127, 128, 175),
    'HANGAR': (128, 191, 128, 175),
    'HANGAR2': (192, 255, 128, 175),
    'GALLERY': (64, 127, 176, 191),
    'ISL':   (128, 191, 176, 207),
    'BRIDGE': (192, 255, 176, 191),
    'ISL2':  (192, 255, 192, 207),
    'SK':    (64, 95, 192, 223),
    'PLAT':  (96, 127, 192, 223),
    'NAVY':  (128, 191, 208, 223),
}
WOOD = [0x57, 0x58, 0x58, 0x59, 0x59, 0x5a]
SEAM = 0x5b
NAV_L, NAV, NAV_D, NAV_DD, BLK = 0x4b, 0x4a, 0x49, 0x48, 0x45
WHITE = 0x91
DECK_X0, DECK_X1 = -33.6, 39.3          # 主甲板寬（vu）→ v 0..127
PXV = 128 / (DECK_X1 - DECK_X0)


def xv(X): return (X - DECK_X0) * PXV


def wood(rng):
    a = np.zeros((128, 64), np.uint8)
    # 橫向木板：每片 3 px 寬（沿 fwd = u 方向），長度方向沿 v；接縫隨機錯開
    for u0 in range(0, 64, 3):
        v = 0
        while v < 128:
            L = int(rng.integers(18, 40))
            c = WOOD[int(rng.integers(0, len(WOOD)))]
            a[v:v + L, u0:u0 + 3] = c
            a[min(127, v + L - 1), u0:u0 + 3] = SEAM if rng.random() < .7 else c
            v += L
        if u0 + 2 < 64: a[:, u0 + 2] = np.where(rng.random(128) < .55, SEAM, a[:, u0 + 2])
    # 繫留點（淺色小點）
    for u in range(5, 64, 16):
        for vv in range(10, 128, 22): a[vv, u] = 0x55
    # 中心虛線（X=0）
    vc = int(round(xv(0)))
    for u in range(0, 64, 16): a[vc - 1:vc + 1, u + 2:u + 10] = WHITE
    return a


def glyph9(a, u0, v0, w, h, flip):
    """方塊字 9：字的「上」沿 +u（flip 時沿 -u），字的「右」沿 +v（flip 時沿 -v）。w=寬(v 方向)，h=高(u 方向)"""
    s = 5
    m = np.zeros((h, w), bool)            # m[row=字的上→下, col=字的左→右]
    m[0:s, :] = 1; m[:h // 2 + s // 2, 0:s] = 1; m[:, w - s:] = 1
    m[h // 2 - s // 2:h // 2 + s - s // 2, :] = 1; m[h - s:, :] = 1
    for r in range(h):
        for c in range(w):
            if not m[r, c]: continue
            u = (h - 1 - r) if not flip else r
            v = c if not flip else (w - 1 - c)
            a[v0 + v, u0 + u] = WHITE


def hull(rng):
    a = np.full((48, 64), NAV_D, np.uint8)
    a[44:, :] = BLK                                   # 水線黑帶（z -2..1）
    a[28, :] = NAV_DD; a[14, :] = NAV_DD              # 鋼板線
    for u in range(3, 64, 7): a[8, u] = BLK; a[8, u + 1] = BLK   # 舷窗
    for u in range(0, 64, 16): a[0:44, u] = np.where(rng.random(44) < .5, NAV_DD, a[0:44, u])
    return a


def hangar(kind):
    a = np.full((48, 64), NAV, np.uint8)
    a[46:, :] = NAV_DD                                 # 機庫甲板線
    if kind == 1:                                      # 機庫側開口（捲門）
        for u0 in (4, 36):
            a[12:44, u0:u0 + 24] = 0x44
            for v in range(13, 44, 3): a[v, u0:u0 + 24] = NAV_DD
            a[12:44, u0] = NAV_L; a[12, u0:u0 + 24] = NAV_L
    else:
        for u0 in (6, 40):                             # 門 + 通風口
            a[22:44, u0:u0 + 8] = NAV_DD; a[23:44, u0 + 1:u0 + 7] = BLK
        for u0 in (22, 28):
            a[16:22, u0:u0 + 4] = NAV_DD
        for u in range(2, 64, 9): a[6, u] = BLK
    return a


def gallery():
    a = np.full((16, 64), NAV_DD, np.uint8)
    a[0:2, :] = NAV_L; a[5, :] = NAV
    for u in range(0, 64, 4): a[2:6, u] = NAV
    a[12:, :] = BLK
    return a


def isl(kind):
    if kind == 'BRIDGE':
        a = np.full((16, 64), NAV, np.uint8)
        a[0:2, :] = NAV_L
        for u in range(1, 64, 5): a[5:10, u:u + 3] = 0x8f
        a[11, :] = NAV_DD
        return a
    a = np.full((32 if kind == 'ISL' else 16, 64), NAV, np.uint8)
    h = a.shape[0]
    a[0, :] = NAV_L
    for u in range(3, 64, 8): a[5, u:u + 2] = BLK
    if kind == 'ISL':
        for u0 in (10, 42): a[14:31, u0:u0 + 7] = NAV_DD; a[15:31, u0 + 1:u0 + 6] = NAV_D
        a[20, :] = NAV_D
    else:
        a[h - 1, :] = NAV_DD
    return a


def sk():
    a = np.full((32, 32), 0xFF, np.uint8)
    a[0:2, :] = 0x9e; a[30:, :] = 0x9e; a[:, 0:2] = 0x9e; a[:, 30:] = 0x9e
    for k in range(4, 30, 4): a[k, :] = 0x9d; a[:, k] = 0x9d
    return a


def plat():
    a = np.full((32, 32), NAV_DD, np.uint8)
    for k in range(0, 32, 4): a[k, :] = NAV_D
    return a


def build_img():
    rng = np.random.default_rng(9)
    img = np.full((256, 256), NAV, np.uint8)

    def put(name, arr):
        u0, u1, v0, v1 = TILES[name]
        assert arr.shape == (v1 - v0 + 1, u1 - u0 + 1), (name, arr.shape)
        img[v0:v1 + 1, u0:u1 + 1] = arr
    w = wood(rng); put('WOOD', w)
    ww = wood(rng)
    for u in (14, 15, 46, 47): ww[:, u] = 0x5e                          # 攔截索
    for u in (14, 46): ww[0:3, u - 1:u + 3] = NAV_DD; ww[125:, u - 1:u + 3] = NAV_DD
    put('WIRE', ww)
    vc = int(round(xv(3.4)))
    n = wood(rng); glyph9(n, 6, vc - 16, 32, 54, False); put('NUM9A', n)
    n = wood(rng); glyph9(n, 4, vc - 16, 32, 54, True); put('NUM9B', n)
    e = wood(rng)
    va, vb = int(round(xv(-9.9))), int(round(xv(24.4)))
    e[va, 1:63] = WHITE; e[vb, 1:63] = WHITE; e[va:vb + 1, 1] = WHITE; e[va:vb + 1, 62] = WHITE
    e[va + 1:vb, 2:62] = np.where(e[va + 1:vb, 2:62] == SEAM, 0x5c, e[va + 1:vb, 2:62])
    put('ELEV', e)
    put('HULL', hull(rng)); put('HANGAR', hangar(1)); put('HANGAR2', hangar(2))
    put('GALLERY', gallery()); put('ISL', isl('ISL')); put('BRIDGE', isl('BRIDGE')); put('ISL2', isl('ISL2'))
    put('SK', sk()); put('PLAT', plat())
    return img


def write_pic(tmpl, out, img):
    d = bytearray(open(tmpl, 'rb').read())
    w, h = struct.unpack_from('<II', d, 2); po = struct.unpack_from('<I', d, 10)[0]
    assert (w, h) == (256, 256)
    d[po:po + 65536] = img[::-1].tobytes()          # 檔案由下往上存
    open(out, 'wb').write(d)


if __name__ == '__main__':
    img = build_img()
    write_pic(sys.argv[1], sys.argv[2], img)
    if len(sys.argv) > 3:
        from PIL import Image
        pal = np.frombuffer(open(_REPO + '/PIC/PALETTE.PAL', 'rb').read()[:768], np.uint8).reshape(256, 3).astype(int) * 4
        pal = np.clip(pal, 0, 255).astype(np.uint8); pal[0xFF] = (255, 0, 255)
        Image.fromarray(pal[img]).resize((768, 768), Image.NEAREST).save(sys.argv[3])
