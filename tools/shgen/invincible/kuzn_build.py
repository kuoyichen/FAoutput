#!/usr/bin/env python3
"""KUZN.SH：庫茲涅佐夫號航艦 Admiral Kuznetsov 063（水線以上），WASP.SH 容器（essex_build 管線，同 INVINC/ELIZ/KAGA）。
Kuoyi 2026-12-07：原本遊戲裡是拿基輔級改的、艦島只是兩片貼圖 → 重做：滑跳甲板（附出唇加力）、
斜角甲板可攔阻降落（一般艦載機也能降）、立體艦島。尺寸與標線見 kuzn_geom.py（三視圖量測）。
碰撞表：斜角降落區 4 條攔阻索（C0 0x12..0x15）、0x18 降落航向 -7.5 度、長跑道起飛點 0x11（3 號位）+ 0x17 起飛航向，
滑跳甲板 24 級等高 0x10 盒 + inv_skijump F0（上坡抬頭 + 唇口前向上 80 fps，ELIZ_8 的做法），唇口離碰撞外框 200。
用法：python3 kuzn_build.py WASP.SH KUZN.SH"""
import sys, os, struct, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inv_build as IB                      # 借 import_va / add_relocs（它會改 E.poly，下面還原）
import essex_build as E
import kuzn_pic as P
import kuzn_geom as G
import inv_skijump
E.poly = IB._poly0
E.TILES = P.TILES
poly, box, frustum, tquad, rect_xy = E.poly, E.box, E.frustum, E.tquad, E.rect_xy
from kuzn_geom import ZD, ZB, ZW, ZK, ZQ, F_AFT, F_FWD, R_F0, R_F1, R_H, F_BOW, ramp_z, w_bow, OUT, edge_x

GREY = [0x94, 0x96, 0x98, 0x9a]
DARK = [0x9b, 0x9c, 0x9d, 0x9e]
WHITE = [0x91, 0x92, 0x93, 0x94]
BLACK = 0x9f
DC = 0x48                                    # 沒貼圖的甲板色（同 INVINC）

# ---------------------------------------------------------------- 船身外形
STEM = [(ZB, 319), (0, 320), (8, 325), (16, 336), (24, 345), (ZQ, 355), (41, 365), (ZD + R_H, F_FWD)]
def stem(z): return float(np.interp(z, [p[0] for p in STEM], [p[1] for p in STEM]))
W_LOW = [(160, 38), (225, 32), (270, 22), (300, 10), (319, 0)]
W_WL = [(160, 42), (225, 38), (270, 30), (300, 18), (321, 0)]
W_MID = [(160, 48), (225, 42), (294, 34), (330, 20), (355, 0)]
def wi(tab, f, mid): return mid if f <= tab[0][0] else float(np.interp(f, [p[0] for p in tab], [p[1] for p in tab]))
W_AFT = (26, 34, 44)                         # 艉板半寬（船底、水線、頂）

def zs(f):
    """外伸部（舷側甲板）下緣：中段 ZK，艏部往上接到甲板邊（F_BOW 之後船身直接頂到甲板）"""
    if f <= 160: return ZK
    return ZK + (ZD - ZK) * min(1.0, (f - 160) / (F_BOW - 160))

def ztop(f): return zs(f) if f < F_BOW else ramp_z(f)

def wtop(f):
    if f >= F_BOW: return w_bow(f)
    if f > 160: return 48 + (42 - 48) * (f - 160) / (F_BOW - 160)
    if f < -250: return 48 + (W_AFT[2] - 48) * (-250 - f) / (-250 - F_AFT)
    return 48.0

def levels(f):
    zt = ztop(f)
    lo, wl = wi(W_LOW, f, 38), wi(W_WL, f, 42)
    if f < -250:
        t = (-250 - f) / (-250 - F_AFT); lo = 38 + (W_AFT[0] - 38) * t; wl = 42 + (W_AFT[1] - 42) * t
    return [(ZB, lo), (ZW, wl), (min(ZQ, zt), wi(W_MID, f, 48) if zt > ZQ else wtop(f)), (zt, wtop(f))]


def hull(detail):
    if detail >= 2: ST = [F_AFT, -330, -250, -120, 20, 160, 190, F_BOW, 250, 270, 295, 320, 340, 355, 368, 'S']
    elif detail == 1: ST = [F_AFT, -250, 160, F_BOW, 295, 340, 'S']
    else: ST = [F_AFT, 160, F_BOW, 320, 'S']
    def Pt(i, k, s):
        f = ST[i]
        if f == 'S':
            if k == 3: return (s * w_bow(F_FWD), F_FWD, ramp_z(F_FWD))
            z = [ZB, ZW, ZQ][k]; return (0, stem(z), z)
        z, w = levels(f)[k]
        if detail == 0 and k == 3 and f < F_BOW: z = ZD
        if w <= 0.01 or f >= stem(z): return (0, min(f, stem(z)), z)
        return (s * w, f, z)
    KL = [0, 1, 2, 3] if detail >= 2 else [0, 2, 3] if detail == 1 else [0, 3]
    for s in (-1, 1):
        for i in range(len(ST) - 1):
            for k, k2 in zip(KL[:-1], KL[1:]):
                q = [Pt(i, k, s), Pt(i + 1, k, s), Pt(i + 1, k2, s), Pt(i, k2, s)]
                fa, fb = q[0][1], q[1][1]
                hi = max(p[2] for p in q)
                if detail >= 2 and abs(fb - fa) > 3:
                    if k == 1 and ST[i] in (270, 295):      # 舷號 063（左舷 u 反向，從外面看都是正字）
                        a0, a1 = (270, 320) if s > 0 else (320, 270)
                        tquad(q, (s, 0, 0), 'HULLN', 1, a0, a1, 2, ZQ, ZW, tcol=0x96)
                    elif hi <= ZQ + 0.5: tquad(q, (s, 0, 0), 'HULLL', 1, fa, fb, 2, ZQ, ZB, tcol=0x96)
                    else: tquad(q, (s, 0.1, 0), 'WALL', 1, fa, fb, 2, ZD + R_H, ZQ, tcol=0x96)
                else: poly(q, (s, 0.2, 0), GREY)
    for k, k2 in zip(KL[:-1], KL[1:]):                   # 艉板
        q = [Pt(0, k, -1), Pt(0, k, 1), Pt(0, k2, 1), Pt(0, k2, -1)]
        if detail >= 2: tquad(q, (0, -1, 0), 'HULLL', 0, -48, 48, 2, ZQ, ZB, tcol=0x96)
        else: poly(q, (0, -1, 0), GREY)
    n = len(ST) - 1                                      # 艏端（滑跳甲板唇口下的三角面）
    poly([Pt(n, KL[-2], 1), Pt(n, 3, 1), Pt(n, 3, -1)], (0, 1, 0.3), GREY)


# ---------------------------------------------------------------- 外伸部下緣 + 舷側
def breakpoints(detail):
    fs = {p[1] for p in OUT if p[1] <= F_BOW + 0.01}
    if detail >= 2: fs |= {-330, -250, -120, 20, 160, 190}
    elif detail == 1: fs |= {-250, 160}
    else: fs |= {160}
    return sorted(fs)

def sponsons(detail):
    fs = breakpoints(detail)
    for s in (-1, 1):
        for fa, fb in zip(fs[:-1], fs[1:]):
            wa, wb = wtop(fa), wtop(fb)
            ea, eb = edge_x(fa, s), edge_x(fb, s)
            if s * ea <= wa + 0.3 and s * eb <= wb + 0.3: continue
            q = [(s * wa, fa, zs(fa)), (ea, fa, zs(fa)), (eb, fb, zs(fb)), (s * wb, fb, zs(fb))]
            poly(q, (0, 0, -1), col=0x9a)
    for a, b in zip(OUT, OUT[1:] + OUT[:1]):             # 舷側（甲板邊 zs..ZD），F_BOW 之前
        if a[1] >= F_BOW - 0.01 and b[1] >= F_BOW - 0.01: continue
        if a[1] == b[1]: pts = [a, b]
        else:
            cut = sorted(set([a[1], b[1]] + [f for f in fs if min(a[1], b[1]) < f < max(a[1], b[1])]))
            if a[1] > b[1]: cut = cut[::-1]
            pts = [(a[0] + (b[0] - a[0]) * (f - a[1]) / (b[1] - a[1]), f) for f in cut]
        n = (b[1] - a[1], -(b[0] - a[0]), 0)
        for (xa, fa), (xb, fb) in zip(pts[:-1], pts[1:]):
            q = [(xa, fa, zs(fa)), (xb, fb, zs(fb)), (xb, fb, ZD), (xa, fa, ZD)]
            L = math.hypot(xb - xa, fb - fa)
            if detail >= 2 and L > 3:
                ax = 1 if abs(fb - fa) >= abs(xb - xa) else 0
                tquad(q, n, 'WALL', ax, q[0][ax], q[1][ax], 2, ZD, ZK, tcol=0x96)
            else: poly(q, n, GREY)


# ---------------------------------------------------------------- 飛行甲板 + 滑跳甲板（整片一張甲板圖）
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

UVD = lambda p: (P.u_of(p[1]), P.v_of(p[0]))

def flight_deck(detail):
    if detail >= 2: cs = [F_AFT, -330, -280, -230, -180, -130, -80, -30, 20, 70, 117, 160, F_BOW, R_F0]
    elif detail == 1: cs = [F_AFT, -180, 20, 117, R_F0]
    else: cs = [F_AFT, 117, R_F0]
    for fa, fb in zip(cs[:-1], cs[1:]):
        Pg = clip(clip(OUT, 1, fa, True), 1, fb, False)
        if len(Pg) < 3: continue
        p3 = [(x, f, ZD) for x, f in Pg]
        if detail >= 2: poly(p3, (0, 0, 1), uv=UVD, tcol=DC)
        else: poly(p3, (0, 0, 1), col=DC)
    fs = [R_F0, 270, 294, 315, 335, 352, 366, F_FWD] if detail >= 2 else [R_F0, 294, 340, F_FWD]
    for a, b in zip(fs[:-1], fs[1:]):
        za, zb = ramp_z(a), ramp_z(b); wa, wb = w_bow(a), w_bow(b)
        q = [(-wa, a, za), (wa, a, za), (wb, b, zb), (-wb, b, zb)]
        n = (0, -(zb - za), b - a)
        if detail >= 2: poly(q, n, uv=UVD, tcol=DC)
        else: poly(q, n, col=DC)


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

def octagon(cx, cy, r, rot=math.pi / 8):
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.arange(8) * math.pi / 4 + rot]

def dome(x, f, z, r, h):
    o0, o1 = octagon(x, f, r), octagon(x, f, r * .5)
    frustum(o0, o0, z, z + h * .6, WHITE)
    frustum(o0, o1, z + h * .6, z + h, WHITE)

def funnel(bot, top, z0, z1):
    frustum(bot, top, z0, z1, GREY, skip_top=True)
    poly([(p[0], p[1], z1) for p in top], (0, 0, 1), col=BLACK)

def mars(c, z, r, normal):
    """Mars-Passat 八角形相位陣列：貼在艦島面外 0.6 vu 的八角形（normal = (nx, nf)）"""
    nx, nf = normal
    u0, u1, v0, v1 = P.TILES['MARS']
    pts = []
    for a in np.arange(8) * math.pi / 4 + math.pi / 8:
        h, v = r * math.cos(a), r * math.sin(a)
        if nx: pts.append((c[0] + nx * 0.6, c[1] - nx * h, z + v))
        else: pts.append((c[0] + nf * h, c[1] + nf * 0.6, z + v))
    def uv(p):
        h = (c[1] - p[1]) * nx if nx else (p[0] - c[0]) * nf
        return (u0 + (h + r) * (u1 - u0) / (2 * r), v0 + (z + r - p[2]) * (v1 - v0) / (2 * r))
    poly(pts, (nx, nf, 0), uv=uv, tcol=0x9c)

IX0, IX1, IF0, IF1 = 44, 90, -172, 13          # 艦島下層（俯視 px 163..297 / py 262..296）

def island(detail):
    hi = detail >= 2
    T = lambda t: t if hi else None
    isl_block(IX0, IX1, IF0, IF1, ZD, ZD + 30, T('ISL'), c=5)                     # 下層（3 層甲板）
    box(81, IX1, IF0 + 5, IF1 - 5, ZK, ZD, GREY, skip=('t', 'l'))                 # 伸出甲板邊的部分的下面
    isl_block(50, 85, -152, -17, ZD + 30, ZD + 52, T('ISLU'))               # 上層
    isl_block(51, 84, -150, -19, ZD + 52, ZD + 62, T('BRIDGE'), T('BRIDGE'))  # 艦橋（四周玻璃窗）
    isl_block(56, 80, -100, -45, ZD + 62, ZD + 66, T('ISL2'))                    # 塔基平台
    TW = octagon(67.5, -67, 9.5)
    uvs = {}
    if hi:
        for k in range(8):
            a, b = TW[k], TW[(k + 1) % 8]
            ax = 1 if abs(b[1] - a[1]) >= abs(b[0] - a[0]) else 0
            uvs[k] = ('TOWER', ax, a[ax], b[ax], 2, ZD + 86, ZD + 66)
    frustum(TW, octagon(67.5, -67, 8.5), ZD + 66, ZD + 86, GREY, uvs=uvs)        # 主塔
    box(65, 70, -69, -65, ZD + 86, ZD + 89, GREY, skip=('b',))
    box(58, 77, -70, -64, ZD + 89, ZD + 97, DARK, skip=())                        # Fregat（Top Plate）雷達
    frustum(rect_xy(66.5, 68.5, -68, -66), rect_xy(67.2, 67.8, -67.3, -66.7), ZD + 97, ZD + 106, GREY)  # 桅頂
    funnel(rect_xy(57, 75, -121, -98, 3), rect_xy(59, 73, -119, -100, 2), ZD + 62, ZD + 72)  # 煙囪
    if hi:
        r = 8.5; zc = ZD + 41
        mars((85, -135), zc, r, (1, 0)); mars((50, -135), zc, r, (-1, 0))         # 左右舷（後段，側視圖白色方板）
        mars((67.5, -17 + 0.01), zc, r, (0, 1)); mars((67.5, -152), zc, r, (0, -1))  # 前、後
        dome(75, -50, ZD + 66, 3.5, 5)                                            # 衛星通訊天線罩
        S = np.array([67.5, -93.0, ZD + 64.0]); D = np.array([67.5, -72.0, ZD + 90.0])
        E.barrel(S, (D - S) / np.linalg.norm(D - S), float(np.linalg.norm(D - S)), 1.6)   # 斜撐桅（側視圖）
        box(58, 77, -68, -66, ZD + 80, ZD + 81.5, GREY, skip=('b',))              # 塔上橫桁

def island_low(detail):
    box(IX0, IX1, IF0, IF1, ZD, ZD + 30, GREY, skip=('b',))
    box(50, 85, -152, -17, ZD + 30, ZD + 62, GREY, skip=('b',))
    if detail >= 1:
        box(59, 76, -75, -59, ZD + 62, ZD + 86, GREY, skip=('b',))
        box(58, 77, -70, -64, ZD + 86, ZD + 97, DARK, skip=('b',))
        box(57, 75, -121, -98, ZD + 62, ZD + 72, GREY, skip=('b',), cols={'t': BLACK})


# ---------------------------------------------------------------- 卡什坦（Kashtan）近迫武器 x4（舷外平台）
KASHTAN = [(-1, 150), (1, 100), (-1, -315), (1, -300)]
def kashtan_pos(s, f): return edge_x(f, s) + s * 4.5, f

def weapons(detail):
    for s, f in KASHTAN:
        x0 = edge_x(f, s)
        box(min(x0, x0 + s * 9), max(x0, x0 + s * 9), f - 5, f + 5, ZD - 7, ZD - 5, GREY, cols={'b': 0x9a},
            skip=('r',) if s < 0 else ('l',))
        xc = x0 + s * 4.5; zb = ZD - 5
        d = 1 if f > 0 else -1                           # 砲口朝前 / 後
        box(xc - 3, xc + 3, f - 3, f + 3, zb, zb + 4, GREY, skip=('b',))               # 砲塔 + 9M311 飛彈箱
        E.barrel(np.array([xc, f + d * 2.4, zb + 2.6]), np.array([0, d * 0.97, 0.24]), 4.5, 1.6)   # 雙 30 mm 六管機砲


def build(detail):
    E.reset()
    hull(detail)
    if detail >= 1: sponsons(detail)
    flight_deck(detail)
    if detail >= 2: island(2); weapons(2)
    else: island_low(detail)
    return list(E.V), list(E.FACES)
E.build = build


# ---------------------------------------------------------------- 碰撞表
DT = ZD * 4
RH4 = R_H * 4
NSTEP = 24
TO = G.TO_LONG                                       # 長跑道起飛線（3 號位 → 艦艏中央）
def f2_table(allv):
    allv = np.array(allv, float)
    rad = int(np.sqrt((allv[:, :2] ** 2).sum(1)).max() * 4) + 8
    xs = int(np.abs(allv[:, 0]).max() * 4) + 1
    zt = int(allv[:, 2].max() * 4)
    fa, fb = int(allv[:, 1].min() * 4), int(allv[:, 1].max() * 4)
    R = []
    Pt = lambda i, *b: R.append(struct.pack('<BB6h', 0xC0, i, *b))
    Bx = lambda i, *b: R.append(struct.pack('<BB6h', 0x80, i, *b))
    # 攔阻索（同 NIMZ/KUZN：0x12 最後一條 … 0x15 最前一條），橫跨斜角降落區（中線 ±45 vu）、甲板 +4..+48、前後 ±40
    for i, fw in zip((0x12, 0x13, 0x14, 0x15), G.WIRES):
        xc = G.lc(fw) * 4
        Pt(i, int(xc - 180), int(xc + 180), DT + 4, DT + 48, int(fw * 4 - 40), int(fw * 4 + 40))
    (f0, x0), (f1, x1) = TO
    Pt(0x11, int(x0 * 4) - 2, int(x0 * 4) + 2, DT, DT, int(f0 * 4) - 4, int(f0 * 4) + 4)     # 起飛點（3 號位）
    hd = math.atan2(x1 - x0, f1 - f0)
    Pt(0x17, int(round(math.degrees(hd) * 182)), 0, 0, 0, 0, 0)                          # 起飛航向（偏右舷 5 度）
    Pt(0x18, int(round(-G.LANG * 182)), 0, 0, 0, 0, 0)                                  # 降落航向（斜角甲板偏左 7.5 度）
    fd = 600.0                                                                         # 起飛方向點（艦艏前方，起飛線延長）
    xd = x0 + (x1 - x0) * (fd - f0) / (f1 - f0)
    Pt(0x23, int(xd * 4), int(xd * 4), DT, DT, int(fd * 4), int(fd * 4))
    for i, f in zip(range(0x19, 0x1e), (100, 220, 340, 460, 580)): Pt(i, 236, 244, DT, DT + 12, f, f + 8)          # 艦島前右舷
    for i, f in zip(range(0x22, 0x1d, -1), (-1280, -1180, -1080, -980, -880)): Pt(i, 236, 244, DT, DT + 12, f, f + 8)  # 艦島後右舷
    Bx(0x10, -55 * 4, 81 * 4, 0, DT, -1480, -1120)                     # 艉段
    Bx(0x10, -90 * 4, 81 * 4, 0, DT, -1120, 468)                       # 斜角甲板段
    Bx(0x10, -58 * 4, 63 * 4, 0, DT, 468, int(F_BOW * 4))              # 前段
    Bx(0x10, -42 * 4, 42 * 4, 0, DT, int(F_BOW * 4), int(R_F0 * 4))
    Bx(0x0F, -45 * 4, 58 * 4, 60, DT, F_AFT * 4, -1480)                # 艉端
    W4 = 40 * 4
    for k in range(NSTEP):                                             # 滑跳甲板：等高 24 級
        a = R_F0 + (R_F1 - R_F0) * math.sqrt(k / NSTEP); b = R_F0 + (R_F1 - R_F0) * math.sqrt((k + 1) / NSTEP)
        top = DT + max(1, int(round(RH4 * (k + 0.5) / NSTEP)))
        Bx(0x10, -W4, W4, 0, top, int(round(a * 4)), int(round(b * 4)))
    fb += 200; rad += 200                                              # ELIZ_5 教訓：唇口不能貼在碰撞外框上
    hdr = struct.pack('<I6h', rad * 256, -xs, xs, 0, zt, fa, fb)
    return hdr + b''.join(R)


SKI = dict(deck_h=DT, kmax=int(RH4) + 1, H=RH4, L=(R_F1 - R_F0) * 4, sh=1, rng=0x68000,
           vz=80, lipk=int(RH4) - 11)                                  # ELIZ_8：唇口前最後幾階向上 80 fps

def main(src, dst):
    E.TEXFL = 0x854   # Kuoyi 2026-12-21 (ESSEX_11/KUZN_2 '很成功'): every carrier we build uses CVN68's perspective-corrected texture flag 0x854
    d = open(src, 'rb').read()
    pe, opt, secs = E.pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    R0, R1 = E.R0, E.R1
    assert c[R0] == 0x82 and c[R1:R1 + 2] == b'\x00\x00' and c[R1 + 2:R1 + 5] == b'\x01\x02\x03'
    f0, _, _ = inv_skijump.f0_block(R0, 0x1000, 0, **SKI)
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
    nc[0x7e:0x8c] = b'_KUZN.PIC'.ljust(14, b'\0')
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
    out = IB.add_relocs(out, f0_rel); print('滑跳甲板 F0', len(f0), 'B, reloc', [hex(x) for x in f0_rel])
    if len(out) >= 65536: sys.exit('SH 超過 64KB')
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B；半徑 {rad}，中心 {cen.astype(int)}，半寬 {hx},{hz},{hf}')


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
