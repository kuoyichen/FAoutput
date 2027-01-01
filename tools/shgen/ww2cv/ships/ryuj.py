"""IJN Ryujo 龍驤（1942），Kuoyi 的三視圖 ryoju.webp（584x347，艦艏朝右，平面圖右舷在下，上側視 = 右舷，下側視 = 左舷）。
量測在 3 倍放大圖上做（原圖 px 換算）：船身全長 180 m = px 6.7..564 → 0.323 m/px → K = 0.808 vu/px；
f = (px - 285.4)·K，x = (py - 191.6)·K；上側視水線 y 88：z = (88 - py)·K → 飛行甲板 z 33.4、船身 z 12。
無艦島（艦橋在飛行甲板前端下）、雙層機庫封閉側面、右舷兩支下彎煙囪、四支無線桅；甲板淺木色、艉紅白條紋、
艉部降落圓圈 + 升降機 + 白框線、前升降機、防護網都從平面圖取樣。4 座 12.7 cm 連裝、25 mm 機銃。"""
import numpy as np
from ships import _ref

NAME, NT_NAME = 'RYUJ', 'Ryujo'
NT_LONG = 'Ryujo Class CVL'
SEED = 33
REF = 'RYUJ.png'
_IMG = None
def ref_img():
    global _IMG
    if _IMG is None:
        from PIL import Image
        im = Image.fromarray(_ref.load(REF).astype(np.uint8))
        _IMG = np.asarray(im.resize((im.size[0] * 3, im.size[1] * 3), Image.LANCZOS)).astype(int)
    return _IMG
K = 0.808
def plan_px(f, x): return (3 * (f / K + 285.4), 3 * (191.6 + x / K))
def OV_SIDE(p): return (p[1] / K + 285.4, 88 - p[2] / K)
def OV_PLAN(p): return (p[1] / K + 285.4, 191.6 + p[0] / K)

ZB, ZQ, ZF, ZDB, ZD = -2, 12, 12, 31.4, 33.4
F_AFT, F_FWD = -225.2, 177
F_HAFT, F_HFWD = -180.5, 177
HB = 25.4
STEM = [(-2, 217), (0, 218.3), (6, 221), (12, 225)]
STERN = [(-2, -220), (0, -221), (12, -226)]
BOW_F, AFT_F = 100, -160
BOW0 = ([100, 140, 180, 205, 218.3], [HB, 22, 16, 9, 0])
BOW1 = ([100, 145, 185, 210, 225], [HB, 24, 18, 10, 0])
AFT0 = ([-221, -213, -200, -180, -160], [0, 11, 18, 23, HB])
AFT1 = ([-226, -219, -205, -185, -160], [0, 13, 20, 24, HB])
ST_HI = [-226, -219, -210, -200, -190, -180.5, 185, 195, 205, 213, 220]
ST_MID = [-219, -200, -180.5, -80, 0, 80, 177, 205]
ST_LOW = [-219, -180.5, 0, 177, 210]
PILLARS = [(-215, 16, ZQ), (-195, 20, ZQ)]

PORT = [(F_AFT, -24), (-206, -24), (-204, -28.4), (F_FWD, -28.4)]
STBD = [(F_AFT, 24), (-206, 24), (-204, 28.4), (F_FWD, 28.4)]

DECK_X0, DECK_X1 = -29.0, 29.0
WIRES = [-110, -96, -82, -68]
FA_ = -205.5
FEAT = [(F_AFT, FA_, 'STRIPE', None), (FA_, -120, 'AFTC', None), (51.4, 80, 'ELEV', 65.7), (105, 130, 'BARR', None)]
SPAN_TILES = ('ELEV', 'STRIPE', 'AFTC', 'BARR')
TILE_SPAN = {}
HALF = [('STRIPE', 32), ('AFTC', 64), ('BARR', 64)]
ELEV_X, ELEVF_X = (-19, 20.5), (-19, 20.5)
WIRE_SPAN = (-26, 26)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x54] * 8 + [0x55, 0x63]
SEAM, SEAM2, XSTRIP = 0x55, 0x55, 0
LINES = [(0, 'dash'), (-23.5, 'solid'), (23.5, 'solid')]
LINE_C = 0x30
STEEL = 0x33
C_DECK, C_DECK2, C_UNDER = 0x54, 0x34, 0x36
C_HULL, C_RED, C_BOOT = 0x95, 0x7f, 0x9f
C_UP, C_UPL, C_UPD = 0x95, 0x93, 0x97
C_MID = 0x95
C_ELEV, C_BOWPLATE = 0x33, 0x33
TILE_COL = {'STRIPE': 0x91, 'AFTC': 0x54}
RAMPS = {'HULL': [0x93, 0x95, 0x97, 0x99], 'UPPER': [0x93, 0x95, 0x97, 0x99]}
HINO_WHITE, HINO_D = 0, 30

CL = [((205, 199, 179), 'wood'), ((208, 192, 176), 'wood'), ((192, 192, 160), 'wood'), ((168, 176, 179), STEEL),
      ((150, 155, 160), STEEL), ((250, 250, 250), 0x30), ((60, 60, 60), 0x9f), ((215, 90, 60), 0xa1)]


def half_tile(P, name, w, rng):
    if name == 'STRIPE': return P.stripe(w)
    if name == 'AFTC': return P.sampled(w, 64, FA_, -120, plan_px, CL, rng, r=1)
    if name == 'BARR': return P.sampled(w, 64, 105, 130, plan_px, CL, rng, r=1)

def post_pic(P, img, rng):
    u0, u1, v0, v1 = P.TILES['ELEV']
    img[v0:v1 + 1, u0:u1 + 1] = P.sampled(u1 - u0 + 1, v1 - v0 + 1, 51.4, 80, plan_px, CL, rng, r=1)


# ---------------------------------------------------------------- 煙囪、艦橋、砲、機銃
GUNS = [(-30, -40), (30, -40), (-30, 67.5), (30, 67.5)]
AA = [(-30, 13.4), (30, 13.4), (-29, 140), (29, 140), (-26, -195), (26, -195)]
MASTS = [(28, -78), (28, -49.6), (28, 87), (28, 135.6)]

def extras(B, detail):
    hi = detail >= 2
    for f0, f1 in ((-48, -36), (-26, -14)):                    # 右舷兩支下彎煙囪
        a = [(HB, f0, 18), (HB, f1, 18), (HB, f1, 26), (HB, f0, 26)]
        b = [(33, f0 + 1, 15), (33, f1 - 1, 15), (33, f1 - 1, 22), (33, f0 + 1, 22)]
        for k in range(4):
            q = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
            m = (np.array(a[k]) + a[(k + 1) % 4]) / 2 - np.mean(np.array(a), 0)
            B.poly(q, (m[0], m[1], m[2]), B.ramp('UPPER'))
        B.poly(b, (1, 0, -0.2), col=0x9f)
    if not hi: return
    B.blk(-16, 16, F_HFWD, F_HFWD + 5, 22, ZDB, 'BRIDGE', c=2)       # 艦橋（飛行甲板前端下）
    for x, f in GUNS: B.gun(x, f, 22, detail, r=5, L=5)
    for x, f in AA: B.aa(x, f, 26, detail)
    for x, f in MASTS: B.mast(x, f, ZD, 67, 0.9)


# ---------------------------------------------------------------- F2（世界單位 = vu*4）
WIRE_X = (-100, 100)
F2_WIRES = [-440, -384, -328, -272]
F2_TAKEOFF = (0, 120)
F2_PARK = [(60, -760), (60, -680), (60, -600), (60, -520), (60, -440), (-56, 600), (-56, 540), (-56, 480), (-56, 420), (-56, 360)]

def F2_BOXES(B, DT):
    return [(0x10, -113, 113, 0, DT, -820, int(F_FWD * 4)),
            (0x0F, -96, 96, 48, DT, int(F_AFT * 4), -820)]

# NT：4 座 12.7 cm 連裝（KS19，hp0 = 唯一主武器 $8），25 mm（M1939 / 20MM_4）
P_, S_ = 49140, 16380
NT_HP = [('$8', 120, 88, -160, S_, 'KS19.JT', '12.7cm twin stbd aft (primary)'),
         ('$a', -120, 88, -160, P_, 'KS19.JT', '12.7cm twin port aft'),
         ('$a', 120, 88, 270, S_, 'KS19.JT', '12.7cm twin stbd fwd'),
         ('$a', -120, 88, 270, P_, 'KS19.JT', '12.7cm twin port fwd'),
         ('$a', -120, 104, 54, P_, 'M1939.JT', '25mm twin port'),
         ('$a', 120, 104, 54, S_, 'M1939.JT', '25mm twin stbd'),
         ('$a', -116, 104, 560, P_, 'M1939.JT', '25mm twin port fwd'),
         ('$a', 116, 104, 560, S_, 'M1939.JT', '25mm twin stbd fwd'),
         ('$a', -104, 104, -780, P_, '20MM_4.JT', '25mm port aft'),
         ('$a', 104, 104, -780, S_, '20MM_4.JT', '25mm stbd aft'),
         ('$a', 0, 56, 860, 0, '20MM_4.JT', '25mm bow'),
         ('$a', 0, 56, -880, 0, '20MM_4.JT', '25mm stern'),
         ('$a', 116, 104, -400, S_, '20MM_4.JT', '13mm stbd')]
NT_EYE = (0, 108, 716)
