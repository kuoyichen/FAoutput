"""USS Saratoga CV-3（1936），Kuoyi 的三視圖（500x342，艦艏朝右，平面圖右舷在下）；量測在 2 倍放大圖（1000x684）上做。
量法：平面圖飛行甲板 x 28..990（放大 px）= 264 m → K = 0.686 vu/px，f = (px - 509)·K，x = (py - 354.5)·K；
側視圖（上，右舷）水線 y 205，同 px 刻度：z = (205 - py)·K → 甲板 z 37.7。
列剋星敦級：船身一路封到飛行甲板（艦艏封閉），艉部短開放甲板；右舷大艦島 + 巨大平板煙囪（黑色直條）、前後各 2 座 8 吋連裝砲塔、
12 門 5"/25 單裝在四角走廊；甲板深紅褐木、黃色縱線與升降機框、艉部白色「SARA」（從平面圖取樣）。"""
import numpy as np
from ships import _ref

NAME, NT_NAME = 'SARA', 'Saratoga'
NT_LONG = 'Lexington Class CV-3'
SEED = 3
REF = 'SARA.png'
_IMG = None
def ref_img():
    global _IMG
    if _IMG is None:
        from PIL import Image
        im = Image.fromarray(_ref.load(REF).astype(np.uint8))
        _IMG = np.asarray(im.resize((1000, 684), Image.LANCZOS)).astype(int)
    return _IMG
K = 0.686
def plan_px(f, x): return (f / K + 509, 354.5 + x / K)
def OV_SIDE(p): return ((p[1] / K + 509) / 2, (205 - p[2] / K) / 2)       # 疊圖用原圖 px（500 寬）
def OV_PLAN(p): return ((p[1] / K + 509) / 2, (354.5 + p[0] / K) / 2)

ZB, ZQ, ZF, ZDB, ZD = -2, 27, 35.7, 35.7, 37.7
F_AFT, F_FWD = -330, 330
F_HAFT, F_HFWD = -308, 300
HB = 38.0
STEM = [(-2, 304), (0, 306), (20, 318), (35.7, 330)]
STERN = [(-2, -325), (0, -327), (27, -335)]
BOW_F, AFT_F = 150, -200
BOW0 = ([150, 200, 250, 280, 300, 306], [HB, 34, 25, 16, 7, 0])
BOW1 = ([150, 220, 270, 300, 320, 330], [HB, 37, 32, 25, 14, 0])
AFT0 = ([-327, -315, -290, -250, -200], [0, 12, 24, 34, HB])
AFT1 = ([-335, -328, -310, -270, -230, -200], [0, 14, 26, 35, 37.5, HB])
ST_HI = [-335, -328, -318, -308, -290, -270, -250, -230, -200, 220, 250, 270, 290, 305, 315, 325]
ST_MID = [-328, -308, -250, -200, 0, 200, 270, 310]
ST_LOW = [-328, -250, 0, 250, 310]
PILLARS = [(-322, 18, ZQ)]

PORT = [(F_AFT, -37.7), (126, -39.4), (150, -37), (250, -32), (300, -26), (F_FWD, -23)]
STBD = [(F_AFT, 37.7), (126, 39.4), (150, 37), (250, 32), (300, 26), (F_FWD, 23)]
DECK_X0, DECK_X1 = -40.0, 40.0
WIRES = [-280, -265, -250, -235, -220]
FEAT = [(F_AFT, -288, 'MARKA', None), (-70, -36, 'ELA', None), (57, 105, 'ELB', None), (130, 141, 'YL', None)]
SPAN_TILES = ('MARKA', 'ELA', 'ELB', 'YL')
TILE_SPAN = {}
HALF = [('MARKA', 64), ('ELA', 64), ('ELB', 64), ('YL', 32)]
ELEV_X, ELEVF_X = (-15, 16), (-15, 16)
WIRE_SPAN = (-34, 34)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x7d] * 8 + [0x7e, 0x7c]
SEAM, SEAM2, XSTRIP = 0x7e, 0x7e, 16
LINES = [(-14.7, 'solid'), (0, 'solid'), (16, 'solid')]
LINE_C = 0x58
C_DECK, C_DECK2, C_UNDER = 0x7d, 0x4c, 0x4a
C_HULL, C_RED, C_BOOT = 0x4e, 0xb2, 0x9f
C_UP, C_UPL, C_UPD = 0x4e, 0x4f, 0x4c
C_MID = 0x4e
C_ELEV, C_BOWPLATE = 0x7d, 0x4c
TILE_COL = {}
RAMPS = {'HULL': [0x4f, 0x4e, 0x4c, 0x4b], 'UPPER': [0x4f, 0x4e, 0x4c, 0x4b]}

CL = [((95, 46, 30), 'wood'), ((80, 35, 20), 'wood'), ((170, 125, 72), 0x58), ((165, 135, 135), 0x91), ((172, 181, 215), 0x4f)]

def half_tile(P, name, w, rng):
    fa, fb = {'MARKA': (F_AFT, -288), 'ELA': (-70, -36), 'ELB': (57, 105), 'YL': (130, 141)}[name]
    return P.sampled(w, 64, fa, fb, plan_px, CL, rng, r=1, xlim=34 if name == 'MARKA' else 26)


# ---------------------------------------------------------------- 艦島、煙囪、砲塔、5 吋砲
TURRETS = [(-98, -1), (-76, -1), (104, 1), (126, 1)]
GUN5 = [(-42, -215), (-42, -195), (-41, 155), (-41, 175), (42, -215), (42, -195), (41, 155), (41, 175)]   # 12 門畫 8 門（rel16 空間）

def extras(B, detail):
    hi = detail >= 2
    if detail == 0:
        B.box(22, 42, -47, 28, ZD, 98, B.ramp('UPPER'), skip=('b',)); return
    # 煙囪（大平板），黑色直條，黑頂
    B.blk(22, 42, -47, 28, ZD, 98, None, c=3 if hi else 0)
    if hi:
        B.poly([(22, -47, 98), (42, -47, 98), (42, 28, 98), (22, 28, 98)], (0, 0, 1), col=0x9f)
        for x, s in ((21.8, -1), (42.2, 1)):
            B.poly([(x, -14, 50), (x, -6, 50), (x, -6, 97), (x, -14, 97)], (s, 0, 0), col=0x9f)
        B.blk(24, 40, 52, 90, ZD, 64, 'ISL', c=2)                           # 前艦橋塔
        B.blk(26, 38, 58, 86, 64, 76, 'BRIDGE', c=2)
        B.box(28, 36, 64, 80, 76, 82, B.ramp('UPPER'), cols={'b': C_UNDER})
        B.mast(32, 70, 82, 134, 1.4)
        B.blk(25, 39, -68, -50, ZD, 62, 'ISL2', c=2)                        # 後射控塔
        B.box(28, 36, -64, -54, 62, 75, B.ramp('UPPER'), cols={'b': C_UNDER})
        for f, d in TURRETS:                                               # 8 吋連裝砲塔
            B.box(24, 38, f - 8, f + 8, ZD, ZD + 6, B.ramp('UPPER'), skip=('b',))
            B.barrel_flat(np.array([31, f + d * 7, ZD + 3.5]), (0, d), 13, 1.6, 0.05)
        for x, f in GUN5: B.gun(x, f, 33, detail, r=4.5, L=5, twin=False)
    else:
        B.box(24, 40, 52, 90, ZD, 76, B.ramp('UPPER'), skip=('b',))


WIRE_X = (-120, 120)
F2_WIRES = [-1100, -1040, -980, -920]
F2_TAKEOFF = (-40, 640)
F2_PARK = [(120, -1150), (120, -1030), (120, -910), (120, -790), (120, -670), (90, 1120), (90, 1000), (90, 880), (90, 760), (90, 640)]

def F2_BOXES(B, DT):
    return [(0x10, -157, 157, 0, DT, -1240, 600),
            (0x10, -120, 120, 0, DT, 600, int(F_FWD * 4)),
            (0x0F, -150, 150, 100, DT, int(F_AFT * 4), -1240)]

P_, S_ = 49140, 16380
NT_HP = [('$8', 168, 132, -880, S_, 'KS19.JT', '5in/25 stbd aft (primary)'),
         ('$a', 124, 175, -392, S_, 'M109.JT', '8in twin turret aft 1'),
         ('$a', 124, 175, -304, S_, 'M109.JT', '8in twin turret aft 2'),
         ('$a', 124, 175, 416, S_, 'M109.JT', '8in twin turret fwd 1'),
         ('$a', 124, 175, 504, S_, 'M109.JT', '8in twin turret fwd 2'),
         ('$a', 168, 132, -760, S_, 'KS19.JT', '5in/25 stbd aft 2'),
         ('$a', 164, 132, 600, S_, 'KS19.JT', '5in/25 stbd fwd'),
         ('$a', 164, 132, 720, S_, 'KS19.JT', '5in/25 stbd fwd 2'),
         ('$a', -168, 132, -880, P_, 'KS19.JT', '5in/25 port aft'),
         ('$a', -168, 132, -760, P_, 'KS19.JT', '5in/25 port aft 2'),
         ('$a', -164, 132, 600, P_, 'KS19.JT', '5in/25 port fwd'),
         ('$a', -164, 132, 720, P_, '20MM_4.JT', '.50 cal port fwd'),
         ('$a', 140, 260, 300, S_, '20MM_4.JT', '.50 cal bridge')]
NT_EYE = (128, 330, 280)
