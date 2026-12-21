#!/usr/bin/env python3
"""二戰航艦通用建造器（2026-12-14，Kuoyi：依 Essex / 翔鶴經驗做美日二戰航母）。
從 shok_build.py（翔鶴）一般化：WASP.SH 容器，essex_build 的面/BSP/重定位工具，三個 LOD + F2 碰撞表全部重做。
每艘船一個規格檔 ships/<name>.py（尺寸、船身線、甲板外形、甲板格、艦島/砲/機銃、F2 點、貼圖設定）。
座標：vu = 0.4 m，(x 右舷, f 前, z 上)，水線 z = 0。
用法：python3 cv_build.py <ship> WASP.SH 輸出.SH"""
import sys, os, struct, math, importlib
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, '..', '..', '..'))
sys.path[:0] = [_HERE, _REPO + '/tools/shgen/invincible']
import numpy as np
import essex_build as E

poly, box, frustum, rect_xy = E.poly, E.box, E.frustum, E.rect_xy
S = None          # 目前的船規格（模組）
P_ = None         # 貼圖規格（cv_pic.Pic）


def set_ship(name):
    global S, P_
    S = importlib.import_module('ships.' + name.lower())
    import cv_pic
    cv_pic.WRECK = os.environ.get('CV_WRECK') == '1'
    P_ = cv_pic.Pic(S)
    E.TILES = P_.TILES
    E.UV16 = bool(getattr(P_, 'HI', False)) or P_.WRECK
    E.VMAX = P_.H - 1
    return S


def tquad(P, out, tile, ax, a0, a1, bx, b0, b1, tcol=None):
    return E.tquad(P, out, tile, ax, a0, a1, bx, b0, b1, tcol=S.C_MID if tcol is None else tcol)


def ramp(name='HULL'): return S.RAMPS[name]


# ---------------------------------------------------------------- 船身線
def stem(z): return float(np.interp(z, [p[0] for p in S.STEM], [p[1] for p in S.STEM]))
def stern(z): return float(np.interp(z, [p[0] for p in S.STERN], [p[1] for p in S.STERN]))

def hb(f, z):
    z = max(0.0, z)
    if f > S.BOW_F:
        t = min(1.0, z / S.ZF)
        return (1 - t) * float(np.interp(f, *S.BOW0, right=0)) + t * float(np.interp(f, *S.BOW1, right=0))
    if f < S.AFT_F:
        t = min(1.0, z / S.ZQ)
        return (1 - t) * float(np.interp(f, *S.AFT0, left=0)) + t * float(np.interp(f, *S.AFT1, left=0))
    return S.HB

def port_edge(f): return float(np.interp(f, *zip(*S.PORT)))
def stbd_edge(f): return float(np.interp(f, *zip(*S.STBD)))
def edge_f(): return sorted(set([p[0] for p in S.PORT] + [p[0] for p in S.STBD]) - {S.F_AFT, S.F_FWD})


def stations(detail):
    if detail >= 2:
        n = max(2, int(round((S.F_HFWD - S.F_HAFT) / 49.0)))
        mid = list(np.linspace(S.F_HAFT, S.F_HFWD, n + 1))
        extra = [round(P_.fmid(), 1)] if getattr(P_, 'HI', False) else []     # 高解析迷彩：前後半長條的切線
        return sorted(set([round(float(m), 1) for m in mid] + S.ST_HI + extra))
    return sorted(set(S.ST_MID if detail == 1 else S.ST_LOW))


def side_uv(s, za, zb, tile, alt, i, ga, gb, detail):
    """船側面的貼圖：側面長條（迷彩船，整條投影）或重複 tile"""
    if getattr(S, 'SIDESTRIP', False):
        return P_.strip_uv(s, ga, gb)
    ua, ub = (ga, gb) if s > 0 else (gb, ga)
    t = alt if (alt and i % 2) else tile
    return E.tuv(t, 1, ua, ub, 2, zb, za)


def hull(detail):
    ST = stations(detail)
    ZB, ZQ, ZF, ZDB = S.ZB, S.ZQ, S.ZF, S.ZDB
    def P(f, z, s):
        if f == 'A': return (0, stern(z), z)
        if f == 'S': return (0, stem(z), z)
        return (s * hb(f, z), f, z)
    def band(fs, za, zb, tile, alt=None, cl=None):
        lo, hi_ = stern(za) + 1.5, stem(za) - 1.5
        fs = [f for f in fs if f in ('A', 'S') or lo < f < hi_]
        for s in (-1, 1):
            for i in range(len(fs) - 1):
                fa, fb = fs[i], fs[i + 1]
                q = [P(fa, za, s), P(fb, za, s), P(fb, zb, s), P(fa, zb, s)]
                ga, gb = q[0][1], q[1][1]
                strip = getattr(S, 'SIDESTRIP', False)
                if detail >= 2 and (strip or (abs(gb - ga) > 3 and 'A' not in (fa, fb) and 'S' not in (fa, fb))):
                    poly(q, (s, 0, 0), uv=side_uv(s, za, zb, tile, alt, i, ga, gb, detail), tcol=cl or S.C_HULL)
                else: poly(q, (s, 0.2 * (1 if fb != 'A' else -1), 0), ramp('HULL') if cl is None else ramp('UPPER'))
    band(['A'] + [f for f in ST if f > stern(ZQ)] + ['S'], ZB, ZQ, 'HULL')
    if ZF > ZQ + 0.5:
        band([S.F_HAFT] + [f for f in ST if f > S.F_HAFT] + ['S'], ZQ, ZF, 'HULL2')
    band([S.F_HAFT] + [f for f in ST if S.F_HAFT < f < S.F_HFWD] + [S.F_HFWD], ZF, ZDB, 'HANGAR', 'HANGAR2', cl=S.C_UP)
    # 艉甲板、艏樓甲板
    qd = [P('A', ZQ, 1)] + [P(f, ZQ, 1) for f in ST if stern(ZQ) < f < S.F_HAFT] + [P(S.F_HAFT, ZQ, 1), P(S.F_HAFT, ZQ, -1)] + \
         [P(f, ZQ, -1) for f in reversed(ST) if stern(ZQ) < f < S.F_HAFT]
    poly(qd, (0, 0, 1), col=S.C_DECK2)
    fc = [P(S.F_HFWD, ZF, -1), P(S.F_HFWD, ZF, 1)] + [P(f, ZF, 1) for f in ST if f > S.F_HFWD] + [P('S', ZF, 1)] + \
         [P(f, ZF, -1) for f in reversed(ST) if f > S.F_HFWD]
    poly(fc, (0, 0, 1), col=S.C_DECK2)
    # 機庫後牆（ZQ..ZDB）、前牆（ZF..ZDB）
    w = hb(S.F_HAFT, ZF)
    q = [(-w, S.F_HAFT, ZQ), (w, S.F_HAFT, ZQ), (w, S.F_HAFT, ZDB), (-w, S.F_HAFT, ZDB)]
    if detail >= 2: tquad(q, (0, -1, 0), 'HANGAR2', 0, w, -w, 2, ZDB, ZQ, tcol=S.C_UP)
    else: poly(q, (0, -1, 0), ramp('UPPER'))
    w = hb(S.F_HFWD, ZF)
    q = [(-w, S.F_HFWD, ZF), (w, S.F_HFWD, ZF), (w, S.F_HFWD, ZDB), (-w, S.F_HFWD, ZDB)]
    if detail >= 2: tquad(q, (0, 1, 0), 'HANGAR2', 0, -w, w, 2, ZDB, ZF, tcol=S.C_UP)
    else: poly(q, (0, 1, 0), ramp('UPPER'))
    if detail >= 1:                                                   # 艏艉懸空甲板的支柱
        for f, x, z0 in S.PILLARS:
            if f > S.F_FWD or f < S.F_AFT: continue
            if SNAP: x = min(x, hb(f, z0) - 1.0)          # 柱腳一定站在下方船體上（Kuoyi 2026-12-15 信濃艦尾柱子）
            for s in (-1, 1): box(s * x - 0.8, s * x + 0.8, f - 0.8, f + 0.8, z0, ZDB, ramp('UPPER'), skip=('b', 't'))


# ---------------------------------------------------------------- 飛行甲板
def fill(f): return S.fill_tile(f) if hasattr(S, 'fill_tile') else 'WOOD'

def deck_cells():
    feats = list(S.FEAT)
    if P_.WRECK: feats += [(a, b, 'BURN%d' % (k + 1), (a + b) / 2) for k, (a, b) in enumerate(P_.BURN)]
    # Kuoyi 2026-12-21: wires are drawn as lines by ship_wires.py (cv_make.sh) -> no painted wire cells on the deck;
    # CV_WIRES=0 keeps the old painted wires (the wreck keeps them too: no drawn wires on a wreck)
    if P_.WRECK or os.environ.get('CV_WIRES', '1') == '0':
        for w in S.WIRES: feats.append((w - 8, w + 8, 'WIRE', w))
    feats.sort()
    out, f = [], S.F_AFT
    for a, b, t, c in feats:
        a = max(a, f)
        while a - f > 0.5:
            g = min(a, f + 36); out.append((f, g, fill(f + 18), f + 18)); f = g
        if b > a: out.append((a, b, t, c)); f = b
    while S.F_FWD - f > 0.5:
        g = min(S.F_FWD, f + 36); out.append((f, g, fill(f + 18), f + 18)); f = g
    cells = []
    EF = edge_f()
    for a, b, t, c in out:
        cut = [a] + [e for e in EF if a < e < b] + [b]
        for p, q in zip(cut[:-1], cut[1:]): cells.append((p, q, t, c, a, b))
    return cells


def flight_deck(detail):
    EF = edge_f()
    if detail >= 2: cells = deck_cells()
    else:
        fs = sorted(set([S.F_AFT, S.F_FWD] + EF + ([(e[0] + e[1]) / 2 for e in S.FEAT if e[2].startswith('ELEV')] if detail == 1 else [])))
        cells = [(a, b, None, None, a, b) for a, b in zip(fs[:-1], fs[1:])]
    for fa, fb, tile, fc, ta, tb in cells:
        Pq = [(port_edge(fa), fa, S.ZD), (stbd_edge(fa), fa, S.ZD), (stbd_edge(fb), fb, S.ZD), (port_edge(fb), fb, S.ZD)]
        if tile: poly(Pq, (0, 0, 1), uv=P_.deck_uv(tile, fc, ta, tb), tcol=P_.tile_col(tile))
        else: poly(Pq, (0, 0, 1), col=S.deck_col((fa + fb) / 2) if hasattr(S, 'deck_col') else S.C_DECK)
    if detail <= 1: return
    fs = sorted(set([S.F_AFT, S.F_FWD] + EF + [-200, -150, -60, 0, 60, 190]))
    fs = [f for f in fs if S.F_AFT <= f <= S.F_FWD]
    for fa, fb in zip(fs[:-1], fs[1:]):
        inside = S.F_HAFT <= fa and fb <= S.F_HFWD
        if inside:
            ha, hb_ = hb(fa, S.ZF), hb(fb, S.ZF)
            poly([(ha, fa, S.ZDB), (stbd_edge(fa), fa, S.ZDB), (stbd_edge(fb), fb, S.ZDB), (hb_, fb, S.ZDB)], (0, 0, -1), col=S.C_UNDER)
            poly([(port_edge(fa), fa, S.ZDB), (-ha, fa, S.ZDB), (-hb_, fb, S.ZDB), (port_edge(fb), fb, S.ZDB)], (0, 0, -1), col=S.C_UNDER)
        else:
            poly([(port_edge(fa), fa, S.ZDB), (stbd_edge(fa), fa, S.ZDB), (stbd_edge(fb), fb, S.ZDB), (port_edge(fb), fb, S.ZDB)],
                 (0, 0, -1), col=S.C_UNDER)
    for s, ef in ((1, stbd_edge), (-1, port_edge)):
        for a, b in zip(fs[:-1], fs[1:]):
            q = [(ef(a), a, S.ZDB), (ef(b), b, S.ZDB), (ef(b), b, S.ZD), (ef(a), a, S.ZD)]
            if b - a > 2: E.tquad(q, (s, 0, 0), 'GALLERY', 1, a, b, 2, S.ZD, S.ZDB, tcol=S.C_UP)
            else: poly(q, (s, 0, 0), ramp('UPPER'))
    for f, d in ((S.F_FWD, 1), (S.F_AFT, -1)):
        q = [(port_edge(f), f, S.ZDB), (stbd_edge(f), f, S.ZDB), (stbd_edge(f), f, S.ZD), (port_edge(f), f, S.ZD)]
        poly(q, (0, d, 0), ramp('UPPER'))


# ---------------------------------------------------------------- 共用小零件
def blk(x0, x1, f0, f1, z0, z1, tile=None, c=0, top=None, rp=None):
    B = rect_xy(x0, x1, f0, f1, c)
    uv = {}
    if tile:
        for k in range(len(B)):
            a, b = B[k], B[(k + 1) % len(B)]
            if abs(b[1] - a[1]) > 6: uv[k] = (tile, 1, a[1], b[1], 2, z1, z0, S.C_UP)
            elif abs(b[0] - a[0]) > 6: uv[k] = (tile, 0, a[0], b[0], 2, z1, z0, S.C_UP)
    frustum(B, B, z0, z1, rp or ramp('UPPER'), uvs=uv, cols={'t': top} if top else None)

def board(x, f0, f1, z0, z1, tile):
    u0, u1, v0, v1 = P_.TILES[tile]
    for s in (-1, 1):
        poly([(x, f0, z0), (x, f1, z0), (x, f1, z1), (x, f0, z1)], (s, 0, 0),
             uv=lambda p: (u0 + (p[1] - f0) * (u1 - u0) / (f1 - f0), v0 + (z1 - p[2]) * (v1 - v0) / (z1 - z0)), tcol=0x9e)

def hexa(x, f, r): return [(x + r * math.cos(a), f + r * math.sin(a)) for a in np.arange(6) * math.pi / 3]

def tub(x, f, z, r=6):
    poly([(px, pf, z) for px, pf in hexa(x, f, r)], (0, 0, 1), col=S.C_DECK2)
    poly([(px, pf, z) for px, pf in hexa(x, f, r)], (0, 0, -1), col=S.C_UNDER)

def barrel_flat(S0, s, L, w=1.5, el=0.17):
    """連裝/單裝砲管：一支三角柱（三角面不會被扭面防護拆）；s = ±1 朝右/左舷，或 (dx, df) 方向"""
    if isinstance(s, tuple): dx, df = s
    else: dx, df = s, 0
    h = np.array([dx, df, 0.0]); h /= np.linalg.norm(h)
    a = h * math.cos(el) + np.array([0, 0, math.sin(el)])
    up = -h * math.sin(el) + np.array([0, 0, math.cos(el)])
    side = np.cross(a, up)
    E0 = S0 + a * L
    cs = [-side * w - up * 0.4, side * w - up * 0.4, up * 0.8]
    P0 = [S0 + c for c in cs]; P1 = [E0 + c for c in cs]
    for k in range(3):
        q = [P0[k], P0[(k + 1) % 3], P1[(k + 1) % 3], P1[k]]
        m = (P0[k] + P0[(k + 1) % 3]) / 2 - S0
        poly([tuple(p) for p in q], tuple(m), [0x9a, 0x9b, 0x9c, 0x9c])
    poly([tuple(p) for p in P1], tuple(a), col=0x9d)

# ---------------------------------------------------------------- 貼近船體（Kuoyi 2026-12-15：船緣零件離船體太遠像浮空）
# 砲座/機槍座/外伸平台蓋之前，沿 x 方向往船中心找已經蓋好的船身/甲板/平台牆（最外側那一面）；
# 平台內緣跟它的距離 > SNAP_TOL 就把零件往內移到重疊 SNAP_IN。CV_NOSNAP=1 關掉（舊版位置）。
SNAP = os.environ.get('CV_NOSNAP') != '1'
SNAP_TOL, SNAP_IN = 2.0, 0.0       # 剛好貼齊（重疊會讓 BSP 多切很多面）
SNAPLOG = []
SHIFTS = []

def follow(x, f, z):
    """站在外伸平台上 → (新 x, True)"""
    for sg, f0, f1, z1, dx in SHIFTS:
        if (x > 0) == (sg > 0) and f0 <= f <= f1 and abs(z - z1) < 0.6: return x + dx, True
    return x, False

def _inpoly(x, y, P):
    c = False; n = len(P)
    for i in range(n):
        x1, y1 = P[i]; x2, y2 = P[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c

def support_x(s, f, z, reach):
    best = None
    for fc in E.FACES:
        n = fc.n
        if abs(n[0]) < 0.2: continue
        P = np.array([E.V[i] for i in fc.ids], float)
        if P[:, 1].min() > f or P[:, 1].max() < f or P[:, 2].min() > z or P[:, 2].max() < z: continue
        x = P[0, 0] - (n[1] * (f - P[0, 1]) + n[2] * (z - P[0, 2])) / n[0]
        if x * s <= 0 or abs(x) > reach: continue
        if not _inpoly(f, z, P[:, 1:3]): continue
        if best is None or abs(x) > abs(best): best = x
    return best

def under_deck(x, f, ztop, half):
    """平台頂貼著飛行甲板底（或在甲板上）而且在甲板範圍內 → 算有連著"""
    if not (S.F_AFT <= f <= S.F_FWD): return False
    near = abs(ztop - S.ZDB) < 2.0 or ztop >= S.ZD - 0.1
    xin = x - half if x > 0 else x + half                       # 平台內緣在甲板範圍內
    return near and (port_edge(f) - 0.3 <= xin <= stbd_edge(f) + 0.3)

def snap(kind, x, f, z0, z1, half, df):
    """回傳新的 x（中心）。half = 平台橫向半寬，df = 前後半長，z0..z1 = 零件高度範圍"""
    if not SNAP or abs(x) < 1: return x
    s = 1 if x > 0 else -1
    if under_deck(x, f, z1, half): return x
    sup = None
    for ff in (f - df * 0.6, f, f + df * 0.6):
        for zz in (z1 + 0.5, z1 - 0.3, (z0 + z1) / 2, z0 + 0.3, z0 - 1.5):
            h = support_x(s, ff, zz, abs(x) + half + 0.5)
            if h is not None and (sup is None or abs(h) > abs(sup)): sup = h
    if sup is None:
        SNAPLOG.append((kind, round(x, 1), round(f, 1), round(z1, 1), None)); return x
    gap = abs(x) - half - abs(sup)
    if gap <= SNAP_TOL: return x
    nx = s * (abs(sup) + half - SNAP_IN)
    SNAPLOG.append((kind, round(x, 1), round(f, 1), round(z1, 1), round(gap, 1)))
    return nx


def lift(kind, x, f, z, half):
    """平台內緣在飛行甲板下、離甲板底 < 6：往上抬到貼住甲板底（比橫移到船身短，BSP 也不會多切）"""
    if not SNAP or not (S.F_AFT <= f <= S.F_FWD): return x, z
    xin = x - half if x > 0 else x + half
    dz = S.ZDB - z
    e = stbd_edge(f) if x > 0 else port_edge(f)
    out = abs(xin) - abs(e)                       # 內緣在甲板邊外多少
    if 0.3 < dz < 6 and out < 10:
        if out > 0: x -= (1 if x > 0 else -1) * out                 # 內緣收到剛好貼甲板邊（重疊會讓 BSP 多切）
        SNAPLOG.append((kind, round(x, 1), round(f, 1), round(z, 1), 'lift %.1f in %.1f' % (dz, max(out + 0.5, 0))))
        return x, S.ZDB
    return x, z


def gun(x, f, z, detail, s=None, r=6, L=5.5, twin=True, shield=True):
    """高角砲：六角平台 + 砲盾 + 砲管（朝外）"""
    if detail >= 1:
        h = r if (r and detail >= 2) else 2.6
        x, onsp = follow(x, f, z)              # 砲不抬；站在外伸平台上就跟平台一起移
        if onsp and SNAP: r = 0                # 平台頂已經是座，不再疊一個同高的六角座（省空間、不閃）
        x = snap('gun', x, f, z - 0.5, z, h, h)
    s = s if s is not None else (1 if x > 0 else -1)
    if detail >= 2:
        if r: tub(x, f, z, r)
        if shield: frustum(rect_xy(x - 2.6, x + 2.6, f - 2.6, f + 2.6), rect_xy(x - 2.1, x + 2.1, f - 2.1, f + 2.1), z, z + 3.5, ramp('UPPER'))
        barrel_flat(np.array([x + (s * 2.2 if not isinstance(s, tuple) else 0), f, z + 1.8]), s, L, 1.5 if twin else 0.8)
    elif detail >= 1:
        box(x - 2.5, x + 2.5, f - 2.5, f + 2.5, z, z + 3.5, ramp('UPPER'), skip=('b',))

def aa(x, f, z, detail):
    if detail < 2: return
    if not os.environ.get('NOAA'): x, z = lift('aa', x, f, z, 3)
    x = snap('aa', x, f, z - 0.5, z, 3, 3)
    q = [(x - 3, f - 3, z), (x + 3, f - 3, z), (x + 3, f + 3, z), (x - 3, f + 3, z)]
    poly(q, (0, 0, 1), col=S.C_DECK2); poly(q, (0, 0, -1), col=S.C_UNDER)
    box(x - 1.2, x + 1.2, f - 1.5, f + 1.5, z, z + 2, [0x9a, 0x9b, 0x9c, 0x9c], skip=('b',))

def mast(x, f, z0, z1, w=1.0):
    if SNAP and abs(z0 - S.ZD) < 0.5 and S.F_AFT <= f <= S.F_FWD:   # 甲板邊的桅杆：腳要站在甲板上（艦島上的不管）
        e = stbd_edge(f) if x > 0 else port_edge(f)
        if abs(x) - w / 2 > abs(e):
            SNAPLOG.append(('mast', round(x, 1), round(f, 1), round(z0, 1), round(abs(x) - w / 2 - abs(e), 1)))
            x = (1 if x > 0 else -1) * (abs(e) - w / 2)
    box(x - w / 2, x + w / 2, f - w / 2, f + w / 2, z0, z1, ramp('UPPER'), skip=('b',))

def sponson(x0, x1, f0, f1, z0, z1):
    xc = (x0 + x1) / 2; h = abs(x1 - x0) / 2
    n0 = len(SNAPLOG)
    nx = snap('sponson', xc, (f0 + f1) / 2, z0, z1, h, (f1 - f0) / 2) if not os.environ.get('NOSP') else xc
    if nx != xc:                       # 平台不整個移（上面的砲位置照圖），內緣往船身伸到貼齊
        sg = 1 if xc > 0 else -1; inner = abs(nx) - h
        if sg > 0: x0, x1 = inner, max(x0, x1)
        else: x0, x1 = min(x0, x1), -inner
    SHIFTS.append((1 if xc > 0 else -1, f0, f1, z1, 0.0))
    if SNAP and len(SNAPLOG) > n0 and SNAPLOG[-1][4] is None and S.ZDB - z1 < 5 and S.F_AFT <= (f0 + f1) / 2 <= S.F_FWD:
        # 旁邊沒有船身可靠（艉部開放甲板下）：平台內緣伸進甲板邊下，加一片支架往上接到飛行甲板底
        fm = (f0 + f1) / 2; sgn = 1 if xc > 0 else -1
        e = stbd_edge(fm) if sgn > 0 else port_edge(fm)
        xin = sgn * abs(e)                # 內緣剛好到甲板邊（伸進去會讓 BSP 多切）
        if sgn > 0: x0, x1 = min(x0, x1, xin), max(x0, x1)
        else: x0, x1 = min(x0, x1), max(x0, x1, xin)
        xe = sgn * abs(e)                # 支架：甲板邊正下方一片雙面直板
        q = [(xe, f0 + 2, z1), (xe, f1 - 2, z1), (xe, f1 - 2, S.ZDB), (xe, f0 + 2, S.ZDB)]
        poly(q, (sgn, 0, 0), ramp("UPPER"))        # 單面朝外（省空間）
        SNAPLOG[-1] = SNAPLOG[-1][:4] + ('bracket',)
    box(min(x0, x1), max(x0, x1), f0, f1, z0, z1, ramp('UPPER'), cols={'t': S.C_DECK2, 'b': S.C_UNDER})


def build(detail):
    E.reset(); SHIFTS.clear()
    hull(detail); flight_deck(detail)
    S.extras(sys.modules[__name__], detail)
    return list(E.V), list(E.FACES)
E.build = build


# ---------------------------------------------------------------- 碰撞表
def f2_table(allv):
    allv = np.array(allv, float)
    DT = int(round(S.ZD * 4))
    rad = int(np.sqrt((allv[:, :2] ** 2).sum(1)).max() * 4) + 8
    xs = int(np.abs(allv[:, 0]).max() * 4) + 1
    zt = int(allv[:, 2].max() * 4)
    fa, fb = int(allv[:, 1].min() * 4), int(allv[:, 1].max() * 4)
    R = []
    Pt = lambda i, *b: R.append(struct.pack('<BB6h', 0xC0, i, *b))
    Bx = lambda i, *b: R.append(struct.pack('<BB6h', 0x80, i, *b))
    wx0, wx1 = S.WIRE_X
    for i, fc in zip((0x12, 0x13, 0x14, 0x15), S.F2_WIRES):       # 攔截索：0x12 最後一條 … 0x15 最前
        Pt(i, wx0, wx1, DT + 4, DT + 48, fc - 34, fc + 34)
    tx, tf = S.F2_TAKEOFF
    Pt(0x11, tx - 2, tx + 2, DT, DT, tf - 4, tf + 4)
    Pt(0x23, tx, tx, DT, DT, tf + 1750, tf + 1750)
    Pt(0x17, 0, 0, 0, 0, 0, 0); Pt(0x18, 0, 0, 0, 0, 0, 0)
    for i, (x, f) in zip(range(0x19, 0x23), S.F2_PARK): Pt(i, x - 4, x + 4, DT, DT + 12, f, f + 8)
    for b in S.F2_BOXES(sys.modules[__name__], DT): Bx(*b)
    hdr = struct.pack('<I6h', rad * 256, -xs, xs, 0, zt, fa, fb)
    return hdr + b''.join(R)


def main(name, src, dst):
    E.TEXFL = 0x854   # Kuoyi 2026-12-21 (ESSEX_11/KUZN_2 '很成功'): every carrier we build uses CVN68's perspective-corrected texture flag 0x854
    set_ship(name)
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
    if R0 + len(region) > 32700: sys.exit(f'rel16 範圍不夠：{R0 + len(region)}')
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
    nc[0x7e:0x8c] = ('_' + S.NAME + ('_A' if P_.WRECK else '') + '.PIC').encode().ljust(14, b'\0')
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
    if len(sys.argv) != 4: sys.exit(__doc__)
    main(*sys.argv[1:])
