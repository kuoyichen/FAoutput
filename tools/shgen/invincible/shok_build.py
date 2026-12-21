#!/usr/bin/env python3
"""SHOK.SH：日本海軍航艦 翔鶴（Shokaku，1942 年 10 月），WASP.SH 容器（essex_build 管線，同 ESSEX/KAGA）。
參考：Kuoyi 的 shipbucket 側視 + 平面圖（1100x500，艦艏朝右，平面圖右舷在下），水線 y 131、中線 y 327.7。
尺寸：全長 257.5 m = 圖上 1032 px（x 32..1064，和比例尺 4.0 px/m 相符）→ K = 0.624 vu/px（vu = 0.4 m），整艘等比例。
座標 (x 右舷, f 前, z 上)：f = (px - 548)·K，x = (py - 327.7)·K，z = (131 - py)·K；水線 z = 0。
飛行甲板 z 35（水線上 14 m）f -312..292；艏樓甲板 z 24、艉甲板 z 15（飛行甲板下開放）；機庫側 f -254..236。
右舷小艦島（f 76..116，伸出甲板外）、右舷兩支下彎煙囪、3 座中線升降機、9 道攔截索、8 座 12.7 cm 連裝高角砲、25 mm 機銃座。
用法：python3 shok_build.py WASP.SH SHOK.SH"""
import sys, os, struct, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import essex_build as E
import shok_pic as SP
E.TILES = SP.TILES
poly, box, frustum, tquad, rect_xy = E.poly, E.box, E.frustum, E.tquad, E.rect_xy

ZD, ZDB, ZF, ZQ, ZB = 35, 33, 24, 15, -2       # 飛行甲板頂、甲板下緣、艏樓/上船身頂、艉甲板、船底
F_AFT, F_FWD = -312, 292                        # 飛行甲板前後端
F_HAFT, F_HFWD = -254, 236                      # 機庫後牆、前牆
HB = 32.5                                       # 船身半寬（26 m）
GREY = [0x95, 0x97, 0x99, 0x9b]
G_L, G, G_D, G_DD, BLK = 0x95, 0x97, 0x99, 0x9b, 0x9e
WOODC = 0x56

# 艦艏線 (z, f)（側視圖）；艦艉（艉甲板高度 -321，水線 -316）
STEM = [(ZB, 307.0), (0, 307.6), (6.9, 308.3), (13.1, 310.1), (19.3, 314.5), (22.5, 318.9), (ZF, 322.0)]
def stem(z): return float(np.interp(z, [p[0] for p in STEM], [p[1] for p in STEM]))
def stern(z): return float(np.interp(z, [ZB, 0, ZQ], [-315, -316, -321]))

# 半寬表：艏（z 0 / z 24）、艉（z 0 / z 15）
BOW0 = ([150, 200, 245, 280, 300, 307.6], [HB, 29, 22, 12, 4, 0])
BOW1 = ([150, 200, 245, 282, 294.5, 307, 316, 322], [HB, 31, 27, 22.8, 17.2, 13.4, 7, 0])
AFT0 = ([-316, -312, -300, -260, -200], [0, 9, 17, 27, HB])
AFT1 = ([-321, -318, -312, -300, -260, -220], [0, 10, 17, 23, 30, HB])

def hb(f, z):
    z = max(0.0, z)
    if f > 150:
        t = min(1.0, z / ZF)
        return (1 - t) * float(np.interp(f, *BOW0, right=0)) + t * float(np.interp(f, *BOW1, right=0))
    if f < -200:
        t = min(1.0, z / ZQ)
        return (1 - t) * float(np.interp(f, *AFT0, left=0)) + t * float(np.interp(f, *AFT1, left=0))
    return HB

def port_edge(f): return float(np.interp(f, [-312, -297, -128, 124, 147, 250, 292], [-28, -31.6, -36, -36, -31, -21.6, -21.6]))
def stbd_edge(f): return float(np.interp(f, [-312, -297, 130, 250, 292], [27.5, 33.3, 33.3, 23.3, 23.3]))


# ---------------------------------------------------------------- 船身
def stations(detail):
    if detail >= 2:
        mid = list(np.arange(-254, 237, 49.0)) + [236]
        return [-318, -312, -300, -280] + sorted(set(round(float(m), 1) for m in mid)) + [245, 265, 282, 294.5, 307, 316]
    if detail == 1: return [-300, -254, -100, 100, 236, 282]
    return [-300, -254, 0, 236, 282]

def hull(detail):
    ST = stations(detail)
    def P(f, z, s):
        if f == 'A': return (0, stern(z), z)
        if f == 'S': return (0, stem(z), z)
        return (s * hb(f, z), f, z)
    def band(fs, za, zb, tile, alt=None):
        lo, hi_ = stern(za) + 1.5, stem(za) - 1.5                  # 船底層比較短：超出艏艉線的站不要
        fs = [f for f in fs if f in ('A', 'S') or lo < f < hi_]
        for s in (-1, 1):
            for i in range(len(fs) - 1):
                fa, fb = fs[i], fs[i + 1]
                q = [P(fa, za, s), P(fb, za, s), P(fb, zb, s), P(fa, zb, s)]
                ga, gb = q[0][1], q[1][1]
                if detail >= 2 and abs(gb - ga) > 3 and 'A' not in (fa, fb) and 'S' not in (fa, fb):
                    ua, ub = (ga, gb) if s > 0 else (gb, ga)
                    t = alt if (alt and i % 2) else tile
                    tquad(q, (s, 0, 0), t, 1, ua, ub, 2, zb, za, tcol=G)
                else: poly(q, (s, 0.2 * (1 if fb != 'A' else -1), 0), GREY)
    band(['A'] + [f for f in ST if f > stern(ZQ)] + ['S'], ZB, ZQ, 'HULL')
    band([F_HAFT] + [f for f in ST if f > F_HAFT] + ['S'], ZQ, ZF, 'HULL2')
    band([F_HAFT] + [f for f in ST if F_HAFT < f < F_HFWD] + [F_HFWD], ZF, ZDB, 'HANGAR', 'HANGAR2')
    # 艉甲板、艏樓甲板
    qd = [P('A', ZQ, 1)] + [P(f, ZQ, 1) for f in ST if stern(ZQ) < f < F_HAFT] + [P(F_HAFT, ZQ, 1), P(F_HAFT, ZQ, -1)] + \
         [P(f, ZQ, -1) for f in reversed(ST) if stern(ZQ) < f < F_HAFT]
    poly(qd, (0, 0, 1), col=G_D)
    fc = [P(F_HFWD, ZF, -1), P(F_HFWD, ZF, 1)] + [P(f, ZF, 1) for f in ST if f > F_HFWD] + [P('S', ZF, 1)] + \
         [P(f, ZF, -1) for f in reversed(ST) if f > F_HFWD]
    poly(fc, (0, 0, 1), col=G_D)
    # 機庫後牆（ZQ..ZDB，向後）、前牆（ZF..ZDB，向前）
    w = hb(F_HAFT, ZF)
    q = [(-w, F_HAFT, ZQ), (w, F_HAFT, ZQ), (w, F_HAFT, ZDB), (-w, F_HAFT, ZDB)]
    if detail >= 2: tquad(q, (0, -1, 0), 'HANGAR2', 0, w, -w, 2, ZDB, ZQ, tcol=G)
    else: poly(q, (0, -1, 0), col=G_D)
    w = hb(F_HFWD, ZF)
    q = [(-w, F_HFWD, ZF), (w, F_HFWD, ZF), (w, F_HFWD, ZDB), (-w, F_HFWD, ZDB)]
    if detail >= 2: tquad(q, (0, 1, 0), 'HANGAR2', 0, -w, w, 2, ZDB, ZF, tcol=G)
    else: poly(q, (0, 1, 0), col=G_D)
    if detail >= 1:                                                   # 艏艉懸空甲板的支柱
        for f, x, z0 in ((-290, 16, ZQ), (264, 13, ZF)):
            for s in (-1, 1): box(s * x - 0.8, s * x + 0.8, f - 0.8, f + 0.8, z0, ZDB, GREY, skip=('b', 't'))


# ---------------------------------------------------------------- 飛行甲板
WIRES = [-190, -165, -137, -110, -78, -19, 5.6, 121.5, 170]
FEAT = [(-229.9 - 1.5, -196.6 + 1.5, 'ELEV', -213.25), (-68.6 - 1.5, -35.6 + 1.5, 'ELEV', -52.1),
        (83.6, 119.6, 'ELEVF', 101.6), (30.5, 66.5, 'BARR', 48.5), (132.5, 150.5 + 18, 'WIND', 150.5),
        (227.5, 254, 'KANA', 245.5), (254, F_FWD, 'BOW', None), (F_AFT, -297, 'STRIPE', None)]
AFT_WIRE_CUT = -1e9   # shok_wires.sh: -60 = no painted wires aft of the mid elevator (Kuoyi 2026-12-21)
EDGE_F = [-297, -254, -128, 124, 130, 147, 236, 250]

def deck_cells():
    feats = list(FEAT)
    for w in WIRES:
        if w < AFT_WIRE_CUT: continue                    # drawn wires (ship_wires.py) replace the aft painted ones
        a, b = w - 8, w + 8                              # 攔截索格（夾在其他格之間就縮）
        feats.append((a, b, 'WIRE', w))
    feats.sort()
    out, f = [], F_AFT
    for a, b, t, c in feats:
        a = max(a, f)
        while a - f > 0.5:                                # 中間補木甲板（每格 ≤ 36）
            g = min(a, f + 36); out.append((f, g, 'WOOD', f + 18)); f = g
        if b > a: out.append((a, b, t, c)); f = b
    while F_FWD - f > 0.5:
        g = min(F_FWD, f + 36); out.append((f, g, 'WOOD', f + 18)); f = g
    cells = []
    for a, b, t, c in out:                               # 在甲板外形轉折點切開（每格都是平的梯形）
        cut = [a] + [e for e in EDGE_F if a < e < b] + [b]
        for p, q in zip(cut[:-1], cut[1:]):
            cells.append((p, q, t, c, a, b))
    return cells

def deck_uv(tile, fc, fa, fb):
    u0, u1, v0, v1 = SP.TILES[tile]
    half = (v1 - v0) < 100
    def uv(p):
        f, x = p[1], p[0]
        if fc is None: u = u0 + (f - fa) / (fb - fa) * (u1 - u0)
        elif tile == 'WIND': u = u0 + 16 + (f - fc) * 32 / 36
        else: u = u0 + 32 + (f - fc) * 64 / 36
        v = v0 + (x - SP.DECK_X0) * SP.PXV * (0.5 if half else 1)
        return (min(max(u, u0), u1), min(max(v, v0), v1))
    return uv

def flight_deck(detail):
    if detail >= 2: cells = deck_cells()
    else:
        fs = sorted(set([F_AFT, F_FWD] + EDGE_F + ([-213, -52, 101] if detail == 1 else [])))
        cells = [(a, b, None, None, a, b) for a, b in zip(fs[:-1], fs[1:])]
    for fa, fb, tile, fc, ta, tb in cells:
        Pq = [(port_edge(fa), fa, ZD), (stbd_edge(fa), fa, ZD), (stbd_edge(fb), fb, ZD), (port_edge(fb), fb, ZD)]
        if tile: poly(Pq, (0, 0, 1), uv=deck_uv(tile, fc, ta, tb), tcol=G if tile in ('BOW',) else WOODC)
        else: poly(Pq, (0, 0, 1), col=G if fa >= 250 else WOODC)
    if detail <= 1: return
    fs = sorted(set([F_AFT, F_FWD] + EDGE_F + [-200, -150, -60, 0, 60, 190]))
    for fa, fb in zip(fs[:-1], fs[1:]):
        # 甲板下面（船身外的部分；艏艉懸空處整片）；粗格就好
        inside = F_HAFT <= fa and fb <= F_HFWD
        if inside:
            ha, hb_ = hb(fa, ZF), hb(fb, ZF)
            poly([(ha, fa, ZDB), (stbd_edge(fa), fa, ZDB), (stbd_edge(fb), fb, ZDB), (hb_, fb, ZDB)], (0, 0, -1), col=G_DD)
            poly([(port_edge(fa), fa, ZDB), (-ha, fa, ZDB), (-hb_, fb, ZDB), (port_edge(fb), fb, ZDB)], (0, 0, -1), col=G_DD)
        else:
            poly([(port_edge(fa), fa, ZDB), (stbd_edge(fa), fa, ZDB), (stbd_edge(fb), fb, ZDB), (port_edge(fb), fb, ZDB)],
                 (0, 0, -1), col=G_DD)
    # 甲板邊（ZDB..ZD）
    for s, ef in ((1, stbd_edge), (-1, port_edge)):
        for a, b in zip(fs[:-1], fs[1:]):
            q = [(ef(a), a, ZDB), (ef(b), b, ZDB), (ef(b), b, ZD), (ef(a), a, ZD)]
            if detail >= 2 and b - a > 2: tquad(q, (s, 0, 0), 'GALLERY', 1, a, b, 2, ZD, ZDB, tcol=G_D)
            else: poly(q, (s, 0, 0), GREY[1:])
    for f, d in ((F_FWD, 1), (F_AFT, -1)):
        q = [(port_edge(f), f, ZDB), (stbd_edge(f), f, ZDB), (stbd_edge(f), f, ZD), (port_edge(f), f, ZD)]
        poly(q, (0, d, 0), GREY[1:])


# ---------------------------------------------------------------- 艦島（右舷，伸出甲板外）
def blk(x0, x1, f0, f1, z0, z1, tile=None, c=0, top=None):
    B = rect_xy(x0, x1, f0, f1, c)
    uv = {}
    if tile:
        for k in range(len(B)):
            a, b = B[k], B[(k + 1) % len(B)]
            if abs(b[1] - a[1]) > 6: uv[k] = (tile, 1, a[1], b[1], 2, z1, z0)
            elif abs(b[0] - a[0]) > 6: uv[k] = (tile, 0, a[0], b[0], 2, z1, z0)
    frustum(B, B, z0, z1, GREY, uvs=uv, cols={'t': top} if top else None)

def board(x, f0, f1, z0, z1, tile):
    u0, u1, v0, v1 = SP.TILES[tile]
    for s in (-1, 1):
        poly([(x, f0, z0), (x, f1, z0), (x, f1, z1), (x, f0, z1)], (s, 0, 0),
             uv=lambda p: (u0 + (p[1] - f0) * (u1 - u0) / (f1 - f0), v0 + (z1 - p[2]) * (v1 - v0) / (z1 - z0)), tcol=BLK)

def island(detail):
    hi = detail >= 2
    box(33.3, 47, 72, 118, 30, ZD, GREY, skip=('l', 't'), cols={'b': G_DD})          # 艦島下的外伸平台
    poly([(33.3, 72, ZD), (47, 72, ZD), (47, 118, ZD), (33.3, 118, ZD)], (0, 0, 1), col=G_D)
    blk(31, 46, 76, 116, ZD, 43.5, 'ISL' if hi else None, c=2 if hi else 0)
    blk(32, 44.5, 80, 113, 43.5, 47.5, 'ISL2' if hi else None)
    if hi:
        blk(32.5, 43.5, 87, 110, 47.5, 52, 'BRIDGE', c=2)
        blk(34, 42, 91, 106, 52, 55, 'ISL2')
        box(34, 42, 86, 99, 55, 57, GREY, cols={'b': G_DD})                       # 電探平台
        board(38, 88.6, 96.7, 58.6, 64.9, 'RADAR')                                 # 21 號電探
        box(37.6, 38.4, 92.2, 93.2, 57, 58.6, GREY, skip=('b', 't'))
        frustum(rect_xy(39, 41.5, 73, 75.5), rect_xy(39.7, 40.8, 73.7, 74.8), ZD, 79, GREY)   # 主桅
        box(35, 46, 73.8, 74.8, 70, 71, GREY)                                       # 桁
    else:
        box(32.5, 43.5, 87, 110, 47.5, 52, GREY, skip=('b',))
        if detail >= 1: box(39.5, 41, 73, 75, ZD, 78, GREY, skip=('b',))


# ---------------------------------------------------------------- 煙囪（右舷，向外下彎）
def funnels(detail):
    for f0, f1 in ((-27, -1), (3, 29)):
        a = [(HB, f0, 21), (HB, f1, 21), (HB, f1, 31), (HB, f0, 31)]                 # 船身側
        b = [(46, f0 + 1, 17.5), (46, f1 - 1, 17.5), (46, f1 - 1, 26.5), (46, f0 + 1, 26.5)]   # 外端（往下 3.5）
        for k in range(4):
            q = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
            m = (np.array(a[k]) + a[(k + 1) % 4]) / 2 - np.mean(np.array(a), 0)
            poly(q, (m[0], m[1], m[2]), GREY)
        if detail >= 2:
            u0, u1, v0, v1 = SP.TILES['MOUTH']
            poly(b, (1, 0, -0.2), uv=lambda p: (u0 + (p[1] - f0 - 1) * (u1 - u0) / (f1 - f0 - 2), v0 + (26.5 - p[2]) * (v1 - v0) / 9), tcol=0x9f)
        else: poly(b, (1, 0, -0.2), col=0x9f)


# ---------------------------------------------------------------- 12.7 cm 連裝高角砲（4 座在左舷、4 座在右舷）
GUNS = [(-40, -179.7), (-40, -144), (41, -136), (41, -100.5), (-38, 140), (-38, 190), (38, 146.6), (38, 189.7)]
def oct_(x, f, r): return [(x + r * math.cos(a), f + r * math.sin(a)) for a in np.arange(6) * math.pi / 3]   # 六角（八角會被扭面防護拆成三角）
def guns(detail):
    for x, f in GUNS:
        s = 1 if x > 0 else -1
        if detail >= 2:
            poly([(px, pf, 27.5) for px, pf in oct_(x, f, 6)], (0, 0, 1), col=G_D)                 # 砲座平台（只有上面）
            poly([(px, pf, 27.5) for px, pf in oct_(x, f, 6)], (0, 0, -1), col=G_DD)               # 下面（同頂點）
            frustum(rect_xy(x - 2.6, x + 2.6, f - 2.6, f + 2.6), rect_xy(x - 2.1, x + 2.1, f - 2.1, f + 2.1), 27.5, 31, GREY)
            barrel_flat(np.array([x + s * 2.2, f, 29.3]), s, 5.5)
        else:
            box(x - 2.5, x + 2.5, f - 2.5, f + 2.5, 27.5, 31, GREY, skip=('b',))

def barrel_flat(S, s, L):
    """連裝砲管：兩根並排畫成一支三角柱（底寬 3、高 1.2），仰角 10 度（三角面不會被扭面防護拆）"""
    a = np.array([s * 0.985, 0, 0.17]); up = np.array([-0.17 * s, 0, 0.985])
    E0 = S + a * L
    cs = [np.array([0, -1.5, 0]) - up * 0.4, np.array([0, 1.5, 0]) - up * 0.4, up * 0.8]
    P0 = [S + c for c in cs]; P1 = [E0 + c for c in cs]
    for k in range(3):
        q = [P0[k], P0[(k + 1) % 3], P1[(k + 1) % 3], P1[k]]
        m = (P0[k] + P0[(k + 1) % 3]) / 2 - S
        poly([tuple(p) for p in q], tuple(m), [0x9a, 0x9b, 0x9c, 0x9c])
    poly([tuple(p) for p in P1], tuple(a), col=0x9d)


# ---------------------------------------------------------------- 25 mm 三連裝機銃座
AA = [(-42, -104.8), (-42, -34), (-42, 45), (37.6, -240), (44, 52), (0, 298)]
def aa(detail):
    for x, f in AA:
        z0 = ZF if f > 290 else (ZQ if f < -300 else 30)
        if z0 == 30:
            q = [(x - 3, f - 3, z0), (x + 3, f - 3, z0), (x + 3, f + 3, z0), (x - 3, f + 3, z0)]
            poly(q, (0, 0, 1), col=G_D); poly(q, (0, 0, -1), col=G_DD)
        box(x - 1.2, x + 1.2, f - 1.5, f + 1.5, z0, z0 + 2, [0x9a, 0x9b, 0x9c, 0x9c], skip=('b',))


def build(detail):
    E.reset()
    hull(detail); flight_deck(detail); island(detail)
    if detail >= 1: funnels(detail)
    if detail >= 2: guns(detail)
    if detail >= 2: aa(detail)
    return list(E.V), list(E.FACES)
E.build = build


# ---------------------------------------------------------------- 碰撞表（照 ESSEX：攔截索、起飛點、停機位、甲板盒）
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
    for i, fc in zip((0x12, 0x13, 0x14, 0x15), (-760, -660, -548, -440)):     # 攔截索：0x12 最後一條 … 0x15 最前
        Pt(i, -110, 120, DT + 4, DT + 48, fc - 34, fc + 34)
    Pt(0x11, -40, -36, DT, DT, 240, 248)                     # 起飛點（中線偏左，前升降機前）
    Pt(0x23, -38, -38, DT, DT, 1990, 1990)                   # 起飛方向點
    Pt(0x17, 0, 0, 0, 0, 0, 0); Pt(0x18, 0, 0, 0, 0, 0, 0)
    for i, f in zip(range(0x19, 0x1e), (-1140, -1000, -860, -720, -580)): Pt(i, 92, 100, DT, DT + 12, f, f + 8)
    for i, f in zip(range(0x22, 0x1d, -1), (1040, 920, 800, 680, 560)): Pt(i, 56, 64, DT, DT + 12, f, f + 8)
    X0, X1 = int(port_edge(0) * 4), int(stbd_edge(0) * 4)
    Bx(0x10, int(-31.6 * 4), X1, 0, DT, -1188, 520)
    Bx(0x10, X0, int(-31.6 * 4), 0, DT, -512, 496)
    Bx(0x10, -124, 112, 0, DT, 520, 800)
    Bx(0x10, -86, 92, 0, DT, 800, F_FWD * 4)
    Bx(0x0F, -110, 108, 120, DT, F_AFT * 4, -1188)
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
    print('sizes', len(hi), len(mid), len(low), len(f2), 'region end', R0 + len(region))
    if R0 + len(region) > 32700: sys.exit('rel16 範圍不夠')
    delta = len(region) - (R1 - R0)
    room = min(s['va'] for s in secs if s['va'] > code['va']) - code['va']
    need = len(c) + delta
    if need > room:
        grow = (need - room + 0xFFF) // 0x1000 * 0x1000
        d = E.grow_vas(d, grow); print(f'VA +{grow:#x}')
        pe, opt, secs = E.pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE')
        c = bytes(d[code['ro']:code['ro'] + code['vs']])      # grow_vas 之後重新讀（匯入 thunk 已指到新的 .idata）
    nc = bytearray(c[:R0] + region + c[R1:])
    def setrel(at, target, end): struct.pack_into('<h', nc, at, target - end)
    setrel(0x10, p_f2, 0x12); setrel(0x39, p_low, 0x3b); setrel(0x41, p_mid, 0x43)
    setrel(0x45, p_end_hi, 0x47); setrel(0x61, p_mid, 0x63)
    nc[0x7e:0x8c] = b'_SHOK.PIC'.ljust(14, b'\0')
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
