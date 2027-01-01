#!/usr/bin/env python3
"""ESSEX.SH：二戰 Essex 級航艦（USS Essex CV-9, 1943），以 WASP.SH 為容器重做全部三個 LOD 與碰撞表。
尺寸：長度取實艦 872 ft = 266 m（三視圖比例尺量起來 287 m，長了約 8%），寬/高依三視圖比例尺（甲板寬 33 m、甲板高出水線 17 m，和實艦相符）。
座標：vu = 0.4 m（shift 10），(x 右舷, fwd 前, up 上)；水線 z=0。
用法：python3 essex_build.py WASP.SH ESSEX.SH"""
import sys, os, struct, math
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
import numpy as np
sys.path += [_REPO + '/tools/shgen', _REPO + '/tools/shgen/glb2sh']
from bsp import Face, Order, count
from shasm import Asm
from sh_subdivide import pe_sections
from f18g_growler import grow_vas
from sh_crashfix import metric, triangulate
from essex_pic import TILES, xv, PXV, DECK_X0, DECK_X1

MAXV = 900
KX = 266.0 / 1878 / 0.4        # 三視圖 px → vu（fwd）
KY = 200.0 / 1310 / 0.4        # 三視圖 px → vu（橫向、高度；比例尺 200 m = 1310 px）
def fx(px): return (px - 959) * KX
def fy(py): return (py - 659) * KY
def fz(py): return (432 - py) * KY

ZD, ZDB, ZH, ZB = 42, 37, 21, -2           # 飛行甲板頂、甲板下緣（走廊）、機庫甲板、船底（水下一點）
F_AFT, F_FWD = -330, 332                   # 飛行甲板前後端
XP, XPW, XS = -33.6, -42.7, 39.3           # 甲板左舷緣、左舷加寬段、右舷緣
F_W0, F_W1, F_W2, F_W3 = -233, -215.6, 129.6, 142   # 左舷加寬的斜邊
ELV = (-8, 38, -58.4)                      # 左舷舷側升降機 f0 f1 x
HB = 34.0                                  # 船身半寬（水線 / 機庫）

# 艦艏輪廓 (z, f)：取自側視圖
STEM = [(0, 307.0), (6.1, 307.7), (13.7, 310.2), (21.4, 313.7), (27.5, 318.3), (35.1, 325.8), (42, 332.5)]
def stem(z): return float(np.interp(z, [p[0] for p in STEM], [p[1] for p in STEM]))
def stern_lo(z): return -307 - (z / 21.0) * 24           # 下船身艉板（斜）
F_HAFT = -303                                            # 機庫後牆


V, VI, FACES = [], {}, []
def reset():
    V.clear(); VI.clear(); FACES.clear()

def vid(p):
    p = tuple(int(round(c)) for c in p)
    if p not in VI: VI[p] = len(V); V.append(p)
    return VI[p]

LIGHT = np.array([0.35, -0.7, 0.62]); LIGHT /= np.linalg.norm(LIGHT)
NAVY = [0x4b, 0x4a, 0x49, 0x48]            # 亮 → 暗
GREY = [0x92, 0x94, 0x96, 0x98]
def shade(n, ramp):
    d = float(np.dot(n, LIGHT)); k = int(round((1 - d) * 1.6))
    return ramp[max(0, min(len(ramp) - 1, k))]

def newell(P):
    P = np.array(P, float); n = np.zeros(3)
    for k in range(len(P)): n -= np.cross(P[k], P[(k+1) % len(P)])
    return n

def poly(pts, out, ramp=NAVY, col=None, uv=None, tcol=None, split_ok=True):
    pts = [tuple(int(round(c)) for c in p) for p in pts]
    q = []
    for p in pts:
        if not q or q[-1] != p: q.append(p)
    while len(q) > 1 and q[0] == q[-1]: q.pop()
    if len(set(q)) < 3: return
    n = newell(q)
    if np.linalg.norm(n) < 1e-6: return
    if np.dot(n, out) < 0: q = q[::-1]; n = -n
    nn = n / np.linalg.norm(n)
    P = np.array(q, float); dev = np.abs((P - P.mean(0)) @ nn).max()
    if dev > 0.3 and len(q) > 3 and split_ok:
        for k in range(1, len(q) - 1): poly([q[0], q[k], q[k+1]], out, ramp, col, uv, tcol, False)
        return
    if len(q) > 3 and uv is None and metric(P) < 2.0:           # 扭面防護：細長的 4 點以上面拆成三角形（Kuoyi 2026-12-05 要求）
        for t in triangulate(P): poly([q[i] for i in t], out, ramp, col, uv, tcol, False)
        return
    ids = [vid(p) for p in q]
    f = Face(ids, [V[i] for i in ids], 0); f.smooth = False; f.uvfn = uv
    f.col = (tcol if tcol is not None else shade(f.n, ramp)) if uv else (col if col is not None else shade(f.n, ramp))
    FACES.append(f); return f

def lin(a0, a1, b0, b1): return lambda a: b0 + (a - a0) * (b1 - b0) / (a1 - a0)

def tuv(tile, ax, a0, a1, bx, b0, b1):
    u0, u1, v0, v1 = TILES[tile]; fu, fv = lin(a0, a1, u0, u1), lin(b0, b1, v0, v1)
    return lambda p: (fu(p[ax]), fv(p[bx]))

def tquad(P, out, tile, ax, a0, a1, bx, b0, b1, tcol=0x4a):
    return poly(P, out, uv=tuv(tile, ax, a0, a1, bx, b0, b1), tcol=tcol)

def box(x0, x1, f0, f1, z0, z1, ramp=NAVY, skip=(), cols=None):
    cols = cols or {}
    S = {'b': ([(x0, f0, z0), (x1, f0, z0), (x1, f1, z0), (x0, f1, z0)], (0, 0, -1)),
         't': ([(x0, f0, z1), (x1, f0, z1), (x1, f1, z1), (x0, f1, z1)], (0, 0, 1)),
         'l': ([(x0, f0, z0), (x0, f1, z0), (x0, f1, z1), (x0, f0, z1)], (-1, 0, 0)),
         'r': ([(x1, f0, z0), (x1, f1, z0), (x1, f1, z1), (x1, f0, z1)], (1, 0, 0)),
         'a': ([(x0, f0, z0), (x1, f0, z0), (x1, f0, z1), (x0, f0, z1)], (0, -1, 0)),
         'f': ([(x0, f1, z0), (x1, f1, z0), (x1, f1, z1), (x0, f1, z1)], (0, 1, 0))}
    for k, (p, o) in S.items():
        if k not in skip: poly(p, o, ramp, cols.get(k))

def frustum(bot, top, z0, z1, ramp=NAVY, skip_top=False, skip_bot=True, cols=None, uvs=None):
    n = len(bot); cols = cols or {}; uvs = uvs or {}
    cb = np.mean(np.array(bot, float), 0)
    for k in range(n):
        a, b = bot[k], bot[(k+1) % n]; c, d = top[(k+1) % n], top[k]
        mid = (np.array(a) + np.array(b)) / 2 - cb
        u = uvs.get(k)
        P = [(a[0], a[1], z0), (b[0], b[1], z0), (c[0], c[1], z1), (d[0], d[1], z1)]
        if u: tquad(P, (mid[0], mid[1], 0), *u)
        else: poly(P, (mid[0], mid[1], 0), ramp, cols.get(k))
    if not skip_top: poly([(p[0], p[1], z1) for p in top], (0, 0, 1), ramp, cols.get('t'))
    if not skip_bot: poly([(p[0], p[1], z0) for p in bot], (0, 0, -1), ramp, cols.get('b'))

def rect_xy(x0, x1, f0, f1, c=0):
    return [(x0 + c, f0), (x1 - c, f0), (x1, f0 + c), (x1, f1 - c), (x1 - c, f1), (x0 + c, f1), (x0, f1 - c), (x0, f0 + c)] if c else \
           [(x0, f0), (x1, f0), (x1, f1), (x0, f1)]


# ---------------------------------------------------------------- 船身
def hb(f, z):
    """船身半寬：艏部收窄（上寬下窄、外飄），艉部收窄"""
    fs = stem(z)
    if f > 95:
        t = min(1.0, (f - 95) / (fs - 95))
        p = 1.55 + 0.9 * (z / ZDB)
        return HB * max(0.0, 1 - t ** p) ** (0.75 if z > 10 else 0.9)
    if f < -190:
        t = min(1.0, (-190 - f) / (190 - 331))
        t = (-190 - f) / (331 - 190)
        return HB * (1 - (0.62 - 0.35 * min(1, z / 21.0)) * min(1, t) ** 2)
    return HB

def stem_c(z):
    """凸的艦艏線：機庫甲板高度取上下兩點的弦"""
    a, b = stem(ZB), stem(ZDB)
    if z <= ZB: return a
    if z >= ZDB: return b
    return a + (b - a) * (z - ZB) / (ZDB - ZB)

def wz(f, z):
    """凸的橫剖面：機庫甲板高度的半寬不小於上下兩點的弦"""
    w0, w2 = hb(f, ZB), hb(f, ZDB)
    if z == ZH: return max(hb(f, ZH), w0 + (w2 - w0) * (ZH - ZB) / (ZDB - ZB))
    return hb(f, z)

def hull(detail):
    if detail >= 2: ST = [-331, -318, -300, -270, -235, -190, -140, -90, -40, 10, 60, 95, 140, 180, 215, 245, 270, 290, 305, 'S']
    elif detail == 1: ST = [-331, -300, -250, -190, -100, 0, 95, 180, 240, 285, 'S']
    else: ST = [-331, -250, -100, 95, 240, 'S']
    def P(i, z, s, lower):
        f = ST[i]
        if f == 'S': return (0, stem_c(z), z)
        if i == 0 and lower: f = stern_lo(z)
        return (s * wz(f, z), f, z)
    LZ = [ZB, ZH]
    for s in (-1, 1):
        for i in range(len(ST) - 1):
            for za, zb in zip(LZ[:-1], LZ[1:]):
                q = [P(i, za, s, True), P(i+1, za, s, True), P(i+1, zb, s, True), P(i, zb, s, True)]
                fa, fb = q[0][1], q[1][1]
                if detail >= 2 and fb - fa > 3:
                    ua, ub = (fa, fb) if s > 0 else (fb, fa)
                    tquad(q, (s, 0, 0), 'HULL', 1, ua, ub, 2, ZH, ZB)
                else: poly(q, (s, 0.2, 0), NAVY[2:])
    poly([P(0, ZB, -1, True), P(0, ZB, 1, True), P(0, ZH, 1, True), P(0, ZH, -1, True)], (0, -1, 0.3), NAVY[2:])
    deck = [P(0, ZH, 1, True), (wz(F_HAFT, ZH), F_HAFT, ZH), (-wz(F_HAFT, ZH), F_HAFT, ZH), P(0, ZH, -1, True)]
    k = 1
    while ST[k] < F_HAFT:
        deck.insert(k, P(k, ZH, 1, True)); deck.append(P(k, ZH, -1, True)); k += 1
    poly(deck, (0, 0, 1), col=0x48)
    UST = [F_HAFT] + [f for f in ST if f == 'S' or f > F_HAFT]
    def U(i, z, s):
        f = UST[i]
        if f == 'S': return (0, stem_c(z), z)
        return (s * wz(f, z), f, z)
    for s in (-1, 1):
        for i in range(len(UST) - 1):
            q = [U(i, ZH, s), U(i+1, ZH, s), U(i+1, ZDB, s), U(i, ZDB, s)]
            fa, fb = q[0][1], q[1][1]
            if detail >= 2 and fb - fa > 3 and UST[i+1] != 'S':
                ua, ub = (fa, fb) if s > 0 else (fb, fa)
                tquad(q, (s, 0, 0), 'HANGAR' if (i + (s > 0)) % 2 else 'HANGAR2', 1, ua, ub, 2, ZDB, ZH)
            else: poly(q, (s, 0.3, 0), NAVY[1:])
    w = wz(F_HAFT, ZH)
    q = [(-w, F_HAFT, ZH), (w, F_HAFT, ZH), (w, F_HAFT, ZDB), (-w, F_HAFT, ZDB)]
    if detail >= 2: tquad(q, (0, -1, 0), 'HANGAR', 0, w, -w, 2, ZDB, ZH)
    else: poly(q, (0, -1, 0), col=0x49)


# ---------------------------------------------------------------- 飛行甲板
CELLS = [(-330, -310, 'WOOD'), (-310, -274, 'WOOD'), (-274, -240, 'WIRE'), (-240, -233, 'WOOD'), (-233, -215.6, 'WIRE'),
         (-215.6, -180, 'WIRE'), (-180, -158, 'WIRE'), (-158, -137, 'WIRE'), (-137, -101, 'ELEV'), (-101, -65, 'WOOD'),
         (-65, -36, 'WOOD'), (-36, -8, 'WOOD'), (-8, 15, 'WOOD'), (15, 38, 'WOOD'), (38, 70, 'WOOD'), (70, 100, 'WOOD'),
         (100, 129.6, 'WOOD'), (129.6, 142, 'WOOD'), (142, 163, 'WOOD'), (163, 199, 'ELEV'), (199, 234, 'WIRE'),
         (234, 268, 'WIRE'), (268, 284, 'WOOD'), (284, 320, 'NUM9A'), (320, 332, 'WOOD')]

def hull_w(f):
    """飛行甲板下緣高度的船身半寬（甲板底面只畫船身外面的部分）"""
    if f <= F_HAFT or f >= stem_c(ZDB): return 0.0
    return min(XS - 0.5, wz(f, ZDB))

def port_edge(f):
    return float(np.interp(f, [F_AFT, F_W0, F_W1, F_W2, F_W3, F_FWD], [XP, XP, XPW, XPW, XP, XP]))

def deck_uv(tile, fa):
    u0, u1, v0, v1 = TILES[tile]
    return lambda p: (u0 + (p[1] - fa) * 64 / 36, v0 + (p[0] - DECK_X0) * PXV)

def deck_uv_strip(fa):
    u0, u1, v0, v1 = TILES['WOOD']
    return lambda p: (u0 + (p[1] - fa) * 64 / 36, v0 + (min(p[0], DECK_X0 + 18) - (DECK_X0 - 18)) * PXV * 0 + 3 + (p[0] - XPW) * PXV)

AFT_WIRE_PAINT = True   # False (ESSEX with drawn wires, ship_wires.py): the aft cells' painted wire stripes -> plain wood

def flight_deck(detail):
    cells = CELLS if detail >= 1 else [(F_AFT, F_W0, None), (F_W0, F_W1, None), (F_W1, F_W2, None), (F_W2, F_W3, None), (F_W3, F_FWD, None)]
    if detail == 1:   # 中 LOD：大格、單色
        cells = [(F_AFT, F_W0, None), (F_W0, F_W1, None), (F_W1, -60, None), (-60, 60, None), (60, F_W2, None), (F_W2, F_W3, None), (F_W3, F_FWD, None)]
    WOODC = 0x59
    for fa, fb, tile in cells:
        if tile == 'WIRE' and fa < 0 and not AFT_WIRE_PAINT: tile = 'WOOD'
        P = [(XP, fa, ZD), (XS, fa, ZD), (XS, fb, ZD), (XP, fb, ZD)]
        if tile: poly(P, (0, 0, 1), uv=deck_uv(tile, fa), tcol=WOODC)
        else: poly(P, (0, 0, 1), col=WOODC)
        pa, pb = port_edge(fa), port_edge(fb)
        if pa < XP - 0.5 or pb < XP - 0.5:
            S = [(pa, fa, ZD), (XP, fa, ZD), (XP, fb, ZD), (pb, fb, ZD)]
            if tile: poly(S, (0, 0, 1), uv=deck_uv_strip(fa), tcol=WOODC)
            else: poly(S, (0, 0, 1), col=WOODC)
        # 甲板底面（從下面看得到：艦艏、艦艉懸空、外伸部分）
        if detail == 0: continue
        ha, hb_ = hull_w(fa), hull_w(fb)
        poly([(ha, fa, ZDB), (XS, fa, ZDB), (XS, fb, ZDB), (hb_, fb, ZDB)], (0, 0, -1), col=0x48)
        poly([(pa, fa, ZDB), (-ha, fa, ZDB), (-hb_, fb, ZDB), (pb, fb, ZDB)], (0, 0, -1), col=0x48)
    # 左舷舷側升降機（放在上面）
    e0, e1, ex = ELV
    if detail >= 1:
        if detail >= 2: poly([(ex, e0, ZD), (XPW, e0, ZD), (XPW, e1, ZD), (ex, e1, ZD)], (0, 0, 1), uv=deck_uv('WOOD', e0), tcol=WOODC)
        else: poly([(ex, e0, ZD), (XPW, e0, ZD), (XPW, e1, ZD), (ex, e1, ZD)], (0, 0, 1), col=WOODC)
        box(ex, XPW, e0, e1, ZDB, ZD, skip=('t', 'r'), cols={'b': 0x48})
    # 甲板邊緣（走廊帶）
    def edge(P, out, L):
        if detail >= 2 and L > 2:
            a = P[0][1] if abs(out[1]) < 0.5 else P[0][0]
            tquad(P, out, 'GALLERY', 1 if abs(out[1]) < 0.5 else 0, P[0][1 if abs(out[1]) < 0.5 else 0],
                  P[1][1 if abs(out[1]) < 0.5 else 0], 2, ZD, ZDB)
        else: poly(P, out, NAVY[2:])
    # 右舷直線
    edge([(XS, F_AFT, ZDB), (XS, F_FWD, ZDB), (XS, F_FWD, ZD), (XS, F_AFT, ZD)], (1, 0, 0), 99) if detail == 0 else None
    if detail >= 1:
        fs = [F_AFT] + [c[1] for c in CELLS]
        for a, b in zip(fs[:-1], fs[1:]):
            edge([(XS, a, ZDB), (XS, b, ZDB), (XS, b, ZD), (XS, a, ZD)], (1, 0, 0), b - a)
    # 左舷（含斜邊）
    pts = [(port_edge(f), f) for f in ([F_AFT, F_W0, F_W1, F_W2, F_W3, F_FWD] if detail < 2 else [F_AFT] + [c[1] for c in CELLS])]
    for (xa, a), (xb, b) in zip(pts[:-1], pts[1:]):
        if detail >= 1 and a < ELV[1] and b > ELV[0] and xa < XP - 1:      # 升降機處：甲板緣在升降機兩側
            pass
        edge([(xb, b, ZDB), (xa, a, ZDB), (xa, a, ZD), (xb, b, ZD)], (-1, 0, 0), math.hypot(b - a, xb - xa))
    # 前後端
    edge([(XS, F_FWD, ZDB), (XP, F_FWD, ZDB), (XP, F_FWD, ZD), (XS, F_FWD, ZD)], (0, 1, 0), 0)
    edge([(XP, F_AFT, ZDB), (XS, F_AFT, ZDB), (XS, F_AFT, ZD), (XP, F_AFT, ZD)], (0, -1, 0), 0)


# ---------------------------------------------------------------- 艦島
def island(detail):
    # 第 1 層（甲板到 z 59），f -47..50，x 24..44
    L1 = rect_xy(25, 44, -47, 50, 3)
    L2 = rect_xy(26, 42, -38, 44, 3)
    z1, z2 = 59, 68
    if detail >= 1:
        n = len(L1); uv = {}
        for k in range(n):
            a, b = L1[k], L1[(k+1) % n]
            if abs(a[0] - b[0]) < 0.5 and abs(b[1] - a[1]) > 10:      # 長邊（側面）
                s = 1 if a[0] > 30 else -1
                ua, ub = (a[1], b[1])
                uv[k] = ('ISL', 1, ua, ub, 2, z1, ZD)
        frustum(L1, L1, ZD, z1, uvs=uv)
        poly([(XS, -47, ZD), (44, -44, ZD), (44, 47, ZD), (XS, 50, ZD)], (0, 0, -1), col=0x48)
        uv = {}
        for k in range(len(L2)):
            a, b = L2[k], L2[(k+1) % len(L2)]
            if abs(a[0] - b[0]) < 0.5 and abs(b[1] - a[1]) > 10: uv[k] = ('ISL2', 1, a[1], b[1], 2, z2, z1)
        frustum(L2, L2, z1, z2, uvs=uv)
    else:
        box(25, 44, -47, 50, ZD, z1, skip=('b',)); box(26, 42, -38, 44, z1, z2, skip=('b',))
    # 煙囪（大型集合煙囪，頂部黑色）
    fb = rect_xy(27, 40, -21, 4, 3); ft = rect_xy(28, 39, -19, 2, 3)
    frustum(fb, ft, z2, 86, skip_top=True)
    poly([(p[0], p[1], 86) for p in ft], (0, 0, 1), col=0x45)
    # 艦橋（前方）+ 駕駛室
    if detail >= 1:
        B = rect_xy(27, 41, 9, 44, 3)
        uv = {}
        for k in range(len(B)):
            a, b = B[k], B[(k+1) % len(B)]
            if abs(b[1] - a[1]) > 8 or abs(b[0] - a[0]) > 8:
                ax = 1 if abs(b[1] - a[1]) > abs(b[0] - a[0]) else 0
                uv[k] = ('BRIDGE', ax, a[ax], b[ax], 2, 75, 68)
        frustum(B, B, z2, 75, uvs=uv)
        P = rect_xy(29, 39, 14, 25, 2)
        frustum(P, P, 75, 82, uvs={k: ('BRIDGE', 1 if k in (2, 6) else 0, P[k][1 if k in (2, 6) else 0],
                                       P[(k+1) % len(P)][1 if k in (2, 6) else 0], 2, 82, 75) for k in range(0, 8, 2)})
        # Mk 37 射控儀（前、後）
        box(30, 38, 28, 36, 75, 80, skip=('b',)); box(32, 36, 30, 34, 80, 82, skip=('b',))
        box(30, 38, -33, -25, z2, 76, skip=('b',)); box(31, 37, -32, -26, 76, 80, skip=('b',))
        # 三腳桅 + 平台 + SK 雷達 + 桿桅
        box(32.5, 35.5, 4, 7.5, z2, 98, skip=('b', 't'))          # 桅杆主幹
        box(28, 40, -8, 8, 98, 100, cols={'t': 0x48, 'b': 0x48})
        box(33, 35, -3, -1, 100, 121, skip=('b',))
        sk_board(34, 1, 13, 100, 113)
    else:
        box(27, 41, 9, 44, z2, 75, skip=('b',))
        box(33, 35, -3, -1, 75, 110, skip=('b',))

def leg(x0, f0, z0, x1, f1, z1):
    """細桿（四面）從 (x0,f0,z0) 到 (x1,f1,z1)"""
    r = 0.6
    a = np.array([x0, f0, z0], float); b = np.array([x1, f1, z1], float)
    for dx, df in ((-r, 0), (r, 0), (0, -r), (0, r)):
        pass
    q = [(x0 - r, f0 - r), (x0 + r, f0 - r), (x0 + r, f0 + r), (x0 - r, f0 + r)]
    t = [(x1 - r, f1 - r), (x1 + r, f1 - r), (x1 + r, f1 + r), (x1 - r, f1 + r)]
    for k in range(4):
        P = [(q[k][0], q[k][1], z0), (q[(k+1) % 4][0], q[(k+1) % 4][1], z0), (t[(k+1) % 4][0], t[(k+1) % 4][1], z1), (t[k][0], t[k][1], z1)]
        mid = ((q[k][0] + q[(k+1) % 4][0]) / 2 - x0, (q[k][1] + q[(k+1) % 4][1]) / 2 - f0, 0)
        poly(P, mid, NAVY, split_ok=True)

def sk_board(x, f0, f1, z0, z1):
    u0, u1, v0, v1 = TILES['SK']
    for s in (-1, 1):
        P = [(x, f0, z0), (x, f1, z0), (x, f1, z1), (x, f0, z1)]
        poly(P, (s, 0, 0), uv=(lambda p: (lin(f0, f1, u0, u1)(p[1]), lin(z1, z0, v0, v1)(p[2]))), tcol=0)


# ---------------------------------------------------------------- 5 吋 38 倍徑雙聯裝砲塔
TURRETS = [(-81, -1), (-60, -1), (63, 1), (89.6, 1)]     # (f 中心, 砲口方向)
def turret(fc, d, detail):
    xc = 33
    if detail == 0:
        box(xc - 6, xc + 6, fc - 7, fc + 7, ZD, ZD + 9, skip=('b',)); return
    b = rect_xy(xc - 6, xc + 6, fc - 7, fc + 7, 3)
    tp = rect_xy(xc - 5, xc + 5, fc - 6, fc + 5, 2) if d > 0 else rect_xy(xc - 5, xc + 5, fc - 5, fc + 6, 2)
    frustum(b, tp, ZD, ZD + 9)
    if WRECK: return                # 殘骸：砲管炸掉（ESSEX 的 rel16 空間不夠放 u16 燒焦 UV）
    for dx in (-2.5, 2.5):          # 砲管：長 6.5（原本一半）、仰角 45 度，從砲塔正面伸出（根部埋進砲塔）
        S = np.array([xc + dx, fc + d * 5.2, ZD + 4.6])
        barrel(S, np.array([0, d * 0.7071, 0.7071]), 7.3, 1.6)


def barrel(S, a, L, w):
    """斜的方形砲管：起點 S、方向 a、長 L、寬 w（四面 + 砲口）"""
    u = np.array([1.0, 0, 0]); v = np.cross(a, u); v /= np.linalg.norm(v)
    E = S + a * L; h = w / 2
    cs = [(-h, -h), (h, -h), (h, h), (-h, h)]
    P0 = [S + u * x + v * y for x, y in cs]; P1 = [E + u * x + v * y for x, y in cs]
    for k in range(4):
        q = [P0[k], P0[(k+1) % 4], P1[(k+1) % 4], P1[k]]
        mid = (P0[k] + P0[(k+1) % 4]) / 2 - S
        poly([tuple(p) for p in q], tuple(mid), [0x49, 0x48, 0x45, 0x45])
    poly([tuple(p) for p in P1], tuple(a), col=0x45)


# ---------------------------------------------------------------- 舷側砲座（40 mm 四聯裝）
SPONS = [(-1, -285, -232, -40.5), (-1, -215, -179, -48.8), (-1, -143, -108, -48.8), (-1, 91, 125, -48.8), (-1, 146, 207, -42),
         (-1, 233, 273, -38.5), (1, -190, -135, 46.6), (1, 176, 204, 46.6), ]
def sponsons(detail):
    for s, f0, f1, xo in SPONS:
        xi = XS if s > 0 else min(port_edge(f0), port_edge(f1))
        x0, x1 = (min(xi, xo), max(xi, xo))
        box(x0, x1, f0, f1, 33, 36, cols={'t': 0x48}, skip=('l',) if s > 0 else ('r',))
        if detail >= 2:
            n = max(1, int((f1 - f0) // 22))
            for k in range(n):
                fc = f0 + (f1 - f0) * (k + 0.5) / n; xc = (x0 + x1) / 2
                box(xc - 2.5, xc + 2.5, fc - 2.5, fc + 2.5, 36, 39, skip=('b',))


def build(detail):
    reset()
    hull(detail); flight_deck(detail); island(2 if detail >= 2 else 0)
    if detail >= 1:
        for fc, d in TURRETS: turret(fc, d, 2 if detail >= 2 else 0)
    if detail >= 2: sponsons(detail)
    return list(V), list(FACES)


# ---------------------------------------------------------------- 編碼
VMAX = 65535          # 高 PIC 的最後一列（v 超出 = 讀到圖外 → 遊戲裡破洞，SHIN_2 船身中段）
TEXFL = None          # 貼圖面旗標覆寫（NIMZ_5：0x854 = 原廠 NIMZ 甲板，0x10 走 DE 高精度貼圖填充、0x800 透視校正；None = 舊的 0x4D）
UV16 = False          # ww2cv 高解析迷彩船才開（舊船照舊 u8 夾到 255，位元組不變）

def face_bytes(f):
    ids = f.ids; P = np.array([V[i] for i in ids], float)
    tex = f.uvfn is not None
    fl = 0x41 | (0x0C if tex else 0)
    if tex and TEXFL is not None: fl = TEXFL
    uvs = [f.uvfn(V[i]) for i in ids] if tex else []
    big = UV16 and any(max(u, v) > 255.5 for u, v in uvs)        # 高的 PIC（v > 255）→ u16 UV（原廠 _A10.PIC 同法）；只在 UV16 開啟時
    if tex and not big: fl |= 0x100
    if any(i > 255 for i in ids): fl |= 0x400
    n = f.n; nrm = [int(round(n[0]*32767)), int(round(n[2]*32767)), int(round(n[1]*32767))]
    cen = P.mean(0); pt = [int(round(cen[0])), int(round(cen[2])), int(round(cen[1]))]
    if all(abs(x) <= 127 for x in pt): fl |= 0x200
    b = bytearray(struct.pack('<BHH', 0xFC, fl, f.col)) + struct.pack('<hhh', *nrm)
    b += struct.pack('<bbb', *pt) if fl & 0x200 else struct.pack('<hhh', *pt)
    b.append(len(ids))
    b += b''.join(struct.pack('<H', i) for i in ids) if fl & 0x400 else bytes(ids)
    if tex and big:
        for u, v in uvs: b += struct.pack('<HH', max(0, min(255, int(round(u)))), max(0, min(VMAX, int(round(v)))))
    elif tex:
        for u, v in uvs:
            b += bytes([max(0, min(255, int(round(u)))), max(0, min(255, int(round(v))))])
    return bytes(b)

def expand(f):
    """扭面防護（切割後再檢查一次）：沒貼圖、4 點以上、頂點離連線 < 2 的面拆成三角形"""
    if f.uvfn is not None or len(f.ids) < 4: return [f]
    P = np.array([V[i] for i in f.ids], float)
    if metric(P) >= 2.0: return [f]
    out = []
    for t in triangulate(P):
        ids = [f.ids[i] for i in t]
        Q = np.array([V[i] for i in ids], float)
        if np.linalg.norm(np.cross(Q[1] - Q[0], Q[2] - Q[0])) < 1e-6: continue
        g = Face(ids, [V[i] for i in ids], f.col); g.uvfn = None; g.col = f.col
        if np.dot(g.n, f.n) < 0: continue
        out.append(g)
    return out


def emit_face(a, f):
    for g in expand(f): a.emit(face_bytes(g))


def emit_tree(a, t):
    if t[0] == 'list':
        for e in t[1]: emit_face(a, e)
        return
    if t[0] == 'leaf': return
    _, n, d, A, Bt, coF, coB = t
    la, lb, lend = a.new('A'), a.new('B'), a.new('E')
    p = np.array(n) * d
    nn = [int(round(n[0]*32767)), int(round(n[2]*32767)), int(round(n[1]*32767))]
    dd = [-int(round(p[0])), -int(round(p[2])), -int(round(p[1]))]
    a.node3(nn, dd, la, lb); a.jmp(lend)
    a.label(la)
    for f in coB: emit_face(a, f)
    emit_tree(a, A); a.ret()
    a.label(lb)
    for f in coF: emit_face(a, f)
    emit_tree(a, Bt); a.ret()
    a.label(lend)

class Ord(Order):
    def split(s, f, n, d):
        a, b = super().split(f, n, d)
        for g in (a, b):
            if g is not None: g.uvfn = f.uvfn; g.col = f.col; g.smooth = False
        return a, b

# ---------------------------------------------------------------- 殘骸模式（Kuoyi 2026-12-15：比照 WASP_A，同船形 + 燒焦貼圖）
# 環境變數 SHIP_WRECK=<輸出前綴>、SHIP_WRECK_H0=<原 PIC 高度>：高 LOD 甲板頂上兩段（甲板長 33%、68% 處，各約 100 vu）
# 的貼圖面改 UV 到 PIC 下方新加的兩塊 256x128 燒焦 tile（v = H0..H0+255，u16 UV）；
# 同時存 <前綴>_grid.npy（燒焦 tile 每個像素在原貼圖的 uv，給 ship_wreck_pic.py 取底圖）和 <前綴>_side.npy（側面貼圖範圍，上煙燻）。
WRECK = os.environ.get('SHIP_WRECK')

def _inpoly(x, y, P):
    c = False; n = len(P)
    for i in range(n):
        x1, y1 = P[i]; x2, y2 = P[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c

def wreck_remap():
    global UV16, VMAX
    UV16 = True
    H0 = int(os.environ.get('SHIP_WRECK_H0', '256'))
    VMAX = H0 + 255
    up = [f for f in FACES if f.uvfn is not None and f.n[2] > 0.95]
    area = {}                                          # 甲板高度 = 朝上貼圖面總面積最大的那一層（滑跳台頂端較高但很小）
    for f in up:
        Q = np.array([V[i] for i in f.ids], float); z = round(Q[:, 2].mean())
        area[z] = area.get(z, 0) + abs(newell(Q)[2]) / 2
    zt = max(area, key=area.get)
    deck = [f for f in up if abs(np.mean([V[i][2] for i in f.ids]) - zt) < 1.0]
    allf = np.array([V[i] for f in deck for i in f.ids], float)
    fmin, fmax = allf[:, 1].min(), allf[:, 1].max(); L = fmax - fmin
    xa, xb = allf[:, 0].min(), allf[:, 0].max()
    grids, side = [], []
    for k, c in enumerate((0.33, 0.68)):
        fc = fmin + c * L
        mem = [f for f in deck if abs(np.mean([V[i][1] for i in f.ids]) - fc) < 50]
        if not mem: continue
        P = np.array([V[i] for f in mem for i in f.ids], float)
        za, zb = P[:, 1].min(), P[:, 1].max()
        u0, v0 = 0, H0 + 128 * k
        g = np.full((128, 256, 2), -1.0)
        polys = [(np.array([V[i] for i in f.ids], float), f.uvfn) for f in mem]
        for j in range(256):
            ff = za + (j + 0.5) / 256 * (zb - za)
            for i in range(128):
                xx = xa + (i + 0.5) / 128 * (xb - xa)
                for Q, fn in polys:
                    if Q[:, 1].min() <= ff <= Q[:, 1].max() and _inpoly(xx, ff, Q[:, :2]):
                        g[i, j] = fn((xx, ff, zt)); break
        grids.append(g)
        for f in mem:
            f.uvfn = (lambda za, zb, v0: lambda p: (min(max((p[1] - za) / (zb - za) * 255.0, 0), 255.0),
                                                    v0 + min(max((p[0] - xa) / (xb - xa) * 127.0, 0), 127.0)))(za, zb, v0)
        print(f'殘骸：燒焦區 {k + 1} f {za:.0f}..{zb:.0f}，{len(mem)} 面')
    for f in FACES:
        if f.uvfn is not None and abs(f.n[2]) < 0.5:
            uv = np.array([f.uvfn(V[i]) for i in f.ids], float); side.append([*uv.min(0), *uv.max(0)])
    np.save(WRECK + '_grid.npy', np.array(grids)); np.save(WRECK + '_side.npy', np.array(side))

def lod_blob(detail, base):
    build(detail)
    if WRECK and detail == 2: wreck_remap()
    def add_vertex(p, i, j, t): return vid(p)
    B = Ord(V, add_vertex); tree = B.build(FACES, [])
    nn, nf = count(tree)
    print(f'LOD{detail}: {len(V)} 頂點、{len(FACES)} 面 → {nf} 面（切割 {B.splits}）、{nn} 節點')
    if len(V) > MAXV: sys.exit('頂點太多')
    a = Asm(base)
    a.emit(struct.pack('<BBHH', 0x82, 0, len(V), 0))
    for v in V: a.emit(struct.pack('<hhh', *v))
    emit_tree(a, tree); a.ret()
    blob, rel = a.link(); assert not rel
    ext = np.array(V, float)
    return blob, ext


# ---------------------------------------------------------------- 檔案組裝
R0, R1 = 0x8c, 0x22ff          # WASP：高 LOD 82 起點 … 碰撞表結尾（00 00 簽章前）
DT = ZD * 4                     # 甲板頂（世界單位）

def f2_table():
    allv = np.array(ALLV, float)
    rad = int(np.sqrt((allv[:, :2] ** 2).sum(1)).max() * 4) + 8
    xs = int(np.abs(allv[:, 0]).max() * 4) + 1
    zt = int(allv[:, 2].max() * 4)
    fa, fb = int(allv[:, 1].min() * 4), int(allv[:, 1].max() * 4)
    R = []
    P = lambda i, *b: R.append(struct.pack('<BB6h', 0xC0, i, *b))
    Bx = lambda i, *b: R.append(struct.pack('<BB6h', 0x80, i, *b))
    # 攔阻索（照 NIMZ：0x12 最後一條 … 0x15 最前一條，橫跨甲板、高度甲板 +4..+48、前後寬 68）
    for i, fc in zip((0x15, 0x14, 0x13, 0x12), (-690, -800, -910, -1020)):
        P(i, -120, 140, DT + 4, DT + 48, fc - 34, fc + 34)
    P(0x11, -100, -96, DT, DT, 240, 248)
    P(0x23, -105, -105, DT, DT, 1990, 1990)
    P(0x17, 0, 0, 0, 0, 0, 0); P(0x18, 0, 0, 0, 0, 0, 0)
    for i, f in zip(range(0x19, 0x1e), (-1140, -1000, -860, -720, -580)): P(i, 100, 108, DT, DT + 12, f, f + 8)
    for i, f in zip(range(0x22, 0x1d, -1), (1220, 1080, 940, 800, 660)): P(i, 100, 108, DT, DT + 12, f, f + 8)
    X0, X1, XW = int(round(XP * 4)), int(round(XS * 4)), int(round(XPW * 4))
    Bx(0x10, X0, X1, 0, DT, -1290, F_FWD * 4)
    Bx(0x10, XW, X0, 0, DT, int(F_W1 * 4), int(F_W2 * 4))
    Bx(0x0F, X0, X1, 120, DT, F_AFT * 4, -1290)
    Bx(0x10, int(ELV[2] * 4), XW, 100, DT, ELV[0] * 4, ELV[1] * 4)
    hdr = struct.pack('<I6h', rad * 256, -xs, xs, 0, zt, fa, fb)
    return hdr + b''.join(R), dict(rad=rad)

def reloc_entries(d, pe, secs):
    rel = next(s for s in secs if s['name'] == '.reloc')
    rdir = pe + 24 + 96 + 8*5; rva, rsz = struct.unpack_from('<II', d, rdir)
    ents, p = [], rel['ro'] + (rva - rel['va'])
    while p < rel['ro'] + (rva - rel['va']) + rsz:
        page, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz-8)//2):
            e = struct.unpack_from('<H', d, p+8+2*k)[0]
            if e >> 12: ents.append((e >> 12, page + (e & 0xFFF)))
        p += sz
    return ents, rel, rdir, rva, rsz

def replace_code(d, new_c, r0, r1, delta):
    """CODE 換成 new_c（= 舊 [:r0] + 新 + 舊 [r1:]），修正重定位、區段位置"""
    d = bytearray(d)
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(new_c)
    ents, rel, rdir, rva, rsz = reloc_entries(d, pe, secs)
    cva = code['va']; old_end = cva + code['vs']
    new_ents = []
    for t, r in ents:
        if cva <= r < old_end:
            assert not (cva + r0 <= r < cva + r1), hex(r)
            if r >= cva + r1: r += delta
            off = r - cva; val = struct.unpack_from('<I', c, off)[0]
            assert not (cva + r0 < val < cva + r1), hex(val)
            if cva + r1 <= val < old_end: struct.pack_into('<I', c, off, val + delta)
        else:
            sec = next(x for x in secs if x['va'] <= r < x['va'] + max(x['vs'], x['rs']))
            val = struct.unpack_from('<I', d, sec['ro'] + r - sec['va'])[0]
            assert not (cva + r0 <= val < old_end), '區段外重定位指到 CODE 後段'
        new_ents.append((t, r))
    tbl = bytearray(); pages = {}
    for t, r in sorted(new_ents, key=lambda x: x[1]): pages.setdefault(r & ~0xFFF, []).append((t << 12) | (r & 0xFFF))
    for pg, es in sorted(pages.items()):
        if len(es) % 2: es.append(0)
        tbl += struct.pack('<II', pg, 8 + 2*len(es)) + b''.join(struct.pack('<H', e) for e in es)
    falign = struct.unpack_from('<I', d, pe+24+36)[0]
    rel_need = (rva - rel['va']) + len(tbl)
    rel_rs = rel['rs']
    if rel_need > rel['rs']: rel_rs = (rel_need + falign - 1) // falign * falign
    new_rs = (len(c) + falign - 1) // falign * falign
    shift = new_rs - code['rs']
    out = bytearray(d[:code['ro']]) + c + b'\x00' * (new_rs - len(c))
    newro = {}
    for s in sorted(secs, key=lambda s: s['ro']):
        if s['ro'] > code['ro']:
            newro[s['name']] = len(out); out += d[s['ro']:s['ro']+s['rs']]
            if s is rel and rel_rs > s['rs']: out += b'\x00' * (rel_rs - s['rs'])
    out += d[max(s['ro']+s['rs'] for s in secs):]
    struct.pack_into('<I', out, code['hdr']+8, len(c)); struct.pack_into('<I', out, code['hdr']+16, new_rs)
    for s in secs:
        if s['ro'] > code['ro']: struct.pack_into('<I', out, s['hdr']+20, newro[s['name']])
    if rel_rs > rel['rs']:
        struct.pack_into('<I', out, rel['hdr']+16, rel_rs); struct.pack_into('<I', out, rel['hdr']+8, max(rel['vs'], rel_need))
    soc = struct.unpack_from('<I', out, pe+24+4)[0]; struct.pack_into('<I', out, pe+24+4, soc + shift)
    rel_ro = newro[rel['name']] + (rva - rel['va'])
    out[rel_ro:rel_ro + max(rsz, len(tbl))] = b'\x00' * max(rsz, len(tbl))
    out[rel_ro:rel_ro + len(tbl)] = tbl
    struct.pack_into('<I', out, rdir + 4, len(tbl))
    return bytes(out)

ALLV = []

def main(src, dst):
    global TEXFL; TEXFL = 0x854   # Kuoyi 2026-12-21 (ESSEX_11/KUZN_2 '很成功'): every carrier we build uses CVN68's perspective-corrected texture flag 0x854
    d = open(src, 'rb').read()
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    assert c[R0] == 0x82 and c[R1:R1+2] == b'\x00\x00' and c[R1+2:R1+5] == b'\x01\x02\x03'
    hi, e2 = lod_blob(2, R0); ALLV.extend(V)
    p_end_hi = R0 + len(hi)
    mid, _ = lod_blob(1, p_end_hi + 2)
    p_mid = p_end_hi + 2
    p_low = p_mid + len(mid) + 2
    low, _ = lod_blob(0, p_low)
    p_f2 = p_low + len(low)
    print("sizes", len(hi), len(mid), len(low))
    f2, info = f2_table()
    region = hi + b'\x1e\x1e' + mid + b'\x1e\x1e' + low + f2
    delta = len(region) - (R1 - R0)
    room = min(s['va'] for s in secs if s['va'] > code['va']) - code['va']
    need = len(c) + delta
    print(f'CODE {len(c)} → {need}（{delta:+d}），VA 空間 {room}')
    if need > room:
        grow = (need - room + 0xFFF) // 0x1000 * 0x1000
        d = grow_vas(d, grow); print(f'後面區段 VA 往後移 {grow:#x}')
        pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE')
        c = bytes(d[code['ro']:code['ro'] + code['vs']])     # 重新讀：匯入 thunk 已指到新的 .idata
    nc = bytearray(c[:R0] + region + c[R1:])
    def setrel(at, target, end): struct.pack_into('<h', nc, at, target - end)
    setrel(0x10, p_f2, 0x12); setrel(0x39, p_low, 0x3b); setrel(0x41, p_mid, 0x43)
    setrel(0x45, p_end_hi, 0x47); setrel(0x61, p_mid, 0x63)
    nc[0x7e:0x8c] = b'_ESSEX.PIC'.ljust(14, b'\0')
    A = np.array(ALLV, float)
    lo, hi_ = A.min(0), A.max(0)
    rad = int(math.ceil(np.sqrt((A ** 2).sum(1)).max() * 1.16))
    cen = (lo + hi_) / 2; half = (hi_ - lo) / 2 * 1.2
    hx, hf, hz = (int(half[0]), int(half[1]), int(half[2]))
    struct.pack_into('<hh', nc, 2, rad * 4, rad)
    struct.pack_into('<3h', nc, 8, 2*hx+1, 2*hz+1, 2*hf+1)
    struct.pack_into('<3h', nc, 0x1f, int(cen[0]), int(cen[1]), int(cen[2]))
    struct.pack_into('<3h', nc, 0x2b, hx, hz, hf)
    out = replace_code(d, bytes(nc), R0, R1, delta)
    if len(out) >= 65536: sys.exit(f'SH 檔超過 64KB：{len(out)}')
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} 位元組；半徑 {rad}，中心 {cen.astype(int)}，半寬 {hx},{hz},{hf}')


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
