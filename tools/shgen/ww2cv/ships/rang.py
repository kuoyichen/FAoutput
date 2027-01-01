"""USS Ranger CV-4（1944 年，Ms33 迷彩），Kuoyi 的 Trumpeter 05629 1/350 塗裝圖（800x554）。
量法：船身全長 234.4 m = 平面圖 px 60..743（683 px）→ K = 0.858 vu/px（0.343 m/px）。
平面圖艦艏朝左、右舷在上：f = (401.5 - px)·K，x = (308.5 - py)·K。
上側視 = 左舷（艦艏朝左）水線 y 214：px = 402 - f/K；下側視 = 右舷（艦艏朝右）水線 y 502：px = 400 + f/K；z = (水線 - py)·K。
飛行甲板 z 43.8（水線上 17.5 m）、機庫甲板 z 20；甲板深藍 + 白色虛線、兩端紅褐「4」、兩座 X 字升降機（取樣自平面圖）；
船身兩側整條投影迷彩（SIDESTRIP），右舷三支可倒煙囪（Ranger 的特徵，左右各三支）。"""
import numpy as np
from ships import _ref

NAME, NT_NAME = 'RANG', 'Ranger'
NT_LONG = 'Ranger Class CV-4'
SEED = 4
REF = 'RANG.png'
def ref_img(): return _ref.load(REF)
K = 0.858
def plan_px(f, x): return (401.5 - f / K, 308.5 - x / K)
def side_px(f, z, s):
    if s < 0: return (402 - f / K, 214 - z / K)
    return (400 + f / K, 502 - z / K)

ZB, ZQ, ZF, ZDB, ZD = -2, 20, 20, 40.5, 43.8
F_AFT, F_FWD = -277, 274
F_HAFT, F_HFWD = -222, 237
HB = 30.5
STEM = [(-2, 276.5), (0, 277), (10, 278.5), (20, 284)]
STERN = [(-2, -273), (0, -274), (10, -282), (20, -290)]
BOW_F, AFT_F = 150, -180
BOW0 = ([150, 200, 240, 265, 277], [HB, 26, 18, 9, 0])
BOW1 = ([150, 200, 245, 272, 284], [HB, 28.5, 22, 12, 0])
AFT0 = ([-274, -265, -245, -215, -180], [0, 10, 20, 27, HB])
AFT1 = ([-290, -284, -265, -235, -200, -180], [0, 13, 23, 28.5, 30.2, HB])
ST_HI = [-290, -284, -265, -240, -200, 240, 255, 265, 272, 280]
ST_MID = [-282, -240, -180, -100, 100, 237, 265]
ST_LOW = [-282, -180, 0, 237, 265]
PILLARS = [(-250, 18, ZQ), (255, 16, ZF)]

PORT = [(F_AFT, -27), (-262, -32), (258, -32), (F_FWD, -28)]
STBD = [(F_AFT, 27), (-262, 31.3), (258, 31.3), (F_FWD, 27)]

DECK_X0, DECK_X1 = -33.0, 32.0
WIRES = [-205, -190, -175, -160, -145]
FEAT = [(-262, -231, 'MARKA', None), (-37, 1.3, 'ELEV', -18), (46, 87, 'ELEV', 66.5), (220, 259, 'MARKF', None)]
SPAN_TILES = ('ELEV', 'MARKA', 'MARKF')
TILE_SPAN = {}
HALF = [('MARKA', 64), ('MARKF', 64)]
ELEV_X, ELEVF_X = (-8, 24.5), (-8, 24.5)
WIRE_SPAN = (-29, 28)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x48] * 10 + [0x49, 0x4a]
SEAM, SEAM2, XSTRIP = 0x49, 0x49, 0
LINES = [(-20, 'dash'), (0, 'dash'), (20, 'dash')]
LINE_C = 0x92
C_DECK, C_DECK2, C_UNDER = 0x48, 0x4a, 0x9d
C_HULL, C_RED, C_BOOT = 0x4b, 0xb2, 0x9f
C_UP, C_UPL, C_UPD = 0x4b, 0x4c, 0x4a
C_MID = 0x4b
C_ELEV, C_BOWPLATE = 0x48, 0x48
TILE_COL = {}
RAMPS = {'HULL': [0x4c, 0x4b, 0x4a, 0x48], 'UPPER': [0x4e, 0x4c, 0x4b, 0x4a]}
CAMO = [0x3a, 0x9e, 0x48, 0x4a, 0x4b, 0x4c, 0x4e, 0x4f, 0x33, 0x92, 0x9c, 0x9b, 0x9f]

SIDESTRIP = True
STRIP_F = (-292.0, 292.0)
# 平面圖取樣：深藍甲板 → 木板、白線、紅褐「4」、黑色
CL = [((40, 55, 73), 'wood'), ((25, 35, 50), 'wood'), ((230, 230, 230), 0x92), ((170, 175, 180), 0x92),
      ((95, 50, 40), 0x7e), ((60, 40, 35), 0x7e), ((15, 15, 20), 0x9e)]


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
    if name == 'MARKA': return P.sampled(w, 64, -262, -231, plan_px, CL, rng, r=0)
    if name == 'MARKF': return P.sampled(w, 64, 220, 259, plan_px, CL, rng, r=0)

def post_pic(P, img, rng):
    u0, u1, v0, v1 = P.TILES['ELEV']                      # X 字升降機（取樣自前升降機）
    img[v0:v1 + 1, u0:u1 + 1] = P.sampled(u1 - u0 + 1, v1 - v0 + 1, 46, 87, plan_px, CL, rng, r=0)

def OV_SIDE(p): return side_px(p[1], p[2], 1)
def OV_SIDE2(p): return side_px(p[1], p[2], -1)
def OV_PLAN(p): return plan_px(p[1], p[0])


# ---------------------------------------------------------------- 艦島、煙囪、砲、機銃
GUNS5 = [(-35, 150), (-35, 171), (34, 150), (34, 171), (-35, -205), (-35, -225), (34, -205), (34, -225)]
AA = [(-36, 230), (35, 232), (-36, -90), (-35, -250)]
FUNNELS = [-125, -144.5, -163.5]

def extras(B, detail):
    hi = detail >= 2
    # 煙囪：左右舷各三支，從船側伸出後向上（1944 固定直立）
    for s in (1, -1):
        if not hi:                                  # 低 LOD：一側一塊
            B.box(min(s * 32, s * 37), max(s * 32, s * 37), -167, -121, 26, 56, B.ramp('UPPER'), skip=('b',))
            continue
        for f in FUNNELS:
            e = abs(B.stbd_edge(f) if s > 0 else B.port_edge(f))
            x = s * (e + 2.3)                      # 內緣貼齊甲板邊（原本 34.5 隔開，Kuoyi 2026-12-15 浮空零件；再往內會穿過甲板）
            bot = B.rect_xy(x - 2.3, x + 2.3, f - 2.3, f + 2.3)
            top = B.rect_xy(x - 2.1, x + 2.1, f - 2.1, f + 2.1)
            B.frustum(bot, top, 26, 56, B.ramp('UPPER'), skip_top=True)
            B.poly([(p[0], p[1], 56) for p in top], (0, 0, 1), col=0x9f)
    for x, f in (GUNS5 if hi else []):
        s = 1 if x > 0 else -1
        B.gun(x, f, 39, detail, r=0, L=5, twin=False)
    # 小艦島（右舷，跨在甲板邊上）
    I0, I1 = -50, 30
    if hi: B.sponson(30, 39, I0 - 2, I1 + 2, 38, ZD)
    if detail == 0:
        B.box(24, 38, I0, I1, ZD, 62, B.ramp('UPPER'), skip=('b',)); return
    B.blk(24, 38, I0, I1, ZD, 54, 'ISL' if hi else None, c=2 if hi else 0)
    B.blk(25, 37, -35, 20, 54, 62, 'BRIDGE' if hi else None, c=2 if hi else 0)
    if hi:
        B.blk(26, 36, -25, 8, 62, 68, 'ISL2')
        B.box(28, 34, -18, -4, 68, 73, B.ramp('UPPER'), skip=('b',))       # 射控
        B.mast(31, -8, 68, 112, 1.3)                                        # 主桅
        B.box(27, 35, -13, -3, 92, 93.5, B.ramp('UPPER'))
        B.board(31, -14, -2, 94, 102, 'RADAR')                              # SK 雷達
        B.aa(31, -45, 54, detail); B.aa(31, 26, 54, detail)                 # 40 mm 四連裝（艦島前後）
        for x, f in AA:
            B.aa(x, f, 38, detail)
    else:
        B.box(30, 32, -9, -7, 62, 110, B.ramp('UPPER'), skip=('b',))


# ---------------------------------------------------------------- F2（世界單位 = vu*4）
WIRE_X = (-110, 110)
F2_WIRES = [-820, -760, -700, -640]
F2_TAKEOFF = (-30, 230)
F2_PARK = [(-60, -1040), (-60, -940), (-60, -840), (-60, -740), (-60, -640),
           (-56, 1000), (-56, 900), (-56, 800), (-56, 700), (-56, 600)]

def F2_BOXES(B, DT):
    return [(0x10, -124, 120, 0, DT, -1048, int(F_FWD * 4)),
            (0x0F, -108, 108, 120, DT, int(F_AFT * 4), -1048)]

# NT：8 門 5"/25 單裝（KS19 代用，hp0 = 唯一主武器 $8），40 mm 四連裝（M1939），20 mm（20MM_4）
P_, S_ = 49140, 16380
NT_HP = [('$8', 136, 156, 600, S_, 'KS19.JT', '5in/25 stbd fwd 1 (primary)'),
         ('$a', 136, 156, 684, S_, 'KS19.JT', '5in/25 stbd fwd 2'),
         ('$a', -140, 156, 600, P_, 'KS19.JT', '5in/25 port fwd 1'),
         ('$a', -140, 156, 684, P_, 'KS19.JT', '5in/25 port fwd 2'),
         ('$a', 136, 156, -820, S_, 'KS19.JT', '5in/25 stbd aft 1'),
         ('$a', 136, 156, -900, S_, 'KS19.JT', '5in/25 stbd aft 2'),
         ('$a', -140, 156, -820, P_, 'KS19.JT', '5in/25 port aft 1'),
         ('$a', -140, 156, -900, P_, 'KS19.JT', '5in/25 port aft 2'),
         ('$a', 124, 224, -180, S_, 'M1939.JT', '40mm quad island aft'),
         ('$a', 124, 224, 104, S_, 'M1939.JT', '40mm quad island fwd'),
         ('$a', -144, 152, 920, P_, '20MM_4.JT', '20mm port bow'),
         ('$a', -144, 152, -360, P_, '20MM_4.JT', '20mm port'),
         ('$a', 140, 152, 440, S_, '20MM_4.JT', '20mm stbd')]
NT_EYE = (128, 280, -40)
