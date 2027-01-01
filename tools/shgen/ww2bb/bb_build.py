#!/usr/bin/env python3
"""二戰戰艦建造器（第一艘：USS Iowa 1944，Kuoyi 2026-12-16）。WASP.SH 容器（同 ESSEX / ww2cv），三個 LOD + F2 全部重做，
再把「會轉的砲塔」插在 F2 表前面（像 ship_sink 的插入法）：
  * 高 / 中 LOD 的 BSP 裡每座砲塔是一個物件（bsp.Obj）→ `12 呼叫 → 砲塔 k 的 F0 跳板`。
  * F0 跳板呼叫 turret.c 的 bb_turret(CODE 起點, H, k) → 回傳 靜止區塊（模型座標固定畫法，沒有 C4）或 C4 區塊。
  * C4 區塊：座圈（模型座標）→ C4 砲塔房（航向）→ 裡面再一個 C4 砲管（俯仰）。
頂點：船身 LOD ≤ NH 格，砲塔區塊從第 NH 格起載入（同一時間只畫一座，格子共用），合計 ≤ 900。
用法：python3 bb_build.py WASP.SH 輸出.SH [--static]（--static = 砲塔全部固定，給殘骸用）"""
import sys, os, struct, math, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SHGEN = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(SHGEN, '..', '..'))
sys.path[:0] = [HERE, SHGEN, SHGEN + '/invincible', SHGEN + '/glb2sh', SHGEN + '/ship_wake']
import numpy as np
import essex_build as E
from bsp import Face, Obj, count
from shasm import Asm
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from rotor_stop import asm, SIG
from wake_curve import find_hooks
import wake_curve as WK
import importlib
G = importlib.import_module(os.environ.get('BB_GEOM', 'iowa_geom'))   # BB_GEOM=yamato_geom → 大和

m = G.m
PICNAME = getattr(G, 'PICNAME', '_IOWA.PIC')
WAKE_NSLOT = 8                                   # 尾跡 / 砲塔各自最多同時追蹤 8 艘 IOWA（64 KB 限制）
DECK_X = getattr(G, 'DECK_X', 17.5)                                  # 甲板貼圖 v 方向：x -DECK_X..DECK_X
DECK_NS = getattr(G, 'DECK_NS', 3)              # 甲板貼圖條數（*_pic.py 同）
DECK_ROWS = getattr(G, 'DECK_ROWS', 64)          # 每條的列數（橫向解析度）
WALL_V0 = getattr(G, 'WALL_V0', 192)             # 側牆貼圖起始列（> 255 → u16 UV、高 PIC）
VMAX = getattr(G, 'PIC_H', 256) - 1              # u16 UV 的 v 上限（v = H 讀到圖外 → 破洞，SHIN_2 教訓）
MAXV = 900
WRECK = False
STATIC_ONLY = False


def P(x, f, z): return (m(x), m(f), m(z))

COMPS = []          # 上層結構的零件（每個是凸的一組面）→ BSP 物件（只用軸向平面排序，不切面）
CSTART = [0]
def cut():
    fs = E.FACES[CSTART[0]:]
    if fs: COMPS.append(list(fs))
    CSTART[0] = len(E.FACES)
def comp_reset():
    COMPS.clear(); CSTART[0] = len(E.FACES)

# v2：上層結構側牆貼圖（舷窗、門、各層甲板邊線）：PIC v 192-255，u = 沿船長 (f+58 m)，v = 高度
WALLTEX = [False]
WALL_F0, WALL_K, WALL_Z0 = getattr(G, 'WALL_F0', -58.0), 2.9, getattr(G, 'WALL_Z0', 5.1)
_poly0 = E.poly
def _poly_w(pts, out, ramp=G.HAZE, col=None, uv=None, tcol=None, split_ok=True):
    o = np.asarray(out, float)
    if WALLTEX[0] and uv is None and col is None and abs(o[0]) > 0.7 * np.linalg.norm(o):
        uv = lambda p: (min(255, max(0, (p[1] / G.VU - WALL_F0) * WALL_K)), min(WALL_V0 + 63, max(WALL_V0, WALL_V0 + (p[2] / G.VU - WALL_Z0) * WALL_K)))
    return _poly0(pts, out, ramp, col, uv, tcol, split_ok)
E.poly = _poly_w

def pg(pts, out, ramp=G.HAZE, col=None, uv=None, tcol=None):
    return E.poly([P(*p) for p in pts], out, ramp, col, uv, tcol)

def boxm(x0, x1, f0, f1, z0, z1, ramp=G.HAZE, skip=(), cols=None):
    E.box(m(x0), m(x1), m(f0), m(f1), m(z0), m(z1), ramp, skip, cols); cut()

def frum(bot, top, z0, z1, ramp=G.HAZE, skip_top=False, skip_bot=True, cols=None):
    E.frustum([(m(a), m(b)) for a, b in bot], [(m(a), m(b)) for a, b in top], m(z0), m(z1), ramp, skip_top, skip_bot, cols); cut()

def ell(xc, fc, rx, rf, n=8, rot=math.pi / 8):
    return [(xc + rx * math.sin(rot + 2 * math.pi * k / n), fc + rf * math.cos(rot + 2 * math.pi * k / n)) for k in range(n)][::-1]

def rect(x0, x1, f0, f1, c=0):
    return E.rect_xy(x0, x1, f0, f1, c)


# ---------------------------------------------------------------- 船身
def hull(detail):
    ST = G.ST_HI if detail >= 2 else G.ST_MID if detail == 1 else G.ST_LOW
    def Pt(f, z, s):
        if f == 'A': return (0, G.stern(z), z)
        if f == 'S': return (0, G.stem(z), z)
        return (s * G.hb(f, z), f, z)
    def ztop(f):
        if f == 'A': return G.ZD[0][1]
        if f == 'S': return G.ZD[-1][1]
        return G.zd(f)
    HT = detail >= 2 and getattr(G, 'HULL_NS', 0)                     # 通用船：船身側面貼圖（取樣自彩色側視圖）
    def band(za, zb, ramp=None, col=None):
        top = zb is None
        lo, hi_ = G.stern(za) + 0.8, G.stem(za) - 0.8
        ST2 = sorted(set(ST) | set(hull_strip_breaks())) if HT else ST
        fs = ['A'] + [f for f in ST2 if lo < f < hi_] + ['S']
        for s in (-1, 1):
            for fa, fb in zip(fs[:-1], fs[1:]):
                zt_a = ztop(fa) if top else zb
                zt_b = ztop(fb) if top else zb
                q = [Pt(fa, za, s), Pt(fb, za, s), Pt(fb, zt_b, s), Pt(fa, zt_a, s)]
                o = (s, -0.3 if fa == 'A' else 0.3 if fb == 'S' else 0, 0)
                if HT:
                    fm = (q[0][1] + q[1][1]) / 2
                    pg(q, o, uv=(lambda k: lambda p: hull_uv(p[1] / G.VU, p[2] / G.VU, k))(hull_strip(fm)), tcol=(ramp or G.HAZE)[1])
                else:
                    pg(q, o, ramp or G.HAZE, col)
    if HT:
        band(G.ZB, None, G.HAZE)
    elif detail >= 1:
        band(G.ZB, G.ZN, G.NAVY)
        band(G.ZN, None, G.HAZE)
    else:
        band(G.ZB, None, G.NAVY)
    # 甲板
    fs = ['A'] + [f for f in ST if G.F_STERN_DK < f < G.F_STEM_DK] + ['S']
    def D(f, s):
        if f == 'A': return (0, G.F_STERN_DK, G.ZD[0][1])
        if f == 'S': return (0, G.F_STEM_DK, G.ZD[-1][1])
        return (s * G.hd(f), f, G.zd(f))
    if detail >= 2:                                                   # v2：整艘俯視貼圖，甲板分 3 條（每條 256x64）
        fs = sorted(set(fs[1:-1] + [f for f in deck_strip_breaks() if G.F_STERN_DK < f < G.F_STEM_DK]))
        fs = ['A'] + fs + ['S']
    for fa, fb in zip(fs[:-1], fs[1:]):
        q = [D(fa, -1), D(fa, 1), D(fb, 1), D(fb, -1)]
        if detail >= 2:
            fm = (q[0][1] + q[2][1]) / 2
            pg(q, (0, 0, 1), uv=(lambda k: lambda p: deck_uv(p[1] / G.VU, p[0] / G.VU, k))(deck_strip(fm)),
               tcol=0x58 if G.TEAK else G.C_DECKB)
        else:
            pg(q, (0, 0, 1), col=0x58 if G.TEAK else G.C_DECKB)


def hull_strip_breaks():
    L = (G.F_STEM_DK - G.F_STERN_DK) / G.HULL_NS
    return [G.F_STERN_DK + k * L for k in range(1, G.HULL_NS)]

def hull_strip(f):
    L = (G.F_STEM_DK - G.F_STERN_DK) / G.HULL_NS
    return min(G.HULL_NS - 1, max(0, int((f - G.F_STERN_DK) // L)))

def hull_uv(f, z, k):
    """船身側面 (f, z) → PIC (u, v)：第 k 條 u = 沿船長，v = HULL_V0 + k*HULL_ROWS + 由上（ZTOP）往下到 ZB"""
    L = (G.F_STEM_DK - G.F_STERN_DK) / G.HULL_NS
    u = (f - G.F_STERN_DK - k * L) / L * 255
    zt = max(z_ for f_, z_ in G.ZD)
    v = G.HULL_V0 + G.HULL_ROWS * k + (zt - z) / (zt - G.ZB) * (G.HULL_ROWS - 1)
    return (min(255, max(0, u)), min(VMAX, max(0, v)))


def deck_strip_breaks():
    L = (G.F_STEM_DK - G.F_STERN_DK) / DECK_NS
    return [G.F_STERN_DK + k * L for k in range(1, DECK_NS)]

def deck_strip(f):
    L = (G.F_STEM_DK - G.F_STERN_DK) / DECK_NS
    return min(DECK_NS - 1, max(0, int((f - G.F_STERN_DK) // L)))

def deck_uv(f, x, k):
    """甲板 (f, x) 公尺 → PIC (u, v)；第 k 條：u = 沿船長 0..255，v = 64k + 橫向 0..63"""
    L = (G.F_STEM_DK - G.F_STERN_DK) / DECK_NS
    u = (f - G.F_STERN_DK - k * L) / L * 255
    v = DECK_ROWS * k + (x + DECK_X) / (2 * DECK_X) * (DECK_ROWS - 1)
    return (min(255, max(0, u)), min(VMAX, max(0, v)))


# ---------------------------------------------------------------- 上層結構
def level(plan, z0, z1, ramp=G.HAZE, top=G.C_DECKB, inset=0.0, ends=True):
    """plan = [(f, 半寬)] 由後往前；每段一個梯形板 = 一個凸零件（整層一起是凹的，v1 排序穿透）"""
    segs = list(zip(plan[:-1], plan[1:]))
    for i, ((fa, wa), (fb, wb)) in enumerate(segs):
        pg([(-wa + inset, fa, z1), (wa - inset, fa, z1), (wb - inset, fb, z1), (-wb + inset, fb, z1)], (0, 0, 1), col=top)
        for s in (-1, 1):
            pg([(s * wa, fa, z0), (s * wb, fb, z0), (s * (wb - inset), fb, z1), (s * (wa - inset), fa, z1)], (s, 0, 0), ramp)
        if ends and i == 0:
            pg([(-wa, fa, z0), (wa, fa, z0), (wa - inset, fa, z1), (-wa + inset, fa, z1)], (0, -1, 0), ramp)
        if ends and i == len(segs) - 1:
            pg([(-wb, fb, z0), (wb, fb, z0), (wb - inset, fb, z1), (-wb + inset, fb, z1)], (0, 1, 0), ramp)
        cut()

def blk(x0, x1, f0, f1, z0, z1, c=0.0, ramp=G.HAZE, top=None, inset=0.0):
    B = rect(x0, x1, f0, f1, c)
    T = rect(x0 + inset, x1 - inset, f0 + inset, f1 - inset, c) if inset else B
    frum(B, T, z0, z1, ramp, cols={'t': top} if top else None)

def oval(fc, rf, rx, z0, z1, ramp=G.HAZE, top=None, shrink=0.0, n=8, xc=0.0):
    B = ell(xc, fc, rx, rf, n); T = ell(xc, fc, rx - shrink, rf - shrink, n)
    frum(B, T, z0, z1, ramp, cols={'t': top} if top else None)

def director38(fc, z0, detail):
    blk(-2.4, 2.4, fc - 2.2, fc + 2.0, z0, z0 + 2.4, 0, G.HAZE, top=0x99, inset=0.3)
    if detail >= 2:
        for s_ in (-1, 1): blk(min(s_ * 2.4, s_ * 7.8), max(s_ * 2.4, s_ * 7.8), fc - 0.7, fc + 0.5, z0 + 1.2, z0 + 1.9)   # 測距儀兩臂（不穿房）
        blk(-1.2, 1.2, fc - 0.2, fc + 0.2, z0 + 2.4, z0 + 4.0, 0, G.DARK)       # Mk 8 雷達天線

def director37(fc, xc, z0, detail):
    blk(xc - 1.9, xc + 1.9, fc - 2.0, fc + 1.8, z0, z0 + 2.4, 0, G.HAZE, top=0x99, inset=0.25)
    if detail >= 2:
        for s_ in (-1, 1): blk(xc + min(s_ * 1.9, s_ * 3.9), xc + max(s_ * 1.9, s_ * 3.9), fc - 0.4, fc + 0.4, z0 + 1.4, z0 + 2.0)

def quad40(f, x, z, detail):
    if detail < 2: return
    s = 1 if x > 0 else -1
    oval(f, 1.9, 1.9, z, z + 1.0, G.HAZE, top=0x9b, n=4, xc=x)
    xb = x + s * 0.4
    q = [(xb, f - 0.9, z + 1.25), (xb + s * 2.6, f - 0.9, z + 1.55), (xb + s * 2.6, f + 0.9, z + 1.55), (xb, f + 0.9, z + 1.25)]
    pg(q, (0, 0, 1), G.STEEL); pg(q, (0, 0, -1), G.DARK); cut()                # 四支砲管併成一片（雙面）

def mast(f, z0, z1, w=0.55, x=0.0):
    boxm(x - w / 2, x + w / 2, f - w / 2, f + w / 2, z0, z1, G.HAZE, skip=('b',))

def kingfisher(f, x, z):
    boxm(x - 0.6, x + 0.6, f - 4.8, f + 4.4, z + 0.3, z + 1.7, G.HAZE, skip=('b',))
    pg([(x - 5.5, f + 1.6, z + 1.8), (x + 5.5, f + 1.6, z + 1.8), (x + 5.5, f + 3.4, z + 1.8), (x - 5.5, f + 3.4, z + 1.8)], (0, 0, 1), G.HAZE)
    pg([(x - 5.5, f + 1.6, z + 1.8), (x + 5.5, f + 1.6, z + 1.8), (x + 5.5, f + 3.4, z + 1.8), (x - 5.5, f + 3.4, z + 1.8)], (0, 0, -1), G.DARK)
    cut()
    pg([(x, f - 4.8, z + 1.7), (x, f - 3.0, z + 1.7), (x, f - 4.6, z + 3.2)], (1, 0, 0), G.HAZE)
    pg([(x, f - 4.8, z + 1.7), (x, f - 3.0, z + 1.7), (x, f - 4.6, z + 3.2)], (-1, 0, 0), G.HAZE)
    cut()

def superstructure_lo(detail):
    if detail == 1:
        level(G.L01, 5.1, G.Z01); level(G.L02, G.Z01, G.Z02); level(G.L03, G.Z02, G.Z03)
    else:
        level([(-58, 7.0), (-43, 12.2), (-31, 15.6), (4.5, 15.6), (22, 9.4), (30, 6.2)], 5.1, G.Z03)
    blk(-6.4, 6.4, 5.5, 23.0, G.Z03, 20.1, 0, top=G.C_DECKB)
    fc, rf, rx, z0, z1 = G.FC_TOWER
    blk(-rx, rx, fc - rf, fc + rf, z0, z1, 0, top=G.C_DECKB)
    for fc, rf, rx, z0, z1 in (G.FUN1, G.FUN2):
        if detail == 1: oval(fc, rf, rx, z0, z1, top=G.C_TOP, n=6)
        else: blk(-rx, rx, fc - rf, fc + rf, z0, z1, 0, top=G.C_TOP)
    if detail == 1:
        fc, rf, rx, z0, z1 = G.CONN
        oval(fc, rf, rx, z0, z1, top=0x99, n=4)
        fc, rf, rx, z0, z1 = G.AFT_TWR
        blk(-rx, rx, fc - rf, fc + rf, z0, z1, 0, top=G.C_DECKB)
        for fc, z0 in G.MK38: blk(-2.4, 2.4, fc - 2.2, fc + 2.0, z0, z0 + 2.4, 0, top=0x99)
        f, z0, z1 = G.FOREMAST; mast(f, z0, z1, 0.9)
        f, z0, z1 = G.MAINMAST; mast(f, z0, z1, 0.8)
        for f, x in G.CATAPULTS: blk(x - 0.6, x + 0.6, f - 8.0, f + 10.5, G.zd(f), G.zd(f) + 1.2, 0, G.DARK)

def superstructure(detail):
    if hasattr(G, 'superstructure'): return G.superstructure(sys.modules[__name__], detail)
    if detail < 2: return superstructure_lo(detail)
    WALLTEX[0] = True
    level(G.L01, 5.1, G.Z01, inset=0.0 if detail < 2 else 0.1)
    level(G.L02, G.Z01, G.Z02, inset=0.0 if detail < 2 else 0.15)
    level(G.L03, G.Z02, G.Z03, inset=0.0 if detail < 2 else 0.15)
    # 前塔
    for i, (f0, f1, w, z0, z1) in enumerate(G.TOWER):
        if detail >= 2 and i == 1:                                     # 航海艦橋：窗帶
            blk(-w, w, f0, f1, z0, z1 - 1.0, 0.0, inset=0.0)                # 頂點預算：不倒角
            blk(-w, w, f0, f1, z1 - 1.0, z1 - 0.4, 0.0, G.DARK)
            blk(-w, w, f0, f1, z1 - 0.4, z1, 0.0, top=G.C_DECKB, inset=0.1)
        else:
            blk(-w, w, f0, f1, z0, z1, 0.8 if detail == 1 else 0, top=G.C_DECKB, inset=0.15 if detail >= 2 else 0)
    if detail >= 2:
        f0, f1, w, z0, z1 = G.WINGS
        for s in (-1, 1):
            blk(min(s * 5.6, s * w), max(s * 5.6, s * w), f0, f1, z0, z1, 0, top=G.C_DECKB)
    WALLTEX[0] = False
    fc, rf, rx, z0, z1 = G.CONN                                       # 司令塔（觀測縫）
    if detail >= 2:
        oval(fc, rf, rx, z0, z1 - 1.1, n=6); oval(fc, rf, rx, z1 - 1.1, z1 - 0.6, G.DARK, n=6); oval(fc, rf, rx, z1 - 0.6, z1, top=0x99, shrink=0.2, n=6)
    else:
        oval(fc, rf, rx, z0, z1, top=0x99, n=6 if detail else 4)
    fc, rf, rx, z0, z1 = G.FC_TOWER
    oval(fc, rf, rx, z0, z1, top=G.C_DECKB, shrink=0.25, n=6 if detail >= 2 else 4)
    # 煙囪
    for fc, rf, rx, z0, z1 in (G.FUN1, G.FUN2):
        n = 8 if detail >= 2 else 6 if detail else 4
        if detail >= 2:
            oval(fc, rf, rx, z0, z1 - 1.2, shrink=0.25, n=n)
            oval(fc, rf - 0.25, rx - 0.25, z1 - 1.2, z1, G.DARK, top=G.C_TOP, n=n)   # 煙囪頂黑帶
        else:
            oval(fc, rf, rx, z0, z1, top=G.C_TOP, shrink=0.2, n=n)
    fc, rf, rx, z0, z1 = G.AFT_TWR
    oval(fc, rf, rx, z0, z1, top=G.C_DECKB, n=6 if detail >= 2 else 4)
    if detail >= 1:
        for fc, z0 in G.MK38: director38(fc, z0, detail)
    if detail >= 2:
        for fc, xc, z0 in G.MK37: director37(fc, xc, z0, detail)
        f, z0, z1 = G.FOREMAST
        mast(f, z0, z1, 0.7)
        blk(-3.2, 3.2, f - 1.4, f + 1.4, 35.0, 35.4, 0, top=G.C_DECKB)        # 平台
        blk(-2.7, 2.7, f + 1.0, f + 1.4, 36.0, 40.8, 0, G.DARK)               # SK 對空雷達（床墊）
        blk(-1.0, 1.0, f - 0.3, f + 0.3, 41.8, 42.4, 0, G.DARK)               # SG
        blk(-5.0, 5.0, f - 0.25, f + 0.25, 38.6, 38.9, 0)                     # 桁
        f, z0, z1 = G.MAINMAST
        mast(f, z0, z1, 0.6)
        blk(-4.2, 4.2, f - 0.25, f + 0.25, 28.0, 28.3, 0)
        blk(-0.9, 0.9, f - 0.25, f + 0.25, 30.0, 31.6, 0, G.DARK)              # SG 後雷達
        for f, x, z in G.QUAD40:
            if not WRECK: quad40(f, x, z, detail); quad40(f, -x, z, detail)     # 殘骸：40 mm 炸掉
        # 艉部：彈射器 + Kingfisher、起重機
        for f, x in G.CATAPULTS:
            z = G.zd(f)
            blk(x - 0.5, x + 0.5, f - 8.0, f + 10.5, z, z + 1.2, 0, G.DARK)
            if not WRECK: kingfisher(f + 1.5, x, z + 1.2)
        f, w = G.CRANE
        z = G.zd(f)
        blk(-0.9, 0.9, f - 0.9, f + 0.9, z, 13.5, 0)
        pg([(-0.3, f, 13.0), (0.3, f, 13.0), (0.3, f + 13.0, 15.0), (-0.3, f + 13.0, 15.0)], (0, 0, 1), G.HAZE)
        pg([(-0.3, f, 13.0), (0.3, f, 13.0), (0.3, f + 13.0, 15.0), (-0.3, f + 13.0, 15.0)], (0, 0, -1), G.DARK)
        cut()
    # 主砲座圈（不轉）畫在船身
    if True:
        for T in G.TURRETS:
            oval(T['f'], G.TUR['rb'], G.TUR['rb'], T['z0'], T['zr'], top=G.C_DECKB, n=6 if detail else 4)


# ---------------------------------------------------------------- 砲塔（零件座標：原點 = 座圈中心、房底，f 沿砲管）
def rot_pt(p, yaw_deg, piv):
    """零件座標 (x, f, z)（公尺）→ 模型座標。yaw 正 = 往右舷（C4 航向）"""
    t = math.radians(yaw_deg); c, s = math.cos(t), math.sin(t)
    x, f, z = p
    return (piv[0] + x * c + f * s, piv[1] - x * s + f * c, piv[2] + z)

class Xf:
    """把 pg / frum 的座標先轉再畫（靜止版本用）"""
    def __init__(s, yaw, piv): s.yaw, s.piv = yaw, piv
    def pt(s, p): return rot_pt(p, s.yaw, s.piv)
    def out(s, o):
        t = math.radians(s.yaw); c, sn = math.cos(t), math.sin(t)
        return (o[0] * c + o[1] * sn, -o[0] * sn + o[1] * c, o[2])

def prism(X, plan_b, plan_t, z0, z1, ramp, top=None, bottom=False):
    """plan (f, x) 多邊形 → 側面 + 頂面（X = 座標轉換或 None）"""
    n = len(plan_b)
    T = (lambda p: X.pt(p)) if X else (lambda p: p)
    O = (lambda o: X.out(o)) if X else (lambda o: o)
    cb = np.mean([(x, f) for f, x in plan_b], 0)
    for k in range(n):
        (fa, xa), (fb, xb) = plan_b[k], plan_b[(k + 1) % n]
        (fc, xc), (fd, xd) = plan_t[(k + 1) % n], plan_t[k]
        mid = ((xa + xb) / 2 - cb[0], (fa + fb) / 2 - cb[1], 0)
        pg([T((xa, fa, z0)), T((xb, fb, z0)), T((xc, fc, z1)), T((xd, fd, z1))], O(mid), ramp)
    pg([T((x, f, z1)) for f, x in plan_t], O((0, 0, 1)), ramp, top)
    if bottom: pg([T((x, f, z0)) for f, x in plan_b], O((0, 0, -1)), ramp)

def oct_plan(xc, fc, r, n=6):
    return [(fc + r * math.cos(2 * math.pi * k / n + math.pi / n), xc + r * math.sin(2 * math.pi * k / n + math.pi / n)) for k in range(n)]

def house_faces(D, X=None, aa=False):
    prism(X, D['house'], D['roof'], 0, D['h'], G.HAZE, top=0x99)
    if False:                                                         # 測距儀耳（後側，頂點不夠先拿掉）
        for s in (-1, 1):
            q = [(-5.8, s * 7.3), (-5.8, s * 8.4), (-3.6, s * 8.4), (-3.6, s * 7.3)]
            if s < 0: q = q[::-1]
            prism(X, q, q, 1.6, 2.6, G.HAZE)
    if aa:                                                            # 砲塔頂 40 mm 四聯
        h = D['h']
        prism(X, oct_plan(0, -3.6, 1.8), oct_plan(0, -3.6, 1.8), h, h + 0.9, G.HAZE, top=0x9b)
        T = (lambda p: X.pt(p)) if X else (lambda p: p)
        O = (lambda o: X.out(o)) if X else (lambda o: o)
        q = [T((-0.9, -3.4, h + 1.1)), T((0.9, -3.4, h + 1.1)), T((0.9, -1.0, h + 1.35)), T((-0.9, -1.0, h + 1.35))]
        pg(q, O((0, 0, 1)), G.STEEL); pg(q, O((0, 0, -1)), G.DARK)

def barrel_root(D):
    """砲管從砲塔房表面開始（v2 穿透）：各俯角下砲管軸離開房體的最短距離"""
    f0, f1, h = D['house'][3][0], D['roof'][3][0], D['h']
    tf, tz = D['trun']; best = 99.0
    for e in range(0, D['elmax'] + 1, 5):
        c, sn = math.cos(math.radians(e)), math.sin(math.radians(e))
        s = 0.0
        while s < 20:
            f, z = tf + s * c, tz + s * sn
            if z >= h or z >= h * (f0 - f) / (f0 - f1): break
            s += 0.02
        best = min(best, s)
    return max(0.0, best - 0.05)

def barrel_faces(D, X=None, base=(0, 0, 0)):
    """砲管：三角柱（根 → 砲口漸細），零件座標原點 = 耳軸；X 給靜止版（再加 base 平移）"""
    T = (lambda p: X.pt((p[0] + base[0], p[1] + base[1], p[2] + base[2]))) if X else (lambda p: p)
    O = (lambda o: X.out(o)) if X else (lambda o: o)
    L = (D['house'][3][0] - D['trun'][0]) + D['gl']
    s0 = barrel_root(D)
    for gx in D['gx']:
        r0, r1 = D['gr0'], D['gr1']
        sec = lambda f, r: [(gx - r, f, -0.55 * r), (gx + r, f, -0.55 * r), (gx, f, 1.0 * r)]
        A, B = sec(s0, r0 + (r1 - r0) * s0 / L), sec(L, r1)
        for k in range(3):
            q = [A[k], A[(k + 1) % 3], B[(k + 1) % 3], B[k]]
            mid = ((A[k][0] + A[(k + 1) % 3][0]) / 2 - gx, 0, (A[k][2] + A[(k + 1) % 3][2]) / 2)
            pg([T(p) for p in q], O(mid), G.STEEL)
        pg([T(p) for p in B], O((0, 1, 0)), col=0x9e)

def barbette_faces(T):
    if T.get('sec'): return
    rb = T['D']['rb'] if 'D' in T else G.TUR['rb']
    oval(T['f'], rb, rb, T['z0'], T['zr'], n=8, xc=T.get('x', 0.0))


def mounts():
    if hasattr(G, 'mounts'): return G.mounts()
    out = []
    for T in G.TURRETS:
        out.append(dict(T, x=0.0, D=G.TUR, kind=0))
    for S in G.sec_mounts():
        out.append(dict(S, zr=S['z0'] + G.SEC['base'], D=G.SEC, kind=1, sec=True))
    return out


# ---------------------------------------------------------------- 編碼（頂點編號 + 基底）
def face_bytes(f, base):
    ids = [i + base for i in f.ids]
    P_ = np.array([E.V[i] for i in f.ids], float)
    tex = f.uvfn is not None
    fl = 0x41 | (0x0C if tex else 0)
    uvs = [f.uvfn(E.V[i]) for i in f.ids] if tex else []
    big = tex and any(v > 255.5 for u, v in uvs)                  # 高 PIC → u16 UV（大和 v2）
    if tex and not big: fl |= 0x100
    if any(i > 255 for i in ids): fl |= 0x400
    n = f.n; nrm = [int(round(n[0] * 32767)), int(round(n[2] * 32767)), int(round(n[1] * 32767))]
    cen = P_.mean(0); pt = [int(round(cen[0])), int(round(cen[2])), int(round(cen[1]))]
    if all(abs(x) <= 127 for x in pt): fl |= 0x200
    b = bytearray(struct.pack('<BHH', 0xFC, fl, f.col)) + struct.pack('<hhh', *nrm)
    b += struct.pack('<bbb', *pt) if fl & 0x200 else struct.pack('<hhh', *pt)
    b.append(len(ids))
    b += b''.join(struct.pack('<H', i) for i in ids) if fl & 0x400 else bytes(ids)
    if big:
        for u, v in uvs: b += struct.pack('<HH', max(0, min(255, int(round(u)))), max(0, min(VMAX, int(round(v)))))
    else:
        for u, v in uvs: b += bytes([max(0, min(255, int(round(u)))), max(0, min(255, int(round(v))))])
    return bytes(b)

def emit_tree(a, t, base):
    def ef(f):
        for g in E.expand(f): a.emit(face_bytes(g, base))
    if t[0] == 'list':
        for e in t[1]:
            if isinstance(e, Obj): e.emit(a)
            else: ef(e)
        return
    if t[0] == 'leaf': return
    _, n, d, A, Bt, coF, coB = t
    la, lb, lend = a.new('A'), a.new('B'), a.new('E')
    p = np.array(n) * d
    nn = [int(round(n[0] * 32767)), int(round(n[2] * 32767)), int(round(n[1] * 32767))]
    dd = [-int(round(p[0])), -int(round(p[2])), -int(round(p[1]))]
    a.node3(nn, dd, la, lb); a.jmp(lend)
    a.label(la)
    for f in coB: ef(f)
    emit_tree(a, A, base); a.ret()
    a.label(lb)
    for f in coF: ef(f)
    emit_tree(a, Bt, base); a.ret()
    a.label(lend)

def add_vertex(p, i, j, t): return E.vid(p)

def compile_tree(objs=()):
    B = E.Ord(E.V, add_vertex)
    tree = B.build(list(E.FACES), list(objs))
    return tree, B

def block(a, base, objs=(), tag=''):
    """目前 E.V / E.FACES → 82 + BSP（頂點載入到第 base 格）"""
    tree, B = compile_tree(objs)
    n = len(E.V)
    assert n > 0; a.emit(struct.pack('<BBHH', 0x82, 0, n, base * 8))
    for v in E.V: a.emit(struct.pack('<hhh', *v))
    emit_tree(a, tree, base)
    nn, nf = count(tree)
    return n, nf, B.splits


# ---------------------------------------------------------------- LOD
ALLV = []
class CObj(Obj):
    """上層結構零件：用真正的頂點判斷在平面哪一側（軸向盒子互相包住時排序會錯：v1 01 甲板蓋過上面的東西）"""
    def __init__(s, name, P, planes, emit):
        P = np.array(P, float)
        super().__init__(name, P.min(0), P.max(0), emit)
        s.P = np.unique(P, axis=0); s.planes = planes


def comp_obj(fs):
    Pv = np.array([E.V[i] for f in fs for i in f.ids], float)
    o = CObj('c', Pv, [(f.n, f.d) for f in fs], lambda a: [a.emit(face_bytes(g, 0)) for f in fs for g in E.expand(f)])
    o.fs = fs
    return o


SPLITTER = [None]
SPLIT_MIN = 2.0                                  # 只跨過平面一點點（< 0.8 m）的零件不切，放在多的那邊

def split_obj(o, n, d):
    """跨平面的凸零件沿平面切成兩半（新頂點進 E.V）"""
    B_ = SPLITTER[0]
    F, Bk = [], []
    for f in o.fs:
        k = f.side(n, d)
        if k == 'F': F.append(f)
        elif k == 'B': Bk.append(f)
        elif k == 'C': (F if np.dot(f.n, n) > 0 else Bk).append(f)
        else:
            a_, b_ = B_.split(f, n, d)
            if a_: F.append(a_)
            if b_: Bk.append(b_)
    return [comp_obj(x) for x in (F, Bk) if x]


def side2(o, n, d):
    """跟 Obj.side 一樣，但只跨過平面一點點（< SPLIT_MIN）的算在多的那邊"""
    k = o.side(n, d)
    if k == 'S':
        v = o.P @ n - d
        if v.max() <= SPLIT_MIN: return 'B'
        if -v.min() <= SPLIT_MIN: return 'F'
    return k


def obj_order(objs, depth=0):
    """凸零件的繪製順序：挑一個平面把零件分兩邊（候選 = 零件自己的面 + 盒子的軸向面），兩邊各自遞迴。
    跨平面的零件（盡量避免）照中心放一邊。回傳 emit_tree 的樹。"""
    if len(objs) <= 1: return ('list', list(objs))
    cand = []
    for o in objs:
        for n, d in getattr(o, 'planes', []): cand.append((np.array(n, float), float(d)))
        for ax in range(3):
            for val in (o.lo[ax], o.hi[ax]):
                n = np.zeros(3); n[ax] = 1; cand.append((n, float(val)))
    best = None
    seen = set()
    for n, d in cand:
        key = (tuple(np.round(n, 3)), round(d, 1))
        if key in seen: continue
        seen.add(key)
        sides = [side2(o, n, d) for o in objs]
        f = sum(k == 'F' for k in sides); b = sum(k == 'B' for k in sides); sp = sum(k in 'SC' for k in sides)
        if f + (sp if sp else 0) == 0 or b == 0 and f == 0: continue
        if f == 0 or b == 0: continue
        score = sp * 100 + abs(f - b)
        if best is None or score < best[0]: best = (score, n, d)
    if best is None:
        return ('list', list(objs))
    _, n, d = best
    F, B = [], []
    for o in objs:
        k = side2(o, n, d)
        if k == 'F': F.append(o)
        elif k == 'B': B.append(o)
        elif hasattr(o, 'fs') and SPLITTER[0] is not None and k == 'S' and min((o.P @ n - d).max(), -(o.P @ n - d).min()) > SPLIT_MIN:
            for h in split_obj(o, n, d): (F if h.side(n, d) in 'FC' else B).append(h)
        else: (F if (o.P @ n - d).mean() >= 0 else B).append(o)
    if not F or not B: return ('list', list(objs))
    return ('node', n, d, obj_order(B, depth + 1), obj_order(F, depth + 1), [], [])


def lod_blob(detail, base_off, stub_at):
    E.reset()
    hull(detail)
    HULLF = list(E.FACES)
    comp_reset()
    superstructure(detail)
    cut()
    objs = []
    MS = mounts()
    if detail >= 1 and not STATIC_ONLY:
        for k, T in enumerate(MS):
            if detail == 1 and T['kind']: continue                     # 中 LOD：只有主砲塔（同一套會轉的區塊）
            D = T['D']
            r = max(math.hypot(f_, x_) for f_, x_ in D['house'])            # 砲塔房轉一圈掃過的圓
            zt = T['zr'] + D['h'] + (1.5 if T.get('aa') else 0)
            P8 = [(m(T['x'] + r * math.cos(t)), m(T['f'] + r * math.sin(t)), z)          # 底 = 座圈頂（取整後，跟座圈一樣）
                  for t in np.linspace(0, 2 * math.pi, 12, endpoint=False) for z in (round(m(T['zr'])), m(zt))]
            objs.append(CObj(T['name'], P8, [], (lambda k: lambda a: a.call(stub_at(k)))(k)))
    if detail >= 1 and STATIC_ONLY:
        for k, T in enumerate(MS):                                     # 固定砲塔（殘骸：5 吋砲座炸掉、砲塔頂 40 mm 也沒了）
            if T['kind']: continue
            static_mount_faces(dict(T, aa=False), detail); cut()
    if detail == 0:
        for T in [T_ for T_ in MS if T_['kind'] == 0]:
            D = T['D']; hw_ = max(abs(x_) for f_, x_ in D['house']) - 0.8
            if getattr(G, 'GENERIC', False):
                fl = [f_ for f_, x_ in D['house']]; hw_ = max(abs(x_) for f_, x_ in D['house']) * 0.85
                f0_, f1_ = (min(fl), max(fl)) if T['stow'] == 0 else (-max(fl), -min(fl))
                blk(T['x'] - hw_, T['x'] + hw_, T['f'] + f0_, T['f'] + f1_, T['z0'], T['zr'] + D['h'], 0, top=0x99)
                continue
            blk(-hw_, hw_, T['f'] - 6, T['f'] + 6, T['z0'], T['zr'] + D['h'], 0, top=0x99)
    cut()
    if detail == 2: ALLV.extend(E.V)
    for fs in COMPS:
        Pv = np.array([E.V[i] for f in fs for i in f.ids], float)
        objs.append(comp_obj(fs))
    B = E.Ord(E.V, add_vertex)
    SPLITTER[0] = B
    tree = obj_order(objs)
    SPLITTER[0] = None
    a = Asm(base_off)
    n = len(E.V)
    assert n > 0; a.emit(struct.pack('<BBHH', 0x82, 0, n, 0))
    for v in E.V: a.emit(struct.pack('<hhh', *v))
    for f in HULLF:
        for g in E.expand(f): a.emit(face_bytes(g, 0))
    emit_tree(a, tree, 0)
    nv, nf, sp = n, len(E.FACES), B.splits
    assert len(E.V) == n
    a.ret()
    print(f'LOD{detail}: {nv} 頂點、{nf} 面（切割 {sp}），約 {len(a.b)} B', flush=True)
    blob, rel = a.link(); assert not rel
    print(f'LOD{detail}: {nv} 頂點、{nf} 面（切割 {sp}），{len(blob)} B')
    return blob, nv

def static_mount_faces(T, detail):
    """模型座標的固定砲塔（收納角、砲管水平）"""
    D = T['D']
    piv = (T['x'], T['f'], T['zr'])
    X = Xf(T['stow'], piv)
    if detail >= 2:
        house_faces(D, X, T.get('aa'))
        barrel_faces(D, X, base=(0, D['trun'][0], D['trun'][1]))
    else:
        prism(X, D['house'], D['roof'], 0, D['h'], G.HAZE, top=0x99)


# ---------------------------------------------------------------- F2 碰撞表（只有實體盒 0x24）
def f2_table(allv):
    A = np.array(allv, float)
    rad = int(np.sqrt((A[:, :2] ** 2).sum(1)).max() * 4) + 8
    xs = int(np.abs(A[:, 0]).max() * 4) + 1
    zt = int(A[:, 2].max() * 4)
    fa, fb = int(A[:, 1].min() * 4), int(A[:, 1].max() * 4)
    W = lambda v: int(round(m(v) * 4))
    R = []
    Bx = lambda *b: R.append(struct.pack('<BB6h', 0x80, 0x24, *b))
    if hasattr(G, 'f2_boxes'):                                         # 通用船（wgeom）：船身 + 上層 + 主砲塔
        for x0, x1, z0, z1, f0, f1 in G.f2_boxes(): Bx(W(x0), W(x1), W(z0), W(z1), W(f0), W(f1))
        hdr = struct.pack('<I6h', rad * 256, -xs, xs, 0, zt, fa, fb)
        return hdr + b''.join(R)
    Bx(-W(16.9), W(16.9), 0, W(6.0), W(-135), W(135))                  # 船身
    Bx(-W(15.6), W(15.6), W(5.0), W(12.6), W(-58), W(30))              # 01-03 層
    Bx(-W(8.0), W(8.0), W(12.6), W(30.0), W(-50), W(27))               # 前塔、煙囪、後塔
    Bx(-W(7.3), W(7.3), W(5.0), W(12.0), W(30), W(68))                 # 1、2 號砲塔
    Bx(-W(7.3), W(7.3), W(4.8), W(9.5), W(-75), W(-60))                # 3 號砲塔
    hdr = struct.pack('<I6h', rad * 256, -xs, xs, 0, zt, fa, fb)
    return hdr + b''.join(R)


# ---------------------------------------------------------------- 砲塔區塊（第二階段插在 F2 前）
HN = 6; MN = 16

def compile_c():
    with tempfile.TemporaryDirectory() as td:
        o = os.path.join(td, 's.o'); b = os.path.join(td, 's.bin')
        subprocess.run(['gcc', '-m32', '-O2', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector',
                        '-fno-asynchronous-unwind-tables', '-mno-sse', '-fno-jump-tables', '-fno-builtin', '-c',
                        os.path.join(HERE, 'turret.c'), '-o', o], check=True)
        rel = subprocess.run(['objdump', '-r', o], capture_output=True, text=True).stdout
        assert 'R_386' not in rel, rel
        sym = subprocess.run(['nm', o], capture_output=True, text=True).stdout
        off = int(next(l.split()[0] for l in sym.splitlines() if l.endswith(' bb_turret')), 16)
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', o, b], check=True)
        return off, open(b, 'rb').read()

def upd_src(here, cfn, hdr, evar):
    return f"""
        call h
    h:
        pop ebx
        mov eax, dword ptr [esp + 4]
        push eax
        lea eax, [ebx + {hdr - here}]
        push eax
        lea eax, [ebx - {here}]
        push eax
        call {0x1000 + cfn}
        add esp, 12
        mov dword ptr [ebx + {evar - here}], eax
        ret
    """

def gen(fn):
    s0 = len(E.FACES); fn(); return ('f', list(E.FACES[s0:]))

def emit_ord(a, t, base):
    """手排的繪製順序（不切面）：('f', 面) / ('s', [..]) / ('x', fn) / ('n', 法向(x,f,z), 點(x,f,z) vu, 先, 後)
    node：眼睛在法向正側 → 先畫「先」再畫「後」；負側相反"""
    k = t[0]
    if k == 'f':
        for f in t[1]:
            for g in E.expand(f): a.emit(face_bytes(g, base))
    elif k == 's':
        for u in t[1]: emit_ord(a, u, base)
    elif k == 'x': t[1]()
    else:
        _, n, p, A, B = t
        n = np.array(n, float); n /= np.linalg.norm(n)
        la, lb, le = a.new('A'), a.new('B'), a.new('E')
        a.node3([int(round(n[0] * 32767)), int(round(n[2] * 32767)), int(round(n[1] * 32767))],
                [-int(round(p[0])), -int(round(p[2])), -int(round(p[1]))], la, lb); a.jmp(le)
        a.label(la); emit_ord(a, A, base); a.ret()
        a.label(lb); emit_ord(a, B, base); a.ret()
        a.label(le)

def _tf(X):
    T = (lambda p: X.pt(p)) if X else (lambda p: p)
    O = (lambda o: X.out(o)) if X else (lambda o: o)
    return T, O

def barrels_ord(D, X=None, base=(0, 0, 0)):
    """砲管各自是凸體；用 x = 兩管中間的平面排序（左→右）"""
    T, O = _tf(X)
    gxs = sorted(D['gx'])
    lists = [gen(lambda g=g: barrel_faces(dict(D, gx=(g,)), X, base)) for g in gxs]
    def tree(i):
        if i == len(gxs) - 1: return lists[i]
        xm = (gxs[i] + gxs[i + 1]) / 2
        return ('n', O((1, 0, 0)), [m(c) for c in T((xm + base[0], base[1], base[2]))], lists[i], tree(i + 1))
    return tree(0)

def house_ord(D, X=None, aa=False):
    h = gen(lambda: prism(X, D['house'], D['roof'], 0, D['h'], G.HAZE, top=0x99))
    if not aa: return h
    def aaf():
        hh = D['h']
        prism(X, oct_plan(0, -3.6, 1.8), oct_plan(0, -3.6, 1.8), hh, hh + 0.9, G.HAZE, top=0x9b)
        T, O = _tf(X)
        q = [T((-0.9, -3.4, hh + 1.1)), T((0.9, -3.4, hh + 1.1)), T((0.9, -1.0, hh + 1.35)), T((-0.9, -1.0, hh + 1.35))]
        pg(q, O((0, 0, 1)), G.STEEL); pg(q, O((0, 0, -1)), G.DARK)
    return ('s', [h, gen(aaf)])

def slope_node(D, X, first, second):
    T, O = _tf(X)
    f0 = D['house'][3][0]; f1 = D['roof'][3][0]
    return ('n', O((0, f0 - f1, D['h'])), [m(c) for c in T((0, f0, 0))], first, second)

def block_ord(a, base, tree):
    n = len(E.V)
    assert n > 0, 'empty 82 vertex block (FA loops 65536 times and crashes)'
    a.emit(struct.pack('<BBHH', 0x82, 0, n, base * 8))
    for v in E.V: a.emit(struct.pack('<hhh', *v))
    emit_ord(a, tree, base)
    return n

def part_blocks(a, D, aa, NH, rng):
    """共用零件（同型砲塔共用：每座的 F0 在 C4 之前寫好自己的航向 / 俯仰）：砲塔房 + 巢狀砲管 C4 + 砲管零件"""
    r = {}
    Lpart, Lbar = a.new('P'), a.new('G')
    a.emit(struct.pack('<3h', *rng)); a.label(Lpart); r['part'] = Lpart
    E.reset()
    tr = (0, int(round(m(D['trun'][1]))), int(round(m(D['trun'][0]))))
    def c4bar(): r['bc4'] = a.c4(tr, (0, 0, 0), Lbar)
    tree = slope_node(D, None, house_ord(D, None, aa), ('x', c4bar))   # 眼睛在前斜面前：先房再砲管
    nH = block_ord(a, NH, tree); a.ret()
    a.emit(struct.pack('<3h', *rng)); a.label(Lbar)
    E.reset()
    nB = block_ord(a, NH + nH, barrels_ord(D)); a.ret()
    r['nv'] = nH + nB
    return r

def mount_blocks(a, T, NH, part):
    """每座：靜止區塊（模型座標）+ C4 區塊（→ 共用零件）"""
    D = T['D']
    piv = (T['x'], T['f'], T['zr'])
    X = Xf(T['stow'], piv)
    r = {}
    E.reset()
    r['static'] = a.here()
    tree = slope_node(D, X, house_ord(D, X, T.get('aa')), barrels_ord(D, X, (0, D['trun'][0], D['trun'][1])))
    nS = block_ord(a, NH, tree); a.ret()
    ALLV.extend(E.V)
    r['c4'] = a.here()
    pos = (int(round(m(piv[0]))), int(round(m(piv[2]))), int(round(m(piv[1]))))
    hs = int(round(T['stow'] * 65536 / 360)) % 65536
    r['tc4'] = a.c4(pos, (hs - 65536 if hs >= 32768 else hs, 0, 0), part['part'])
    a.ret()
    r['bc4'] = part['bc4']
    r['nv'] = max(nS, part['nv'])
    return r


def assemble_wreck(src, dst):
    """殘骸（--static）：沒有 x86，三個 LOD + F2 全在 rel16 範圍內（給 ship_sink 包）"""
    d = open(src, 'rb').read()
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    R0, R1 = E.R0, E.R1
    ALLV.clear()
    hi, NH = lod_blob(2, R0, None)
    hull_allv = list(ALLV)
    p_end_hi = R0 + len(hi)
    P_LOW = p_end_hi + 2                    # 殘骸：中 LOD 也用低 LOD（rel16 範圍要留給 ship_sink 的包裝）
    low, nlow = lod_blob(0, P_LOW, None)
    P_MID, mid, nmid = P_LOW, b'', nlow
    p_f2 = P_LOW + len(low)
    f2 = f2_table(hull_allv)
    region = hi + b'\x1e\x1e' + mid + low + f2
    print(f'殘骸 LOD {len(hi)}/{len(mid)}/{len(low)}，頂點 {NH}/{nmid}/{nlow}，region end {R0 + len(region)}')
    assert NH <= MAXV
    if R0 + len(region) > 32700: sys.exit(f'rel16 範圍不夠：{R0 + len(region)}')
    delta = len(region) - (R1 - R0)
    room = min(s['va'] for s in secs if s['va'] > code['va']) - code['va']
    if len(c) + delta > room:
        grow = (len(c) + delta - room + 0xFFF) // 0x1000 * 0x1000
        d = grow_vas(d, grow)
        pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE')
        c = bytes(d[code['ro']:code['ro'] + code['vs']])
    nc = bytearray(c[:R0] + region + c[R1:])
    def setrel(at, target, end_): struct.pack_into('<h', nc, at, target - end_)
    setrel(0x10, p_f2, 0x12)
    for f, b_, tgt in HDR_LOD(P_LOW, P_MID): setrel(f, tgt, b_)
    nc[0x7e:0x8c] = PICNAME.encode().ljust(14, b'\0')
    set_extents(nc, hull_allv)
    d = E.replace_code(d, bytes(nc), R0, R1, delta)
    assert len(d) < 65536
    open(dst, 'wb').write(d)
    print(f'{dst}: {len(d)} B')
    return dict(size=len(d))


def HDR_LOD(low, mid):
    return ((0x39, 0x3b, low), (0x41, 0x43, mid), (0x45, 0x49, mid), (0x61, 0x63, mid))


def set_extents(nc, allv):
    A = np.array(allv, float)
    lo, hi_ = A.min(0), A.max(0)
    rad = int(math.ceil(np.sqrt((A ** 2).sum(1)).max() * 1.16))
    cen = (lo + hi_) / 2; half = (hi_ - lo) / 2 * 1.2
    hx, hf, hz = (int(half[0]), int(half[1]), int(half[2]))
    struct.pack_into('<hh', nc, 2, rad * 4, rad)
    struct.pack_into('<3h', nc, 8, 2 * hx + 1, 2 * hz + 1, 2 * hf + 1)
    struct.pack_into('<3h', nc, 0x1f, int(cen[0]), int(cen[1]), int(cen[2]))
    struct.pack_into('<3h', nc, 0x2b, hx, hz, hf)


def assemble(src, dst, WL=0):
    d = open(src, 'rb').read()
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    R0, R1 = E.R0, E.R1
    assert c[R0] == 0x82 and c[R1:R1 + 2] == b'\x00\x00' and c[R1 + 2:R1 + 5] == b'\x01\x02\x03'
    STUB, LSTUB = 28, 13
    MS = mounts() if not STATIC_ONLY else []
    AT = [R0]
    def stub_at(k): return AT[0] + STUB * k
    for it in range(3):
        ALLV.clear()
        hi, NH = lod_blob(2, R0, stub_at)
        p_end_hi = R0 + len(hi)
        p_f2 = p_end_hi + 2
        if AT[0] == p_f2 + WL: break
        AT[0] = p_f2 + WL                    # 尾跡（wake_curve）會插在 F2 表前面 WL 位元組，砲塔區塊再插在它後面
    at0 = AT[0]
    hull_allv = list(ALLV)
    WAKE = not STATIC_ONLY
    if WAKE:                                 # 給 wake_curve 分析用的版本：砲塔呼叫先指到 1E（同長度），尾跡插好後再換回
        hi_ph, _ = lod_blob(2, R0, lambda k: p_end_hi)
        assert len(hi_ph) == len(hi)
        ALLV.clear(); ALLV.extend(hull_allv)
    f2 = f2_table(hull_allv)
    region = hi + b'\x1e\x1e' + f2
    print('高 LOD', len(hi), 'F2', len(f2), 'region end', R0 + len(region))
    if R0 + len(region) > 32700: sys.exit(f'rel16 範圍不夠：{R0 + len(region)}')
    # ---- 插入區版面
    MIDS = at0 + STUB * len(MS); LOWS = MIDS + LSTUB
    cfn, cbin = compile_c()
    ulen = len(asm(upd_src(5, 0x4000, 0x5000, 0x6000), 0x1000)) + 4
    UPD = LOWS + LSTUB
    CFN = UPD + ulen
    p = CFN + len(cbin); p += (-p) % 4
    HDR = p; p += 4 * (HN + MN * len(MS))
    EVAR = p; p += 4
    STATE = p; p += 16
    NSLOT = WAKE_NSLOT
    SSZ = 12 + 8 * len(MS)
    SLOTS = p; p += SSZ * NSLOT
    P_MID = p
    mid, nmid = lod_blob(1, P_MID, stub_at)
    P_LOW = P_MID + len(mid)
    low, nlow = lod_blob(0, P_LOW, stub_at)
    BLK0 = P_LOW + len(low)
    NHM = max(NH, nmid)
    a = Asm(BLK0)
    A_ = np.array(hull_allv, float)
    rng = (int(np.abs(A_[:, 0]).max() * 2.4) + 1, int(A_[:, 2].max() * 2.4) + 1, int(np.abs(A_[:, 1]).max() * 2.4) + 1)
    parts = {}
    for T in MS:
        key = (T['kind'], bool(T.get('aa')))
        if key not in parts: parts[key] = part_blocks(a, T['D'], T.get('aa'), NHM, rng)
    info = [mount_blocks(a, T, NHM, parts[(T['kind'], bool(T.get('aa')))]) for T in MS]
    blob_m, relm = a.link(); assert not relm
    for I in info:
        if isinstance(I['bc4'], str): pass
    info = [dict(I, bc4=a.addr(I['bc4']) if isinstance(I['bc4'], str) else I['bc4'], tc4=I['tc4']) for I in info]
    print('砲塔區塊', len(blob_m), BLK0, [I['static'] for I in info], [I['c4'] for I in info])
    nv_max = max([i['nv'] for i in info] or [0])
    print(f'船身 {NH} 頂點（中 {nmid}、低 {nlow}），砲塔最多 {nv_max} → {NHM + nv_max} / {MAXV}')
    assert NHM + nv_max <= MAXV, '頂點太多'
    end = BLK0 + len(blob_m)
    allv = list(ALLV)
    # ---- 第一階段：換掉 WASP 的 LOD 區
    delta = len(region) - (R1 - R0)
    room = min(s['va'] for s in secs if s['va'] > code['va']) - code['va']
    if len(c) + delta > room:
        grow = (len(c) + delta - room + 0xFFF) // 0x1000 * 0x1000
        d = grow_vas(d, grow); print(f'VA +{grow:#x}')
        pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE')
        c = bytes(d[code['ro']:code['ro'] + code['vs']])
    nc = bytearray(c[:R0] + ((hi_ph + region[len(hi):]) if WAKE else region) + c[R1:])
    def setrel(at, target, end_): struct.pack_into('<h', nc, at, target - end_)
    setrel(0x10, p_f2, 0x12)
    # header：C8 0x33 → 0x39（基準 0x3b）低、C8 0x3b → 0x41（0x43）中、A6 0x43 → 0x45（基準 0x49！）中、48 0x5f → 0x61（0x63）中
    for f, b_, tgt in HDR_LOD(LOWS, MIDS):
        setrel(f, R0 if WAKE else tgt, b_)                                   # 有尾跡：先指高 LOD，包好後改包裝的跳躍
    nc[0x7e:0x8c] = PICNAME.encode().ljust(14, b'\0')
    A = np.array(allv, float)
    lo, hi_ = A.min(0), A.max(0)
    rad = int(math.ceil(np.sqrt((A ** 2).sum(1)).max() * 1.16))
    cen = (lo + hi_) / 2; half = (hi_ - lo) / 2 * 1.2
    hx, hf, hz = (int(half[0]), int(half[1]), int(half[2]))
    struct.pack_into('<hh', nc, 2, rad * 4, rad)
    struct.pack_into('<3h', nc, 8, 2 * hx + 1, 2 * hz + 1, 2 * hf + 1)
    struct.pack_into('<3h', nc, 0x1f, int(cen[0]), int(cen[1]), int(cen[2]))
    struct.pack_into('<3h', nc, 0x2b, hx, hz, hf)
    d = E.replace_code(d, bytes(nc), R0, R1, delta)
    if WAKE:
        tmp = dst + '.stage1'
        open(tmp, 'wb').write(d)
        WK.NSLOT = WAKE_NSLOT                                       # 同時追蹤幾艘（省檔案空間：24 → 8）
        A_, U_ = WK.make_atlas()
        d, winfo = WK.build(tmp, U_)
        open(os.path.join(os.path.dirname(os.path.abspath(dst)), '_WAKE.PIC'), 'wb').write(
            WK.write_pic(os.path.join(REPO, 'PIC', '_ARLE.PIC'), A_))
        pe, opt, secs = pe_sections(d); code = secs[0]
        c1 = bytearray(d[code['ro']:code['ro'] + code['vs']])
        wl = 0x12 + struct.unpack_from('<H', c1, 0x10)[0] - p_f2
        if wl != WL:
            print(f'尾跡長度 {wl}（猜 {WL}），重做'); ALLV.clear()
            return assemble(src, dst, wl)
        c1[R0:R0 + len(hi)] = hi                                   # 真正的砲塔呼叫
        for f, b_, tgt in HDR_LOD(LOWS, MIDS):                     # 尾跡包裝（12 尾跡, E2 貼圖, 48 跳）→ 中 / 低 LOD 跳板
            wr = b_ + struct.unpack_from('<h', c1, f)[0]
            assert c1[wr] == 0x12 and c1[wr + 4] == 0xE2 and c1[wr + 20] == 0x48, hex(wr)
            assert wr + 2 + 22 + struct.unpack_from('<h', c1, wr + 22)[0] == R0
            struct.pack_into('<h', c1, wr + 22, tgt - (wr + 24))
        d = bytearray(d); d[code['ro']:code['ro'] + code['vs']] = c1; d = bytes(d)
        print(f'尾跡 {wl} B')
    # ---- 第二階段：插入跳板 + 中低 LOD + x86 + 砲塔區塊（F2 表前）
    pe, opt, secs = pe_sections(d)
    code = secs[0]
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    sig = bytes(c).rfind(SIG)
    assert 0x12 + struct.unpack_from('<H', c, 0x10)[0] == at0
    L = end - at0
    VA = lambda off: 0x1000 + off
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    needva = VA(len(c) + L) - nxt
    g = 0 if needva <= 0 else (needva + 0xFFF) // 0x1000 * 0x1000
    if g:
        d = grow_vas(d, g); print(f'VA +{g:#x}（插入區）')
        pe, opt, secs = pe_sections(d)
        code = secs[0]
        c = bytearray(d[code['ro']:code['ro'] + code['vs']])     # grow_vas 之後重新讀（跳板 IAT，KAGA_1 教訓）
    Hk = find_hooks(c, sig)
    assert Hk['thunk'] is not None
    thunk_va = VA(Hk['thunk'] + L)
    ins = bytearray(); relocs = []
    for k in range(len(MS)):
        at = at0 + STUB * k
        b = bytearray(b'\xF0\x00\x9C\x60\x6A' + bytes([k]) + b'\xE8' + struct.pack('<i', UPD - (at + 11)) + b'\x83\xC4\x04\x61\x9D')
        b += b'\xFF\x35'; relocs.append(at + len(b)); b += struct.pack('<I', VA(EVAR))
        b += b'\x68'; relocs.append(at + len(b)); b += struct.pack('<I', thunk_va)
        b += b'\xC3'
        assert len(b) == STUB
        ins += b
    for at, tgt in ((MIDS, P_MID), (LOWS, P_LOW)):
        b = bytearray(b'\xF0\x00\x68'); relocs.append(at + len(b)); b += struct.pack('<I', VA(tgt))
        b += b'\x68'; relocs.append(at + len(b)); b += struct.pack('<I', thunk_va)
        b += b'\xC3'
        assert len(b) == LSTUB
        ins += b
    upd = asm(upd_src(UPD + 5, CFN + cfn, HDR, EVAR), VA(UPD))
    assert len(upd) <= ulen
    ins += upd + b'\x90' * (ulen - len(upd)) + cbin + bytes(HDR - CFN - len(cbin))
    hdr = [len(MS), NSLOT, SLOTS, STATE, 4, 150000]
    deg = lambda v: int(round(v * 65536 / 360))
    for T, I in zip(MS, info):
        D = T['D']
        stow = deg(T['stow']); stow = stow - 65536 if stow >= 32768 else stow
        row = [int(round(m(T['x']))), int(round(m(T['f']))), int(round(m(T['zr'] + D['trun'][1]))), stow, deg(T['arc']),
               deg(D['trate']), deg(D['erate']), deg(D['elmax']), D['rmax'], I['static'], I['c4'], I['tc4'], I['bc4'],
               D.get('air', 300 if T['kind'] == 0 else 150), D.get('surf', 1 if T['kind'] == 0 else 0), 0]
        assert len(row) == MN
        hdr += row
    ins += struct.pack('<%di' % len(hdr), *hdr)
    ins += bytes(4) + bytes(16) + bytes(SSZ * NSLOT)
    assert at0 + len(ins) == P_MID, (at0 + len(ins), P_MID)
    ins += mid + low + blob_m
    assert at0 + len(ins) == end
    struct.pack_into('<H', c, 0x10, struct.unpack_from('<H', c, 0x10)[0] + L)      # F2 表往後移 L
    out = bytearray(insert_blocks(bytearray(d), pe, secs, code, c, at0, bytes(ins), extra_relocs=[r - at0 for r in relocs]))
    pe3, _, secs3 = pe_sections(out)
    cro = secs3[0]['ro']
    idv = next(s_ for s_ in secs3 if s_['name'] == '.idata')
    cc = out[cro:cro + secs3[0]['vs']]
    for t in range(sig + L, len(cc) - 5):
        if cc[t:t + 2] == b'\xff\x25':
            iat = struct.unpack_from('<I', cc, t + 2)[0]
            assert idv['va'] <= iat < idv['va'] + idv['vs'], ('thunk IAT outside .idata', hex(t), hex(iat))
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B；砲塔 {len(MS)} 座，插入區 {L} B（中 {len(mid)}、低 {len(low)}、砲塔 {len(blob_m)}），at0 {at0:#x}')
    return dict(size=len(out), at0=at0, L=L, MS=[(T['name'], I) for T, I in zip(MS, info)], STATE=STATE, EVAR=EVAR,
                HDR=HDR, SLOTS=SLOTS, thunk_va=thunk_va, STUB=STUB, NH=NHM, MIDS=MIDS, LOWS=LOWS, P_MID=P_MID, P_LOW=P_LOW)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    STATIC_ONLY = '--static' in sys.argv
    if '--teak' in sys.argv: G.TEAK = True
    if len(args) != 2: sys.exit(__doc__)
    if '--wreck' in sys.argv:
        STATIC_ONLY = True; WRECK = True; PICNAME = getattr(G, 'PICNAME_A', '_IOWA_A.PIC')
        info = assemble_wreck(*args)
    else:
        info = assemble(*args)
    import json
    json.dump(info, open(args[1] + '.json', 'w'), indent=1, default=str)
