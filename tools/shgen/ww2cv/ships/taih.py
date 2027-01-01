"""IJN Taiho 大鳳（1944 年 6 月），Kuoyi 的 Stefan Dramiński 三視圖（750x530，艦艏朝右，平面圖右舷在下，上側視 = 右舷）。
量法：船身全長 260.6 m = px 10..737 → 0.3585 m/px → K = 0.896 vu/px；f = (px - 373.5)·K，x = (py - 237)·K；
上側視水線 y 140：z = (140 - py)·K → 飛行甲板 z 33.2、船身（裝甲甲板下）z 16.4。
封閉式颶風艦艏（船身一路封到飛行甲板，像列剋星敦）、艉部開放；右舷大型艦島 + 向外傾的煙囪（隼鷹型）、外伸到甲板外。
甲板淺褐木 + 白色虛線中線、兩座灰色升降機、艉紅白條紋、艦艏白色放射線（取樣自平面圖）。6 座 10 cm 連裝高角砲、25 mm 機銃。"""
import numpy as np
from ships import _ref

NAME, NT_NAME = 'TAIH', 'Taiho'
NT_LONG = 'Taiho Class CV'
SEED = 44
REF = 'TAIH.png'
def ref_img(): return _ref.load(REF)
K = 0.896
def plan_px(f, x): return (f / K + 373.5, 237 + x / K)
def OV_SIDE(p): return (p[1] / K + 373.5, 140 - p[2] / K)
def OV_PLAN(p): return plan_px(p[1], p[0])

ZB, ZQ, ZF, ZDB, ZD = -2, 16.4, 31.2, 31.2, 33.2
F_AFT, F_FWD = -319.7, 324
F_HAFT, F_HFWD = -263, 300
HB = 34.6
STEM = [(-2, 308), (0, 309), (16, 314), (31.2, 324)]
STERN = [(-2, -322), (0, -324), (16.4, -326)]
BOW_F, AFT_F = 160, -230
BOW0 = ([160, 220, 260, 285, 300, 309], [HB, 30, 22, 14, 7, 0])
BOW1 = ([160, 230, 275, 300, 315, 324], [HB, 35, 30, 23, 13, 0])
AFT0 = ([-324, -310, -290, -260, -230], [0, 14, 24, 31, HB])
AFT1 = ([-326, -318, -300, -270, -230], [0, 18, 28, 33, HB])
ST_HI = [-326, -318, -310, -300, -290, -275, -263, -245, -230, 230, 260, 275, 290, 300, 309, 316]
ST_MID = [-318, -290, -263, -200, 0, 200, 275, 300, 315]
ST_LOW = [-318, -263, 0, 275, 315]
PILLARS = [(-300, 24, ZQ), (-280, 30, ZQ)]

PORT = [(F_AFT, -34), (-300, -38), (35, -38), (F_FWD, -29)]
STBD = [(F_AFT, 32), (-300, 38), (35, 38), (80, 36), (F_FWD, 30)]

DECK_X0, DECK_X1 = -39.0, 39.0
WIRES = [-180, -165, -150, -135, -120, -105]
FEAT = [(F_AFT, -300, 'STRIPE', None), (-245, -208, 'ELEV', -226.5), (170, 207, 'ELEV', 188.5),
        (236, 254, 'BARR', None), (300, F_FWD, 'BOWK', None)]
SPAN_TILES = ('ELEV', 'STRIPE', 'BARR', 'BOWK')
TILE_SPAN = {}
HALF = [('STRIPE', 32), ('BARR', 32), ('BOWK', 64)]
ELEV_X, ELEVF_X = (-18, 20.6), (-18, 20.6)
WIRE_SPAN = (-33, 33)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x54] * 8 + [0x55, 0x53]
SEAM, SEAM2, XSTRIP = 0x55, 0x55, 0
LINES = [(1.8, 'dash')]
LINE_C = 0x91
STEEL = 0x98
C_DECK, C_DECK2, C_UNDER = 0x54, 0x9b, 0x9d
C_HULL, C_RED, C_BOOT = 0x9c, 0xb2, 0x9f
C_UP, C_UPL, C_UPD = 0x9b, 0x99, 0x9c
C_MID = 0x9b
C_ELEV, C_BOWPLATE = 0x98, 0x98
TILE_COL = {'STRIPE': 0x91, 'BOWK': STEEL}
RAMPS = {'HULL': [0x99, 0x9a, 0x9b, 0x9c], 'UPPER': [0x98, 0x99, 0x9a, 0x9b]}
HINO_WHITE, HINO_D = 0, 30

CL = [((195, 180, 162), 'wood'), ((180, 160, 145), 'wood'), ((144, 157, 161), STEEL), ((120, 135, 140), STEEL),
      ((245, 245, 245), 0x91), ((215, 60, 60), 0xa1), ((60, 60, 60), 0x9f)]


def half_tile(P, name, w, rng):
    if name == 'STRIPE': return P.stripe(w)                    # 參考圖條紋太淡，用標準紅白條紋
    if name == 'BARR': return P.sampled(w, 64, 236, 254, plan_px, CL, rng, r=1)
    if name == 'BOWK': return P.sampled(w, 64, 300, F_FWD, plan_px, CL, rng, base=STEEL, r=1)

def post_pic(P, img, rng):
    u0, u1, v0, v1 = P.TILES['ELEV']
    img[v0:v1 + 1, u0:u1 + 1] = P.sampled(u1 - u0 + 1, v1 - v0 + 1, -245, -208, plan_px, CL, rng, r=1)


# ---------------------------------------------------------------- 艦島、煙囪、砲、機銃
GUNS = [(-40, -209), (-40, -185), (-40, -140), (40, -209), (40, -185), (40, -140)]
AA = [(-41, -60), (-41, 40), (-40, 120), (-38, 260), (41, -90), (40, 140), (38, 260), (0, -310)]
MASTS = [(-39, -146), (-39, -128), (-39, -73), (-39, -42)]

def extras(B, detail):
    hi = detail >= 2
    # 艦島：右舷外伸（x 32..48），f -9..100；煙囪 f 17.5..44.4 向右舷外傾
    if hi:
        B.box(36, 48, -9, 100, 22, ZD, B.ramp('UPPER'), skip=('l', 't'), cols={'b': C_UNDER})
        B.poly([(36, -9, ZD), (48, -9, ZD), (48, 100, ZD), (36, 100, ZD)], (0, 0, 1), col=C_DECK2)
    if detail == 0:
        B.box(36, 48, -9, 100, ZD, 50, B.ramp('UPPER'), skip=('b',))
        B.box(38, 48, 18, 44, 50, 74, B.ramp('UPPER'), skip=('b',))
        return
    B.blk(36, 48, -9, 100, ZD, 44, 'ISL' if hi else None, c=2 if hi else 0)
    B.blk(37, 47, 20, 85, 44, 52, 'ISL2' if hi else None, c=2 if hi else 0)
    B.blk(38, 46, 50, 80, 52, 59, 'BRIDGE' if hi else None, c=2 if hi else 0)
    fb = B.rect_xy(37, 47, 17.5, 44.4, 2 if hi else 0)
    ft = [(p[0] + 6, p[1]) for p in B.rect_xy(38, 46, 19, 43, 2 if hi else 0)]
    B.frustum(fb, ft, 44, 76, B.ramp('UPPER'), skip_top=True)
    B.poly([(p[0], p[1], 76) for p in ft], (0, 0, 1), col=0x9f)
    if hi:
        B.box(39, 45, 60, 72, 59, 64, B.ramp('UPPER'), cols={'b': C_UNDER})       # 射控
        B.mast(42, 64, 59, 84, 1.0)
        B.board(42, 58, 70, 66, 72, 'RADAR')                                    # 21 號電探
        for x, f in GUNS: B.gun(x, f, 22, detail, r=5.5, L=6)
        for x, f in AA: B.aa(x, f, 26 if abs(x) > 1 else ZQ, detail)
        for x, f in MASTS: B.mast(x, f, ZD, 52, 0.9)


# ---------------------------------------------------------------- F2（世界單位 = vu*4）
WIRE_X = (-120, 120)
F2_WIRES = [-720, -660, -600, -540]
F2_TAKEOFF = (-30, 320)
F2_PARK = [(-80, -1150), (-80, -1050), (-80, -950), (-80, -850), (-80, -750),
           (-80, 1150), (-80, 1050), (-80, 950), (-80, 850), (-80, 750)]

def F2_BOXES(B, DT):
    return [(0x10, -150, 150, 0, DT, -1200, int(F_FWD * 4)),
            (0x0F, -134, 128, 120, DT, int(F_AFT * 4), -1200)]

# NT：6 座 10 cm/65 連裝（KS19 代用，hp0 = 唯一主武器 $8），25 mm 三連裝（M1939 / 20MM_4）
P_, S_ = 49140, 16380
NT_HP = [('$8', 160, 88, -836, S_, 'KS19.JT', '10cm twin stbd 1 (primary)'),
         ('$a', 160, 88, -740, S_, 'KS19.JT', '10cm twin stbd 2'),
         ('$a', 160, 88, -560, S_, 'KS19.JT', '10cm twin stbd 3'),
         ('$a', -160, 88, -836, P_, 'KS19.JT', '10cm twin port 1'),
         ('$a', -160, 88, -740, P_, 'KS19.JT', '10cm twin port 2'),
         ('$a', -160, 88, -560, P_, 'KS19.JT', '10cm twin port 3'),
         ('$a', -164, 104, -240, P_, 'M1939.JT', '25mm triple port'),
         ('$a', -164, 104, 160, P_, 'M1939.JT', '25mm triple port fwd'),
         ('$a', -152, 104, 1040, P_, '20MM_4.JT', '25mm triple port bow'),
         ('$a', 164, 104, -360, S_, 'M1939.JT', '25mm triple stbd'),
         ('$a', 160, 104, 560, S_, 'M1939.JT', '25mm triple stbd fwd'),
         ('$a', 152, 104, 1040, S_, '20MM_4.JT', '25mm triple stbd bow'),
         ('$a', 0, 64, -1240, 0, '20MM_4.JT', '25mm triple stern')]
NT_EYE = (168, 220, 260)
