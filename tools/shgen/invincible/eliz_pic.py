#!/usr/bin/env python3
"""_ELIZ.PIC：伊莉莎白女王級航艦（HMS Queen Elizabeth R08）貼圖（256x256，FA 全域調色盤）。
甲板 = _INVINC 畫法（inv_pic.deck，ELIZ_2 起）：0x48 底 + 0x9e 抖色污漬、左舷跑道帶、白邊線、白色中心虛線、黃邊線，
加升降機黑黃虛線框；船身淺灰、艦島窗、R08 舷號、Flyco 綠色玻璃。
用法：python3 eliz_pic.py 樣板.PIC 輸出.PIC [預覽.png]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import inv_pic as P

# (u0, u1, v0, v1)；甲板 tile：u 沿 fwd，v 沿 x（左舷 → 右舷）
TILES = {
    'DECK':  (0, 63, 0, 127),
    'DECKR': (64, 127, 0, 127),       # u=0 有紅色橫線
    'LIFTA': (128, 191, 0, 127),      # 右舷升降機前半（黑黃虛線框）
    'LIFTB': (192, 255, 0, 127),      # 後半
    'WALL':  (0, 63, 128, 175),       # 舷側（飛行甲板外伸部）z ZD..ZK
    'WALL2': (64, 127, 128, 175),     # 同上 + 深色長開口
    'ISL':   (128, 191, 128, 159),
    'ISLR':  (192, 255, 128, 159),    # R08
    'BRIDGE': (128, 191, 160, 175),   # 艦橋窗（綠玻璃）
    'ISL2':  (192, 255, 160, 175),
    'HULLL': (0, 63, 176, 207),       # 下船身 z ZK..ZB：灰 + 黑線 + 紅色船底漆
    'FLYCO': (64, 127, 176, 191),     # 後艦島飛行管制室玻璃
    'FUNNEL': (128, 159, 176, 207),
}
DECK_X0, DECK_X1 = -92.0, 90.0
PXV = 128 / (DECK_X1 - DECK_X0)
RUN_X0, RUN_X1, RUN_C = -42.0, -7.0, -26.0
RED_X = (-48.0, -2.3)
LIFT_X = (49.0, 89.0)
BASE, STAIN = P.BASE, P.STAIN      # 0x48 / 0x9e（同 INVINC）
WHITE, RED, YEL, BLK = 0x91, 0xb1, 0xbc, 0x9f
TEAL = 0x8d
HL, H, HD, HDD = 0x94, 0x96, 0x98, 0x9a


def xv(X): return (X - DECK_X0) * PXV


def deck(kind):
    """無敵號（inv_pic）甲板畫法：0x48 底 + 0x9e Bayer 抖色污漬、跑道帶較暗、白邊線、白色中心虛線、黃色甲板邊線、繫留點；
    只多升降機黑黃虛線框（LIFTA/LIFTB）"""
    P.DECK_X0, P.DECK_X1, P.PXV = DECK_X0, DECK_X1, PXV
    P.RUN_X0, P.RUN_X1, P.RUN_C = RUN_X0, RUN_X1, RUN_C
    a = P.deck(None)
    if kind in ('LA', 'LB'):
        l0, l1 = int(round(xv(LIFT_X[0]))), int(round(xv(LIFT_X[1])))
        dash = lambda n: np.where((np.arange(n) // 3) % 2 == 0, YEL, BLK)
        a[l0, :] = dash(64); a[l0 + 1, :] = dash(64)
        if kind == 'LA': a[l0:l1, 2] = dash(l1 - l0); a[l0:l1, 3] = dash(l1 - l0)
        else: a[l0:l1, 61] = dash(l1 - l0); a[l0:l1, 60] = dash(l1 - l0)
    return a


def wall(kind, rng):
    a = np.full((48, 64), H, np.uint8)
    a[0:2, :] = HL; a[2:4, :] = 0x9b                         # 甲板邊走廊
    for u in range(0, 64, 3): a[4:6, u] = HD
    a[8, :] = HD
    for u in range(0, 64, 16): a[9:47, u] = np.where(rng.random(38) < .5, HD, a[9:47, u])
    a[47, :] = HDD
    if kind == 2: a[40:44, 6:58] = BLK; a[39, 6:58] = HDD    # 舷側長開口（三視圖的深色長條）
    else:
        for u in range(6, 64, 12): a[18:20, u:u + 3] = BLK  # 舷窗
    return a


def hull_low():
    a = np.full((32, 64), H, np.uint8)        # z ZK(15) .. ZB(-6)：21 vu / 32 px
    zrow = lambda z: int(round((15 - z) * 32 / 21))
    a[zrow(2.5):zrow(0.5), :] = BLK            # 水線上黑線
    a[zrow(0.5):, :] = 0xb0                    # 紅色船底漆（水線以下）
    a[0, :] = HDD
    return a


def isl(kind):
    a = np.full((32, 64), H, np.uint8)
    a[0, :] = HL; a[31, :] = HD
    for u in range(3, 64, 10): a[6:8, u:u + 3] = BLK
    for u0 in (12, 44): a[18:31, u0:u0 + 5] = HDD; a[19:31, u0 + 1:u0 + 4] = HD
    if kind == 'ISLR':
        a[:, :] = HD; a[0, :] = HL
        for k, ch in enumerate('R08'): P.side_glyph(a, ch, 14 + k * 13, 9, 2, 0x9e)
        a[25:29, 20:44] = HDD
    return a


def glass(col):
    a = np.full((16, 64), H, np.uint8)
    a[0:2, :] = HL
    a[3:11, :] = col
    for u in range(0, 64, 6): a[3:11, u] = HD
    a[12, :] = HD
    return a


def build_img():
    rng = np.random.default_rng(8)
    P.FONT['8'] = ["01110", "10001", "10001", "01110", "10001", "10001", "01110"]
    img = np.full((256, 256), H, np.uint8)

    def put(name, arr):
        u0, u1, v0, v1 = TILES[name]
        assert arr.shape == (v1 - v0 + 1, u1 - u0 + 1), (name, arr.shape)
        img[v0:v1 + 1, u0:u1 + 1] = arr
    put('DECK', deck('')); put('DECKR', deck('R')); put('LIFTA', deck('LA')); put('LIFTB', deck('LB'))
    put('WALL', wall(1, rng)); put('WALL2', wall(2, rng)); put('HULLL', hull_low())
    put('ISL', isl('ISL')); put('ISLR', isl('ISLR')); put('BRIDGE', glass(TEAL)); put('ISL2', P.isl2())
    put('FLYCO', glass(TEAL)); put('FUNNEL', P.funnel())
    return img


if __name__ == '__main__':
    img = build_img()
    P.write_pic(sys.argv[1], sys.argv[2], img)
    if len(sys.argv) > 3:
        from PIL import Image
        pal = np.frombuffer(open(P._REPO + '/PIC/PALETTE.PAL', 'rb').read()[:768], np.uint8).reshape(256, 3).astype(int) * 4
        pal = np.clip(pal, 0, 255).astype(np.uint8); pal[0xFF] = (255, 0, 255)
        Image.fromarray(pal[img]).resize((768, 768), Image.NEAREST).save(sys.argv[3])
