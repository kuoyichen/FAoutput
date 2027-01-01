"""USS Yorktown CV-5（1942 年，Midway 時期），Kuoyi 的 Trumpeter 1/350 塗裝圖（800x555，艦艏朝右，平面圖右舷在下）。
量法：平面圖飛行甲板 x 38.75..627.5 px = 802 ft = 244.4 m → K = 1.0378 vu/px，f = (px - 333.1)·K，x = (py - 295.4)·K。
側視圖（上）：水線 y 203，比例 2.33 px/m（z = (203 - py)·1.073）；側視 px → 平面 px：p = 1.021·px - 4.6。
甲板 z 41（水線上 16 m）、船身/機庫甲板 z 22、半寬 31.7（水線寬 25.4 m）。
顏色照圖：船身海軍藍、機庫側/艦島藍灰、甲板藍灰（Deck Blue）木板、水線下紅。"""
import numpy as np

NAME, NT_NAME = 'YORK', 'Yorktown'
NT_LONG = 'Yorktown Class CV'
SEED = 5
REF = 'YORK.png'
K = 1.0378
def f_px(px): return (px - 333.1) * K
def side_f(px): return f_px(px * 1.021 - 4.6)
def side_z(py): return (203 - py) * 1.073

ZB, ZQ, ZF, ZDB, ZD = -2, 22, 22, 38, 41
F_AFT, F_FWD = -305.5, 305.5
F_HAFT, F_HFWD = -175, 237
HB = 31.7
STEM = [(-2, 305.5), (0, 306.4), (11, 310.5), (22, 314.6)]
STERN = [(-2, -297), (0, -297.5), (22, -303)]
BOW_F, AFT_F = 150, -200
BOW0 = ([150, 200, 245, 280, 300, 306.4], [HB, 28, 21, 12, 4, 0])
BOW1 = ([150, 200, 245, 280, 300, 314.6], [HB, 30.5, 26, 18, 9, 0])
AFT0 = ([-297.5, -290, -270, -240, -200], [0, 10, 18, 26, HB])
AFT1 = ([-303, -298, -285, -260, -220, -200], [0, 12, 22, 29, 31.5, HB])
ST_HI = [-303, -297, -285, -260, -230, -200, 245, 265, 282, 297, 306]
ST_MID = [-297, -260, -200, -100, 100, 237, 282]
ST_LOW = [-297, -200, 0, 237, 282]
PILLARS = [(-250, 18, ZQ), (-205, 22, ZQ), (270, 14, ZF)]

PORT = [(F_AFT, -30.2), (-198, -30.2), (-138, -36.9), (-55, -40.1), (-20, -41.9), (131.8, -41.9), (142, -36.4),
        (183.7, -32.8), (277, -32.8), (F_FWD, -26.5)]
STBD = [(F_AFT, 30.2), (277, 30.8), (F_FWD, 25.6)]

# 甲板 tile（u 64 px = 36 vu；SPAN_TILES 整格對應 feature 範圍）
DECK_X0, DECK_X1 = -42.0, 32.0
WIRES = [-200, -180, -160, -140, -120]
FEAT = [(-258.4, -221, 'ELEV', -239.7), (-80.7, -42.8, 'ELEV', -61.7), (188.8, 219.9, 'ELEVF', 204.3),
        (101.8, 117.4, 'BARR', 109.6), (225, 240, 'BARR', 232.5)]
SPAN_TILES = ('ELEV', 'ELEVF', 'BARR')
TILE_SPAN = {}
HALF = [('BARR', 64), ('WIND', 32)]
ELEV_X, ELEVF_X = (-18, 19), (-19, 16)
WIRE_SPAN = (-30, 29)
PLANK_DIR, PLANK_W = 'f', 4
WOODS = [0x4c] * 10 + [0x4b, 0x4d]
SEAM, SEAM2, XSTRIP = 0x4b, 0x4a, 16
LINES = [(-24, 'dash'), (2, 'dash'), (22, 'dash')]
LINE_C = 0x91
C_DECK, C_DECK2, C_UNDER = 0x4c, 0x4b, 0x48
C_HULL, C_RED, C_BOOT = 0x8d, 0xb1, 0x9f
C_UP, C_UPL, C_UPD = 0x4e, 0x4f, 0x4c
C_MID = 0x4e
C_ELEV, C_BOWPLATE = 0x4b, 0x4c
TILE_COL = {}
RAMPS = {'HULL': [0x8c, 0x8d, 0x8e, 0x8f], 'UPPER': [0x4f, 0x4e, 0x4c, 0x4b]}

def half_tile(P, name, w, rng):
    if name == 'BARR': return P.barr(rng, w)
    if name == 'WIND': return P.wind(rng, w)


# ---------------------------------------------------------------- 艦島、砲、機銃
GUNS5 = [(-40, -248), (-40, -228), (38, -248), (38, -228), (-39, 198), (-39, 220), (36, 198), (36, 220)]
AA = [(-44, -135), (-44, -112), (-43, 152), (-43, 172), (35, -160), (35, -135), (36, 125), (36, 150)]

def extras(B, detail):
    hi = detail >= 2
    # 5 吋砲的外伸平台（甲板下）+ 砲
    for x, f in (GUNS5 if hi else []):
        s = 1 if x > 0 else -1
        B.sponson(s * HB, x + s * 3, f - 8, f + 8, 33, 35)
        B.gun(x, f, 35, detail, r=0, L=6, twin=False)
    # 艦島（右舷，跨在甲板邊上）
    if hi: B.sponson(30.2, 38, -88, 86, 36, ZD)
    if detail == 0:
        B.box(21, 37, -86, 84, ZD, 61, B.ramp('UPPER'), skip=('b',))
        B.box(25, 35, -13, 37, 61, 81, B.ramp('UPPER'), skip=('b',))
        return
    B.blk(21, 37, -86, 84, ZD, 51.5, 'ISL' if hi else None, c=2 if hi else 0)
    B.blk(22, 36, -72, 52, 51.5, 61, 'ISL2' if hi else None)
    # 煙囪（大型、頂部黑）
    fb = B.rect_xy(24, 36, -16, 40, 3); ft = B.rect_xy(25, 35, -13, 37, 3)
    B.frustum(fb, ft, 61, 81, B.ramp('UPPER'), skip_top=True)
    B.poly([(p[0], p[1], 81) for p in ft], (0, 0, 1), col=0x9f)
    if hi:
        B.blk(23, 35, -52, -22, 61, 69, 'BRIDGE', c=2)            # 艦橋
        B.blk(25, 33, -47, -32, 69, 74, 'ISL2')                    # 射控
        B.box(27, 31, -45, -36, 74, 78, B.ramp('UPPER'), skip=('b',))
        B.mast(29.5, -33, 61, 119, 1.4)                            # 三腳桅主桿
        B.box(25, 34, -37, -29, 96, 97.5, B.ramp('UPPER'))         # 桅頂平台
        B.board(29.5, -39, -27, 98, 106, 'RADAR')                  # CXAM 雷達
        B.mast(30, 20, 81, 113, 1.0)                               # 後桅
        B.box(28, 33, 64, 70, 51.5, 56, B.ramp('UPPER'), skip=('b',))   # 吊車基座
        B.barrel_flat(np.array([30.5, 66, 55]), (-0.2, 1), 22, 0.5, 0.5)   # 吊臂
        B.aa(29, -80, 51.5, detail); B.aa(29, 75, 51.5, detail)     # 1.1 吋四連裝（艦島前後）
    else:
        B.box(29, 30.5, -34, -32, 61, 110, B.ramp('UPPER'), skip=('b',))
    if hi:
        for x, f in AA:
            s = 1 if x > 0 else -1
            B.aa(x, f, 36, detail)


# ---------------------------------------------------------------- F2（世界單位 = vu*4）
WIRE_X = (-110, 110)
F2_WIRES = [-800, -720, -640, -560]          # 0x12（最後）… 0x15
F2_TAKEOFF = (-40, 240)
F2_PARK = [(100, -1100), (100, -980), (100, -860), (100, -740), (100, -620),
           (96, 1080), (96, 960), (96, 840), (96, 720), (96, 600)][:10]

def F2_BOXES(B, DT):
    return [(0x10, -121, 121, 0, DT, -1150, int(F_FWD * 4)),
            (0x10, -167, -121, 0, DT, -552, 528),
            (0x0F, -121, 121, 120, DT, int(F_AFT * 4), -1150)]

# NT：8 門 5"/38 單裝（KS19 代用，hp0 = 唯一主武器 $8），1.1 吋四連裝（M1939），20 mm（20MM_4）
P_, S_ = 49140, 16380
NT_HP = [('$8', 152, 140, -992, S_, 'KS19.JT', '5in/38 stbd aft 1 (primary)'),
         ('$a', 152, 140, -912, S_, 'KS19.JT', '5in/38 stbd aft 2'),
         ('$a', -160, 140, -992, P_, 'KS19.JT', '5in/38 port aft 1'),
         ('$a', -160, 140, -912, P_, 'KS19.JT', '5in/38 port aft 2'),
         ('$a', 144, 140, 792, S_, 'KS19.JT', '5in/38 stbd fwd 1'),
         ('$a', 144, 140, 880, S_, 'KS19.JT', '5in/38 stbd fwd 2'),
         ('$a', -156, 140, 792, P_, 'KS19.JT', '5in/38 port fwd 1'),
         ('$a', -156, 140, 880, P_, 'KS19.JT', '5in/38 port fwd 2'),
         ('$a', 116, 212, -320, S_, 'M1939.JT', '1.1in quad island aft'),
         ('$a', 116, 212, 300, S_, 'M1939.JT', '1.1in quad island fwd'),
         ('$a', -176, 148, -500, P_, '20MM_4.JT', '20mm port aft'),
         ('$a', -172, 148, 640, P_, '20MM_4.JT', '20mm port fwd'),
         ('$a', 144, 148, 560, S_, '20MM_4.JT', '20mm stbd fwd')]
NT_EYE = (120, 250, -160)

# 疊圖投影（SH 點 (x, f, z) → 參考圖 px）
def OV_SIDE(p): return ((p[1] / K + 333.1 + 4.6) / 1.021, 203 - p[2] / 1.073)
def OV_PLAN(p): return (p[1] / K + 333.1, 295.4 + p[0] / K)
