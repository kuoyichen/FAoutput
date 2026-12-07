#!/usr/bin/env python3
"""庫茲涅佐夫號（Admiral Kuznetsov 063）共用尺寸：Kuoyi 2026-12-07 給的側視 + 俯視圖（576x324，艦艏朝右，
俯視圖上方 = 左舷）。全長 305 m = px 12.5..563 → 0.5535 m/px = 1.384 vu/px（vu = 0.4 m）。
座標 (X 右舷, f 前, z 上)；f = (px - 287.5) * 1.384，X = (py - 230.5) * 1.384（俯視圖 py），
z = (127.5 - y) * 1.384（側視圖 y，水線 = 紅色船底漆上緣 y 127.5）。"""
import math
import numpy as np

VU = 1.384
def F(px): return (px - 287.5) * VU
def X(py): return (py - 230.5) * VU

ZD, ZB, ZW, ZK, ZQ = 43, -6, 3, 22, 32     # 飛行甲板（側視 y 96.5）、船底、水線上、外伸部下緣（y 112）、艏部中層
F_AFT, F_FWD = -380, 381
R_F0, R_F1, R_H = 245.0, 381.0, 16.0       # 滑跳甲板：側視 px 465..563，升 11.5 px = 16 vu（出口約 13 度）
F_BOW = 225.0                              # 這之後甲板左右對稱、船身直接頂到甲板（艏部外飄）

def ramp_z(f):
    t = min(1.0, max(0.0, (f - R_F0) / (R_F1 - R_F0))); return ZD + R_H * t * t

# 艏部甲板半寬（俯視圖量）
W_BOW = [(F_BOW, 42.0), (294, 36.0), (366, 30.4), (F_FWD, 27.7)]
def w_bow(f): return float(np.interp(f, [p[0] for p in W_BOW], [p[1] for p in W_BOW]))

# 飛行甲板外形 (X, f)，從艦艉左舷開始逆時針（上視：先右舷往前，再左舷往後）
_STBD = [(13, 273), (24, 279), (48, 289), (372, 289), (378, 277), (444, 276)]
_PORT = [(390, 188), (372, 157), (96, 166), (84, 175), (48, 189), (24, 193), (13, 198)]
OUT = ([(X(py), max(F_AFT, F(px))) for px, py in _STBD] + [(w, f) for f, w in W_BOW] +
       [(-w, f) for f, w in W_BOW[::-1]] + [(X(py), max(F_AFT, F(px))) for px, py in _PORT])

def edge_x(f, side):
    """甲板邊 X（side -1 左舷 / +1 右舷）"""
    pts = sorted([p for p in OUT if (p[0] < 0) == (side < 0)], key=lambda p: p[1])
    return float(np.interp(f, [p[1] for p in pts], [p[0] for p in pts]))

# 斜角降落區：兩條紅線的中線 X = LC0 + LK*(f - LF0)，偏左 7.5 度；半寬 35 vu
LF0, LC0, LK = F(65), (224.25 - 230.5) * VU, -0.1315
LANG = math.degrees(math.atan(-LK))
LHW = 35.3
def lc(f): return LC0 + LK * (f - LF0)
WIRES = [F(px) for px in (98, 120, 145, 162)]          # 攔阻索（中線上）：後 → 前

# 起飛線（黃色虛線）：長跑道 3 號位從斜角甲板中段（JBD 前）到艦艏中央；1、2 號位在前段兩側
TO_LONG = ((F(190), X(197)), (F_FWD, 0.0))
TO_1 = ((F(350), X(212)), (F_FWD, 0.0))
TO_2 = ((F(347), X(257)), (F_FWD, 0.0))

# 起降點（白圈）、黃圈、白色實心圓
SPOTS = [(F(px), X(py)) for px, py in ((38, 218), (82, 215), (130, 188), (222, 194), (270, 194), (313, 182),
                                        (359, 181), (390, 213), (433, 216))]
YSPOT = (F(60), X(228))
DISC = (F(121), X(218))
SPOT_R = 9.7
# 右舷舷側升降機（俯視圖中的深色方框）
LIFTS = [(F(128), F(157)), (F(305), F(333))]
LIFT_X = (X(262), X(289))
# 噴流偏流板（JBD）(f0, f1, X0, X1)
JBD = [(F(342), F(350), X(202), X(222)), (F(342), F(350), X(247), X(260)), (F(177), F(186), X(187), X(205))]
# 花崗岩（P-700）垂直發射艙蓋 6x2（滑跳甲板前段）
GRANIT = (F(432), F(472), X(225), X(240))

# 艦島（俯視 px 163..297 / py 262..296，側視 y 98..24）
def ZI(y): return ZD + (96.5 - y) * VU
