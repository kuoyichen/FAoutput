"""（v1 規格，飛龍 hiry.py 沿用；蒼龍 v2 見 sory.py）
IJN Soryu 蒼龍（1942），Kuoyi 的三視圖（562x250，艦艏朝右，平面圖右舷在下）。
量法：平面圖飛行甲板 x 28.75..502.5 px = 216.9 m → K = 1.1446 vu/px，f = (px - 265.6)·K，x = (py - 155)·K；
側視圖（上，右舷）和平面圖同一個 px 刻度：z = (76.7 - py)·K（水線 y 76.7）。全長 227.5 m、寬 21.3 m。
甲板：中段木甲板、前後兩端灰色鋼板、艉紅白條紋、艉部識別假名、降落圓圈（Kuoyi 圈起來的）、艦艏白框日之丸、艦艏放射線；
甲板標記用參考平面圖取樣（cv_pic.sampled）。右舷前方小艦島、右舷兩支下彎煙囪、6 座 12.7 cm 連裝、25 mm 機銃。"""
import numpy as np
from ships import _ref

NAME, NT_NAME = 'SORY', 'Soryu'
NT_LONG = 'Soryu Class CV'
SEED = 17
REF = 'SORY.png'
def ref_img(): return _ref.load(REF)
K = 1.1446
def plan_px(f, x): return (f / K + 265.6, 155 + x / K)
def OV_SIDE(p): return (p[1] / K + 265.6, 76.7 - p[2] / K)
def OV_PLAN(p): return plan_px(p[1], p[0])

ZB, ZQ, ZF, ZDB, ZD = -2, 13, 15, 29.5, 31.5
F_AFT, F_FWD = -271.1, 271.2
F_HAFT, F_HFWD = -216, 237.7
HB = 26.6
STEM = [(-2, 284.5), (0, 285.4), (8, 288), (15, 291.2)]
STERN = [(-2, -275), (0, -275.4), (13, -277)]
BOW_F, AFT_F = 150, -180
BOW0 = ([150, 200, 240, 265, 280, 285.4], [HB, 23, 17, 10, 4, 0])
BOW1 = ([150, 200, 240, 265, 280, 291.2], [HB, 25.5, 21, 14, 7, 0])
AFT0 = ([-275.4, -268, -250, -220, -180], [0, 8, 16, 23, HB])
AFT1 = ([-277, -272, -255, -225, -200, -180], [0, 10, 18, 24, 26, HB])
ST_HI = [-277, -272, -262, -250, -235, -216, -200, -180, 245, 258, 268, 276, 283, 289]
ST_MID = [-272, -250, -216, -180, 0, 150, 237.7, 268]
ST_LOW = [-272, -216, 0, 237.7, 268]
PILLARS = [(-245, 15, ZQ), (255, 12, ZF)]

FA_ = -252.6
PORT = [(F_AFT, -30), (FA_, -32.9), (145, -32.9), (F_FWD, -27.2)]
STBD = [(F_AFT, 28.6), (FA_, 32.9), (145, 32.9), (F_FWD, 22.9)]

DECK_X0, DECK_X1 = -34.0, 34.0
WIRES = [-128, -114, -100, -86, -72]
F_WOOD0, F_WOOD1 = -211, 133.8
FEAT = [(F_AFT, FA_, 'STRIPE', None), (FA_, F_WOOD0, 'AFTS', None), (-196.7, -136, 'ELA', None),
        (-57.9, -30.7, 'ELEV', -44.3), (82.3, 110.9, 'ELEV', 96.6), (182, 235, 'HINO', None), (235, F_FWD, 'BOWL', None)]
SPAN_TILES = ('ELEV', 'STRIPE', 'AFTS', 'ELA', 'HINO', 'BOWL')
TILE_SPAN = {}
HALF = [('STRIPE', 32), ('AFTS', 64), ('ELA', 64), ('HINO', 64), ('BOWL', 32)]
ELEV_X, ELEVF_X = (-15, 17), (-15, 17)
WIRE_SPAN = (-27, 27)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x5b] * 8 + [0x5c, 0x5a]
SEAM, SEAM2, XSTRIP = 0x5c, 0x5c, 0
LINES = [(0, 'solid'), (-20.6, 'dash'), (21.5, 'dash')]
LINE_C = 0x91
STEEL = 0x4c
C_DECK, C_DECK2, C_UNDER = 0x5b, 0x4c, 0x4a
C_HULL, C_RED, C_BOOT = 0x4c, 0x7f, 0x9f
C_UP, C_UPL, C_UPD = 0x4c, 0x4e, 0x4b
C_MID = 0x4c
C_ELEV, C_BOWPLATE = 0x4c, 0x4c
TILE_COL = {'STRIPE': 0x91, 'AFTS': STEEL, 'HINO': STEEL, 'BOWL': STEEL, 'ELEVF': STEEL}
RAMPS = {'HULL': [0x4e, 0x4c, 0x4b, 0x4a], 'UPPER': [0x4e, 0x4c, 0x4b, 0x4a]}

def fill_tile(f): return 'WOOD' if F_WOOD0 <= f <= F_WOOD1 else 'ELEVF'
def deck_col(f): return C_DECK if F_WOOD0 <= f <= F_WOOD1 else STEEL

# 參考圖顏色分類 → 動作
CL = [((155, 130, 65), 'wood'), ((95, 125, 132), STEEL), ((235, 235, 235), 0x91), ((170, 40, 40), 0xa1),
      ((45, 60, 60), 0x9e), ((215, 195, 120), 'wood')]
CL_STEEL = [((155, 130, 65), STEEL), ((95, 125, 132), STEEL), ((235, 235, 235), 0x91), ((170, 40, 40), 0xa1),
            ((215, 195, 120), 0x91)]
CL_NORED = [c for c in CL if c[1] != 0xa1] + [((200, 40, 40), 'wood')]      # Kuoyi 的紅色註記圈不能取樣進去

def steel_tile(P, w, h, rng):
    a = np.full((h, w), STEEL, np.uint8)
    for u in range(0, w, 16): a[:, u] = 0x4b
    for X, kind in LINES:
        v = int(round(P.xv(X) * h / 128))
        for u in range(w):
            if kind == 'solid' or (u % 16) < 9: a[v, u] = LINE_C
    return a

def half_tile(P, name, w, rng):
    if name == 'STRIPE': return P.stripe(w)
    if name == 'AFTS': return P.sampled(w, 64, FA_, F_WOOD0, plan_px, CL_NORED, rng, base=STEEL)
    if name == 'ELA': return P.sampled(w, 64, -196.7, -136, plan_px, CL_NORED, rng)
    if name == 'HINO': return P.sampled(w, 64, 182, 235, plan_px, CL_STEEL, rng, base=STEEL, xlim=20)
    if name == 'BOWL': return P.sampled(w, 64, 235, F_FWD, plan_px, CL_STEEL, rng, base=STEEL, xlim=18)

def post_pic(P, img, rng):
    u0, u1, v0, v1 = P.TILES['ELEVF']                 # ELEVF 格拿來當前後鋼板甲板
    img[v0:v1 + 1, u0:u1 + 1] = steel_tile(P, 64, 128, rng)


# ---------------------------------------------------------------- 艦島、煙囪、砲、機銃
GUNS = [(-33, -150), (-33, -112), (-31, 152), (33, -150), (33, -112), (31, 178)]
AA = [(-36, -60), (-36, 30), (-35, 100), (36, -200), (37, 125), (0, 262)]
MASTS = [(-34, -198), (-34, -190), (-34, -60), (-34, -48)]

def funnels(B, detail):
    for f0, f1 in ((-8, 18), (25, 53)):
        a = [(HB, f0, 15), (HB, f1, 15), (HB, f1, 24), (HB, f0, 24)]
        b = [(39, f0 + 1, 12), (39, f1 - 1, 12), (39, f1 - 1, 20), (39, f0 + 1, 20)]
        for k in range(4):
            q = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
            m = (np.array(a[k]) + a[(k + 1) % 4]) / 2 - np.mean(np.array(a), 0)
            B.poly(q, (m[0], m[1], m[2]), B.ramp('UPPER'))
        if detail >= 2:
            u0, u1, v0, v1 = B.P_.TILES['MOUTH']
            B.poly(b, (1, 0, -0.2), uv=lambda p, f0=f0, f1=f1: (u0 + (p[1] - f0 - 1) * (u1 - u0) / (f1 - f0 - 2), v0 + (20 - p[2]) * (v1 - v0) / 8), tcol=0x9f)
        else: B.poly(b, (1, 0, -0.2), col=0x9f)

def extras(B, detail):
    hi = detail >= 2
    # 艦島（右舷前，伸出甲板邊）
    if hi:
        B.box(32.9, 40, 82, 116, 27, ZD, B.ramp('UPPER'), skip=('l', 't'), cols={'b': C_UNDER})
        B.poly([(32.9, 82, ZD), (40, 82, ZD), (40, 116, ZD), (32.9, 116, ZD)], (0, 0, 1), col=C_DECK2)
    if detail == 0:
        B.box(28, 39, 86, 112, ZD, 50, B.ramp('UPPER'), skip=('b',)); return
    B.blk(28, 39, 86, 112, ZD, 41, 'ISL' if hi else None, c=2 if hi else 0)
    B.blk(29, 38, 89, 110, 41, 47, 'BRIDGE' if hi else None, c=2 if hi else 0)
    if hi:
        B.blk(30, 37, 93, 107, 47, 52, 'ISL2')
        B.box(31, 36, 95, 104, 52, 57, B.ramp('UPPER'), cols={'b': C_UNDER})        # 射控
        B.mast(33, 85, ZD, 70, 1.2)                                                  # 主桅
        B.box(29, 38, 84.5, 85.5, 63, 64, B.ramp('UPPER'))
    funnels(B, detail)
    if hi:
        for x, f in GUNS: B.gun(x, f, 25, detail, r=5.5, L=5.5)
        for x, f in AA: B.aa(x, f, 28 if abs(x) > 1 else ZF, detail)
        for x, f in MASTS: B.mast(x, f, ZD, 50, 0.9)


# ---------------------------------------------------------------- F2（世界單位 = vu*4）
WIRE_X = (-100, 100)
F2_WIRES = [-512, -456, -400, -344]
F2_TAKEOFF = (-32, 240)
F2_PARK = [(92, -960), (92, -860), (92, -760), (92, -660), (92, -560), (56, 900), (56, 800), (56, 700), (56, 600), (56, 500)]

def F2_BOXES(B, DT):
    return [(0x10, -131, 131, 0, DT, int(FA_ * 4), 580),
            (0x10, -112, 96, 0, DT, 580, int(F_FWD * 4)),
            (0x0F, -120, 114, 100, DT, int(F_AFT * 4), int(FA_ * 4))]

# NT：6 座 12.7 cm 連裝（KS19，hp0 = 唯一主武器 $8），25 mm 三連裝（M1939 / 20MM_4）
P_, S_ = 49140, 16380
NT_HP = [('$8', 132, 100, -600, S_, 'KS19.JT', '12.7cm twin stbd aft 1 (primary)'),
         ('$a', 132, 100, -448, S_, 'KS19.JT', '12.7cm twin stbd aft 2'),
         ('$a', 124, 100, 712, S_, 'KS19.JT', '12.7cm twin stbd fwd'),
         ('$a', -132, 100, -600, P_, 'KS19.JT', '12.7cm twin port aft 1'),
         ('$a', -132, 100, -448, P_, 'KS19.JT', '12.7cm twin port aft 2'),
         ('$a', -124, 100, 608, P_, 'KS19.JT', '12.7cm twin port fwd'),
         ('$a', -144, 112, -240, P_, 'M1939.JT', '25mm triple port'),
         ('$a', -144, 112, 120, P_, '20MM_4.JT', '25mm triple port fwd'),
         ('$a', -140, 112, 400, P_, 'M1939.JT', '25mm triple port bow'),
         ('$a', 144, 112, -800, S_, 'M1939.JT', '25mm triple stbd aft'),
         ('$a', 148, 112, 500, S_, '20MM_4.JT', '25mm triple stbd fwd'),
         ('$a', 0, 60, 1048, 0, 'M1939.JT', '25mm triple bow'),
         ('$a', 128, 112, -200, S_, '20MM_4.JT', '25mm triple stbd')]
NT_EYE = (134, 216, 392)
