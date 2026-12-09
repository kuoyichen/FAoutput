#!/usr/bin/env python3
"""_SHOK.PIC：日本海軍航艦 翔鶴（Shokaku，1942 年 10 月）貼圖（256x256，FA 全域調色盤）。
顏色照 Kuoyi 的 shipbucket 三視圖：木甲板 (202,169,126) + 灰色縱向木板線、三條白色縱線、黑色攔截索、灰色升降機、
艦艉紅白條紋、艦艏灰鋼板 + 白色放射線、「シ」識別字、船身灰 (165,165,169)、水線下紅 (183,95,95)。
甲板 tile：u 沿 fwd（64 px = 36 vu），v 沿 x（左舷 → 右舷，DECK_X0..DECK_X1）；半解析度 tile v 只有 64 px。
用法：python3 shok_pic.py 樣板.PIC 輸出.PIC [預覽.png]"""
import sys, os, struct
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
import numpy as np

TILES = {
    'WOOD':  (0, 63, 0, 127),
    'WIRE':  (64, 127, 0, 127),      # 攔截索在 u 32
    'ELEV':  (128, 191, 0, 127),     # 中、後升降機（u 2..61，x -14.5..16）
    'ELEVF': (192, 255, 0, 127),     # 前升降機（x -19..21）
    'STRIPE': (0, 31, 128, 191),     # 半解析度：艦艉紅白條紋
    'KANA':  (32, 95, 128, 191),     # 半解析度：「シ」
    'BOW':   (96, 159, 128, 191),    # 半解析度：艦艏鋼板 + 放射白線（u 整格 = f 254..292）
    'BARR':  (160, 223, 128, 191),   # 半解析度：兩道防護網
    'WIND':  (224, 255, 128, 191),   # 半解析度 u 也半解析度：遮風柵
    'HULL':  (0, 63, 192, 223),      # 下船身 z ZB..ZQ
    'HULL2': (64, 127, 192, 207),    # z ZQ..ZF
    'HANGAR': (64, 127, 208, 239),   # z ZF..ZDB 機庫側（走廊開口）
    'HANGAR2': (128, 191, 192, 223),
    'GALLERY': (128, 191, 224, 239), # 甲板邊 ZDB..ZD
    'ISL':   (192, 255, 192, 223),
    'BRIDGE': (192, 255, 224, 239),
    'RADAR': (0, 31, 224, 255),      # 21 號電探（透明網）
    'MOUTH': (32, 63, 224, 255),     # 煙囪口
    'ISL2':  (64, 127, 240, 255),
    'PLAT':  (128, 191, 240, 255),
}
DECK_X0, DECK_X1 = -36.0, 34.0
PXV = 128 / (DECK_X1 - DECK_X0)
WOODS = [0x56] * 8 + [0x57, 0x55]
SEAM = 0x97                       # 圖上木板線是灰色
WHITE, RED, BLK, DARK = 0x91, 0xa1, 0x9e, 0x9d
G_L, G, G_D, G_DD = 0x95, 0x97, 0x99, 0x9b       # 船灰 (165,165,169) = 0x97
HULLRED = 0x7b
LINES_X = (-10.0, 0.0, 10.4)      # 三條白色縱線


def xv(X): return (X - DECK_X0) * PXV


def wood(rng, h=128):
    """縱向木板（沿 u），每 4 px 一條灰色木板線；h=64 是半解析度"""
    k = h / 128
    a = np.zeros((h, 64), np.uint8)
    for v0 in range(0, h, 4):
        u = int(rng.integers(0, 64)); done = 0
        while done < 64:                  # 木板段沿 u 循環排滿（tile 接起來沒有接縫）
            L = min(int(rng.integers(20, 48)), 64 - done)
            c = WOODS[int(rng.integers(0, len(WOODS)))]
            for uu in range(u, u + L): a[v0:v0 + 3, uu % 64] = c
            u += L; done += L
        a[min(h - 1, v0 + 3), :] = SEAM
    for X in LINES_X:
        v = int(round(xv(X) * k))
        a[v - (1 if X == 0 and h == 128 else 0):v + 1, :] = WHITE
    return a


def wire(a, u, h=128):
    k = h / 128
    v0, v1 = int(round(xv(-28) * k)), int(round(xv(27) * k))
    a[v0:v1, u] = BLK
    for v in (v0, v1 - 1): a[v - 2:v + 3, u - 1:u + 2] = BLK


def elev(a, x0, x1, h=128):
    """灰色圓角升降機，白線照畫在上面"""
    v0, v1 = int(round(xv(x0))), int(round(xv(x1)))
    u0, u1 = 2, 61
    c = 7
    for v in range(v0, v1 + 1):
        for u in range(u0, u1 + 1):
            dv = max(0, max(v0 + c - v, v - (v1 - c))); du = max(0, max(u0 + c - u, u - (u1 - c)))
            r = (dv * dv + du * du) ** 0.5
            if r <= c - 1: a[v, u] = G
            elif r <= c: a[v, u] = BLK
    for X in LINES_X:
        v = int(round(xv(X)))
        if X == 0: a[v - 1:v + 1, u0 + 2:u1 - 1] = WHITE
        else: a[v, u0 + 2:u1 - 1] = WHITE


def stripe():
    a = np.full((64, 32), WHITE, np.uint8)
    for v in range(64):
        if (v // 3) % 2 == 0: a[v, :] = RED
    a[:, 0] = G_D
    return a


def kana(rng):
    a = wood(rng, 64)
    # 「シ」（圖上：一道斜白線 + 兩點），位置 f 240..251、x -7..+6（u 以 f 245.5 為中心）
    U = lambda f: int(round(32 + (f - 245.5) * 64 / 36))
    V = lambda X: int(round(xv(X) / 2))
    for t in np.linspace(0, 1, 60):
        f = 240 + 9 * t; X = -6.7 + 13 * t
        a[V(X) - 1:V(X) + 1, U(f) - 1:U(f) + 1] = WHITE
    for f, X in ((250.5, -4.5), (250.5, -1.0)):
        a[V(X) - 1:V(X) + 1, U(f) - 1:U(f) + 1] = WHITE
    return a


def bow():
    a = np.full((64, 64), G, np.uint8)
    a[:, 63] = BLK; a[0, :] = BLK; a[63, :] = BLK
    a[:, 0] = BLK
    vc = xv(0) / 2
    for X in np.linspace(-20, 22, 9):
        vt = xv(X) / 2
        for u in range(1, 62):
            t = u / 62.0
            v = int(round(vt + (vc - vt) * t))
            if 0 < v < 63: a[v, u] = WHITE
    return a


def barr(rng):
    a = wood(rng, 64)
    U = lambda f: int(round(32 + (f - 48.5) * 64 / 36))
    v0, v1 = int(round(xv(-30) / 2)), int(round(xv(27) / 2))
    for f in (37, 44, 53, 60):
        u = U(f); a[v0:v1, u] = BLK
    for fa, fb in ((37, 44), (53, 60)):
        for v in (v0, v1 - 1): a[v, U(fa):U(fb) + 1] = BLK
    return a


def wind(rng):
    a = wood(rng, 64)[:, :32].copy()
    U = lambda f: int(round(16 + (f - 150.5) * 32 / 36))
    v0, v1 = int(round(xv(-25) / 2)), int(round(xv(25) / 2))
    u0, u1 = U(144), U(157)
    a[v0:v1, u0:u1 + 1] = G_D
    for v in range(v0, v1, 3): a[v, u0:u1 + 1] = BLK
    a[v0:v1, u0] = BLK; a[v0:v1, u1] = BLK
    return a


def hull(rng):
    """z ZB(-2)..ZQ(15)：32 px / 17 vu；z<0 紅色船底"""
    a = np.full((32, 64), G, np.uint8)
    zrow = lambda z: int(round((15 - z) * 32 / 17))
    a[zrow(0):, :] = HULLRED
    a[zrow(0) - 1, :] = G_DD
    for u in range(2, 64, 5): a[zrow(9), u] = BLK                      # 舷窗
    for u in range(4, 64, 7): a[zrow(5.5), u] = BLK
    a[zrow(12), :] = G_D
    for u in range(0, 64, 16): a[1:zrow(0) - 1, u] = np.where(rng.random(zrow(0) - 2) < .4, G_D, a[1:zrow(0) - 1, u])
    return a


def hull2(rng):
    a = np.full((16, 64), G, np.uint8)
    for u in range(1, 64, 4): a[7, u] = BLK
    a[0, :] = G_D
    a[13, :] = G_D
    return a


def hangar(kind):
    a = np.full((32, 64), G, np.uint8)
    a[30:, :] = G_D
    if kind == 1:                       # 走廊開口（深色）+ 支柱
        a[2:14, :] = DARK
        for u in range(0, 64, 8): a[2:14, u:u + 2] = G_D
        a[14, :] = G_DD
        for u in range(3, 64, 6): a[20, u] = BLK
    else:
        a[3:9, :] = DARK
        for u in range(0, 64, 6): a[3:9, u] = G_D
        for u0 in (10, 42): a[14:29, u0:u0 + 8] = G_D; a[15:29, u0 + 1:u0 + 7] = BLK
        for u in range(2, 64, 5): a[22, u] = BLK
    return a


def gallery():
    a = np.full((16, 64), G_D, np.uint8)
    a[0:2, :] = G_L; a[2, :] = BLK
    a[12:, :] = G_DD
    return a


def isl():
    a = np.full((32, 64), G, np.uint8)
    a[0, :] = G_L
    for u in range(3, 64, 6): a[6:8, u:u + 2] = BLK
    for u in range(5, 64, 9): a[18:20, u:u + 2] = BLK
    a[31, :] = G_D
    return a


def bridge():
    a = np.full((16, 64), G, np.uint8)
    a[0:2, :] = G_L
    a[4:10, :] = 0x9c
    for u in range(0, 64, 4): a[4:10, u] = G_D
    a[12, :] = G_D
    return a


def isl2():
    a = np.full((16, 64), G, np.uint8)
    a[0, :] = G_L; a[15, :] = G_D
    for u in range(4, 64, 8): a[6:8, u:u + 2] = BLK
    return a


def radar():
    a = np.full((32, 32), 0xFF, np.uint8)
    a[0:2, :] = BLK; a[30:, :] = BLK; a[:, 0:2] = BLK; a[:, 30:] = BLK
    for k in range(4, 30, 4): a[k, :] = DARK; a[:, k] = DARK
    return a


def mouth():
    a = np.full((32, 32), 0x9f, np.uint8)
    a[0:2, :] = G_D; a[30:, :] = G_D; a[:, 0:2] = G_D; a[:, 30:] = G_D
    for k in range(6, 30, 6): a[2:30, k] = 0x9e
    return a


def plat():
    a = np.full((16, 64), G_D, np.uint8)
    for k in range(0, 64, 4): a[:, k] = G_DD
    return a


def build_img():
    rng = np.random.default_rng(11)
    img = np.full((256, 256), G, np.uint8)

    def put(name, arr):
        u0, u1, v0, v1 = TILES[name]
        assert arr.shape == (v1 - v0 + 1, u1 - u0 + 1), (name, arr.shape)
        img[v0:v1 + 1, u0:u1 + 1] = arr
    put('WOOD', wood(rng))
    w = wood(rng); wire(w, 32); put('WIRE', w)
    e = wood(rng); elev(e, -14.5, 16.0); put('ELEV', e)
    e = wood(rng); elev(e, -19.2, 20.8); put('ELEVF', e)
    put('STRIPE', stripe()); put('KANA', kana(rng)); put('BOW', bow()); put('BARR', barr(rng)); put('WIND', wind(rng))
    put('HULL', hull(rng)); put('HULL2', hull2(rng)); put('HANGAR', hangar(1)); put('HANGAR2', hangar(2))
    put('GALLERY', gallery()); put('ISL', isl()); put('BRIDGE', bridge()); put('RADAR', radar()); put('MOUTH', mouth())
    put('ISL2', isl2()); put('PLAT', plat())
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
