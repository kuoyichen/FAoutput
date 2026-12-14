"""IJN Shoho 祥鳳（1942），Kuoyi 的 Snow Cloud in Summer 三視圖（900x450，艦艏朝右，平面圖右舷在下，側視 = 右舷）。
量法：船身全長 205.5 m = px 30..852 → 4.0 px/m → K = 0.625 vu/px；f = (px - 441)·K，x = (py - 275.5)·K；
側視水線 y 128.5：z = (128.5 - py)·K → 飛行甲板 z 29.7、船身上緣 z 10.5（潛水母艦改裝，乾舷很低）。
平甲板無艦島（艦橋在飛行甲板下前端）、右舷一支下彎煙囪、前後開放機庫端；甲板淺木色 + 縱向細線、艉紅白條紋，
兩座升降機、攔阻索、防護網都從平面圖取樣（cv_pic.sampled）。4 座 12.7 cm 連裝、25 mm 機銃。"""
import numpy as np
from ships import _ref

NAME, NT_NAME = 'SHOH', 'Shoho'
NT_LONG = 'Zuiho Class CVL'
SEED = 31
REF = 'SHOH.png'
def ref_img(): return _ref.load(REF)
K = 0.625
def plan_px(f, x): return (f / K + 441, 275.5 + x / K)
def OV_SIDE(p): return (p[1] / K + 441, 128.5 - p[2] / K)
def OV_PLAN(p): return plan_px(p[1], p[0])

ZB, ZQ, ZF, ZDB, ZD = -2, 10.5, 10.5, 27.7, 29.7
F_AFT, F_FWD = -247.5, 205.6
F_HAFT, F_HFWD = -188, 155.6
HB = 22.8
STEM = [(-2, 250), (0, 251), (5, 252.5), (10.5, 255)]
STERN = [(-2, -251), (0, -253), (10.5, -256)]
BOW_F, AFT_F = 110, -170
BOW0 = ([110, 160, 200, 230, 251], [HB, 20, 15, 8, 0])
BOW1 = ([110, 165, 205, 235, 255], [HB, 21.5, 17, 10, 0])
AFT0 = ([-253, -245, -230, -205, -170], [0, 9, 16, 21, HB])
AFT1 = ([-256, -250, -235, -210, -170], [0, 11, 18, 22, HB])
ST_HI = [-256, -250, -240, -225, -205, -188, 170, 190, 210, 230, 245, 253]
ST_MID = [-250, -225, -188, -100, 0, 100, 155.6, 210, 245]
ST_LOW = [-250, -188, 0, 155.6, 230]
PILLARS = [(-235, 18, ZQ), (180, 16, ZF), (200, 12, ZF)]

PORT = [(F_AFT, -26), (-176, -26), (-174, -29.7), (150, -29.7), (162, -22.5), (F_FWD, -15.5)]
STBD = [(F_AFT, 26), (-176, 26), (-174, 29.7), (150, 29.7), (162, 22.5), (F_FWD, 15.5)]

DECK_X0, DECK_X1 = -30.0, 30.0
WIRES = [-94, -69, -47, -16]
FA_ = -212.5
FEAT = [(F_AFT, FA_, 'STRIPE', None), (FA_, -175, 'AFTK', None), (-130.6, -99, 'ELEV', -114.8),
        (28.7, 58.8, 'ELEV', 43.8), (62, 112, 'BARR', None), (162, F_FWD, 'BOWK', None)]
SPAN_TILES = ('ELEV', 'STRIPE', 'AFTK', 'BARR', 'BOWK')
TILE_SPAN = {}
HALF = [('STRIPE', 32), ('AFTK', 64), ('BARR', 64), ('BOWK', 64)]
ELEV_X, ELEVF_X = (-12.8, 13.4), (-12.8, 13.4)
WIRE_SPAN = (-27, 27)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x56] * 8 + [0x55, 0x57]
SEAM, SEAM2, XSTRIP = 0x57, 0x57, 0
LINES = [(-21.5, 'solid'), (-12.8, 'solid'), (0, 'solid'), (13.4, 'solid'), (22, 'solid')]
LINE_C = 0x54
STEEL = 0x33
C_DECK, C_DECK2, C_UNDER = 0x56, 0x34, 0x36
C_HULL, C_RED, C_BOOT = 0x33, 0x7f, 0x9f
C_UP, C_UPL, C_UPD = 0x33, 0x32, 0x35
C_MID = 0x33
C_ELEV, C_BOWPLATE = 0x33, 0x33
TILE_COL = {'STRIPE': 0x91, 'AFTK': STEEL, 'BOWK': STEEL}
RAMPS = {'HULL': [0x32, 0x33, 0x34, 0x36], 'UPPER': [0x32, 0x33, 0x34, 0x36]}
HINO_WHITE, HINO_D = 0, 30

CL = [((202, 169, 126), 'wood'), ((168, 168, 172), STEEL), ((255, 255, 255), 0x91), ((225, 205, 170), 0x54),
      ((55, 55, 55), 0x9f), ((220, 30, 30), 0xa1), ((98, 100, 105), 0x36)]


def half_tile(P, name, w, rng):
    if name == 'STRIPE': return P.sampled(w, 64, F_AFT, FA_, plan_px, CL, rng, base=STEEL)
    if name == 'AFTK': return P.sampled(w, 64, FA_, -175, plan_px, CL, rng, base=STEEL)
    if name == 'BARR': return P.sampled(w, 64, 62, 112, plan_px, CL, rng)
    if name == 'BOWK': return P.sampled(w, 64, 162, F_FWD, plan_px, CL, rng, base=STEEL)

def post_pic(P, img, rng):
    u0, u1, v0, v1 = P.TILES['ELEV']
    img[v0:v1 + 1, u0:u1 + 1] = P.sampled(u1 - u0 + 1, v1 - v0 + 1, -130.6, -99, plan_px, CL, rng)


# ---------------------------------------------------------------- 煙囪、艦橋、砲、機銃
GUNS = [(-31, -144), (31, -144), (-31, 37), (31, 37)]
AA = [(-31, -94), (31, -69), (-31, 80), (31, 80), (-30, 120), (30, -180)]
MASTS = [(31, -97.5), (31, -22.5), (-31, -97.5), (-31, -22.5)]

def extras(B, detail):
    hi = detail >= 2
    # 下彎煙囪（右舷，f 7.5..24.4）
    f0, f1 = 7.5, 24.4
    a = [(HB, f0, 12), (HB, f1, 12), (HB, f1, 22), (HB, f0, 22)]
    b = [(33, f0 + 1, 10), (33, f1 - 1, 10), (33, f1 - 1, 18), (33, f0 + 1, 18)]
    for k in range(4):
        q = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
        m = (np.array(a[k]) + a[(k + 1) % 4]) / 2 - np.mean(np.array(a), 0)
        B.poly(q, (m[0], m[1], m[2]), B.ramp('UPPER'))
    if hi:
        u0, u1, v0, v1 = B.P_.TILES['MOUTH']
        B.poly(b, (1, 0, -0.2), uv=lambda p: (u0 + (p[1] - f0 - 1) * (u1 - u0) / (f1 - f0 - 2), v0 + (18 - p[2]) * (v1 - v0) / 8), tcol=0x9f)
    else: B.poly(b, (1, 0, -0.2), col=0x9f)
    if not hi: return
    # 艦橋：機庫前端、飛行甲板下
    B.blk(-14, 14, F_HFWD, F_HFWD + 6, 20, ZDB, 'BRIDGE', c=2)
    for x, f in GUNS: B.gun(x, f, 20, detail, r=5, L=5)
    for x, f in AA: B.aa(x, f, 24, detail)
    for x, f in MASTS: B.mast(x, f, ZD, 46, 0.8)


# ---------------------------------------------------------------- F2（世界單位 = vu*4）
WIRE_X = (-100, 100)
F2_WIRES = [-376, -276, -188, -64]
F2_TAKEOFF = (-20, 160)
F2_PARK = [(60, -840), (60, -760), (60, -680), (60, -600), (60, -520), (-56, 560), (-56, 500), (-56, 440), (-56, 380), (-56, 320)]

def F2_BOXES(B, DT):
    return [(0x10, -118, 118, 0, DT, -700, 600),
            (0x10, -86, 86, 0, DT, 600, int(F_FWD * 4)),
            (0x0F, -104, 104, 80, DT, int(F_AFT * 4), -700)]

# NT：4 座 12.7 cm 連裝（KS19，hp0 = 唯一主武器 $8），25 mm（M1939 / 20MM_4）
P_, S_ = 49140, 16380
NT_HP = [('$8', 124, 80, -576, S_, 'KS19.JT', '12.7cm twin stbd aft (primary)'),
         ('$a', -124, 80, -576, P_, 'KS19.JT', '12.7cm twin port aft'),
         ('$a', 124, 80, 148, S_, 'KS19.JT', '12.7cm twin stbd fwd'),
         ('$a', -124, 80, 148, P_, 'KS19.JT', '12.7cm twin port fwd'),
         ('$a', -124, 96, -376, P_, 'M1939.JT', '25mm triple port aft'),
         ('$a', 124, 96, -276, S_, 'M1939.JT', '25mm triple stbd'),
         ('$a', -124, 96, 320, P_, 'M1939.JT', '25mm triple port fwd'),
         ('$a', 124, 96, 320, S_, 'M1939.JT', '25mm triple stbd fwd'),
         ('$a', -120, 96, 480, P_, '20MM_4.JT', '25mm port bow'),
         ('$a', 120, 96, -720, S_, '20MM_4.JT', '25mm stbd aft'),
         ('$a', 0, 60, 900, 0, '20MM_4.JT', '25mm bow'),
         ('$a', 0, 60, -980, 0, '20MM_4.JT', '25mm stern'),
         ('$a', 120, 96, 0, S_, '20MM_4.JT', '25mm stbd mid')]
NT_EYE = (0, 100, 628)
