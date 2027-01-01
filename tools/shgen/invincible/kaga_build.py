#!/usr/bin/env python3
"""KAGA.SH：護衛艦加賀 JS Kaga DDH-184（出雲級，2024 年第二階段改裝後：矩形艦艏、F-35B 用黃色中線），水線以上。
WASP.SH 容器（essex_build 管線，同 INVINC/ELIZ）。沒有滑跳甲板、沒有彈射器，單一右舷艦島。
尺寸：全長 248 m、飛行甲板寬約 38 m（vu = 0.4 m：f -310..310、x -48..48），甲板 z 40（水線上 16 m）。
俯視照片（Kuoyi 2026-12-07）：黃線在中線左 22 vu；艦島 f -110..50、x 31..53（右舷，略伸出甲板邊）；舷側升降機在艦島後 f -190..-128（伸出到 x 78）。
用法：python3 kaga_build.py WASP.SH KAGA.SH"""
import sys, os, struct, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inv_build as IB                      # 借 import_va / add_relocs（它會改 E.poly，下面還原）
import essex_build as E
import kaga_pic as P
E.poly = IB._poly0
E.TILES = P.TILES
poly, box, frustum, tquad, rect_xy = E.poly, E.box, E.frustum, E.tquad, E.rect_xy

ZD, ZB, ZW, ZK = 40, -6, 3, 30          # 飛行甲板、船底、水線上、舷側甲板外伸部下緣
F_AFT, F_FWD = -310, 310
XW = 48                                  # 甲板半寬
LIFT = (-190, -128, 78)                  # 舷側升降機外伸部 f0, f1, 外緣 x
ISL_F = (-110, 50)
GREY = [0x94, 0x96, 0x98, 0x9a]
DARK = [0x9b, 0x9c, 0x9d, 0x9e]
WHITE = [0x91, 0x92, 0x93, 0x94]
BLACK = 0x9f

# 飛行甲板外形（x, f），從艦艉左舷逆時針（上視）
OUT = [(-XW, F_AFT), (XW, F_AFT), (XW, LIFT[0] - 4), (LIFT[2], LIFT[0]), (LIFT[2], LIFT[1]), (XW, LIFT[1] + 6),
       (XW, F_FWD), (-XW, F_FWD)]

STEM = [(ZB, 284), (0, 288), (ZW, 291), (12, 297), (22, 302), (ZK, 305)]
def stem(z): return float(np.interp(z, [p[0] for p in STEM], [p[1] for p in STEM]))
# 船身半寬（艏部收窄；上寬下窄）
W_LOW = [(180, 34), (230, 28), (262, 17), (284, 0)]
W_WL = [(180, 40), (230, 35), (265, 23), (291, 0)]
W_TOP = [(180, 46), (230, 43), (270, 32), (295, 16), (305, 0)]
def wi(tab, f, mid): return mid if f <= tab[0][0] else float(np.interp(f, [p[0] for p in tab], [p[1] for p in tab]))
W_AFT = {0: 32, 1: 39, 2: 46}            # 艉板半寬（船底、水線、頂）

def levels(f):
    a = [(ZB, wi(W_LOW, f, 34)), (ZW, wi(W_WL, f, 40)), (ZK, wi(W_TOP, f, 46))]
    if f < -250:                         # 艉部船底收窄
        t = (-250 - f) / 60
        a[0] = (ZB, 34 + (W_AFT[0] - 34) * t); a[1] = (ZW, 40 + (W_AFT[1] - 40) * t)
    return a


# ---------------------------------------------------------------- 船身
def hull(detail):
    if detail >= 2: ST = [-310, -250, -120, 40, 180, 205, 230, 250, 270, 285, 'S']
    elif detail == 1: ST = [-310, -250, 180, 230, 270, 'S']
    else: ST = [-310, 180, 250, 'S']
    def Pt(i, k, s):
        f = ST[i]
        z = [ZB, ZW, ZK][k]
        if f == 'S': return (0, stem(z), z)
        zz, w = levels(f)[k]
        if w <= 0.01 or f >= stem(z): return (0, min(f, stem(z)), z)
        return (s * w, f, z)
    KL = [0, 1, 2]
    for s in (-1, 1):
        for i in range(len(ST) - 1):
            for k, k2 in zip(KL[:-1], KL[1:]):
                q = [Pt(i, k, s), Pt(i + 1, k, s), Pt(i + 1, k2, s), Pt(i, k2, s)]
                fa, fb = q[0][1], q[1][1]
                if detail >= 2 and abs(fb - fa) > 3:
                    if fa == 230:                      # 舷號 184：左舷 u 反向，從外面看都是正字
                        tquad(q, (s, 0, 0), 'HULLN', 1, fa if s > 0 else fb, fb if s > 0 else fa, 2, ZK, ZB, tcol=0x96)
                    else: tquad(q, (s, 0, 0), 'HULLL', 1, fa, fb, 2, ZK, ZB, tcol=0x96)
                else: poly(q, (s, 0.2, 0), GREY)
    for k, k2 in zip(KL[:-1], KL[1:]):                       # 艉板
        q = [Pt(0, k, -1), Pt(0, k, 1), Pt(0, k2, 1), Pt(0, k2, -1)]
        if detail >= 2: tquad(q, (0, -1, 0), 'HULLL', 0, -48, 48, 2, ZK, ZB, tcol=0x96)
        else: poly(q, (0, -1, 0), GREY)


# ---------------------------------------------------------------- 外伸部下緣 + 舷側
def breakpoints(detail):
    if detail >= 2: return [-310, -250, -194, -190, -128, -122, -120, 40, 180, 205, 230, 250, 270, 285, 295, 305, 310]
    if detail == 1: return [-310, -250, -194, -190, -128, -122, 180, 230, 270, 295, 310]
    return [-310, -194, -190, -128, -122, 180, 250, 310]

def edge_x(f, side):
    if side < 0: return -XW
    return float(np.interp(f, [LIFT[0] - 4, LIFT[0], LIFT[1], LIFT[1] + 6], [XW, LIFT[2], LIFT[2], XW]))

def hull_w(f): return levels(f)[2][1] if f < stem(ZK) else 0.0

def sponsons(detail):
    fs = breakpoints(detail)
    for s in (-1, 1):
        for fa, fb in zip(fs[:-1], fs[1:]):
            wa, wb = hull_w(fa), hull_w(fb)
            ea, eb = edge_x(fa, s), edge_x(fb, s)
            q = [(s * wa, fa, ZK), (ea, fa, ZK), (eb, fb, ZK), (s * wb, fb, ZK)]
            poly(q, (0, 0, -1), col=0x9a)
    for a, b in zip(OUT, OUT[1:] + OUT[:1]):                 # 舷側（甲板邊 ZK..ZD）
        cut = sorted(set([a[1], b[1]] + [f for f in fs if min(a[1], b[1]) < f < max(a[1], b[1])]))
        if a[1] > b[1]: cut = cut[::-1]
        pts = [a, b] if a[1] == b[1] else [(a[0] + (b[0] - a[0]) * (f - a[1]) / (b[1] - a[1]), f) for f in cut]
        n = (b[1] - a[1], -(b[0] - a[0]), 0)
        for (xa, fa), (xb, fb) in zip(pts[:-1], pts[1:]):
            q = [(xa, fa, ZK), (xb, fb, ZK), (xb, fb, ZD), (xa, fa, ZD)]
            L = math.hypot(xb - xa, fb - fa)
            if detail >= 2 and L > 3:
                ax = 1 if abs(fb - fa) >= abs(xb - xa) else 0
                tquad(q, n, 'WALL', ax, q[0][ax], q[1][ax], 2, ZD, ZK, tcol=0x96)
            else: poly(q, n, GREY)


# ---------------------------------------------------------------- 飛行甲板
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

# 起降點（白色橫線 + 斜線）在 f 175, 78, -23, -125, -235（照片）；黃色橫線 f 144；前方中線升降機 f 95..135
CELLS = [(-310, -265, 'DECK'), (-265, -205, 'SPOT'), (-205, -155, 'DECK'), (-155, -95, 'SPOT'), (-95, -53, 'DECK'),
         (-53, 7, 'SPOT'), (7, 48, 'DECK'), (48, 108, 'SPOT'), (108, 132, 'DECK'), (132, 156, 'DECKY'),
         (156, 205, 'SPOT'), (205, 258, 'DECK'), (258, 310, 'DECK')]
LIFTC = (88, 128)                          # 前方中線升降機（f），x -6..28
DC = 0x48

def deck_uv(tile, fa, fb):
    u0, u1, v0, v1 = P.TILES[tile]
    return lambda p: (u0 + (p[1] - fa) * (u1 - u0) / (fb - fa), v0 + (p[0] - P.DECK_X0) * P.PXV)

def flight_deck(detail):
    main = [(-XW, F_AFT), (XW, F_AFT), (XW, F_FWD), (-XW, F_FWD)]
    if detail >= 2:
        cells = []
        for fa, fb, t in CELLS:                 # 中線升降機蓋在 SPOT 格（48..108）上 → 拆出來
            if fa < LIFTC[1] and fb > LIFTC[0]:
                if fa < LIFTC[0]: cells.append((fa, LIFTC[0], t))
                cells.append((LIFTC[0], LIFTC[1], 'LIFTC'))
                if fb > LIFTC[1]: cells.append((LIFTC[1], fb, t))
            else: cells.append((fa, fb, t))
    elif detail == 1: cells = [(-310, -128, None), (-128, 50, None), (50, 180, None), (180, 310, None)]
    else: cells = [(-310, 0, None), (0, 310, None)]
    for fa, fb, tile in cells:
        Pg = clip(clip(main, 1, fa, True), 1, fb, False)
        p3 = [(x, f, ZD) for x, f in Pg]
        if tile == 'SPOT':                     # 起降點標線畫在格中央：tile 對齊格中心
            mid = (fa + fb) / 2; h = 30
            poly(p3, (0, 0, 1), uv=deck_uv(tile, mid - h, mid + h), tcol=DC)
        elif tile: poly(p3, (0, 0, 1), uv=deck_uv(tile, fa, fb), tcol=DC)
        else: poly(p3, (0, 0, 1), col=DC)
    lp = [(XW, LIFT[0] - 4), (LIFT[2], LIFT[0]), (LIFT[2], LIFT[1]), (XW, LIFT[1] + 6)]       # 舷側升降機
    if detail >= 2:
        u0, u1, v0, v1 = P.TILES['LIFTE']
        uv = lambda p: (u0 + (p[1] - LIFT[0]) * (u1 - u0) / (LIFT[1] - LIFT[0]), v0 + (p[0] - XW) * (v1 - v0) / (LIFT[2] - XW))
        poly([(x, f, ZD) for x, f in lp], (0, 0, 1), uv=uv, tcol=DC)
    else: poly([(x, f, ZD) for x, f in lp], (0, 0, 1), col=DC)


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
    frustum(o0, o0, z, z + h * .6, WHITE)
    frustum(o0, o1, z + h * .6, z + h, WHITE)

def funnel(bot, top, z0, z1):
    frustum(bot, top, z0, z1, GREY, skip_top=True)
    poly([(p[0], p[1], z1) for p in top], (0, 0, 1), col=BLACK)

def panel(x, f0, f1, z0, z1, side):
    """FCS-3 平面陣列（貼在艦島側面外 0.5 vu）"""
    xx = x + side * 0.5
    q = [(xx, f0, z0), (xx, f1, z0), (xx, f1, z1), (xx, f0, z1)]
    u0, u1, v0, v1 = P.TILES['RADAR']
    poly(q, (side, 0, 0), uv=lambda p: (u0 + (p[1] - f0) * (u1 - u0) / (f1 - f0), v0 + (z1 - p[2]) * (v1 - v0) / (z1 - z0)), tcol=0x9c)

def panel_f(xa, xb, f, z0, z1, d):
    q = [(xa, f, z0), (xb, f, z0), (xb, f, z1), (xa, f, z1)]
    u0, u1, v0, v1 = P.TILES['RADAR']
    poly(q, (0, d, 0), uv=lambda p: (u0 + (p[0] - xa) * (u1 - u0) / (xb - xa), v0 + (z1 - p[2]) * (v1 - v0) / (z1 - z0)), tcol=0x9c)

def island(detail):
    hi = detail >= 2
    X0, X1 = 31, 53
    isl_block(X0, X1, -110, 50, ZD, ZD + 18, 'ISL' if hi else None)               # 下層（2 層）
    isl_block(X0 + 2, X1 - 1, -70, 46, ZD + 18, ZD + 30, 'ISLN' if hi else None)  # 上層
    isl_block(X0 + 3, X1 - 2, 6, 44, ZD + 30, ZD + 38, 'BRIDGE' if hi else None, 'BRIDGE' if hi else None)  # 艦橋
    isl_block(X0 + 5, X1 - 4, 10, 36, ZD + 38, ZD + 48, 'ISL2' if hi else None)  # 前 FCS-3 塔
    isl_block(X0 + 4, X1 - 3, -100, -70, ZD + 18, ZD + 36, 'ISL2' if hi else None)  # 後 FCS-3 塔
    funnel(rect_xy(X0 + 5, X1 - 4, -60, -36), rect_xy(X0 + 6, X1 - 5, -58, -38), ZD + 30, ZD + 42)   # 煙囪
    funnel(rect_xy(X0 + 6, X1 - 5, -34, -16), rect_xy(X0 + 7, X1 - 6, -32, -18), ZD + 30, ZD + 40)
    frustum(rect_xy(39, 46, -8, 2), rect_xy(41.5, 43.5, -4.5, -1.5), ZD + 30, ZD + 72, GREY)       # 主桅
    if hi:
        box(36, 49, -4, -2, ZD + 56, ZD + 58, GREY, skip=('b',))                                # 桁
        panel(X1 - 4, 14, 32, ZD + 39, ZD + 47, 1); panel(X0 + 5, 14, 32, ZD + 39, ZD + 47, -1)
        panel_f(X0 + 6, X1 - 5, 36, ZD + 39, ZD + 47, 1)
        panel(X1 - 3, -96, -74, ZD + 21, ZD + 34, 1); panel(X0 + 4, -96, -74, ZD + 21, ZD + 34, -1)
        panel_f(X0 + 5, X1 - 4, -100, ZD + 21, ZD + 34, -1)
        dome(42, 24, ZD + 48, 4, 6)            # 衛星通訊天線罩（白）
        dome(37, -86, ZD + 36, 3.5, 5)
        dome(48, -86, ZD + 36, 3.5, 5)

def island_low(detail):
    box(31, 53, -110, 50, ZD, ZD + 18, GREY, skip=('b',))
    box(33, 52, -70, 46, ZD + 18, ZD + 30, GREY, skip=('b',))
    if detail >= 1:
        box(36, 49, 10, 36, ZD + 30, ZD + 48, GREY, skip=('b',))
        box(35, 50, -100, -70, ZD + 18, ZD + 36, GREY, skip=('b',))
        box(36, 49, -60, -16, ZD + 30, ZD + 41, GREY, skip=('b',), cols={'t': BLACK})
        box(41, 44, -6, 0, ZD + 30, ZD + 72, GREY, skip=('b',))


# ---------------------------------------------------------------- 近迫武器（Phalanx x2、SeaRAM x2）
CIWS = [(-46, 300, ZD), (44, -300, ZD)]          # Phalanx：左舷艏、右舷艉
RAM = [(46, 296, ZD), (-44, -302, ZD)]           # SeaRAM：右舷艏、左舷艉
def weapons(detail):
    for x, f, z in CIWS:
        box(x - 2.5, x + 2.5, f - 2.5, f + 2.5, z, z + 2.5, DARK, skip=('b',))
        frustum(rect_xy(x - 2, x + 2, f - 2, f + 1.5), rect_xy(x - 1.5, x + 1.5, f - 1.8, f + 1.2), z + 2.5, z + 6.5,
                [0x91, 0x92, 0x93, 0x94])
        E.barrel(np.array([x, f + 1.2 if f > 0 else f - 1.2, z + 3.9]), np.array([0, 0.97 if f > 0 else -0.97, 0.24]), 4.0, 1.0)
    for x, f, z in RAM:
        box(x - 2.5, x + 2.5, f - 2.5, f + 2.5, z, z + 2.5, DARK, skip=('b',))
        box(x - 2, x + 2, f - 2.5, f + 2.5, z + 2.5, z + 6.5, WHITE, skip=('b',))


def build(detail):
    E.reset()
    hull(detail); sponsons(detail); flight_deck(detail)
    if detail >= 2: island(2); weapons(2)
    else: island_low(detail)
    return list(E.V), list(E.FACES)
E.build = build


# ---------------------------------------------------------------- 碰撞表
DT = ZD * 4
def f2_table(allv):
    allv = np.array(allv, float)
    rad = int(np.sqrt((allv[:, :2] ** 2).sum(1)).max() * 4) + 8
    xs = int(np.abs(allv[:, 0]).max() * 4) + 1
    zt = int(allv[:, 2].max() * 4)
    fa, fb = int(allv[:, 1].min() * 4), int(allv[:, 1].max() * 4)
    R = []
    Pt = lambda i, *b: R.append(struct.pack('<BB6h', 0xC0, i, *b))
    Bx = lambda i, *b: R.append(struct.pack('<BB6h', 0x80, i, *b))
    XR = int(P.YEL_X * 4)                                # 黃色中線
    Pt(0x13, XR - 4, XR + 4, DT, DT + 58, -704, -696)    # 垂直降落/懸停點：中線後段（起降點 f -175 附近）
    Pt(0x11, XR - 2, XR + 2, DT, DT, -1004, -996)        # 起飛點：中線後段
    Pt(0x23, XR, XR, DT, DT, 2400, 2400)                 # 起飛方向點（艦艏前方）
    Pt(0x17, 0, 0, 0, 0, 0, 0); Pt(0x18, 0, 0, 0, 0, 0, 0)
    for i, f in zip(range(0x19, 0x1e), (400, 520, 640, 760, 880)): Pt(i, 120, 128, DT, DT + 12, f, f + 8)       # 艦島前右舷
    for i, f in zip(range(0x22, 0x1d, -1), (-1180, -1080, -980, -880, -780)): Pt(i, 120, 128, DT, DT + 12, f, f + 8)  # 艦島後方（艉部右舷）
    X0, X1 = -XW * 4, XW * 4
    Bx(0x10, X0, X1, 0, DT, F_AFT * 4 + 40, F_FWD * 4)
    Bx(0x10, X1, LIFT[2] * 4, 0, DT, LIFT[0] * 4, LIFT[1] * 4)      # 舷側升降機
    Bx(0x0F, X0 + 8, X1 - 8, 60, DT, F_AFT * 4, F_AFT * 4 + 40)     # 艉端
    fb += 200; rad += 200                                           # 艏前留白（ELIZ_5 的教訓：起飛滑出的邊不能貼在外框上）
    hdr = struct.pack('<I6h', rad * 256, -xs, xs, 0, zt, fa, fb)
    return hdr + b''.join(R)


def main(src, dst):
    E.TEXFL = 0x854   # Kuoyi 2026-12-21 (ESSEX_11/KUZN_2 '很成功'): every carrier we build uses CVN68's perspective-corrected texture flag 0x854
    d = open(src, 'rb').read()
    pe, opt, secs = E.pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    R0, R1 = E.R0, E.R1
    assert c[R0] == 0x82 and c[R1:R1 + 2] == b'\x00\x00' and c[R1 + 2:R1 + 5] == b'\x01\x02\x03'
    hi, _ = E.lod_blob(2, R0); allv = list(E.V)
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
        c = bytes(d[code['ro']:code['ro'] + code['vs']])
    nc = bytearray(c[:R0] + region + c[R1:])
    def setrel(at, target, end): struct.pack_into('<h', nc, at, target - end)
    setrel(0x10, p_f2, 0x12); setrel(0x39, p_low, 0x3b); setrel(0x41, p_mid, 0x43)
    setrel(0x45, p_end_hi, 0x47); setrel(0x61, p_mid, 0x63)
    nc[0x7e:0x8c] = b'_KAGA.PIC'.ljust(14, b'\0')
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
    if len(out) >= 65536: sys.exit('SH 超過 64KB')
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B；半徑 {rad}，中心 {cen.astype(int)}，半寬 {hx},{hz},{hf}')


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
