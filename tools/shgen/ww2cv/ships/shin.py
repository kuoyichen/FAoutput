"""IJN Shinano 信濃（1944），Kuoyi 的 Tamiya 1/350 塗裝圖（939x326，艦艏朝左，平面圖右舷在上，側視 = 左舷）。
量法：船身全長 266.1 m = px 15..797 → 0.3403 m/px → K = 0.851 vu/px；f = (406 - px)·K，x = (229.3 - py)·K；
側視水線 y 130（圖只畫到水線）：z = (130 - py)·K → 飛行甲板 z 33.2。
大和級船身：封閉艦艏到飛行甲板、艉部開放；右舷外伸大艦島 + 外傾煙囪（大鳳型）；甲板灰藍鋼板 + 白中線/虛線、
艏部白色放射線、艉紅白條紋、兩座八角升降機（取樣自平面圖）；船身綠色迷彩從左舷側視投影（SIDESTRIP，右舷用同一張）。"""
import numpy as np
from ships import _ref

NAME, NT_NAME = 'SHIN', 'Shinano'
NT_LONG = 'Shinano Class CV'
SEED = 110
REF = 'SHIN.png'
_IMG = None
def ref_img():
    global _IMG
    if _IMG is None:
        from PIL import Image
        im = Image.fromarray(_ref.load(REF).astype(np.uint8))
        _IMG = np.asarray(im.resize((im.size[0] * 2, im.size[1] * 2), Image.LANCZOS)).astype(int)
    return _IMG
K = 0.851
def plan_px(f, x): return (2 * (406 - f / K), 2 * (229.3 - x / K))       # 2 倍放大圖
def side_px(f, z, s): return (2 * (406 - f / K), 2 * (130 - z / K))
def OV_SIDE(p): return (406 - p[1] / K, 130 - p[2] / K)
def OV_PLAN(p): return (406 - p[1] / K, 229.3 - p[0] / K)

ZB, ZQ, ZF, ZDB, ZD = -2, 14, 31.2, 31.2, 33.2
F_AFT, F_FWD = -328.2, 315.7
F_HAFT, F_HFWD = -293, 300
HB = 45.4
STEM = [(-2, 316), (0, 317.4), (16, 323), (31.2, 332)]
STERN = [(-2, -328), (0, -330), (14, -332.5)]
BOW_F, AFT_F = 150, -220
BOW0 = ([150, 210, 255, 285, 305, 317.4], [HB, 40, 31, 21, 10, 0])
BOW1 = ([150, 220, 270, 300, 320, 332], [HB, 44, 37, 28, 15, 0])
AFT0 = ([-330, -318, -300, -270, -220], [0, 18, 31, 40, HB])
AFT1 = ([-332.5, -325, -305, -275, -220], [0, 22, 35, 42, HB])
ST_HI = [-332.5, -325, -318, -305, -293, -275, -250, -220, 220, 255, 275, 290, 305, 317, 325]
ST_MID = [-325, -293, -250, -150, 0, 150, 255, 300, 320]
ST_LOW = [-325, -250, 0, 270, 320]
PILLARS = [(-320, 30, ZQ), (-305, 40, ZQ)]

PORT = [(F_AFT, -38.9), (-265, -46), (130, -46), (F_FWD, -28.1)]
STBD = [(F_AFT, 44.8), (-265, 50.5), (110, 50.5), (F_FWD, 28.6)]

DECK_X0, DECK_X1 = -47.0, 51.0
WIRES = [-230, -215, -200, -185, -170, -155]
FEAT = [(F_AFT, -305.5, 'STRIPE', None), (-291, -257, 'ELEV', -274), (157.7, 194.6, 'ELEV', 176.1),
        (279, F_FWD, 'BOWK', None)]
SPAN_TILES = ('ELEV', 'STRIPE', 'BOWK')
TILE_SPAN = {}
HALF = [('STRIPE', 32), ('BOWK', 64)]
ELEV_X, ELEVF_X = (-17.6, 17.9), (-17.6, 17.9)
WIRE_SPAN = (-40, 44)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x4e] * 10 + [0x4f, 0x9a]
SEAM, SEAM2, XSTRIP = 0x4e, 0x4e, 0
LINES = [(-23.3, 'dash'), (0, 'solid'), (23.5, 'dash')]
LINE_C = 0x30
STEEL = 0x4e
C_DECK, C_DECK2, C_UNDER = 0x4e, 0x68, 0x6b
C_HULL, C_RED, C_BOOT = 0x68, 0xb2, 0x9f
C_UP, C_UPL, C_UPD = 0x67, 0x66, 0x69
C_MID = 0x67
C_ELEV, C_BOWPLATE = 0x4e, 0x4e
TILE_COL = {'STRIPE': 0x91, 'BOWK': STEEL}
RAMPS = {'HULL': [0x66, 0x67, 0x68, 0x69], 'UPPER': [0x66, 0x67, 0x68, 0x69]}
HINO_WHITE, HINO_D = 0, 30
CAMO = [0x65, 0x66, 0x67, 0x68, 0x69, 0x6a, 0x6b, 0x6c, 0x9a, 0x9c, 0x9d, 0x9f]

SIDESTRIP = True
STRIP_F = (-334.0, 334.0)
CL = [((143, 150, 170), 'wood'), ((128, 144, 160), 'wood'), ((235, 235, 240), 0x30), ((95, 100, 115), 0x9c),
      ((60, 60, 70), 0x9d)]


def sample(px, py, r=1):
    a = ref_img(); x, y = int(round(px)), int(round(py))
    y = min(max(y, 0), a.shape[0] - 1); x = min(max(x, 0), a.shape[1] - 1)
    return a[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3).mean(0)


def side_strip(P, s):
    import cv_pic
    u0, u1, v0, v1 = P.TILES['STRIPS']
    W, H = u1 - u0 + 1, v1 - v0 + 1
    fa, fb = STRIP_F
    rgb = np.zeros((H, W, 3))
    for v in range(H):
        z = ZDB - (v + 0.5) / H * (ZDB - ZB)
        for u in range(W):
            f = fa + (u + 0.5) / W * (fb - fa)
            rgb[v, u] = sample(*side_px(f, max(z, 0.6), s), r=2)
    out = cv_pic.nearest(rgb.reshape(-1, 3), CAMO).reshape(H, W).astype(np.uint8)
    zr = lambda z: int(round((ZDB - z) / (ZDB - ZB) * H))
    out[zr(0):, :] = C_RED
    out[zr(0) - 1, :] = C_BOOT
    return out


def half_tile(P, name, w, rng):
    if name == 'STRIPE': return P.stripe(w)
    if name == 'BOWK': return P.sampled(w, 64, 279, F_FWD, plan_px, CL, rng, r=1)

def post_pic(P, img, rng):
    u0, u1, v0, v1 = P.TILES['ELEV']
    img[v0:v1 + 1, u0:u1 + 1] = P.sampled(u1 - u0 + 1, v1 - v0 + 1, 157.7, 194.6, plan_px, CL, rng, r=1)


# ---------------------------------------------------------------- 艦島、煙囪、砲、機銃
GUNS = [(-52, 230), (-52, 200), (-52, -190), (-52, -220), (55, 230), (55, -150), (55, -190), (55, -220)]
AA = [(-50, 100), (-50, 20), (-50, -60), (-50, -120), (54, 160), (54, -100), (0, 326), (0, -330)]
MASTS = [(-48, 230), (-48, 130), (40, -230)]

def extras(B, detail):
    hi = detail >= 2
    # 艦島：右舷外伸（x 48..72），f -42..62；煙囪 f -33..-3.4 外傾
    if hi:
        B.box(48, 72, -48, 66, 22, ZD, B.ramp('UPPER'), skip=('l', 't'), cols={'b': C_UNDER})
        B.poly([(48, -48, ZD), (72, -48, ZD), (72, 66, ZD), (48, 66, ZD)], (0, 0, 1), col=C_DECK2)
    if detail == 0:
        B.box(50, 70, -42, 62, ZD, 58, B.ramp('UPPER'), skip=('b',))
        B.box(54, 68, -33, -3, 58, 78, B.ramp('UPPER'), skip=('b',))
        return
    B.blk(50, 70, -45, 62, ZD, 41, 'ISL' if hi else None, c=2 if hi else 0)
    B.blk(52, 68, -42, 39, 41, 52, 'ISL2' if hi else None, c=2 if hi else 0)
    B.blk(54, 66, 5, 35, 52, 60, 'BRIDGE' if hi else None, c=2 if hi else 0)
    fb = B.rect_xy(53, 67, -33, -3.4, 2 if hi else 0)
    ft = [(p[0] + 6, p[1]) for p in B.rect_xy(54, 66, -31, -5, 2 if hi else 0)]
    B.frustum(fb, ft, 52, 78, B.ramp('UPPER'), skip_top=True)
    B.poly([(p[0], p[1], 78) for p in ft], (0, 0, 1), col=0x9f)
    if hi:
        B.box(56, 64, 12, 24, 60, 65, B.ramp('UPPER'), cols={'b': C_UNDER})       # 射控
        B.mast(60, 30, 60, 86, 1.0)
        B.board(60, 24, 36, 70, 76, 'RADAR')
        for x, f in GUNS: B.gun(x, f, 24, detail, r=5.5, L=6)
        for x, f in AA: B.aa(x, f, 28 if abs(x) > 1 else ZD, detail)
        for x, f in MASTS: B.mast(x, f, ZD, 58, 0.9)


# ---------------------------------------------------------------- F2（世界單位 = vu*4）
WIRE_X = (-150, 150)
F2_WIRES = [-920, -860, -800, -740]
F2_TAKEOFF = (0, 300)
F2_PARK = [(-120, -1160), (-120, -1060), (-120, -960), (-120, -860), (-120, -760),
           (-100, 1100), (-100, 1000), (-100, 900), (-100, 800), (-100, 700)]

def F2_BOXES(B, DT):
    return [(0x10, -184, 202, 0, DT, -1060, 440),
            (0x10, -150, 150, 0, DT, 440, int(F_FWD * 4)),
            (0x0F, -150, 170, 120, DT, int(F_AFT * 4), -1060)]

# NT：8 座 12.7 cm 連裝（KS19，hp0 = 唯一主武器 $8），25 mm 三連裝（M1939 / 20MM_4）
P_, S_ = 49140, 16380
NT_HP = [('$8', 220, 96, 920, S_, 'KS19.JT', '12.7cm twin stbd fwd (primary)'),
         ('$a', 220, 96, -600, S_, 'KS19.JT', '12.7cm twin stbd aft 1'),
         ('$a', 220, 96, -760, S_, 'KS19.JT', '12.7cm twin stbd aft 2'),
         ('$a', 220, 96, -880, S_, 'KS19.JT', '12.7cm twin stbd aft 3'),
         ('$a', -208, 96, 920, P_, 'KS19.JT', '12.7cm twin port fwd 1'),
         ('$a', -208, 96, 800, P_, 'KS19.JT', '12.7cm twin port fwd 2'),
         ('$a', -208, 96, -760, P_, 'KS19.JT', '12.7cm twin port aft 1'),
         ('$a', -208, 96, -880, P_, 'KS19.JT', '12.7cm twin port aft 2'),
         ('$a', -200, 112, 400, P_, 'M1939.JT', '25mm triple port'),
         ('$a', -200, 112, -240, P_, 'M1939.JT', '25mm triple port aft'),
         ('$a', 216, 112, 640, S_, 'M1939.JT', '25mm triple stbd fwd'),
         ('$a', 216, 112, -400, S_, '20MM_4.JT', '25mm triple stbd'),
         ('$a', 0, 132, 1304, 0, '20MM_4.JT', '25mm triple bow')]
NT_EYE = (240, 236, 80)
