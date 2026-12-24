#!/usr/bin/env python3
"""F-15 Eagle 外掛與派龍（Kuoyi 2026-12-24：以他的 F15.PT 為準，如同 F18 但沒有鳳凰）。
同 f18_stores.py 的機制（執行時讀這架飛機的掛架、FA 自己的武器模型、插進模型的 BSP；f14_stores.py 式的機型模組）。

Kuoyi 的 F15.PT（x, 上, 前 = 武器中心 / FA 發射點）：
  hp4  (0, -10, 0)    中線，預設空（掛油箱時畫）。機腹在 x 0 是上 -9，照 PT 油箱會一半埋進機身 → 油箱畫在 -14，1 單位高的短派龍
  hp5  (17, -11, 26)  AIM-120 ×4：進氣道外下角（外壁 x 16、底 -11.5），左右各兩發前後排列：前 fwd 26、後 fwd -14（一發長 + 間隔）
  hp6  (29, -7, 12)   F500.GAS ×2：機翼油箱派龍（機翼下表面約上 1.7）
  hp7  (25, -2, 19)   AIM-9M ×2：hp6 派龍內側的小派龍（1 單位厚的橫向掛架，從派龍側面伸到飛彈上方）
  hp9  (34, -2, 12)   AIM-120 ×2：hp6 派龍外側的小派龍
  hp8  (44, -2, 4)    AIM-120 ×2：外側機翼派龍
AIM-54 不畫（名稱表拿掉，掛了就當一般飛彈）。
其他武器（AGM、炸彈）不畫：只有 F-15C 會掛的外形，檔案才放得下（SH 上限約 64 KB）。
用法：python3 f15_stores.py 輸入.SH 輸出.SH [--static]
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import f18_stores as S
from f18g_growler import orient, FLAT, GREY

T, A9, AAM, NONE = S.TANK, S.AIM9, S.AAM, S.NONE
# 檔案上限（約 64 KB）：只帶 F-15C 會掛的外形（油箱、AIM-9、AIM-120/其他 AIM、AIM-7）；AIM-54（沒有鳳凰）、
# AGM / GBU / Mk-8x / JDAM 換成一個看不見的小零件（種類編號不變），掛了也不畫


def _empty():
    import fa_weapons
    fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 1
    V = [(0, 0, 0), (0, 1, 0), (0, 0, 1)]
    return V, [(FLAT, GREY, [0, 1, 2])]


for _k in (S.ARM, S.LGB, S.AIM54, S.JDAM): S.SHAPES[_k] = _empty


def _mk84():
    """Kuoyi 2026-12-24「能塞一個 MK84 炸彈嗎」：MK-8x / CBU 畫成 MK-84。FA 的 MK84.SH 放不進 64 KB，
    照它的尺寸（長 -21..15、菱形彈身 x ±3 / 上 0..-8、尾翼 ±5）做低面數版本：菱形彈身 + 十字尾翼（雙面）"""
    from f18g_growler import lathe, FLAT
    sec = [(0, 4), (3, 0), (0, -4), (-3, 0)]
    V, F, R = lathe(sec, [(15, 0, -4), (9, .8, -4), (0, 1, -4), (-12, 1, -4), (-19, .4, -4)], S.OLIVE)
    V = list(V); F = list(F)
    for p in ((5, -4), (-5, -4), (0, 2), (0, -10)):          # 尾翼：根在彈身尾段，尖到 ±5（左右）/ 上 2、下 -10
        x, u = p
        rx, ru = (round(x * .3), -4) if u == -4 else (0, round(-4 + (u + 4) * .3))
        i = len(V); V += [(rx, -13, ru), (x, -17, u), (x, -21, u), (rx, -20, ru)]
        q = [i, i + 1, i + 2, i + 3]
        F += [(FLAT, S.OLIVE, q), (FLAT, S.OLIVE, q[::-1])]
    return V, F


S.SHAPES[S.BOMB] = _mk84

PT = {4: (0, -14, 0), 5: (17, -11, 26), 6: (29, -7, 12), 7: (25, -2, 19), 8: (44, -2, 4), 9: (34, -2, 12)}
A5REAR = -37      # Kuoyi 2026-12-24：前發往後退，前發彈尾和後發彈頭只差 1 單位（AAM 長 -8..28 → 前 fwd 23、後 -14）
A5FRONT = -3
A5DOWN = -1       # 進氣道飛彈畫低 1：內側水平尾翼不插進進氣道底（-11.5）
WING_UNDER = {6: 1.7, 8: 2.1}
BELLY = -9


def att(st, kind, side=1, dfwd=0, dup=0):
    x, u, f = PT[st]
    return (side * x, round(u + S.top_of(kind)) + dup, f + dfwd)


S.SLOTS = {
    'BRL': (5, 1, AAM, att(5, AAM, -1, A5FRONT + A5REAR, A5DOWN)), 'BRR': (5, 2, AAM, att(5, AAM, 1, A5FRONT + A5REAR, A5DOWN)),
    'BFL': (5, 3, AAM, att(5, AAM, -1, A5FRONT, A5DOWN)),          'BFR': (5, 4, AAM, att(5, AAM, 1, A5FRONT, A5DOWN)),
    'L6': (6, 1, T, att(6, T, -1)),    'R6': (6, 2, T, att(6, T, 1)),
    'L7': (7, 1, A9, att(7, A9, -1)),  'R7': (7, 2, A9, att(7, A9, 1)),
    'L9': (9, 1, AAM, att(9, AAM, -1)), 'R9': (9, 2, AAM, att(9, AAM, 1)),
    'L8': (8, 1, AAM, att(8, AAM, -1)), 'R8': (8, 2, AAM, att(8, AAM, 1)),
    'C4': (4, 1, NONE, att(4, T)),
}


def solid(sections, col=GREY):
    """f14_stores.solid：上到下的截面 [(x 外, 上 外, x 內, 上 內, 前, 後)] 組成的封閉板"""
    V = []
    for xo, uo, xi, ui, f0, f1 in sections:
        V += [(xo, f0, uo), (xo, f1, uo), (xi, f0, ui), (xi, f1, ui)]
    F = []
    for k in range(len(sections) - 1):
        a, b = 4 * k, 4 * k + 4
        seg = [(FLAT, col, [a, a+1, b+1, b]), (FLAT, col, [a+2, a+3, b+3, b+2]),
               (FLAT, col, [a, a+2, b+2, b]), (FLAT, col, [a+1, a+3, b+3, b+1])]
        if k == 0: seg.append((FLAT, col, [a, a+1, a+3, a+2]))
        if k == len(sections) - 2: seg.append((FLAT, col, [b, b+1, b+3, b+2]))
        cen = [sum(V[i][j] for i in range(a, b + 4)) / 8 for j in range(3)]
        F += orient(V, seg, cen)
    return V, F


def box(xs, us, fs, col=GREY):
    """軸對齊方塊（零件座標 x, 前, 上）"""
    V = [(x, f, u) for x in xs for f in fs for u in us]
    q = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
    cen = (sum(xs) / 2, sum(fs) / 2, sum(us) / 2)
    return V, orient(V, [(FLAT, col, f) for f in q], cen)


PW = (0, 1)   # Kuoyi 2026-12-24「都縮到1」：垂直派龍寬 1（頂點只能是整數：右側 x 中心..+1、左側 -1..中心，左右對稱）


def wing_le(x):
    """機翼前緣的 fwd（右翼前緣 (21,34)→(66,-11)：fwd = 55 - x）"""
    return 55 - abs(x)


def wing_pylon(st, f_bot, f_top, side=1):
    """機翼派龍：底 = 外掛頂（上 0），頂伸進機翼 1 單位；寬 1；前緣後掠"""
    x, u, f = S.SLOTS['R%d' % st][3]
    H = round(WING_UNDER[st] + 1 - u)
    # Kuoyi 2026-12-24：派龍不可突出機翼前緣 → 頂端前緣最多到前緣後 1 單位，底端保持原本的後掠差
    lim = wing_le(x + PW[1]) - 1 - f
    if f_top[0] > lim:
        d = f_top[0] - lim
        f_top, f_bot = (lim, f_top[1]), (f_bot[0] - d, f_bot[1])
    xo, xi = (PW[1], PW[0]) if side > 0 else (-PW[0], -PW[1])
    return solid([(xo, H, xi, H, f_top[0], f_top[1]), (xo, 0, xi, 0, f_bot[0], f_bot[1])])


def rail(side_dx):
    """小派龍（hp7 / hp9）：1 單位厚的橫向掛架，零件原點 = 飛彈頂；side_dx = 伸到主派龍中心的 x"""
    xs = (0, side_dx) if side_dx > 0 else (side_dx, 0)
    return box(xs, (0, 1), (-6, 4))


_x6 = S.SLOTS['R6'][3][0]
_hc = BELLY + 1 - S.SLOTS['C4'][3][1]
S.PYLONS = {
    'pyW6R': wing_pylon(6, (10, -10), (12, -8)), 'pyW6L': wing_pylon(6, (10, -10), (12, -8), -1),
    'pyW8R': wing_pylon(8, (8, -8), (10, -6)),   'pyW8L': wing_pylon(8, (8, -8), (10, -6), -1),
    'pyC': solid([(PW[1], _hc, PW[0], _hc, 8, -8), (PW[1], 0, PW[0], 0, 7, -7)]),
    # 小派龍從飛彈頂伸到 6 號派龍的面（右 x 中心..+1：內側到中心、外側到中心 +1）
    'rI_R': rail(_x6 + PW[0] - S.SLOTS['R7'][3][0]), 'rI_L': rail(-(_x6 + PW[0] - S.SLOTS['R7'][3][0])),
    'rO_R': rail(_x6 + PW[1] - S.SLOTS['R9'][3][0]), 'rO_L': rail(-(_x6 + PW[1] - S.SLOTS['R9'][3][0])),
}


def f15_pylon_units():
    out = []
    for s in ('R6', 'L6', 'R8', 'L8'):
        x, u, f = S.SLOTS[s][3]; st = S.SLOTS[s][0]
        out.append(('py' + s, 'pyW%d%s' % (st, s[0]), (x, u, f), u + 8))
    for s, part in (('R7', 'rI_R'), ('L7', 'rI_L'), ('R9', 'rO_R'), ('L9', 'rO_L')):
        x, u, f = S.SLOTS[s][3]
        out.append(('py' + s, part, (x, u, f), u + 1))
    x, u, f = S.SLOTS['C4'][3]
    out.append(('pyC4', 'pyC', (x, u, f), u + 2))
    return out


S.PYLON_UNITS = f15_pylon_units


# 機翼下的外掛一律接在同一個機翼下表面分支（右 0x417d、左 0x4337），眼睛在機翼下方時由內往外畫
# （7 號小派龍 + AIM-9 → 6 號派龍 → 油箱 → 9 號小派龍 + AIM-120 → 8 號派龍 → AIM-120），
# 在機翼上方時整組先畫、被機翼蓋住。Kuoyi 2026-12-24：原本油箱 / 派龍被放到別的分支，從外側看會蓋掉 9 號飛彈
WING_T = {'R': 0x417d, 'L': 0x4337}
WING_EYE = 1     # 機翼下表面約上 1.7：眼睛低於上 1 時整組畫在機翼下表面之後
WING_SEQ = ('py%s7', '%s7', 'py%s6', '%s6', 'py%s9', '%s9', 'py%s8', '%s8')


def placer(c, ROOT, ugeo, ubox):
    import sh_order
    wing = {side: [f % side for f in WING_SEQ] for side in 'RL'}
    wnames = {u for v in wing.values() for u in v}
    big = sorted(ugeo, key=lambda u: -(ubox[u][1][0] - ubox[u][0][0]) * (ubox[u][1][1] - ubox[u][0][1]) * (ubox[u][1][2] - ubox[u][0][2]))
    rest = [u for u in big if u not in wnames]
    plan, refs, M, *_ = sh_order.place(c, ROOT, ugeo, ubox, [u for u in rest if u.startswith('py')] + [u for u in rest if not u.startswith('py')])
    for side, seq in wing.items():
        T = WING_T[side]
        assert T in M.refs, hex(T)
        for u in seq:
            if u not in ugeo: continue
            plan.setdefault(T, []).append((u, (0, -16384, 0), (0, -WING_EYE, 0)))
            print(f'  {u:5s} -> {hex(T)}  plane up - at {WING_EYE} (wing group, inboard -> outboard)')
        refs[T] = M.refs[T]
    return plan, refs


S.PLACER = placer
S.FALL_SLOTS = {'C4': 0, 'R6': 1, 'L6': 2}

if __name__ == '__main__':
    S.main()
