"""IJN Akagi 赤城（1942，單層全通甲板），Kuoyi 的 shipbucket 風格三視圖（723x436，艦艏朝右，平面圖左舷在上）。
量法：平面圖飛行甲板 x 15..693.3 px = 249.2 m → K = 0.9185 vu/px，f = (px - 354.15)·K，x = (py - 364)·K；
第二張側視圖（右舷，艦艏朝右）水線 y 256，同 px 刻度：z = (256 - py)·K → 甲板 z 47.8（水線上 19 m）。
左舷中段艦島、右舷巨大下彎煙囪、艉部 20 cm 單裝砲廓（3+3）、12 cm 連裝高角砲 6 座、25 mm 機銃。
甲板：整片木甲板（艉灰鋼板 + 「ア」+ 紅白條紋、艦艏白框日之丸），標記從參考平面圖取樣；船身淺灰。"""
import numpy as np
from ships import _ref

NAME, NT_NAME = 'AKAG', 'Akagi'
NT_LONG = 'Akagi CV'
SEED = 23
REF = 'AKAG.png'
def ref_img(): return _ref.load(REF)
K = 0.9185
def plan_px(f, x): return (f / K + 354.15, 364 + x / K)
def OV_SIDE(p): return (p[1] / K + 354.15, 256 - p[2] / K)
def OV_PLAN(p): return plan_px(p[1], p[0])

ZB, ZQ, ZF, ZDB, ZD = -2, 12.4, 12.4, 45.5, 47.8
F_AFT, F_FWD = -311.5, 311.5
F_HAFT, F_HFWD = -256, 267
HB = 37.0
STEM = [(-2, 314.5), (0, 315.4), (6, 319), (12.4, 324.6)]
STERN = [(-2, -313), (0, -313.8), (12.4, -319.8)]
BOW_F, AFT_F = 180, -200
BOW0 = ([180, 230, 270, 295, 310, 315.4], [HB, 33, 24, 14, 5, 0])
BOW1 = ([180, 230, 270, 295, 312, 324.6], [HB, 35, 28, 19, 9, 0])
AFT0 = ([-313.8, -305, -285, -250, -200], [0, 10, 20, 30, HB])
AFT1 = ([-319.8, -314, -298, -265, -230, -200], [0, 12, 22, 31, 35.5, HB])
ST_HI = [-319, -314, -305, -292, -275, -256, -230, -200, 275, 290, 302, 312, 320]
ST_MID = [-314, -290, -256, -200, 0, 180, 267, 300]
ST_LOW = [-314, -256, 0, 267, 300]
PILLARS = [(-300, 18, ZQ), (-280, 26, ZQ), (285, 18, ZF), (300, 12, ZF)]

PORT = [(F_AFT, -30.6), (-288.6, -30.6), (-258, -37.5), (81.6, -37.5), (158.5, -35), (F_FWD, -25)]
STBD = [(F_AFT, 30.6), (-288.6, 30.6), (-258, 37.5), (81.6, 37.5), (158.5, 35), (F_FWD, 24)]
DECK_X0, DECK_X1 = -38.0, 38.0
WIRES = [-150, -135, -120, -105, -90, -75, -60]
FEAT = [(F_AFT, -288.6, 'STRIPE', None), (-288.6, -258, 'AFTK', None), (-205, -161, 'ELA', None),
        (-36, -8.4, 'ELEV', -22.2), (91, 103.6, 'ELEVF', None), (102.7, 131.5, 'ELEV', 117.1), (141.6, 152.3, 'ELEVF', None),
        (187.6, 239.6, 'HINO', None), (239.6, F_FWD, 'BOWA', None)]
SPAN_TILES = ('ELEV', 'ELEVF', 'STRIPE', 'AFTK', 'ELA', 'HINO', 'BOWA')
TILE_SPAN = {}
HALF = [('STRIPE', 32), ('AFTK', 64), ('ELA', 64), ('HINO', 64), ('BOWA', 32)]
ELEV_X, ELEVF_X = (-12, 13), (-12, 13)
WIRE_SPAN = (-33, 33)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x57] * 8 + [0x58, 0x56]
SEAM, SEAM2, XSTRIP = 0x58, 0x58, 0
LINES = [(0, 'solid'), (-18.4, 'dash'), (18.4, 'dash')]
LINE_C = 0x91
STEEL = 0x95
C_DECK, C_DECK2, C_UNDER = 0x57, 0x96, 0x9a
C_HULL, C_RED, C_BOOT = 0x97, 0xb1, 0x9f
C_UP, C_UPL, C_UPD = 0x97, 0x95, 0x99
C_MID = 0x97
C_ELEV, C_BOWPLATE = 0x96, 0x96
TILE_COL = {'STRIPE': 0x91, 'AFTK': STEEL, 'HINO': 0x91}
RAMPS = {'HULL': [0x95, 0x97, 0x99, 0x9b], 'UPPER': [0x95, 0x97, 0x99, 0x9b]}

CL = [((211, 177, 88), 'wood'), ((185, 185, 184), STEEL), ((255, 255, 255), 0x91), ((173, 20, 20), 0xb2),
      ((15, 16, 17), 0x9e), ((150, 150, 150), 0x98), ((115, 95, 50), 0x5c), ((90, 80, 60), 0x9e)]

def half_tile(P, name, w, rng):
    if name == 'STRIPE':
        return P.sampled(w, 64, F_AFT, -288.6, plan_px, [((255, 255, 255), 0x91), ((190, 30, 30), 0xa1), ((185, 185, 184), STEEL)], rng, base=0x91)
    rng_ = {'AFTK': (-288.6, -258), 'ELA': (-205, -161), 'HINO': (187.6, 239.6), 'BOWA': (239.6, F_FWD)}[name]
    return P.sampled(w, 64, rng_[0], rng_[1], plan_px, CL, rng, base=STEEL if name == 'AFTK' else 'wood', xlim=34 if name != 'BOWA' else 22)

def post_pic(P, img, rng):
    """ELEVF 格 = 黑色梯形防護網（取樣第一道）"""
    u0, u1, v0, v1 = P.TILES['ELEVF']
    img[v0:v1 + 1, u0:u1 + 1] = P.sampled(64, 128, 91, 103.6, plan_px, CL, rng, xlim=34)


# ---------------------------------------------------------------- 艦島（左舷）、煙囪（右舷）、砲
I0, I1 = -2, 38
GUN12 = [(-44, -70), (-44, -40), (-43, 70), (44, -70), (44, -40), (43, 110)]
CASE = [-222, -200, -178]
AA = [(-44, 130), (-44, 160), (44, 140), (44, 170), (-42, -120), (42, -130)]
MASTS = [(-40, -170), (-40, -100), (-40, -80), (40, 220)]

def funnel(B, detail):
    f0, f1 = 18, 82
    a = [(HB, f0, 26), (HB, f1, 26), (HB, f1, 43), (HB, f0, 43)]
    b = [(52, f0 + 4, 20), (52, f1 - 4, 20), (52, f1 - 4, 34), (52, f0 + 4, 34)]
    for k in range(4):
        q = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
        m = (np.array(a[k]) + a[(k + 1) % 4]) / 2 - np.mean(np.array(a), 0)
        B.poly(q, (m[0], m[1], m[2]), B.ramp('UPPER'))
    if detail >= 2:
        u0, u1, v0, v1 = B.P_.TILES['MOUTH']
        B.poly(b, (1, 0, -0.3), uv=lambda p: (u0 + (p[1] - f0 - 4) * (u1 - u0) / (f1 - f0 - 8), v0 + (34 - p[2]) * (v1 - v0) / 14), tcol=0x9f)
        B.box(HB, 44, 40, 50, ZDB - 6, ZD + 3, B.ramp('UPPER'), skip=('l', 'b'))     # 小直立煙囪（甲板邊）
    else: B.poly(b, (1, 0, -0.3), col=0x9f)

def extras(B, detail):
    hi = detail >= 2
    if hi:
        B.box(-48, -37.5, I0 - 3, I1 + 3, 40, ZD, B.ramp('UPPER'), skip=('r', 't'), cols={'b': C_UNDER})
        B.poly([(-48, I0 - 3, ZD), (-37.5, I0 - 3, ZD), (-37.5, I1 + 3, ZD), (-48, I1 + 3, ZD)], (0, 0, 1), col=C_DECK2)
    if detail == 0:
        B.box(-47, -36, I0, I1, ZD, 70, B.ramp('UPPER'), skip=('b',)); return
    B.blk(-47, -36, I0, I1, ZD, 58, 'ISL' if hi else None, c=2 if hi else 0)
    B.blk(-46, -37, I0 + 5, I1 - 3, 58, 66, 'BRIDGE' if hi else None, c=2 if hi else 0)
    if hi:
        B.blk(-45, -38, I0 + 9, I1 - 9, 66, 72, 'ISL2')
        B.box(-44, -39, I0 + 12, I1 - 13, 72, 77, B.ramp('UPPER'), cols={'b': C_UNDER})
        B.mast(-41, I0 - 2, ZD, 86, 1.2)
    funnel(B, detail)
    if hi:
        for x, f in GUN12: B.gun(x, f, 38, detail, r=5.5, L=5.5)
        for f in CASE:
            for s in (-1, 1):
                B.barrel_flat(np.array([s * (HB - 1), f, 10.0]), s, 9, 0.9, 0.05)
        for x, f in AA: B.aa(x, f, 42, detail)
        for x, f in MASTS: B.mast(x, f, ZD, 68, 0.9)


WIRE_X = (-120, 120)
F2_WIRES = [-560, -500, -440, -380]
F2_TAKEOFF = (-32, 300)
F2_PARK = [(120, -1100), (120, -980), (120, -860), (120, -740), (120, -620), (100, 1040), (100, 920), (100, 800), (100, 680), (100, 560)]

def F2_BOXES(B, DT):
    return [(0x10, -150, 150, 0, DT, -1032, 634),
            (0x10, -128, 128, 0, DT, 634, int(F_FWD * 4)),
            (0x0F, -122, 122, 100, DT, int(F_AFT * 4), -1032)]

P_, S_ = 49140, 16380
NT_HP = [('$8', 176, 152, -280, S_, 'KS19.JT', '12cm twin stbd 1 (primary)'),
         ('$a', 176, 152, -160, S_, 'KS19.JT', '12cm twin stbd 2'),
         ('$a', 172, 152, 440, S_, 'KS19.JT', '12cm twin stbd 3'),
         ('$a', -176, 152, -280, P_, 'KS19.JT', '12cm twin port 1'),
         ('$a', -176, 152, -160, P_, 'KS19.JT', '12cm twin port 2'),
         ('$a', -172, 152, 280, P_, 'KS19.JT', '12cm twin port 3'),
         ('$a', 148, 40, -800, S_, 'M109.JT', '20cm casemate stbd'),
         ('$a', -148, 40, -800, P_, 'M109.JT', '20cm casemate port'),
         ('$a', -176, 168, 520, P_, 'M1939.JT', '25mm twin port fwd'),
         ('$a', 176, 168, 560, S_, 'M1939.JT', '25mm twin stbd fwd'),
         ('$a', -168, 168, -480, P_, '20MM_4.JT', '25mm twin port aft'),
         ('$a', 168, 168, -520, S_, '20MM_4.JT', '25mm twin stbd aft'),
         ('$a', -176, 168, 640, P_, '20MM_4.JT', '25mm twin port bow')]
NT_EYE = (-166, 300, 72)
