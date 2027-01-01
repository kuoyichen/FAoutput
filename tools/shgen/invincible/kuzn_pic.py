#!/usr/bin/env python3
"""_KUZN.PIC：庫茲涅佐夫號（Admiral Kuznetsov 063）貼圖（256x256，FA 全域調色盤）。
上面 160 列 = 整片飛行甲板一張圖（u 沿 f：-381..381，v 沿 X：DX0..DX1），用 INVINC/ELIZ 的畫法：
0x48 底 + 0x9e Bayer 抖色污漬（世界座標下的大片柔和污漬，不是逐點雜色），標線照三視圖：
斜角降落區（兩條紅線 + 白色虛線中線 + 4 條攔阻索）、三條黃色起飛虛線、白色起降圈、黃圈、白色圓、
右舷兩座舷側升降機框、噴流偏流板、艦艏花崗岩發射艙蓋 6x2、甲板邊白線。
下面 96 列：舷側、下船身（含舷號 063）、艦島各面、煙囪。
用法：python3 kuzn_pic.py 樣板.PIC 輸出.PIC [預覽.png]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import inv_pic as P
import kuzn_geom as G

DX0, DX1 = -103.0, 92.0          # 甲板圖 v 方向的 X 範圍
DV = 160                         # 甲板圖高度（列）
TILES = {
    'DECKMAP': (0, 255, 0, DV - 1),
    'WALL':   (0, 63, 160, 191),      # 舷側 z ZD..ZK
    'HULLL':  (64, 127, 160, 191),    # 下船身 z ZK..ZB：灰 + 黑水線 + 紅船底漆
    'HULLN':  (128, 191, 160, 191),   # 艏部 z ZQ..ZW：舷號 063（白字）
    'ISL':    (192, 255, 160, 191),   # 艦島下層（舷窗、門）
    'ISLU':   (0, 63, 192, 223),      # 艦島上層（窗帶）
    'BRIDGE': (64, 127, 192, 207),    # 艦橋玻璃
    'ISL2':   (64, 127, 208, 223),
    'FUNNEL': (128, 159, 192, 223),
    'MARS':   (160, 191, 192, 223),   # Mars-Passat 八角形相位陣列
    'TOWER':  (192, 255, 192, 223),   # 主塔（圓筒）
}
BASE, STAIN = P.BASE, P.STAIN
PAINT_WIRES = True       # kuzn_wires.sh: False (wires drawn as lines)
WHITE, RED, YEL, BLK = 0x91, 0xb1, 0xbc, 0x9f
TEAL = 0x8d
HL, H, HD, HDD = 0x94, 0x96, 0x98, 0x9a


def u_of(f): return (f - G.F_AFT) * 255.0 / (G.F_FWD - G.F_AFT)
def v_of(x): return (x - DX0) * (DV - 1) / (DX1 - DX0)


def seg_dist(px, py, a, b):
    """點 (px,py) 到線段 a-b 的距離與沿線位置 t（世界單位）"""
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy)
    t = ((px - ax) * dx + (py - ay) * dy) / L
    tc = np.clip(t, 0, L)
    return np.hypot(px - (ax + dx * tc / L), py - (ay + dy * tc / L)), t


def inside(poly, px, py):
    n = len(poly); c = np.zeros(px.shape, bool)
    for k in range(n):
        (x1, y1), (x2, y2) = poly[k], poly[(k + 1) % n]
        m = ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-9) + x1)
        c ^= m
    return c


def deck_map():
    # 每個 texel 中心的世界座標（f, X）
    vv, uu = np.mgrid[0:DV, 0:256].astype(float)
    f = G.F_AFT + (uu) * (G.F_FWD - G.F_AFT) / 255.0
    x = DX0 + (vv) * (DX1 - DX0) / (DV - 1)
    a = np.full((DV, 256), BASE, np.uint8)
    # 柔和大片污漬（世界座標），胎痕沿降落區中線與長起飛線
    rng = np.random.default_rng(63)
    fld = np.zeros(f.shape)
    for _ in range(230):
        cf, cx = rng.uniform(G.F_AFT, G.F_FWD), rng.uniform(DX0, DX1)
        rf, rx = rng.uniform(9, 22), rng.uniform(5, 11)
        fld += np.exp(-(((f - cf) / rf) ** 2 + ((x - cx) / rx) ** 2))
    fld = np.clip(fld, 0, 1) * 0.55
    d, _ = seg_dist(f, x, (G.WIRES[0] - 60, G.lc(G.WIRES[0] - 60)), (G.WIRES[-1] + 90, G.lc(G.WIRES[-1] + 90)))
    fld += 0.3 * np.exp(-(d / 8.0) ** 2)
    d, _ = seg_dist(f, x, *G.TO_LONG)
    fld += 0.18 * np.exp(-(d / 7.0) ** 2)
    fld = np.clip(fld, 0, 0.95)
    a[fld > np.tile(P.BAYER, (DV // 4, 64))] = STAIN

    def paint(mask, col): a[mask] = col
    # 升降機（深一點的框）
    for f0, f1 in G.LIFTS:
        m = (f >= f0) & (f <= f1) & (x >= G.LIFT_X[0]) & (x <= G.LIFT_X[1])
        inner = (f >= f0 + 3.5) & (f <= f1 - 3.5) & (x >= G.LIFT_X[0] + 1.3) & (x <= G.LIFT_X[1] - 1.3)
        paint(m & ~inner, 0x9c)
    # 噴流偏流板
    for f0, f1, x0, x1 in G.JBD:
        m = (f >= f0) & (f <= f1) & (x >= x0) & (x <= x1)
        paint(m, 0x9b)
        paint(m & ((x < x0 + 1.3) | (x > x1 - 1.3)), 0x94)
    # 花崗岩發射艙蓋 6x2
    f0, f1, x0, x1 = G.GRANIT
    for i in range(6):
        for j in range(2):
            a0, a1 = f0 + (f1 - f0) * i / 6 + 0.8, f0 + (f1 - f0) * (i + 1) / 6 - 0.8
            b0, b1 = x0 + (x1 - x0) * j / 2 + 0.6, x0 + (x1 - x0) * (j + 1) / 2 - 0.6
            m = (f >= a0) & (f <= a1) & (x >= b0) & (x <= b1)
            paint(m, 0x9a); paint(m & (x > b0 + 1.3) & (x < b1 - 1.3) & (f > a0 + 3) & (f < a1 - 3), 0x98)
    # 降落區紅線（兩條邊線）
    for off, fa, fb in ((-G.LHW, -340, 110), (G.LHW, -355, 70)):
        dd, t = seg_dist(f, x, (fa, G.lc(fa) + off), (fb, G.lc(fb) + off))
        paint(dd < 0.9, RED)
    # 攔阻索（垂直於降落中線，深色）；PAINT_WIRES False = 改由 ship_wires.py 畫線（Kuoyi 2026-12-21）
    ang = math.atan(G.LK)
    for fw in (G.WIRES if PAINT_WIRES else []):
        c = (fw, G.lc(fw)); n = (-math.sin(ang), math.cos(ang))      # 沿索方向（橫跨降落區）
        dd, t = seg_dist(f, x, (c[0] - n[0] * 33, c[1] - n[1] * 33), (c[0] + n[0] * 33, c[1] + n[1] * 33))
        paint(dd < 1.2, BLK)
    # 降落區白色虛線中線
    dd, t = seg_dist(f, x, (-368, G.lc(-368)), (115, G.lc(115)))
    paint((dd < 0.8) & ((t % 9.0) < 5.0), WHITE)
    # 黃色起飛虛線
    for seg in (G.TO_LONG, G.TO_1, G.TO_2):
        dd, t = seg_dist(f, x, *seg)
        paint((dd < 0.8) & ((t % 10.0) < 5.5), YEL)
    # 起降圈（白圈 + 中央短十字）、黃圈、白色實心圓
    for cf, cx in G.SPOTS:
        r = np.hypot(f - cf, x - cx)
        paint((r < G.SPOT_R) & (r > G.SPOT_R - 1.4), WHITE)
        paint(((abs(f - cf) < 1.6) & (abs(x - cx) < 4)) | ((abs(x - cx) < 0.7) & (abs(f - cf) < 4)), WHITE)
    r = np.hypot(f - G.YSPOT[0], x - G.YSPOT[1]); paint((r < 10.5) & (r > 9.0), YEL)
    r = np.hypot(f - G.DISC[0], x - G.DISC[1]); paint(r < 7.5, WHITE)
    # 甲板邊白線（離外形 < 1.3 vu）
    ins = inside([(p[1], p[0]) for p in G.OUT], f, x)
    de = np.full(f.shape, 99.0)
    for k in range(len(G.OUT)):
        p, q = G.OUT[k], G.OUT[(k + 1) % len(G.OUT)]
        de = np.minimum(de, seg_dist(f, x, (p[1], p[0]), (q[1], q[0]))[0])
    paint(ins & (de < 1.3), HL)
    return a


def wall(rng):
    a = np.full((32, 64), H, np.uint8)           # z ZD..ZK（21 vu）
    a[0:2, :] = HL; a[2, :] = 0x9b
    for u in range(0, 64, 3): a[3:5, u] = HD       # 欄杆
    a[6, :] = HD
    for u in range(0, 64, 16): a[7:31, u] = np.where(rng.random(24) < .5, HD, a[7:31, u])
    for u in range(4, 64, 10): a[11:14, u:u + 4] = BLK   # 走廊開口
    a[20, :] = HD
    a[31, :] = HDD
    return a


def hull_low(rng):
    a = np.full((32, 64), H, np.uint8)            # z ZK(22) .. ZB(-6)：28 vu / 32 px
    zrow = lambda z: int(round((G.ZK - z) * 32 / (G.ZK - G.ZB)))
    a[0, :] = HDD
    for u in range(0, 64, 16): a[1:zrow(3), u] = np.where(rng.random(zrow(3) - 1) < .5, HD, a[1:zrow(3), u])
    a[zrow(3):zrow(0.5), :] = BLK
    a[zrow(0.5):, :] = 0xb0
    return a


def hull_num():
    a = np.full((32, 64), H, np.uint8)            # z ZQ(32) .. ZW(3)；側視圖 063 在 z 14..31
    for k, ch in enumerate('063'): P.side_glyph(a, ch, 8 + k * 17, 5, 2, WHITE)
    a[31, :] = HD
    return a


def isl(rng):
    a = np.full((32, 64), H, np.uint8)
    a[0, :] = HL; a[31, :] = HD; a[15, :] = HD
    for u in range(3, 64, 7): a[5:7, u:u + 2] = BLK; a[20:22, u + 3:u + 5] = BLK
    for u0 in (12, 44): a[23:31, u0:u0 + 5] = HDD
    for u in range(0, 64, 21): a[1:31, u] = HD
    return a


def isl_up():
    a = np.full((32, 64), H, np.uint8)
    a[0, :] = HL; a[31, :] = HD
    a[8:13, :] = 0x9e                               # 窗帶
    for u in range(0, 64, 5): a[8:13, u] = HD
    for u in range(2, 64, 9): a[20:22, u:u + 3] = BLK
    a[26, :] = HD
    return a


def glass():
    a = np.full((16, 64), H, np.uint8)
    a[0:2, :] = HL
    a[4:11, :] = TEAL
    for u in range(0, 64, 5): a[4:11, u] = HD
    a[12, :] = HD
    return a


def mars():
    """八角形相位陣列（深灰格子；角落是牆色，八角形外形由多邊形本身決定）"""
    a = np.full((32, 32), 0x9c, np.uint8)
    for k in range(2, 31, 3): a[k, 1:31] = 0x9d; a[1:31, k] = 0x9d
    a[0, :] = 0x9a; a[31, :] = 0x9a; a[:, 0] = 0x9a; a[:, 31] = 0x9a
    return a


def tower():
    a = np.full((32, 64), H, np.uint8)
    a[0:2, :] = HL
    for u in range(0, 64, 8): a[2:30, u] = HD
    a[10:14, :] = 0x9e
    for u in range(3, 64, 8): a[20:23, u:u + 2] = BLK
    a[30:, :] = HD
    return a


def build_img():
    rng = np.random.default_rng(8)
    P.FONT.setdefault('6', ["01110", "10000", "10000", "11110", "10001", "10001", "01110"])
    P.FONT.setdefault('3', ["11110", "00001", "00001", "01110", "00001", "00001", "11110"])
    img = np.full((256, 256), H, np.uint8)

    def put(name, arr):
        u0, u1, v0, v1 = TILES[name]
        assert arr.shape == (v1 - v0 + 1, u1 - u0 + 1), (name, arr.shape)
        img[v0:v1 + 1, u0:u1 + 1] = arr
    put('DECKMAP', deck_map()); put('WALL', wall(rng)); put('HULLL', hull_low(rng)); put('HULLN', hull_num())
    put('ISL', isl(rng)); put('ISLU', isl_up()); put('BRIDGE', glass()); put('ISL2', P.isl2())
    put('FUNNEL', P.funnel()); put('MARS', mars()); put('TOWER', tower())
    return img


if __name__ == '__main__':
    img = build_img()
    P.write_pic(sys.argv[1], sys.argv[2], img)
    if len(sys.argv) > 3:
        from PIL import Image
        pal = np.frombuffer(open(P._REPO + '/PIC/PALETTE.PAL', 'rb').read()[:768], np.uint8).reshape(256, 3).astype(int) * 4
        pal = np.clip(pal, 0, 255).astype(np.uint8); pal[0xFF] = (255, 0, 255)
        Image.fromarray(pal[img]).resize((768, 768), Image.NEAREST).save(sys.argv[3])
