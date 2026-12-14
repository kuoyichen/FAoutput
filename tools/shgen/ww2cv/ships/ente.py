"""USS Enterprise CV-6（1944 年，Ms33/4ab 迷彩），Kuoyi 的 Grzegorz Nowak 1:700 圖（701x438）。
Yorktown 級同級艦：船身/甲板/艦島幾何直接用 york.py（平面圖量出來升降機、防護網位置和約克鎮圖一致）。
參考圖：平面圖甲板 x 10..648.75 px（244.4 m）→ Kp = 0.9566 vu/px，f = (px - 329.4)·Kp，x = (py - 228.75)·Kp；
上側視 = 右舷（艦艏朝右）水線 y 124，z = (124 - py)·0.982；下側視 = 左舷（艦艏朝左）水線 y 410，平面 px = 681 - 側視 px。
迷彩：船身兩側整條投影（SIDESTRIP），從兩張側視圖取色再量化成迷彩色；甲板深灰 + 兩端紅褐色「6」（從平面圖取形）+ 兩道黑色防護網。"""
import numpy as np
from ships.york import *          # noqa: F401,F403  幾何、艦島、武器同約克鎮
from ships import york as _Y
import os

NAME, NT_NAME = 'ENTE', 'Enterprise'
NT_LONG = 'Yorktown Class CV-6'
SEED = 6
REF = 'ENTE.png'
KP = 0.9566
def plan_px(f, x): return (f / KP + 329.4, 228.75 + x / KP)
def side_px(f, z, s):
    px = f / KP + 329.4
    if s > 0: return (px, 124 - z / 0.982)
    return (681 - px, 410 - z / 0.982)

SIDESTRIP = True
STRIP_F = (-312.0, 318.0)
FEAT = _Y.FEAT + [(-300, -258.4, 'MARKA', None), (254, 302, 'MARKF', None)]
SPAN_TILES = ('ELEV', 'ELEVF', 'BARR', 'MARKA', 'MARKF')
HALF = [('BARR', 64), ('MARKA', 64), ('MARKF', 64)]
WOODS = [0x9c] * 12 + [0x36, 0x40]
SEAM, SEAM2, XSTRIP = 0x40, 0x40, 0
C_DECK, C_DECK2, C_UNDER = 0x9c, 0x9b, 0x9d
C_HULL, C_RED, C_BOOT = 0x9b, 0xb2, 0x9f
C_UP, C_UPL, C_UPD = 0x9b, 0x99, 0x9c
C_MID = 0x9b
C_ELEV = 0x40
RAMPS = {'HULL': [0x99, 0x9a, 0x9b, 0x9c], 'UPPER': [0x99, 0x9a, 0x9b, 0x9c]}
MARK_C = 0x7f
CAMO = [0x48, 0x4a, 0x8f, 0x9b, 0x9c, 0x99, 0x67, 0x93, 0x95, 0xb2, 0xb3, 0x9f, 0x9e, 0x9d, 0x36]

_IMG = None
def img():
    global _IMG
    if _IMG is None:
        from PIL import Image
        _IMG = np.asarray(Image.open(os.path.join('/mnt/project-files/ww2cv/ref', REF)).convert('RGB')).astype(int)
    return _IMG

def sample(px, py, r=1):
    a = img(); x, y = int(round(px)), int(round(py))
    y = min(max(y, 0), a.shape[0] - 1); x = min(max(x, 0), a.shape[1] - 1)
    return a[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3).mean(0)

def side_strip(P, s):
    import cv_pic
    u0, u1, v0, v1 = P.TILES['STRIPS']
    W, H = u1 - u0 + 1, v1 - v0 + 1
    fa, fb = STRIP_F
    out = np.zeros((H, W), np.uint8)
    rgb = np.zeros((H, W, 3))
    for v in range(H):
        z = ZDB - (v + 0.5) / H * (ZDB - ZB)
        for u in range(W):
            f = fa + (u + 0.5) / W * (fb - fa)
            rgb[v, u] = sample(*side_px(f, z, s), r=1)
    out[:] = cv_pic.nearest(rgb.reshape(-1, 3), CAMO).reshape(H, W)
    zr = lambda z: int(round((ZDB - z) / (ZDB - ZB) * H))
    out[zr(0):, :] = C_RED                     # 水線下紅色、黑色水線帶
    out[zr(0) - 1, :] = C_BOOT
    return out

def mark(P, w, rng, fa, fb):
    """平面圖上的紅褐色「6」投影到木甲板 tile（span 模式：u 對應 fa..fb）"""
    a = P.wood(rng, 64, w)
    for v in range(64):
        x = P.X0 + (v + 0.5) / (P.PXV / 2)
        for u in range(w):
            f = fa + (u + 0.5) / w * (fb - fa)
            r, g, b = sample(*plan_px(f, x), r=0)
            if r - g > 8 and r - b > 6 and r < 95: a[v, u] = MARK_C
    return a

def half_tile(P, name, w, rng):
    if name == 'BARR':
        a = P.wood(rng, 64, w)
        a[:, w // 2 - 18:w // 2 + 18] = 0x9f
        return a
    if name == 'MARKA': return mark(P, w, rng, -300, -258.4)
    if name == 'MARKF': return mark(P, w, rng, 254, 302)

def OV_SIDE(p): return side_px(p[1], p[2], 1)
def OV_PLAN(p): return plan_px(p[1], p[0])
def OV_SIDE2(p): return side_px(p[1], p[2], -1)

# 1944：1.1 吋換成 40 mm 四連裝（L-60 = M1939 代用）；hp0 仍是唯一主武器
NT_HP = list(_Y.NT_HP)
NT_HP[8] = NT_HP[8][:6] + ('40mm quad island aft',)
NT_HP[9] = NT_HP[9][:6] + ('40mm quad island fwd',)
