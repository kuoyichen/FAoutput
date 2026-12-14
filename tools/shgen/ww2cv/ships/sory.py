"""IJN Soryu 蒼龍（1942）v2，Kuoyi 的第二張三視圖（原檔名 RYUJO.jpg，800x477，存為 ref/SORY2.png）：
甲板「サ」、右舷艦島、三座升降機。平面圖艦艏朝右、右舷在下；下側視 = 右舷（艦艏朝右），上側視 = 左舷。
量法：飛行甲板 px 14..773 = 216.9 m → 0.2858 m/px → K = 0.7145 vu/px；f = (px - 400.5)·K，x = (py - 403)·K；
右舷側視水線 y 252.5：z = (252.5 - py)·K → 飛行甲板 z 33.9、船身 z 13.4。全長 227.5 m、寬 21.3 m。
甲板：中段木甲板、前後灰鋼板、艉紅白條紋、艉部「サ」、艉升降機外的降落圓圈、艦艏白框日之丸、艦艏線條（取樣自平面圖）。
（v1 用第一張圖，規格凍結在 sory1.py 給飛龍沿用。）"""
import numpy as np
from ships import _ref

NAME, NT_NAME = 'SORY', 'Soryu'
NT_LONG = 'Soryu Class CV'
SEED = 17
REF = 'SORY2.png'
def ref_img(): return _ref.load(REF)
K = 0.7145
def plan_px(f, x): return (f / K + 400.5, 403 + x / K)
def OV_SIDE(p): return (p[1] / K + 400.5, 252.5 - p[2] / K)
def OV_SIDE2(p): return (400.5 - p[1] / K, 104 - p[2] / K)      # 上側視 = 左舷（艦艏朝左）
def OV_PLAN(p): return plan_px(p[1], p[0])

ZB, ZQ, ZF, ZDB, ZD = -2, 13.4, 15, 31.9, 33.9
F_AFT, F_FWD = -276.2, 266.1
F_HAFT, F_HFWD = -225, 230
HB = 26.6
STEM = [(-2, 275.5), (0, 276.5), (8, 279.5), (15, 283.6)]
STERN = [(-2, -281), (0, -281.7), (13.4, -285)]
BOW_F, AFT_F = 150, -180
BOW0 = ([150, 200, 240, 260, 272, 276.5], [HB, 23, 17, 11, 5, 0])
BOW1 = ([150, 200, 240, 262, 276, 283.6], [HB, 25.5, 21, 15, 7, 0])
AFT0 = ([-281.7, -274, -255, -225, -180], [0, 8, 16, 23, HB])
AFT1 = ([-285, -279, -260, -230, -205, -180], [0, 10, 18, 24, 26, HB])
ST_HI = [-285, -279, -268, -255, -240, -225, -205, -180, 245, 258, 268, 276, 283]
ST_MID = [-279, -255, -225, -180, 0, 150, 230, 268]
ST_LOW = [-279, -225, 0, 230, 268]
PILLARS = [(-250, 15, ZQ), (248, 12, ZF)]

FA_ = -257.6
PORT = [(F_AFT, -30), (FA_, -32.5), (150, -32.5), (F_FWD, -26)]
STBD = [(F_AFT, 28.6), (FA_, 32.5), (150, 32.5), (F_FWD, 22.9)]

DECK_X0, DECK_X1 = -34.0, 34.0
WIRES = [-128, -114, -100, -86, -72]
F_WOOD0, F_WOOD1 = -220.4, 126.1
FEAT = [(F_AFT, FA_, 'STRIPE', None), (FA_, F_WOOD0, 'AFTS', None), (-205, -140, 'ELA', None),
        (-64, -36, 'ELEV', -50), (78.2, 105.8, 'ELEV', 92), (180, 228, 'HINO', None), (228, F_FWD, 'BOWL', None)]
SPAN_TILES = ('ELEV', 'STRIPE', 'AFTS', 'ELA', 'HINO', 'BOWL')
TILE_SPAN = {}
HALF = [('STRIPE', 32), ('AFTS', 64), ('ELA', 64), ('HINO', 64), ('BOWL', 32)]
ELEV_X, ELEVF_X = (-9.3, 19.3), (-9.3, 19.3)
WIRE_SPAN = (-27, 27)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x58] * 8 + [0x59, 0x57]
SEAM, SEAM2, XSTRIP = 0x59, 0x59, 0
LINES = [(0, 'dash')]
LINE_C = 0x91
STEEL = 0x95
C_DECK, C_DECK2, C_UNDER = 0x58, 0x95, 0x99
C_HULL, C_RED, C_BOOT = 0x95, 0x7f, 0x9f
C_UP, C_UPL, C_UPD = 0x95, 0x93, 0x97
C_MID = 0x95
C_ELEV, C_BOWPLATE = 0x95, 0x95
TILE_COL = {'STRIPE': 0x91, 'AFTS': STEEL, 'HINO': STEEL, 'BOWL': STEEL, 'ELEVF': STEEL}
RAMPS = {'HULL': [0x93, 0x95, 0x97, 0x99], 'UPPER': [0x93, 0x95, 0x97, 0x99]}

def fill_tile(f): return 'WOOD' if F_WOOD0 <= f <= F_WOOD1 else 'ELEVF'
def deck_col(f): return C_DECK if F_WOOD0 <= f <= F_WOOD1 else STEEL

# 參考圖顏色分類 → 動作
CL = [((209, 173, 79), 'wood'), ((112, 77, 0), 0x5e), ((178, 178, 178), STEEL), ((153, 153, 153), 0x97),
      ((250, 250, 250), 0x91), ((200, 3, 3), 0xa1), ((20, 20, 20), 0x9f)]
CL_STEEL = [((209, 173, 79), STEEL), ((178, 178, 178), STEEL), ((153, 153, 153), 0x97), ((250, 250, 250), 0x91),
            ((200, 3, 3), 0xa1), ((20, 20, 20), 0x9f)]
CL_NORED = CL

def steel_tile(P, w, h, rng):
    a = np.full((h, w), STEEL, np.uint8)
    for u in range(0, w, 16): a[:, u] = 0x97
    for X, kind in LINES:
        v = int(round(P.xv(X) * h / 128))
        for u in range(w):
            if kind == 'solid' or (u % 16) < 9: a[v, u] = LINE_C
    return a

def half_tile(P, name, w, rng):
    if name == 'STRIPE': return P.stripe(w)
    if name == 'AFTS': return P.sampled(w, 64, FA_, F_WOOD0, plan_px, CL_NORED, rng, base=STEEL)
    if name == 'ELA': return P.sampled(w, 64, -205, -140, plan_px, CL_NORED, rng)
    if name == 'HINO': return P.sampled(w, 64, 180, 228, plan_px, CL_STEEL, rng, base=STEEL, xlim=22)
    if name == 'BOWL': return P.sampled(w, 64, 228, F_FWD, plan_px, CL_STEEL, rng, base=STEEL, xlim=20)

def post_pic(P, img, rng):
    u0, u1, v0, v1 = P.TILES['ELEVF']                 # ELEVF 格拿來當前後鋼板甲板
    img[v0:v1 + 1, u0:u1 + 1] = steel_tile(P, 64, 128, rng)


# ---------------------------------------------------------------- 艦島、煙囪、砲、機銃
GUNS = [(-33, -161), (-33, -125), (-31, 150), (33, -161), (33, 131.8), (31, 162.2)]
AA = [(-36, -60), (-36, 30), (-35, 100), (36, -200), (37, 125), (0, 262)]
MASTS = [(34, -179), (34, -174.7), (34, -104.9), (34, -91.5)]

def funnels(B, detail):
    for f0, f1 in ((-16, 10), (16, 48)):
        a = [(HB, f0, 21), (HB, f1, 21), (HB, f1, 30), (HB, f0, 30)]
        b = [(39, f0 + 1, 16), (39, f1 - 1, 16), (39, f1 - 1, 24), (39, f0 + 1, 24)]
        for k in range(4):
            q = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
            m = (np.array(a[k]) + a[(k + 1) % 4]) / 2 - np.mean(np.array(a), 0)
            B.poly(q, (m[0], m[1], m[2]), B.ramp('UPPER'))
        if detail >= 2:
            u0, u1, v0, v1 = B.P_.TILES['MOUTH']
            B.poly(b, (1, 0, -0.2), uv=lambda p, f0=f0, f1=f1: (u0 + (p[1] - f0 - 1) * (u1 - u0) / (f1 - f0 - 2), v0 + (24 - p[2]) * (v1 - v0) / 8), tcol=0x9f)
        else: B.poly(b, (1, 0, -0.2), col=0x9f)

def extras(B, detail):
    hi = detail >= 2
    # 艦島（右舷前，伸出甲板邊）f 75.4..105（v2 圖）
    if hi:
        B.box(32.5, 40, 72, 109, 27, ZD, B.ramp('UPPER'), skip=('l', 't'), cols={'b': C_UNDER})
        B.poly([(32.5, 72, ZD), (40, 72, ZD), (40, 109, ZD), (32.5, 109, ZD)], (0, 0, 1), col=C_DECK2)
    if detail == 0:
        B.box(28, 39, 75.4, 105, ZD, 52, B.ramp('UPPER'), skip=('b',)); return
    B.blk(28, 39, 75.4, 105, ZD, 39.3, 'ISL' if hi else None, c=2 if hi else 0)
    B.blk(29, 38, 79, 104, 39.3, 46, 'BRIDGE' if hi else None, c=2 if hi else 0)
    if hi:
        B.blk(30, 37, 84, 102, 46, 52, 'ISL2')
        B.box(31, 36, 86, 98, 52, 59.8, B.ramp('UPPER'), cols={'b': C_UNDER})      # 射控
        B.mast(33, 70.2, ZD, 73, 1.2)                                                # 主桅
        B.box(29, 38, 69.7, 70.7, 64, 65, B.ramp('UPPER'))
    funnels(B, detail)
    if hi:
        for x, f in GUNS: B.gun(x, f, 27.7, detail, r=5.5, L=5.5)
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
