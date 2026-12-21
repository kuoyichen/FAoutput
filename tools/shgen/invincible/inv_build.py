#!/usr/bin/env python3
"""INVINC.SH：英國無敵號航艦 HMS Invincible R05（2005 年樣子，水線以上），以 WASP.SH 為容器（essex_build 管線）。
尺寸：全長 209 m（三視圖 434 px → 0.4816 m/px = 1.204 vu/px），vu = 0.4 m；寬、高照三視圖比例。
座標 (x 右舷, f 前, z 上)；水線 z=0。滑跳甲板在艦艏「左舷」（照三視圖與照片），12 度、長 31 m、唇口高 3.4 m。
碰撞表：滑跳甲板用 12 個逐級升高的 0x10 可降落盒（每級 < 0.6 m），讓飛機在上面滑行時高度跟著上升。
用法：python3 inv_build.py WASP.SH INVINC.SH"""
import sys, struct, math
import numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import essex_build as E
import inv_pic as P
E.TILES = P.TILES                       # E.tuv 用的 tile 表
rect_xy = E.rect_xy
DZ = 5                                   # 水線在三視圖 y=141（紅色船底漆上緣），下面的 z 都是以 y=137 量的，畫的時候整體 +5
_poly0 = E.poly
_depth = [0]
def poly(pts, out, *a, **k):
    if _depth[0]: return _poly0(pts, out, *a, **k)          # essex poly 自己遞迴拆面時：已經移過
    _depth[0] += 1
    try: return _poly0([(p[0], p[1], p[2] + DZ) for p in pts], out, *a, **k)
    finally: _depth[0] -= 1
E.poly = poly                            # E.box / E.frustum / E.tquad / E.barrel 都經過這裡
box, frustum, tquad = E.box, E.frustum, E.tquad

VU = 1.204                              # 每個三視圖 px 幾個 vu
def fpx(px): return (px - 228) * VU      # 側視/平面 x → f
def zpx(py): return (137 - py) * VU      # 側視 y → z（水線 y=137）

ZD, ZG, ZB = 32, 29, -8                  # 飛行甲板頂、甲板下緣、船底（水線下一點）
ZF = 31                                  # 艏樓甲板
F_AFT, F_FWD = -258, 197                 # 飛行甲板前後端
XP, XS = -42.7, 42.7
R_F0, R_F1, R_X0, R_X1, R_H = 120.0, 197.0, -42.7, -8.0, 8.4     # 滑跳甲板
GREY = [0x94, 0x96, 0x98, 0x9a]
DARK = [0x9b, 0x9c, 0x9d, 0x9e]
BLACK = 0x9f

# 艦艏輪廓 (z, f)
STEM = [(ZB, 238.0), (-5, 239.0), (0, 241.0), (12, 246.0), (24, 254.0), (ZG, 257.5), (ZF, 260.0)]
def stem(z): return float(np.interp(z, [p[0] for p in STEM], [p[1] for p in STEM]))
# 艏部半寬（平面圖）：上緣 z=ZG..ZF、下緣 z=ZB
BOW_TOP = [(110, 41.5), (160, 39), (197, 33), (207, 29), (219, 24.7), (231, 20), (243, 15), (255, 7), (260, 0)]
BOW_LOW = [(100, 33.5), (140, 30), (170, 25), (200, 17), (220, 10), (232, 4.5), (239, 0)]
MID = [(ZB, 32.5), (-5, 33), (0, 34), (12, 37), (ZG, 41.5)]
def hb(f, z):
    w_mid = float(np.interp(z, [p[0] for p in MID], [p[1] for p in MID]))
    if f > 100:
        fs = stem(z); t = (z - ZB) / (ZG - ZB)
        top = float(np.interp(f / stem(ZG) * 260, [p[0] for p in BOW_TOP], [p[1] for p in BOW_TOP]))
        low = float(np.interp(f / stem(ZB) * 239, [p[0] for p in BOW_LOW], [p[1] for p in BOW_LOW]))
        w = low + (top - low) * min(1, max(0, t)) ** 0.8
        w = min(w, w_mid)
        if f >= fs: return 0.0
        return w
    if f < -200:
        t = (-200 - f) / 61.0
        return w_mid * (1 - (0.18 - 0.14 * min(1, (z - ZB) / (ZG - ZB))) * min(1, t) ** 1.5)
    return w_mid

def stern_f(z): return -251 - (z - ZB) / (ZG - ZB) * 7       # 艉板（往後傾，頂端 = 飛行甲板後緣 -258）


# ---------------------------------------------------------------- 船身
def hull(detail):
    if detail >= 2: ST = [-261, -250, -235, -215, -190, -150, -100, -50, 0, 50, 100, 130, 160, 185, 205, 220, 232, 245, 'S']
    elif detail == 1: ST = [-261, -200, 100, 160, 205, 232, 'S']
    else: ST = [-261, -190, 100, 190, 'S']
    LZ = [ZB, 12, ZG] if detail >= 2 else [ZB, ZG]
    def Pt(i, z, s):
        f = ST[i]
        if f == 'S': return (0, stem(z), z)
        if i == 0: f = stern_f(z)
        return (s * hb(f, z), f, z)
    for s in (-1, 1):
        for i in range(len(ST) - 1):
            for za, zb in zip(LZ[:-1], LZ[1:]):
                q = [Pt(i, za, s), Pt(i + 1, za, s), Pt(i + 1, zb, s), Pt(i, zb, s)]
                fa, fb = q[0][1], q[1][1]
                if detail >= 2 and fb - fa > 3:
                    ua, ub = (fa, fb) if s > 0 else (fb, fa)
                    tquad(q, (s, 0, 0), 'HULL' if i % 3 else 'HULL2', 1, ua, ub, 2, ZD + 3 + DZ, ZB + DZ, tcol=0x96)
                else: poly(q, (s, 0.2, 0), GREY)
    # 艉板
    for za, zb in zip(LZ[:-1], LZ[1:]):
        q = [Pt(0, za, -1), Pt(0, za, 1), Pt(0, zb, 1), Pt(0, zb, -1)]
        if detail >= 2: tquad(q, (0, -1, 0.2), 'HULL', 0, -40, 40, 2, ZD + 3 + DZ, ZB + DZ, tcol=0x96)
        else: poly(q, (0, -1, 0.2), GREY)
    # 艏樓（飛行甲板前方）：舷牆 ZG..ZF + 艏樓甲板
    fb_ = [f for f in ST if f != 'S' and f > F_FWD - 1] + ['S']
    pts = []
    for f in fb_:
        if f == 'S': pts.append((0, stem(ZF)))
        else: pts.append((hb(f, ZG), f))
    pts = [(hb(F_FWD, ZG), F_FWD)] + [p for p in pts if p[1] > F_FWD]
    for s in (-1, 1):
        for (xa, fa), (xb, fb) in zip(pts[:-1], pts[1:]):
            q = [(s * xa, fa, ZG), (s * xb, fb, ZG), (s * xb, fb, ZF), (s * xa, fa, ZF)]
            poly(q, (s, 0.3, 0), GREY)
    top = [(x, f, ZF) for x, f in pts] + [(-x, f, ZF) for x, f in pts[::-1] if x > 0]
    poly(top, (0, 0, 1), col=0x48)
    # 甲板下緣底面（飛行甲板外伸）
    if detail >= 1:
        for fa, fb in [(F_AFT, -200), (-200, 100), (100, F_FWD)]:
            for s in (-1, 1):
                ha, hb2 = hb(fa, ZG), hb(fb, ZG)
                q = [(s * ha, fa, ZG), (s * hb2, fb, ZG), (s * XS, fb, ZG), (s * XS, fa, ZG)]
                poly(q, (0, 0, -1), col=0x9a)
        poly([(XP, F_FWD, ZG), (XS, F_FWD, ZG), (hb(F_FWD, ZG), F_FWD, ZG)], (0, 0, -1), col=0x9a)


# ---------------------------------------------------------------- 飛行甲板 + 滑跳甲板
def deck_uv(tile, fa):
    u0, u1, v0, v1 = P.TILES[tile]
    return lambda p: (u0 + (p[1] - fa) * 64 / 36, v0 + (p[0] - P.DECK_X0) * P.PXV)

CELLS = [(-258, -222, 'DECK'), (-222, -186, 'DECKN'), (-186, -150, 'SPOT'), (-150, -114, 'DECK'), (-114, -78, 'SPOT'),
         (-78, -42, 'DECK'), (-42, -6, 'SPOT'), (-6, 30, 'DECK'), (30, 66, 'DECK'), (66, 102, 'SPOT'), (102, 120, 'DECK'),
         (120, 156, 'DECK'), (156, 197, 'DECK')]
CH = 2.2        # 艉部切角

def ramp_z(f): t = (f - R_F0) / (R_F1 - R_F0); return ZD + R_H * t * t

def flight_deck(detail):
    if detail >= 2: cells = CELLS
    elif detail == 1: cells = [(-258, -150, None), (-150, 0, None), (0, 120, None), (120, 197, None)]
    else: cells = [(-258, 120, None), (120, 197, None)]
    DC = 0x48
    for fa, fb, tile in cells:
        x0 = R_X1 if fa >= R_F0 else XP               # 滑跳甲板下面不畫
        P4 = [(x0, fa, ZD), (XS, fa, ZD), (XS, fb, ZD), (x0, fb, ZD)]
        if fa == F_AFT: P4 = [(x0 + CH, fa, ZD), (XS - CH, fa, ZD), (XS, fa + CH, ZD), (XS, fb, ZD), (x0, fb, ZD), (x0, fa + CH, ZD)]
        if tile: poly(P4, (0, 0, 1), uv=deck_uv(tile, fa), tcol=DC)
        else: poly(P4, (0, 0, 1), col=DC)
    # 甲板邊（走廊帶）
    fs = [F_AFT] + [c[1] for c in cells]
    for s, x in ((1, XS), (-1, XP)):
        for a, b in zip(fs[:-1], fs[1:]):
            q = [(x, a, ZG), (x, b, ZG), (x, b, ZD), (x, a, ZD)]
            if detail >= 2: tquad(q, (s, 0, 0), 'GALLERY', 1, a, b, 2, ZD + DZ, ZG + DZ, tcol=0x96)
            else: poly(q, (s, 0, 0), GREY)
    q = [(XS, F_FWD, ZG), (XP, F_FWD, ZG), (XP, F_FWD, ZD), (XS, F_FWD, ZD)]
    poly(q, (0, 1, 0), GREY)
    q = [(XP + CH, F_AFT, ZG), (XS - CH, F_AFT, ZG), (XS - CH, F_AFT, ZD), (XP + CH, F_AFT, ZD)]
    poly(q, (0, -1, 0), GREY)
    for s in (-1, 1):
        q = [(s * (XS - CH), F_AFT, ZG), (s * XS, F_AFT + CH, ZG), (s * XS, F_AFT + CH, ZD), (s * (XS - CH), F_AFT, ZD)]
        poly(q, (s, -1, 0), GREY)
    ski_jump(detail)

def ramp_fs(detail):
    n = 8 if detail >= 2 else (4 if detail == 1 else 2)
    return [R_F0 + (R_F1 - R_F0) * k / n for k in range(n + 1)]

def ski_jump(detail):
    fs = ramp_fs(detail)
    for a, b in zip(fs[:-1], fs[1:]):
        za, zb = ramp_z(a), ramp_z(b)
        q = [(R_X0, a, za), (R_X1, a, za), (R_X1, b, zb), (R_X0, b, zb)]
        n = (0, -(zb - za), b - a)
        if detail >= 2: poly(q, n, uv=deck_uv('RAMP', 156 if a >= 156 else 120), tcol=0x48)
        else: poly(q, n, col=0x48)
    # 兩側（從甲板到坡面）+ 前緣
    for s, x in ((-1, R_X0), (1, R_X1)):
        side = [(x, R_F0, ZD)] + [(x, f, ramp_z(f)) for f in fs[1:]] + [(x, R_F1, ZD)]
        if s < 0: side = [(x, R_F0, ZG)] + [(x, f, ramp_z(f)) for f in fs[1:]] + [(x, R_F1, ZG)]
        poly(side, (s, 0, 0), GREY)
    poly([(R_X0, R_F1, ZF), (R_X1, R_F1, ZF), (R_X1, R_F1, ramp_z(R_F1)), (R_X0, R_F1, ramp_z(R_F1))], (0, 1, 0), GREY)
    # 唇口欄杆座（白線感：淺色細條）
    if detail >= 2:
        for x0 in (R_X0, R_X1 - 0.8):
            for a, b in zip(fs[:-1], fs[1:]):
                pass


# ---------------------------------------------------------------- 艦島
def isl_block(x0, x1, f0, f1, z0, z1, tile=None, c=1.5, top_col=None):
    B = rect_xy(x0, x1, f0, f1, c)
    uv = {}
    if tile:
        for k in range(len(B)):
            a, b = B[k], B[(k + 1) % len(B)]
            if abs(b[1] - a[1]) > 6: uv[k] = (tile, 1, a[1], b[1], 2, z1 + DZ, z0 + DZ)
            elif abs(b[0] - a[0]) > 6: uv[k] = ('ISL2' if tile == 'BRIDGE' else tile, 0, a[0], b[0], 2, z1 + DZ, z0 + DZ)
    frustum(B, B, z0, z1, GREY, uvs=uv, cols={'t': top_col} if top_col else None)

def funnel(f0, f1, ztop, detail):
    bot = rect_xy(17, 37, f0, f1, 2); top = rect_xy(19.5, 34.5, f0 + 6, f1 - 1, 2)
    frustum(bot, top, 45, ztop, GREY, skip_top=True)
    poly([(p[0], p[1], ztop) for p in top], (0, 0, 1), col=BLACK)
    if detail >= 2:   # 兩個黑色排氣口
        fm = (f0 + 6 + f1 - 1) / 2
        for fa, fb in ((f0 + 7.5, fm - 0.8), (fm + 0.8, f1 - 2.5)):
            box(21.5, 32.5, fa, fb, ztop, ztop + 2.2, cols={k: BLACK for k in 'tlrafb'}, skip=('b',))

def island_low(detail):
    box(13, 40, -123, 119, ZD, 45, GREY, skip=('b',))
    box(17, 37, -80, -45, 45, 67, GREY, skip=('b',), cols={'t': BLACK})
    box(17, 37, 13, 47, 45, 72, GREY, skip=('b',), cols={'t': BLACK})
    box(21, 31, -18, -8, 45, 99, GREY, skip=('b',), cols={'t': BLACK})
    box(14, 39, 60, 92, 45, 64, GREY, skip=('b',))
    if detail >= 1:
        box(25, 27, 57.5, 60.5, 64, 114, GREY, skip=('b',))
        box(25, 28, 70, 90, 64, 90, DARK, skip=('b',))

def island(detail):
    hi = detail >= 2
    isl_block(13, 40, -123, 119, ZD, 45, 'ISL' if hi else None)
    if hi:   # R05 在艦島右舷外側
        q = [(40, -10, ZD), (40, 22, ZD), (40, 22, 45), (40, -10, 45)]
        tquad(q, (1, 0, 0), 'ISLR', 1, -10, 22, 2, 45 + DZ, ZD + DZ, tcol=0x96)
    # 艉部上層 + 兩個衛星天線罩
    isl_block(15, 38, -121, -82, 45, 49, 'ISL2' if hi else None)
    if detail >= 1:
        for fc in (-111, -95):
            oct0 = [(26 + 3.2 * math.cos(a), fc + 3.2 * math.sin(a)) for a in np.arange(8) * math.pi / 4 + math.pi / 8]
            oct1 = [(26 + 1.6 * math.cos(a), fc + 1.6 * math.sin(a)) for a in np.arange(8) * math.pi / 4 + math.pi / 8]
            frustum(oct0, oct0, 49, 53, [0x92, 0x93, 0x94, 0x95])
            frustum(oct0, oct1, 53, 56, [0x92, 0x93, 0x94, 0x95])
    funnel(-80, -45, 67, detail)
    isl_block(16, 38, -45, -8, 45, 50, 'ISL2' if hi else None)
    # 主桅塔（上段黑）
    box(21, 31, -18, -8, 50, 72, GREY, skip=('b',))
    box(21.5, 30.5, -17.5, -8.5, 72, 99, cols={k: BLACK for k in 'tlrafb'}, skip=('b',))
    if detail >= 1:
        box(19, 33, -15, -11, 99, 101, GREY)                 # 頂部雷達
        box(25.5, 26.5, -13.5, -12.5, 101, 108, GREY, skip=('b',))
        box(19, 33, -13.6, -12.4, 104, 105, GREY)
    funnel(13, 47, 72, detail)
    # 前桅（細）+ 桁
    box(25, 27, 57.5, 60.5, 64, 114, GREY, skip=('b',))
    if detail >= 1:
        box(19, 33, 58.5, 59.5, 104, 105, GREY)
        box(21, 31, 58.5, 59.5, 95, 96, GREY)
    # 艦橋
    isl_block(14, 39, 60, 92, 45, 57, 'ISL2' if hi else None)
    isl_block(15, 38, 62, 91, 57, 64, 'BRIDGE' if hi else None)
    # 1022 雷達（座 + 天線板）
    box(25, 28, 76, 80, 64, 80, GREY, skip=('b',))
    if hi:
        for s in (-1, 1):
            q = [(26.5 + s * 0.5, 68, 80), (26.5 + s * 0.5, 91, 80), (26.5 + s * 0.5, 91, 90), (26.5 + s * 0.5, 68, 90)]
            u0, u1, v0, v1 = P.TILES['RADAR']
            poly(q, (s, 0, 0), uv=(lambda p: (E.lin(68, 91, u0, u1)(p[1]), E.lin(90 + DZ, 80 + DZ, v0, v1)(p[2]))), tcol=0x9d)
        box(26, 27, 68, 91, 89.5, 90, GREY)
    else:
        box(26, 27, 68, 91, 80, 90, DARK)
    # 前段低層
    isl_block(14, 38, 92, 119, 45, 48, 'ISL2' if hi else None)


# ---------------------------------------------------------------- 近迫武器（守門員）：艏、艉左舷、艦島後
CIWS = [(0, 243, ZF), (36, -246, ZD), (28, -128, 45)]
def ciws(detail):
    for x, f, z in CIWS:
        box(x - 2.5, x + 2.5, f - 2.5, f + 2.5, z, z + 2, DARK, skip=('b',))
        box(x - 2, x + 2, f - 2, f + 1.5, z + 2, z + 5, GREY, skip=('b',))
        if detail >= 2: E.barrel(np.array([x, f + 1.4, z + 3.4]), np.array([0, 0.97, 0.24]), 4.0, 0.8)


# 20 mm GAM-BO1（Oerlikon）：左舷中段、右舷艦島前，甲板邊外的小平台（NT 掛點 3/4）
GUN20 = [(-1, -50), (1, 130)]
def gun20(detail):
    for s, f in GUN20:
        x0 = s * XS
        box(min(x0, x0 + s * 4), max(x0, x0 + s * 4), f - 3, f + 3, ZG - 1, ZD, GREY, cols={'b': 0x9a})
        xc = x0 + s * 2
        box(xc - 0.8, xc + 0.8, f - 0.8, f + 0.8, ZD, ZD + 2.5, DARK, skip=('b',))
        E.barrel(np.array([xc, f + 0.5, ZD + 2.2]), np.array([0, 0.94, 0.34]), 3.5, 0.5)

def build(detail):
    E.reset()
    hull(detail); flight_deck(detail)
    if detail >= 2: island(2)
    else: island_low(detail)
    if detail >= 2: ciws(detail); gun20(detail)
    return list(E.V), list(E.FACES)
E.build = build


# ---------------------------------------------------------------- 碰撞表
DT = (ZD + DZ) * 4
def f2_table(allv):
    allv = np.array(allv, float)
    rad = int(np.sqrt((allv[:, :2] ** 2).sum(1)).max() * 4) + 8
    xs = int(np.abs(allv[:, 0]).max() * 4) + 1
    zt = int(allv[:, 2].max() * 4)
    fa, fb = int(allv[:, 1].min() * 4), int(allv[:, 1].max() * 4)
    R = []
    Pt = lambda i, *b: R.append(struct.pack('<BB6h', 0xC0, i, *b))
    Bx = lambda i, *b: R.append(struct.pack('<BB6h', 0x80, i, *b))
    XR = int(-24 * 4)                                  # 跑道中心線
    Pt(0x13, -60, -52, DT, DT + 58, -404, -396)        # 垂直降落/直升機懸停點：艦島後方、中線左側
    Pt(0x11, XR - 2, XR + 2, DT, DT, -604, -596)       # 起飛點：跑道後段（往前滑可上滑跳甲板）
    Pt(0x23, XR, XR, DT, DT, 1400, 1400)               # 起飛方向點（艦艏前方）
    Pt(0x17, 0, 0, 0, 0, 0, 0); Pt(0x18, 0, 0, 0, 0, 0, 0)
    for i, f in zip(range(0x19, 0x1e), (-1000, -900, -800, -700, -600)): Pt(i, 100, 108, DT, DT + 12, f, f + 8)
    for i, f in zip(range(0x22, 0x1d, -1), (760, 700, 640, 580, 520)): Pt(i, 100, 108, DT, DT + 12, f, f + 8)
    X0, X1 = int(round(XP * 4)), int(round(XS * 4))
    Bx(0x10, X0, X1, 0, DT, -980, F_FWD * 4)
    Bx(0x10, -116, 116, 0, (ZF + DZ) * 4, F_FWD * 4, 900)                 # 艏樓
    Bx(0x0F, X0 + 8, X1 - 8, 60, DT, F_AFT * 4, -980)              # 艉端
    # 滑跳甲板：12 級，每級頂 = 該段後端的坡面高度（往上不超過坡面）
    n = 12
    for k in range(n):
        a = R_F0 + (R_F1 - R_F0) * k / n; b = R_F0 + (R_F1 - R_F0) * (k + 1) / n
        top = int(round((ramp_z((a + b) / 2) + DZ) * 4))
        if top <= DT: continue
        Bx(0x10, int(round(R_X0 * 4)), int(round(R_X1 * 4)), 0, top, int(round(a * 4)), int(round(b * 4)))
    hdr = struct.pack('<I6h', rad * 256, -xs, xs, 0, zt, fa, fb)
    return hdr + b''.join(R)


def import_va(d, name):
    pe, opt, secs = E.pe_sections(d)
    def r2o(r):
        x = next(x for x in secs if x['va'] <= r < x['va'] + max(x['vs'], x['rs'])); return x['ro'] + r - x['va']
    p = r2o(struct.unpack_from('<I', d, pe + 24 + 96 + 8)[0])
    while True:
        ilt, ts, fc, nm, iat = struct.unpack_from('<5I', d, p)
        if not nm: break
        k = 0
        while True:
            e = struct.unpack_from('<I', d, r2o(ilt) + 4 * k)[0]
            if not e: break
            if d[r2o(e) + 2:].split(b'\0')[0] == name: return iat + 4 * k
            k += 1
        p += 20
    raise KeyError(name)

def add_relocs(d, code_offs):
    """在 .reloc 加 HIGHLOW 項（CODE 位移），重建整個表（要放得進原本的 raw size）"""
    d = bytearray(d)
    pe, opt, secs = E.pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    ents, rel, rdir, rva, rsz = E.reloc_entries(d, pe, secs)
    ents = ents + [(3, code['va'] + o) for o in code_offs]
    tbl = bytearray(); pages = {}
    for t, r in sorted(set(ents), key=lambda x: x[1]): pages.setdefault(r & ~0xFFF, []).append((t << 12) | (r & 0xFFF))
    for pg, es in sorted(pages.items()):
        if len(es) % 2: es.append(0)
        tbl += struct.pack('<II', pg, 8 + 2 * len(es)) + b''.join(struct.pack('<H', e) for e in es)
    ro = rel['ro'] + (rva - rel['va'])
    assert (rva - rel['va']) + len(tbl) <= rel['rs'], '.reloc 放不下'
    d[ro:ro + max(rsz, len(tbl))] = b'\0' * max(rsz, len(tbl))
    d[ro:ro + len(tbl)] = tbl
    struct.pack_into('<I', d, rdir + 4, len(tbl))
    if (rva - rel['va']) + len(tbl) > rel['vs']: struct.pack_into('<I', d, rel['hdr'] + 8, (rva - rel['va']) + len(tbl))
    return bytes(d)

SKIJUMP = True
SKI_VZ = dict(vz=80, lipk=21)   # INVINC_5（Kuoyi 2026-12-07，同 ELIZ_8）：最後約 4 階把玩家垂直速度設成至少往上 80 fps

def main(src, dst):
    E.TEXFL = 0x854   # Kuoyi 2026-12-21 (ESSEX_11/KUZN_2 '很成功'): every carrier we build uses CVN68's perspective-corrected texture flag 0x854
    d = open(src, 'rb').read()
    pe, opt, secs = E.pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    R0, R1 = E.R0, E.R1
    assert c[R0] == 0x82 and c[R1:R1 + 2] == b'\x00\x00' and c[R1 + 2:R1 + 5] == b'\x01\x02\x03'
    f0 = b''; f0_rel = []
    if SKIJUMP:     # 先佔位（長度固定），等 grow_vas 之後再填真正的位址
        import inv_skijump
        f0, _, _ = inv_skijump.f0_block(R0, 0x1000, 0, DT, **SKI_VZ)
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
    if SKIJUMP:
        th_iat = import_va(d, b'do_start_interp')
        th = next(i for i in range(len(c) - 5) if c[i:i + 2] == b'\xff\x25' and struct.unpack_from('<I', c, i + 2)[0] == th_iat)
        th += delta if th >= R1 else 0
        f0b, f0_rel, nxt = inv_skijump.f0_block(R0, code['va'], code['va'] + th, DT, **SKI_VZ)
        assert len(f0b) == len(f0) and nxt == R0 + len(f0)
        region = f0b + region[len(f0b):]
    nc = bytearray(c[:R0] + region + c[R1:])
    def setrel(at, target, end): struct.pack_into('<h', nc, at, target - end)
    setrel(0x10, p_f2, 0x12); setrel(0x39, p_low, 0x3b); setrel(0x41, p_mid, 0x43)
    setrel(0x45, p_end_hi, 0x47); setrel(0x61, p_mid, 0x63)
    nc[0x7e:0x8c] = b'_INVINC.PIC'.ljust(14, b'\0')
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
    if f0_rel: out = add_relocs(out, f0_rel); print('滑跳甲板 F0', len(f0), 'B, reloc', [hex(x) for x in f0_rel])
    if len(out) >= 65536: sys.exit('SH 超過 64KB')
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B；半徑 {rad}，中心 {cen.astype(int)}，半寬 {hx},{hz},{hf}')


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
