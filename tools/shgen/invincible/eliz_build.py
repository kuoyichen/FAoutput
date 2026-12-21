#!/usr/bin/env python3
"""ELIZ.SH：伊莉莎白女王級航艦 HMS Queen Elizabeth R08（水線以上），WASP.SH 容器（essex_build 管線，同 INVINC.SH）。
三視圖（725x405，艦艏朝左）：全長 284 m = 675 px → 0.4207 m/px = 1.052 vu/px（vu = 0.4 m）。
座標 (x 右舷, f 前, z 上)，水線 z=0（紅色船底漆上緣 y 150），中線 = 三視圖平面列 303，f=0 在 px 372。
飛行甲板 z 48（水線上 19 m），寬 x -91.5..89.4，f -351..355；左舷/中央艏部 = 滑跳甲板 f 181..355（高 16.8 vu，出口約 11 度）。
雙艦島在右舷（前艦島 f 95..169 頂上 S1850M；後艦島 f -35..-119 + Flyco + 主桅 + R08）。沒有彈射器。
碰撞表：滑跳甲板 24 級等高 0x10 盒；滑跳 F0（inv_skijump，玩家飛機上坡時抬頭）。
用法：python3 eliz_build.py WASP.SH ELIZ.SH"""
import sys, os, struct, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inv_build as IB                      # 借 import_va / add_relocs（它會改 E.poly，下面還原）
import essex_build as E
import eliz_pic as P
import inv_skijump
E.poly = IB._poly0                          # 不要 INVINC 的 DZ 位移
E.TILES = P.TILES
poly, box, frustum, tquad, rect_xy = E.poly, E.box, E.frustum, E.tquad, E.rect_xy

VU = 1.052
ZD, ZB, ZW, ZK, ZQ = 48, -6, 3, 15, 28     # 飛行甲板、船底、水線上、外伸部下緣、艉部開放甲板下緣
F_AFT, F_FWD = -351, 355
R_F0, R_F1, R_H, R_W = 181.0, 355.0, 16.8, 51.5
GREY = [0x94, 0x96, 0x98, 0x9a]
DARK = [0x9b, 0x9c, 0x9d, 0x9e]
BLACK = 0x9f

# 飛行甲板外形（x, f），從艦艉左舷逆時針（上視）
OUT = [(-80, -351), (55, -351), (89.4, -326), (89.4, 192), (R_W, 223), (50.5, 280), (46, 320), (41, 345), (38, 355),
       (-38, 355), (-41, 345), (-46, 320), (-50.5, 280), (-R_W, 223), (-52.6, 208), (-91.5, 168), (-91.5, -330)]

def ramp_z(f):
    t = min(1.0, max(0.0, (f - R_F0) / (R_F1 - R_F0))); return ZD + R_H * t * t

DET = [2]
def zs(f):     # 外伸部（舷側甲板）下緣（遠距 LOD：艉部不挖開放甲板）
    if DET[0] < 2 and f <= 149: return ZK
    if f <= -236: return ZQ
    if f <= -232: return ZQ + (ZK - ZQ) * (f + 236) / 4
    if f <= 149: return ZK
    if f <= 204: return ZK + (39 - ZK) * (f - 149) / 55
    return 39 + (ramp_z(223) - 39) * min(1, (f - 204) / 19)

def edge_x(f, side):
    """甲板邊 x（side -1 左舷 / +1 右舷）"""
    pts = [p for p in OUT if (p[0] < 0) == (side < 0)]
    pts = sorted(pts, key=lambda p: p[1])
    fs = [p[1] for p in pts]; xs = [p[0] for p in pts]
    return float(np.interp(f, fs, xs))

STEM = [(ZB, 327), (0, 330), (ZW, 331.5), (9.5, 334.5), (20, 343), (ZQ, 351), (ZD, 354), (70, 355)]
def stem(z): return float(np.interp(z, [p[0] for p in STEM], [p[1] for p in STEM]))
W_LOW = [(149, 44), (220, 41), (260, 34), (300, 20), (320, 8), (327, 0)]
W_WL = [(149, 48), (223, 47), (260, 43), (300, 32), (320, 22), (331.5, 0)]
W_MID = [(149, 48), (223, 49), (280, 46), (320, 36), (345, 20), (351, 0)]
W_TOP = [(149, 48), (223, R_W), (280, 50.5), (320, 46), (345, 41), (355, 38)]
def wi(tab, f, mid): return mid if f <= tab[0][0] else float(np.interp(f, [p[0] for p in tab], [p[1] for p in tab]))

def ztop(f): return zs(f) if f <= 223 else ramp_z(f)

def levels(f):
    """每個站的 (z, 半寬)：船底、水線上、z 28、頂"""
    zt = ztop(f)
    return [(ZB, wi(W_LOW, f, 44)), (ZW, wi(W_WL, f, 48)), (min(ZQ, zt), wi(W_MID, f, 48)), (zt, wi(W_TOP, f, 48))]


# ---------------------------------------------------------------- 船身
def hull(detail):
    if detail >= 2: ST = [-351, -236, -232, -120, 20, 149, 175, 204, 223, 250, 280, 305, 320, 335, 345, 'S']
    elif detail == 1: ST = [-351, 149, 204, 223, 300, 'S']
    else: ST = [-351, 149, 223, 300, 'S']
    def Pt(i, k, s):
        f = ST[i]
        if f == 'S':
            if k == 3: return (s * 38, F_FWD, ramp_z(F_FWD))
            z = [ZB, ZW, ZQ][k]; return (0, stem(z), z)
        z, w = levels(f)[k]
        if w <= 0.01 or f >= stem(z): return (0, min(f, stem(z)), z)
        return (s * w, f, z)
    KL = [0, 1, 2, 3] if detail >= 2 else [0, 2, 3]
    for s in (-1, 1):
        for i in range(len(ST) - 1):
            for k, k2 in zip(KL[:-1], KL[1:]):
                q = [Pt(i, k, s), Pt(i + 1, k, s), Pt(i + 1, k2, s), Pt(i, k2, s)]
                fa, fb = q[0][1], q[1][1]
                if detail >= 2 and abs(fb - fa) > 3:
                    hi = max(p[2] for p in q)
                    if hi <= ZK + 0.5: tquad(q, (s, 0, 0), 'HULLL', 1, fa, fb, 2, ZK, ZB, tcol=0x96)
                    else: tquad(q, (s, 0.1, 0), 'WALL', 1, fa, fb, 2, ZD, ZK, tcol=0x96)
                else: poly(q, (s, 0.2, 0), GREY)
    # 艉板
    for k, k2 in zip(KL[:-1], KL[1:]):
        q = [Pt(0, k, -1), Pt(0, k, 1), Pt(0, k2, 1), Pt(0, k2, -1)]
        if detail >= 2: tquad(q, (0, -1, 0), 'HULLL', 0, -48, 48, 2, ZK, ZB, tcol=0x96)
        else: poly(q, (0, -1, 0), GREY)
    # 艏端（滑跳甲板唇口下的平面）
    n = len(ST) - 1
    poly([Pt(n, 2, 1), Pt(n, 3, 1), Pt(n, 3, -1)], (0, 1, 0.3), GREY)


# ---------------------------------------------------------------- 外伸部（舷側甲板下緣 + 舷牆）
def breakpoints(detail):
    if detail >= 2: b = [-351, -330, -326, -236, -232, -120, 20, 149, 168, 175, 192, 204, 208, 223]
    elif detail == 1: b = [-351, -330, -326, 149, 168, 192, 204, 223]
    else: b = [-351, -330, -326, 149, 168, 192, 223]
    return b

def sponsons(detail):
    fs = breakpoints(detail)
    for s in (-1, 1):
        for fa, fb in zip(fs[:-1], fs[1:]):
            wa, wb = levels(fa)[3][1], levels(fb)[3][1]
            ea, eb = edge_x(fa, s), edge_x(fb, s)
            q = [(s * wa, fa, zs(fa)), (ea, fa, zs(fa)), (eb, fb, zs(fb)), (s * wb, fb, zs(fb))]
            poly(q, (0, 0, -1), col=0x9a)
    # 艉端下緣（艉板 -351 外的那條；艉板就在甲板後緣，只補兩側切角）
    # 舷牆：沿外形，窄艏部（f>223）以外
    walls = []
    for a, b in zip(OUT, OUT[1:] + OUT[:1]):
        if a[1] >= 223 - 0.01 and b[1] >= 223 - 0.01: continue
        walls.append((a, b))
    for a, b in walls:
        cut = sorted(set([a[1], b[1]] + [f for f in fs if min(a[1], b[1]) < f < max(a[1], b[1])]))
        if a[1] > b[1]: cut = cut[::-1]
        if a[1] == b[1]: cut = [a[1], b[1]]
        pts = []
        for f in cut:
            t = 0 if b[1] == a[1] else (f - a[1]) / (b[1] - a[1])
            pts.append((a[0] + (b[0] - a[0]) * t, f))
        if a[1] == b[1]: pts = [a, b]
        n = (b[1] - a[1], -(b[0] - a[0]), 0)       # 逆時針外形 → 外側法線
        for (xa, fa), (xb, fb) in zip(pts[:-1], pts[1:]):
            za, zb = zs(fa), zs(fb)
            q = [(xa, fa, za), (xb, fb, zb), (xb, fb, ZD), (xa, fa, ZD)]
            L = math.hypot(xb - xa, fb - fa)
            if detail >= 2 and L > 3:
                tile = 'WALL2' if (abs(n[0]) > abs(n[1]) and any(lo < (fa + fb) / 2 < hi for lo, hi in SLOTS)) else 'WALL'
                ax = 1 if abs(fb - fa) >= abs(xb - xa) else 0
                tquad(q, n, tile, ax, q[0][ax], q[1][ax], 2, ZD, ZK, tcol=0x96)
            else: poly(q, n, GREY)

SLOTS = [(-215, -182), (-71, -39), (22, 55)]     # 舷側深色長開口（三視圖）


# ---------------------------------------------------------------- 飛行甲板 + 滑跳甲板
def clip(Pg, ax, v, keep_ge):
    out = []
    n = len(Pg)
    for k in range(n):
        a, b = Pg[k], Pg[(k + 1) % n]
        ia, ib = (a[ax] >= v) == keep_ge or a[ax] == v, (b[ax] >= v) == keep_ge or b[ax] == v
        if ia: out.append(a)
        if ia != ib:
            t = (v - a[ax]) / (b[ax] - a[ax])
            out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(2)))
    return out

CELLS = [(-351, -310, 'DECK'), (-310, -268, 'DECK'), (-268, -235, 'DECKR'), (-235, -199, 'DECK'), (-199, -163, 'LIFTA'),
         (-163, -126, 'LIFTB'), (-126, -90, 'DECK'), (-90, -40, 'DECK'), (-40, -6, 'DECKR'), (-6, 29, 'LIFTA'),
         (29, 64, 'LIFTB'), (64, 100, 'DECKR'), (100, 140, 'DECK'), (140, R_F0, 'DECK'), (R_F0, 223, 'DECK')]
DC = 0x48                 # 沒貼圖的甲板色（同 INVINC）

def deck_uv(tile, fa, fb):
    u0, u1, v0, v1 = P.TILES[tile]
    return lambda p: (u0 + (p[1] - fa) * (u1 - u0) / (fb - fa), v0 + (p[0] - P.DECK_X0) * P.PXV)

def flight_deck(detail):
    if detail >= 2: cells = CELLS
    elif detail == 1: cells = [(-351, -163, None), (-163, -6, None), (-6, 100, None), (100, R_F0, None), (R_F0, 223, None)]
    else: cells = [(-351, R_F0, None), (R_F0, 223, None)]
    for fa, fb, tile in cells:
        Pg = clip(clip(OUT, 1, fa, True), 1, fb, False)
        pieces = [Pg]
        if fa >= R_F0 - 0.01:            # 滑跳甲板兩側的平甲板
            pieces = [clip(Pg, 0, R_W, True), clip(Pg, 0, -R_W, False)]
        for pc in pieces:
            if len(pc) < 3: continue
            p3 = [(x, f, ZD) for x, f in pc]
            if tile: poly(p3, (0, 0, 1), uv=deck_uv(tile, fa, fb), tcol=DC)
            else: poly(p3, (0, 0, 1), col=DC)
    ski_jump(detail)

def ramp_fs(detail):
    if detail >= 2: return [R_F0, 202, 223, 250, 280, 305, 320, 335, 345, F_FWD]
    if detail == 1: return [R_F0, 223, 300, F_FWD]
    return [R_F0, 223, 300, F_FWD]

def ramp_w(f): return R_W if f <= 223 else levels(f)[3][1] if f < F_FWD else 38

def ski_jump(detail):
    fs = ramp_fs(detail)
    for a, b in zip(fs[:-1], fs[1:]):
        za, zb = ramp_z(a), ramp_z(b); wa, wb = ramp_w(a), ramp_w(b)
        q = [(-wa, a, za), (wa, a, za), (wb, b, zb), (-wb, b, zb)]
        n = (0, -(zb - za), b - a)
        if detail >= 2: poly(q, n, uv=deck_uv('DECK', a, b), tcol=DC)
        else: poly(q, n, col=DC)
    # 平甲板段（f 181..223）兩側的坡邊
    for s in (-1, 1):
        side = [(s * R_W, f, ramp_z(f)) for f in fs if f <= 223]
        side = [(s * R_W, R_F0, ZD)] + side[1:] + [(s * R_W, 223, ZD)]
        poly(side, (s, 0, 0), GREY)


# ---------------------------------------------------------------- 艦島
def isl_block(x0, x1, f0, f1, z0, z1, tile=None, front=None, c=0, top_col=None):
    B = rect_xy(x0, x1, f0, f1, c)
    uv = {}
    if tile:
        for k in range(len(B)):
            a, b = B[k], B[(k + 1) % len(B)]
            if abs(b[1] - a[1]) > 6: uv[k] = (tile, 1, a[1], b[1], 2, z1, z0)
            elif abs(b[0] - a[0]) > 6: uv[k] = (front or tile, 0, a[0], b[0], 2, z1, z0)
    frustum(B, B, z0, z1, GREY, uvs=uv, cols={'t': top_col} if top_col else None)

def dome(x, f, z, r, h):
    o0 = [(x + r * math.cos(a), f + r * math.sin(a)) for a in np.arange(8) * math.pi / 4 + math.pi / 8]
    o1 = [(x + r * .5 * math.cos(a), f + r * .5 * math.sin(a)) for a in np.arange(8) * math.pi / 4 + math.pi / 8]
    frustum(o0, o0, z, z + h * .6, [0x92, 0x93, 0x94, 0x95])
    frustum(o0, o1, z + h * .6, z + h, [0x92, 0x93, 0x94, 0x95])

def funnel(bot, top, z0, z1):
    frustum(bot, top, z0, z1, GREY, skip_top=True)
    poly([(p[0], p[1], z1) for p in top], (0, 0, 1), col=BLACK)

def fwd_island(detail):
    hi = detail >= 2
    isl_block(45, 93, 121, 169, ZD, 70, 'ISL' if hi else None)
    isl_block(46, 92, 122, 168, 70, 86, 'BRIDGE' if hi else None, 'BRIDGE' if hi else None)
    isl_block(47, 90, 95, 121, ZD, 66, 'ISL2' if hi else None)
    frustum(rect_xy(57, 80, 124, 146), rect_xy(59, 78, 126, 144), 86, 110, GREY)
    S0, S1 = rect_xy(58, 76, 130, 147), rect_xy(62, 72, 133, 143)          # S1850M 天線（黑）
    frustum(S0, S1, 110, 123, DARK, cols={'t': 0x9e})
    funnel(rect_xy(55, 80, 97, 121), rect_xy(57, 78, 85, 106), 66, 101)
    if hi:
        box(70, 73, 162, 166, 86, 96, GREY, skip=('b',))       # 前桅

def aft_island(detail):
    hi = detail >= 2
    isl_block(46, 88, -79, -35, ZD, 88, 'ISL' if hi else None)
    B0, B1 = rect_xy(40, 46.01, -72, -49), rect_xy(31, 46.01, -73, -48)  # Flyco（面向跑道的玻璃）
    frustum(B0, B1, 63, 86, GREY, skip_bot=False, uvs={3: ('FLYCO', 1, -48, -73, 2, 86, 63)} if hi else None)
    K = [(69, -119), (88, -119), (88, -79), (46, -79)]
    frustum(K, K, ZD, 86, GREY, uvs={3: ('ISLR', 1, -79, -119, 2, 86, ZD)} if hi else None)
    isl_block(55, 80, -71, -37, 88, 105, 'ISL2' if hi else None)
    frustum(rect_xy(66, 70, -43, -39), rect_xy(67.5, 68.5, -41.5, -40.5), 105, 155, GREY)   # 主桅
    funnel(rect_xy(67, 86, -118, -92), rect_xy(69, 84, -116, -94), 86, 98)
    if detail >= 1:
        box(66, 70, -57, -53, 105, 112, GREY, skip=('b',))       # Artisan 997
        box(60, 76, -56, -54, 112, 118, DARK)

def island_low(detail):
    box(45, 93, 95, 169, ZD, 86, GREY, skip=('b',))
    box(46, 88, -119, -35, ZD, 88, GREY, skip=('b',))
    if detail >= 1:
        box(57, 80, 124, 146, 86, 110, GREY, skip=('b',))
        box(55, 80, -71, -37, 88, 105, GREY, skip=('b',))
        box(58, 76, 130, 147, 110, 123, DARK, skip=('b',))
        box(57, 78, 90, 108, 86, 101, GREY, skip=('b',), cols={'t': BLACK})
        box(69, 84, -116, -94, 88, 98, GREY, skip=('b',), cols={'t': BLACK})
        box(66, 70, -43, -39, 105, 155, GREY, skip=('b',))


# ---------------------------------------------------------------- 近迫武器 + 30 mm
CIWS = [(80, 195, ZD), (-78, 178, ZD), (40, -356, 33)]       # Phalanx 1B
GUN30 = [(-1, 120), (1, 80), (-1, -300), (1, -290)]           # DS30M Mk2 30 mm（舷外小平台）
def weapons(detail):
    box(34, 46, -362, -351, 30, 33, GREY, cols={'b': 0x9a}, skip=('f',))  # 艉 Phalanx 平台
    for x, f, z in CIWS:
        box(x - 2.5, x + 2.5, f - 2.5, f + 2.5, z, z + 2.5, DARK, skip=('b',))
        frustum(rect_xy(x - 2, x + 2, f - 2, f + 1.5), rect_xy(x - 1.5, x + 1.5, f - 1.8, f + 1.2), z + 2.5, z + 6.5,
                [0x91, 0x92, 0x93, 0x94])
        E.barrel(np.array([x, f + 1.2, z + 3.9]), np.array([0, 0.97, 0.24]), 4.0, 1.0)
    for s, f in GUN30:
        x0 = edge_x(f, s)
        box(min(x0, x0 + s * 5), max(x0, x0 + s * 5), f - 3, f + 3, ZD - 3, ZD - 0.5, GREY, cols={'b': 0x9a},
            skip=('r',) if s < 0 else ('l',))
        xc = x0 + s * 2.5
        box(xc - 1.5, xc + 1.5, f - 1.5, f + 1.5, ZD - 0.5, ZD + 2.5, DARK, skip=('b',))

def build(detail):
    E.reset(); DET[0] = detail
    hull(detail); sponsons(detail); flight_deck(detail)
    if detail >= 2: fwd_island(2); aft_island(2); weapons(2)
    else: island_low(detail)
    return list(E.V), list(E.FACES)
E.build = build


# ---------------------------------------------------------------- 碰撞表
DT = ZD * 4
RH4 = R_H * 4                         # 滑跳甲板高（世界單位）
NSTEP = 24
def f2_table(allv):
    allv = np.array(allv, float)
    rad = int(np.sqrt((allv[:, :2] ** 2).sum(1)).max() * 4) + 8
    xs = int(np.abs(allv[:, 0]).max() * 4) + 1
    zt = int(allv[:, 2].max() * 4)
    fa, fb = int(allv[:, 1].min() * 4), int(allv[:, 1].max() * 4)
    R = []
    Pt = lambda i, *b: R.append(struct.pack('<BB6h', 0xC0, i, *b))
    Bx = lambda i, *b: R.append(struct.pack('<BB6h', 0x80, i, *b))
    XR = int(-26 * 4)                                  # 跑道中心線
    Pt(0x13, XR - 4, XR + 4, DT, DT + 58, -704, -696)  # 垂直降落/懸停點：跑道後段
    Pt(0x11, XR - 2, XR + 2, DT, DT, -1004, -996)      # 起飛點：跑道後段（ELIZ_4 的 f 32 沒解決墜毀，改回）
    Pt(0x23, XR, XR, DT, DT, 2400, 2400)               # 起飛方向點（艦艏前方）
    Pt(0x17, 0, 0, 0, 0, 0, 0); Pt(0x18, 0, 0, 0, 0, 0, 0)
    # 停機位（ELIZ_9，Kuoyi 2026-12-07）：沿右舷排成一列（x 70 vu），避開兩座艦島：
    # 兩島之間 4 個（f -12..72）、後艦島後方 6 個（f -150..-310）。斜放的角度由任務裡飛機的航向決定。
    PARK = [72, 44, 16, -12, -150, -182, -214, -246, -278, -310]
    for i, f in zip(range(0x19, 0x23), PARK): Pt(i, 276, 284, DT, DT + 12, f * 4 - 4, f * 4 + 4)
    X0, X1 = int(round(-91.5 * 4)), int(round(89.4 * 4))
    FR = int(R_F0 * 4)
    Bx(0x10, X0, X1, 0, DT, -1350, FR)
    Bx(0x10, int(R_W * 4), int(80 * 4), 0, DT, FR, 800)                 # 滑跳甲板右側的平甲板
    Bx(0x0F, X0 + 8, X1 - 8, 60, DT, F_AFT * 4, -1350)                   # 艉端
    W4 = int(R_W * 4)
    for k in range(NSTEP):                                               # 滑跳甲板：等高 24 級
        a = R_F0 + (R_F1 - R_F0) * math.sqrt(k / NSTEP); b = R_F0 + (R_F1 - R_F0) * math.sqrt((k + 1) / NSTEP)
        top = DT + max(1, int(round(RH4 * (k + 0.5) / NSTEP)))
        Bx(0x10, -W4, W4, 0, top, int(round(a * 4)), int(round(b * 4)))
    if EXP.get('foc'):                                                  # 試驗：艏前方像 INVINC 艏樓的低一點的 0x10 盒（隱形）
        Bx(0x10, -150, 150, 0, DT - 4, F_FWD * 4, F_FWD * 4 + EXP['foc'])
    # ELIZ_5（Kuoyi 實測 OK）：碰撞外框往艦艏前方多 200。唇口剛好在外框邊緣時，飛機一離開唇口就爆炸
    # （無敵號唇口前面還有艏樓，所以沒事）。滑跳甲板唇口必須在 F2 外框裡面，不能貼在邊上。
    BOW_PAD = EXP.get('bbox', 200)
    fb += BOW_PAD
    rad += BOW_PAD
    hdr = struct.pack('<I6h', rad * 256, -xs, xs, 0, zt, fa, fb)
    return hdr + b''.join(R)


EXP = dict(a.split('=') for a in os.environ.get('ELIZ_EXP', '').split(',') if a)
EXP = {k: int(v) for k, v in EXP.items()}
SKI = dict(deck_h=DT, kmax=int(RH4) + 1, H=RH4, L=(R_F1 - R_F0) * 4, sh=1, rng=0x60000,
           vz=EXP.get('vz', 80), lipk=EXP.get('lipk', int(RH4) - 11))   # ELIZ_8 正式（Kuoyi 實測完美）：出唇向上 80 fps

def main(src, dst):
    E.TEXFL = 0x854   # Kuoyi 2026-12-21 (ESSEX_11/KUZN_2 '很成功'): every carrier we build uses CVN68's perspective-corrected texture flag 0x854
    d = open(src, 'rb').read()
    pe, opt, secs = E.pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    R0, R1 = E.R0, E.R1
    assert c[R0] == 0x82 and c[R1:R1 + 2] == b'\x00\x00' and c[R1 + 2:R1 + 5] == b'\x01\x02\x03'
    f0, _, _ = inv_skijump.f0_block(R0, 0x1000, 0, **SKI)
    if EXP.get('nokick'): f0 = b''
    hi, _ = E.lod_blob(2, R0 + len(f0)); allv = list(E.V)
    hi = f0 + hi
    p_end_hi = R0 + len(hi)
    mid, _ = E.lod_blob(1, p_end_hi + 2)
    p_mid = p_end_hi + 2
    p_low = p_mid + len(mid) + 2
    low, _ = E.lod_blob(0, p_low)
    p_f2 = p_low + len(low)
    f2 = f2_table(allv)
    region = hi + b'\x1e\x1e' + mid + b'\x1e\x1e' + low + f2
    print('sizes', len(hi), len(mid), len(low), len(f2), 'region', R0 + len(region))
    if R0 + len(region) > 32700: sys.exit('rel16 範圍不夠')
    delta = len(region) - (R1 - R0)
    room = min(s['va'] for s in secs if s['va'] > code['va']) - code['va']
    need = len(c) + delta
    if need > room:
        grow = (need - room + 0xFFF) // 0x1000 * 0x1000
        d = E.grow_vas(d, grow); print(f'VA +{grow:#x}')
        pe, opt, secs = E.pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE')
        c = bytes(d[code['ro']:code['ro'] + code['vs']])          # grow_vas 之後重讀（匯入 thunk）
    f0_rel = []
    if f0:
        th_iat = IB.import_va(d, b'do_start_interp')
        th = next(i for i in range(len(c) - 5) if c[i:i + 2] == b'\xff\x25' and struct.unpack_from('<I', c, i + 2)[0] == th_iat)
        th += delta if th >= R1 else 0
        f0b, f0_rel, nxt = inv_skijump.f0_block(R0, code['va'], code['va'] + th, **SKI)
        assert len(f0b) == len(f0) and nxt == R0 + len(f0)
        region = f0b + region[len(f0b):]
    nc = bytearray(c[:R0] + region + c[R1:])
    def setrel(at, target, end): struct.pack_into('<h', nc, at, target - end)
    setrel(0x10, p_f2, 0x12); setrel(0x39, p_low, 0x3b); setrel(0x41, p_mid, 0x43)
    setrel(0x45, p_end_hi, 0x47); setrel(0x61, p_mid, 0x63)
    nc[0x7e:0x8c] = b'_ELIZ.PIC'.ljust(14, b'\0')
    A = np.array(allv, float)
    lo, hi_ = A.min(0), A.max(0)
    rad = int(math.ceil(np.sqrt((A ** 2).sum(1)).max() * 1.16))
    cen = (lo + hi_) / 2; half = (hi_ - lo) / 2 * 1.2
    hx, hf, hz = (int(half[0]), int(half[1]), int(half[2]))
    struct.pack_into('<hh', nc, 2, rad * 4, rad)
    struct.pack_into('<3h', nc, 8, 2 * hx + 1, 2 * hz + 1, 2 * hf + 1)
    struct.pack_into('<3h', nc, 0x1f, int(cen[0]), int(cen[1]), int(cen[2]))
    struct.pack_into('<3h', nc, 0x2b, hx, hz, hf)
    out = E.replace_code(d, bytes(nc), R0, R1, delta)
    if f0_rel: out = IB.add_relocs(out, f0_rel); print('滑跳甲板 F0', len(f0), 'B, reloc', [hex(x) for x in f0_rel])
    if len(out) >= 65536: sys.exit('SH 超過 64KB')
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B；半徑 {rad}，中心 {cen.astype(int)}，半寬 {hx},{hz},{hf}')


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
