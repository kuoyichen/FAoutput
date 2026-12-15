"""USS Independence CVL-22（1943-44，Ms33 迷彩），Kuoyi 的側視 + 平面圖（612x262，艦艏朝左，平面圖右舷在上）。
量測在 3 倍放大圖（1836x786）上做：船身全長 189.7 m = 原圖 px 163..593 → K3 = 0.3677 vu/px（放大 px）。
平面圖 f = (1134 - px)·K3，x = (642 - py)·K3；側視（左舷，艦艏朝左）同 px 刻度，水線 y 415.5：z = (415.5 - py)·K3。
克里夫蘭級輕巡船身：飛行甲板 z 37、船身上緣 z 18.5、艏樓伸出甲板前；右舷小艦島 + 四支外伸煙囪（兩兩一組）；
甲板藍色 + 白色虛線、兩端黑色「22」、兩座升降機（取樣自平面圖）；船身兩側迷彩從左舷側視投影（右舷用同一張）。"""
import numpy as np
from ships import _ref

NAME, NT_NAME = 'INDE', 'Independence'
NT_LONG = 'Independence Class CVL-22'
SEED = 22
REF = 'INDE.png'
_IMG = None
def ref_img():
    global _IMG
    if _IMG is None:
        from PIL import Image
        im = Image.fromarray(_ref.load(REF).astype(np.uint8))
        _IMG = np.asarray(im.resize((im.size[0] * 3, im.size[1] * 3), Image.LANCZOS)).astype(int)
    return _IMG
K = 0.3677
def plan_px(f, x): return (1134 - f / K, 642 - x / K)
def side_px(f, z, s): return (1134 - f / K, 415.5 - z / K)

ZB, ZQ, ZF, ZDB, ZD = -2, 18.5, 18.5, 35, 37
F_AFT, F_FWD = -221, 194.5
F_HAFT, F_HFWD = -214, 188
HB = 27.2
STEM = [(-2, 231), (0, 231.6), (10, 234), (18.5, 237)]
STERN = [(-2, -217), (0, -218), (18.5, -223)]
BOW_F, AFT_F = 120, -160
BOW0 = ([120, 160, 195, 218, 231.6], [HB, 24, 17, 9, 0])
BOW1 = ([120, 165, 200, 225, 237], [HB, 26, 20, 11, 0])
AFT0 = ([-218, -210, -195, -180, -160], [0, 12, 21, 25.5, HB])
AFT1 = ([-223, -217, -200, -180, -160], [0, 16, 24, 26.8, HB])
ST_HI = [-223, -217, -205, -190, -170, 195, 210, 222, 232]
ST_MID = [-217, -190, -120, 0, 120, 188, 222]
ST_LOW = [-217, -150, 0, 188, 222]
PILLARS = [(-218, 16, ZQ)]

PORT = [(F_AFT, -28.7), (F_FWD, -28.7)]
STBD = [(F_AFT, 30.1), (F_FWD, 30.1)]

DECK_X0, DECK_X1 = -29.0, 31.0
WIRES = [-115, -100, -85, -70]
FEAT = [(-208, -163, 'MARKA', None), (-149, -118, 'ELEV', -133.5), (63.2, 94, 'ELEV', 78.6), (139, 185, 'MARKF', None)]
SPAN_TILES = ('ELEV', 'MARKA', 'MARKF')
TILE_SPAN = {}
HALF = [('MARKA', 64), ('MARKF', 64)]
ELEV_X, ELEVF_X = (-15.8, 17.3), (-15.8, 17.3)
WIRE_SPAN = (-26, 27)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x5c] * 5 + [0x34] * 3 + [0x5d] * 2 + [0x35] * 2 + [0x5b]     # 褐灰木甲板（Kuoyi 2026-12-15 照片）
SEAM, SEAM2, XSTRIP = 0x5d, 0x5d, 0
LINES = [(-21.3, 'dash'), (0, 'dash'), (23.5, 'dash')]
LINE_C = 0x31
C_DECK, C_DECK2, C_UNDER = 0x5c, 0x37, 0x39
C_HULL, C_RED, C_BOOT = 0x36, 0xb1, 0x9f
C_UP, C_UPL, C_UPD = 0x94, 0x32, 0x36
C_MID = 0x94
C_ELEV, C_BOWPLATE = 0x5c, 0x5c
TILE_COL = {}
RAMPS = {'HULL': [0x33, 0x34, 0x36, 0x37], 'UPPER': [0x32, 0x94, 0x34, 0x36]}
CAMO = [0x3a, 0x39, 0x38, 0x4a, 0x36, 0x4c, 0x98, 0x94, 0x32, 0x31, 0x9f]

SIDESTRIP = True
STRIP_F = (-226.0, 240.0)
CL = [((64, 99, 131), 'wood'), ((48, 80, 112), 'wood'), ((80, 112, 140), 'wood'), ((235, 240, 245), 0x31),
      ((20, 20, 25), 0x9f), ((35, 45, 60), 0x9f)]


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
            rgb[v, u] = sample(*side_px(f, z, s), r=1)
    out = cv_pic.nearest(rgb.reshape(-1, 3), CAMO).reshape(H, W).astype(np.uint8)
    zr = lambda z: int(round((ZDB - z) / (ZDB - ZB) * H))
    out[zr(0):, :] = C_RED
    out[zr(0) - 1, :] = C_BOOT
    return out


def half_tile(P, name, w, rng):
    if name == 'MARKA': return P.sampled(w, 64, -208, -163, plan_px, CL, rng, r=1)
    if name == 'MARKF': return P.sampled(w, 64, 139, 185, plan_px, CL, rng, r=1)

def post_pic(P, img, rng):
    u0, u1, v0, v1 = P.TILES['ELEV']
    img[v0:v1 + 1, u0:u1 + 1] = P.sampled(u1 - u0 + 1, v1 - v0 + 1, 63.2, 94, plan_px, CL, rng, r=1)

def OV_SIDE(p): return ((1134 - p[1] / K) / 3, (415.5 - p[2] / K) / 3)
def OV_PLAN(p): return ((1134 - p[1] / K) / 3, (642 - p[0] / K) / 3)


# ---------------------------------------------------------------- 艦島、煙囪、砲
FUNNELS = [(45.5, 52.6), (26.5, 32.8), (-18.7, -11.4), (-37.2, -29.8)]
AA = [(-31, 150), (31, 150), (-31, -190), (30, -190), (-31, -60), (-31, 40)]

def extras(B, detail):
    hi = detail >= 2
    # 四支煙囪：從右舷船側伸出（z 24..30）再直立到 z 62
    if not hi:
        B.box(31, 40, -37, 53, 24, 60, B.ramp('UPPER'), skip=('b',))
    else:
        for f0, f1 in FUNNELS:
            B.box(HB, 41, f0, f1, 24, 30, B.ramp('UPPER'), skip=('t',))
            B.box(36, 41.5, f0, f1, 30, 62, B.ramp('UPPER'), skip=('b', 't'))
            B.poly([(36, f0, 62), (41.5, f0, 62), (41.5, f1, 62), (36, f1, 62)], (0, 0, 1), col=0x9f)
    # 小艦島（右舷前段，跨在甲板邊上）
    I0, I1 = 56, 86
    if hi: B.sponson(27, 37, I0 - 2, I1 + 2, 33, ZD)
    if detail == 0:
        B.box(28, 37, I0, I1, ZD, 52, B.ramp('UPPER'), skip=('b',)); return
    B.blk(28, 37, I0, I1, ZD, 47, 'ISL' if hi else None, c=2 if hi else 0)
    B.blk(29, 36, I0 + 4, I1 - 6, 47, 53, 'BRIDGE' if hi else None, c=2 if hi else 0)
    if hi:
        B.mast(32.5, 70, 53, 86, 1.0)
        B.box(29, 36, 66, 74, 74, 75.5, B.ramp('UPPER'))
        B.board(32.5, 64, 76, 76.5, 83, 'RADAR')
        B.mast(30, 105, ZD, 64, 0.8)                                       # 吊車
        for x, f in AA: B.aa(x, f, 34, detail)


# ---------------------------------------------------------------- F2
WIRE_X = (-100, 100)
F2_WIRES = [-460, -400, -340, -280]
F2_TAKEOFF = (-20, 140)
F2_PARK = [(-60, -820), (-60, -740), (-60, -660), (-60, -580), (-60, -500),
           (-56, 740), (-56, 660), (-56, 580), (-56, 500), (-56, 420)]

def F2_BOXES(B, DT):
    return [(0x10, -114, 120, 0, DT, -840, int(F_FWD * 4)),
            (0x0F, -100, 100, 72, DT, int(F_AFT * 4), -840)]

# NT：40 mm 雙聯/四連裝（M1939 代用，hp0 = 唯一主武器 $8）、20 mm（20MM_4）
P_, S_ = 49140, 16380
NT_HP = [('$8', -124, 136, 600, P_, 'M1939.JT', '40mm quad port fwd (primary)'),
         ('$a', 124, 136, 600, S_, 'M1939.JT', '40mm quad stbd fwd'),
         ('$a', -124, 136, -760, P_, 'M1939.JT', '40mm quad port aft'),
         ('$a', 120, 136, -760, S_, 'M1939.JT', '40mm quad stbd aft'),
         ('$a', -124, 136, -240, P_, 'M1939.JT', '40mm twin port'),
         ('$a', -124, 136, 160, P_, 'M1939.JT', '40mm twin port fwd'),
         ('$a', 140, 200, 280, S_, 'M1939.JT', '40mm twin island'),
         ('$a', 124, 136, -400, S_, 'M1939.JT', '40mm twin stbd aft'),
         ('$a', -120, 140, 400, P_, '20MM_4.JT', '20mm port fwd'),
         ('$a', -120, 140, -480, P_, '20MM_4.JT', '20mm port aft'),
         ('$a', 120, 140, 400, S_, '20MM_4.JT', '20mm stbd fwd'),
         ('$a', 120, 140, -560, S_, '20MM_4.JT', '20mm stbd aft'),
         ('$a', 0, 100, -860, 0, '20MM_4.JT', '20mm stern')]
NT_EYE = (130, 200, 280)
