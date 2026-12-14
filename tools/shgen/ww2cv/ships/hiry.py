"""IJN Hiryu 飛龍（1942），Kuoyi 的 the-blueprints 三視圖（400x271，艦艏朝左！平面圖右舷在上）。
蒼龍的改良型：船身、甲板長寬幾乎相同 → 幾何沿用 sory.py，艦島改到左舷中段（飛龍、赤城的特徵），兩支煙囪在右舷。
量法：平面圖飛行甲板 x 22.5（艦艏）..386.25（艉條紋）px = 216.9 m → K = 1.4907 vu/px，f = (204.4 - px)·K，x = (112.5 - py)·K；
側視圖（上，艦艏朝左 = 左舷）水線 y 51.25，和平面圖同 px 刻度：z = (51.25 - py)·K。
甲板：前段灰鋼板（大圓圈、箭頭、黑色擋風柵）、中段淡色木甲板、後段灰鋼板（升降機、「ヒ」）、艉紅白條紋；顏色照圖（淺灰船身）。"""
import numpy as np
from ships.sory1 import *          # noqa: F401,F403
from ships import sory1 as _S
from ships import _ref

NAME, NT_NAME = 'HIRY', 'Hiryu'
NT_LONG = 'Hiryu Class CV'
SEED = 18
REF = 'HIRY.png'
def ref_img(): return _ref.load(REF)
K = 1.4907
def plan_px(f, x): return (204.4 - f / K, 112.5 - x / K)
def OV_SIDE2(p): return (204.4 - p[1] / K, 51.25 - p[2] / K)      # 左舷側視（艦艏朝左）
def OV_PLAN(p): return plan_px(p[1], p[0])
def OV_SIDE(p): return OV_SIDE2(p)

PORT = [(F_AFT, -31.7), (-159, -31.7), (-150, -29.8), (125, -29.8), (135, -20.5), (F_FWD, -18.6)]
STBD = [(F_AFT, 31.7), (-159, 31.7), (-150, 29.8), (125, 29.8), (135, 20.5), (F_FWD, 18.6)]
DECK_X0, DECK_X1 = -33.0, 33.0
F_WOOD0, F_WOOD1 = -159.3, 131.4
WIRES = [-150, -136, -122, -108, -94, -80]
FEAT = [(F_AFT, -247.4, 'STRIPE', None), (-247.4, F_WOOD0, 'AFTK', None),
        (-56.8, -25.1, 'ELEV', -41), (81.1, 112.8, 'ELEV', 97), (F_WOOD1, 200, 'CIRC', None), (200, F_FWD, 'ARROW', None)]
SPAN_TILES = ('ELEV', 'STRIPE', 'AFTK', 'CIRC', 'ARROW')
HALF = [('STRIPE', 32), ('AFTK', 64), ('CIRC', 64), ('ARROW', 64)]
ELEV_X, ELEVF_X = (-14, 15), (-14, 15)
WIRE_SPAN = (-28, 28)
WOODS = [0x53] * 8 + [0x54, 0x52]
SEAM, SEAM2 = 0x54, 0x54
LINES = [(0, 'solid'), (-13, 'solid'), (13, 'solid')]
STEEL = 0x98
C_DECK, C_DECK2, C_UNDER = 0x53, 0x98, 0x9b
C_HULL, C_RED, C_BOOT = 0x98, 0xb0, 0x9f
C_UP, C_UPL, C_UPD = 0x98, 0x96, 0x9a
C_MID = 0x98
C_ELEV, C_BOWPLATE = 0x98, 0x98
TILE_COL = {'STRIPE': 0x91, 'AFTK': STEEL, 'CIRC': STEEL, 'ARROW': STEEL, 'ELEVF': STEEL}
RAMPS = {'HULL': [0x96, 0x97, 0x99, 0x9b], 'UPPER': [0x96, 0x97, 0x99, 0x9b]}

def fill_tile(f): return 'WOOD' if F_WOOD0 <= f <= F_WOOD1 else 'ELEVF'
def deck_col(f): return C_DECK if F_WOOD0 <= f <= F_WOOD1 else STEEL

CL = [((224, 211, 160), 'wood'), ((150, 160, 157), STEEL), ((166, 153, 141), STEEL), ((245, 245, 240), 0x91),
      ((60, 65, 65), 0x9e)]

def steel_tile(P, w, h, rng):
    a = np.full((h, w), STEEL, np.uint8)
    for u in range(0, w, 16): a[:, u] = 0x99
    for X, kind in LINES:
        v = int(round(P.xv(X) * h / 128)); a[v, :] = LINE_C
    return a

def half_tile(P, name, w, rng):
    if name == 'STRIPE': return P.stripe(w)
    if name == 'AFTK': return P.sampled(w, 64, -247.4, F_WOOD0, plan_px, CL, rng, base=STEEL, xlim=27)
    if name == 'CIRC': return P.sampled(w, 64, F_WOOD1, 200, plan_px, CL, rng, base=STEEL, xlim=27)
    if name == 'ARROW': return P.sampled(w, 64, 200, F_FWD, plan_px, CL, rng, base=STEEL, xlim=17)

def post_pic(P, img, rng):
    u0, u1, v0, v1 = P.TILES['ELEVF']
    img[v0:v1 + 1, u0:u1 + 1] = steel_tile(P, 64, 128, rng)


# ---------------------------------------------------------------- 左舷艦島、右舷煙囪
GUNS = [(-33, -150), (-33, -110), (-31, 150), (33, -150), (33, -110), (31, 160)]
AA = [(-36, -60), (-36, 60), (-35, 100), (36, -200), (37, 125), (0, 262)]
MASTS = [(34, -95), (34, -120), (34, -185), (34, -200)]

def funnels(B, detail):
    for f0, f1 in ((-12, 10), (21.5, 44)):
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
    I0, I1 = -16, 21                      # 艦島 f 範圍（左舷）
    if hi:
        B.box(-37, -29.8, I0 - 3, I1 + 3, 27, ZD, B.ramp('UPPER'), skip=('r', 't'), cols={'b': C_UNDER})
        B.poly([(-37, I0 - 3, ZD), (-29.8, I0 - 3, ZD), (-29.8, I1 + 3, ZD), (-37, I1 + 3, ZD)], (0, 0, 1), col=C_DECK2)
    if detail == 0:
        B.box(-37, -26, I0, I1, ZD, 50, B.ramp('UPPER'), skip=('b',)); return
    B.blk(-37, -26, I0, I1, ZD, 42, 'ISL' if hi else None, c=2 if hi else 0)
    B.blk(-36, -27, I0 + 4, I1 - 2, 42, 49, 'BRIDGE' if hi else None, c=2 if hi else 0)
    if hi:
        B.blk(-35, -28, I0 + 7, I1 - 5, 49, 54, 'ISL2')
        B.box(-34, -29, I0 + 9, I1 - 8, 54, 59, B.ramp('UPPER'), cols={'b': C_UNDER})
        B.mast(-31, I0 - 1, ZD, 71, 1.2)
        B.box(-36, -26, I0 - 1.5, I0 - 0.5, 64, 65, B.ramp('UPPER'))
    funnels(B, detail)
    if hi:
        for x, f in GUNS: B.gun(x, f, 25, detail, r=5.5, L=5.5)
        for x, f in AA: B.aa(x, f, 28 if abs(x) > 1 else ZF, detail)
        for x, f in MASTS: B.mast(x, f, ZD, 50, 0.9)

F2_TAKEOFF = (-24, 240)
F2_PARK = [(-92, -960), (-92, -860), (-92, -760), (-92, -660), (-92, -560), (56, 900), (56, 800), (56, 700), (56, 600), (56, 500)]
def F2_BOXES(B, DT):
    return [(0x10, -126, 126, 0, DT, int(F_AFT * 4) + 100, 520),
            (0x10, -80, 80, 0, DT, 520, int(F_FWD * 4)),
            (0x0F, -120, 120, 100, DT, int(F_AFT * 4), int(F_AFT * 4) + 100)]

P_, S_ = 49140, 16380
NT_HP = [('$8', 132, 100, -600, S_, 'KS19.JT', '12.7cm twin stbd aft 1 (primary)'),
         ('$a', 132, 100, -440, S_, 'KS19.JT', '12.7cm twin stbd aft 2'),
         ('$a', 124, 100, 640, S_, 'KS19.JT', '12.7cm twin stbd fwd'),
         ('$a', -132, 100, -600, P_, 'KS19.JT', '12.7cm twin port aft 1'),
         ('$a', -132, 100, -440, P_, 'KS19.JT', '12.7cm twin port aft 2'),
         ('$a', -124, 100, 600, P_, 'KS19.JT', '12.7cm twin port fwd'),
         ('$a', -144, 112, -240, P_, 'M1939.JT', '25mm triple port'),
         ('$a', -144, 112, 240, P_, '20MM_4.JT', '25mm triple port fwd'),
         ('$a', -140, 112, 400, P_, 'M1939.JT', '25mm triple port bow'),
         ('$a', 144, 112, -800, S_, 'M1939.JT', '25mm triple stbd aft'),
         ('$a', 148, 112, 500, S_, '20MM_4.JT', '25mm triple stbd fwd'),
         ('$a', 0, 60, 1048, 0, 'M1939.JT', '25mm triple bow'),
         ('$a', 128, 112, -200, S_, '20MM_4.JT', '25mm triple stbd')]
NT_EYE = (-126, 224, 8)
