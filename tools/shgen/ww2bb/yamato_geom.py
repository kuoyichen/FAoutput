"""大和（1945 年 4 月，天一號作戰時的樣子）幾何。量自 Kuoyi 2026-12-16 給的模型說明圖（ref/YAMATO.png 1200x504，
側視 + 俯視，艦艏在左）：艦艏 px 22、艦艉 px 1130 = 全長 263 m → 0.2374 m/px；側視水線 y 213.5、俯視中線 y 390.5。
座標同 iowa_geom：公尺（x 右舷、f 前、z 上，水線 z = 0，船中 f = 0），×2.5 = SH 單位。
武器（1945）：46 cm 三聯 x3、15.5 cm 三聯 x2（艦首尾中線）、12.7 cm 雙聯高角砲 x12（每舷 6）、25 mm 三聯（部分做成靜態）。
用法：BB_GEOM=yamato_geom python3 bb_build.py ../../../SH/WASP.SH OUT/YAMATO.SH"""
import math
import numpy as np

VU = 2.5
def m(v): return v * VU

PICNAME, PICNAME_A = '_YAMATO.PIC', '_YAMATOW.PIC'     # 8.3：_YAMATO_A 太長 → _YAMATOW
REF = dict(bow_x=22.0, f_bow=131.5, k=0.2374, yc=390.5)  # yamato_pic.py 取樣用

# ---------------------------------------------------------------- 顏色：吳海軍工廠灰（整艘灰，水線下紅看不到）
HAZE = [0x99, 0x9a, 0x9b, 0x9c]
HAZE_D = [0x9a, 0x9b, 0x9c, 0x9d]
NAVY = HAZE
DARK = [0x9c, 0x9d, 0x9d, 0x9e]
STEEL = [0x97, 0x98, 0x99, 0x9a]
C_BOOT, C_TOP, C_DECKB, C_WIN = 0x9e, 0x9f, 0x9b, 0x9e
TEAK = True

# ---------------------------------------------------------------- 船身線
HD = [(-133.0, 0.0), (-132.0, 4.0), (-129.0, 6.5), (-125.0, 9.0), (-120.0, 11.5), (-112.0, 14.5), (-105.0, 16.5),
      (-95.0, 17.8), (-84.0, 18.6), (-77.0, 19.8), (8.5, 19.8), (22.8, 19.6), (29.9, 18.9), (37.0, 18.2), (44.1, 17.7),
      (51.3, 17.0), (58.4, 15.8), (65.5, 14.6), (72.6, 13.9), (79.7, 12.2), (86.9, 10.8), (94.0, 9.4), (101.1, 8.2),
      (108.2, 7.5), (115.4, 6.5), (122.5, 6.05), (126.8, 5.6), (128.7, 5.1), (129.6, 4.4), (130.6, 3.0), (131.5, 0.0)]
ZD = [(-133.0, 8.2), (-100, 8.0), (-60, 7.9), (0, 7.8), (60, 7.9), (75, 8.0), (90, 8.6), (105, 9.1), (115, 9.6),
      (125, 10.3), (131.5, 11.3)]
F_STEM_WL, F_STEM_DK = 127.5, 131.5
F_STERN_WL, F_STERN_DK = -129.5, -133.0
ZB, ZT, ZN = -0.5, 0.8, 4.0
DECK_X = 20.0                          # 甲板貼圖 v：x -20..20
DECK_NS, DECK_ROWS = 6, 128            # v2（Kuoyi「艦艉鋼甲板解析度低」）：6 條 x 128 列 → 0.17 m x 0.31 m 一格（v1 0.35 x 0.63）
WALL_V0, PIC_H = 768, 832              # 側牆在 768-831 列；PIC 256x832（< 1024 列上限），u16 UV
WALL_F0, WALL_Z0 = -50.0, 7.8          # 側牆貼圖 u = (f+50)*2.9，v = (z-7.8)*2.9

def hd(f): return float(np.interp(f, *zip(*HD)))
def zd(f): return float(np.interp(f, *zip(*ZD)))
def hw(f):
    k = F_STEM_DK / F_STEM_WL if f > 0 else F_STERN_DK / F_STERN_WL
    return hd(f * k)
def stem(z):
    t = max(0.0, min(1.0, z / ZD[-1][1]))
    return F_STEM_WL + (F_STEM_DK - F_STEM_WL) * t ** 1.25
def stern(z):
    t = max(0.0, min(1.0, z / ZD[0][1]))
    return F_STERN_WL + (F_STERN_DK - F_STERN_WL) * t
def hb(f, z):
    zt = zd(f)
    if z >= zt: return hd(f)
    if z <= 0: return hw(f)
    t = z / zt
    return hw(f) + (hd(f) - hw(f)) * t ** 1.6

ST_HI = [-131.5, -129, -125, -120, -112, -104, -94, -80, -60, -40, -20, 0, 20, 40, 58, 72, 86, 100, 112, 122, 127.5, 130]
ST_MID = [-130, -122, -106, -84, -60, -30, 0, 30, 60, 84, 106, 122, 129]
ST_LOW = [-127, -100, -45, 30, 84, 122]

# ---------------------------------------------------------------- 46 cm 九四式三聯裝
TURRETS = [dict(name='T1', f=49.4, z0=7.9, zr=9.0, stow=0, arc=150),
           dict(name='T2', f=27.8, z0=7.8, zr=13.5, stow=0, arc=150, aa=True),
           dict(name='T3', f=-65.0, z0=7.9, zr=11.0, stow=180, arc=150, aa=True)]
TUR = dict(rb=6.8,
           house=[(-7.0, -7.4), (-7.0, 7.4), (4.0, 7.4), (7.5, 5.6), (7.5, -5.6), (4.0, -7.4)],
           roof=[(-6.7, -7.1), (-6.7, 7.1), (2.6, 7.1), (5.0, 5.3), (5.0, -5.3), (2.6, -7.1)],
           h=3.6, trun=(4.2, 1.7), gx=(-3.05, 0.0, 3.05), gl=21.0, gr0=0.75, gr1=0.42,
           elmax=45, trate=2.0, erate=8.0, rmax=130000)

# ---------------------------------------------------------------- 15.5 cm 三年式三聯裝（艦首尾中線，1945 年兩舷的已拆）
SEC3 = [dict(name='S1', f=11.5, z0=7.8, zr=15.2, stow=0, arc=150),
        dict(name='S2', f=-48.0, z0=7.9, zr=14.2, stow=180, arc=150)]
TUR15 = dict(rb=3.6,
             house=[(-4.5, -3.8), (-4.5, 3.8), (2.0, 3.8), (4.0, 2.8), (4.0, -2.8), (2.0, -3.8)],
             roof=[(-4.3, -3.6), (-4.3, 3.6), (1.0, 3.6), (2.6, 2.6), (2.6, -2.6), (1.0, -3.6)],
             h=2.8, trun=(2.2, 1.3), gx=(-1.6, 0.0, 1.6), gl=8.0, gr0=0.4, gr1=0.25,
             elmax=55, trate=6.0, erate=10.0, rmax=90000, surf=0, air=150)

# ---------------------------------------------------------------- 12.7 cm 八九式雙聯高角砲（每舷 6 座，01 甲板舷側）
HA_F = [-1.0, -8.0, -15.0, -24.0, -31.0, -38.0]
HA_X, HA_Z = 13.0, 10.3
SEC = dict(rb=1.9, house=[(-2.2, -1.9), (-2.2, 1.9), (1.2, 1.9), (2.4, 1.2), (2.4, -1.2), (1.2, -1.9)],
           roof=[(-2.0, -1.7), (-2.0, 1.7), (0.8, 1.7), (1.8, 1.0), (1.8, -1.0), (0.8, -1.7)],
           h=2.4, base=0.4, trun=(1.4, 1.0), gx=(-0.6, 0.6), gl=5.0, gr0=0.22, gr1=0.16,
           elmax=85, trate=16.0, erate=12.0, rmax=80000)

def sec_mounts():
    out = []
    for i, f in enumerate(HA_F):
        for s in (1, -1):
            out.append(dict(name=f'H{i}{"S" if s > 0 else "P"}', f=f, x=s * HA_X, z0=HA_Z, stow=90 * s, arc=110))
    return out

def mounts():
    out = [dict(T, x=0.0, D=TUR, kind=0) for T in TURRETS]
    out += [dict(T, x=0.0, D=TUR15, kind=2) for T in SEC3]
    out += [dict(S, zr=S['z0'] + SEC['base'], D=SEC, kind=1, sec=True) for S in sec_mounts()]
    return out

# ---------------------------------------------------------------- 上層結構
Z01, Z02 = 10.3, 12.8
L01 = [(-44, 9.0), (-40, 13.0), (-34, 15.0), (-4, 15.0), (2, 13.0), (5.5, 9.5), (7.5, 6.0)]
L02 = [(-42, 7.0), (-36, 9.5), (-30, 10.0), (-6, 10.0), (0, 8.5), (3.5, 6.5), (5.0, 4.5)]
TOWER = [(-12.0, 4.0, 7.0, Z02, 17.0), (-11.0, 3.0, 6.0, 17.0, 22.0), (-10.0, 2.0, 5.0, 22.0, 27.0),
         (-9.0, 1.0, 4.2, 27.0, 31.0)]          # 中 LOD 用（簡化）
# v2（Kuoyi「艦橋太工整，要參差不齊」）：核心各層寬窄、前後都不一樣，中間夾突出的平台；外加側室、探照燈台、
# 單邊小屋（不對稱）。全部是互相「貼著」不互插的方塊（穿透規則）。(f0, f1, 半寬, z0, z1)
TOWER2 = [(-12.0, 4.0, 7.0, Z02, 15.5),
          (-11.0, 2.5, 5.2, 15.5, 19.0),
          (-10.5, 3.2, 6.0, 19.0, 19.5),        # 平台（比下面寬、往前突）
          (-9.5, 1.0, 4.4, 19.5, 23.5),
          (-10.5, 0.2, 5.2, 23.5, 24.0),        # 平台（往後突）
          (-8.5, 0.6, 3.8, 24.0, 28.0),
          (-7.2, 2.4, 4.8, 28.0, 28.5)]         # 艦橋甲板（往前突出）
BRIDGE = (-8.0, 1.6, 4.0, 28.5, 31.0)          # 艦橋（窗帶 29.7-30.6）
TOPS = [(-7.6, 0.8, 4.4, 31.0, 31.4),          # 防空指揮所平台
        (-6.6, -0.6, 3.2, 31.4, 33.5)]
ANNEX = [  # 側室 / 探照燈台：(x0, x1, f0, f1, z0, z1)，貼在核心牆外、坐在下一層頂上
    (5.2, 6.8, -6.0, -1.0, 15.5, 18.2), (-6.8, -5.2, -6.0, -1.0, 15.5, 18.2),
    (5.2, 6.4, -10.0, -7.5, 15.5, 17.0),                                       # 右舷小屋（左舷沒有）
    (4.4, 5.8, -8.8, -6.6, 19.5, 22.2), (-5.8, -4.4, -8.8, -6.6, 19.5, 22.2),  # 探照燈台
    (-5.6, -4.4, -3.0, 0.0, 19.5, 21.3),                                       # 左舷小屋（右舷沒有）
    (3.8, 5.0, -3.2, -0.6, 24.0, 26.2), (-5.0, -3.8, -3.2, -0.6, 24.0, 26.2),
    (3.8, 4.8, -8.4, -6.8, 24.0, 25.4),                                        # 右舷後側小室
    (3.2, 4.2, -5.0, -3.0, 31.4, 32.6), (-4.2, -3.2, -5.0, -3.0, 31.4, 32.6),  # 頂部兩側的望遠鏡座
    ]
WINGS = (-1.2, 1.0, 7.2, 28.2, 28.5)           # 艦橋兩翼（從艦橋甲板兩側伸出）
RF15 = (-6.5, -1.5, 2.6, 33.5, 36.5)           # 主砲射擊指揮所 + 15 m 測距儀
FUNNEL = ((-22.0, 5.0, 3.6, Z02), (-27.0, 4.4, 3.2, 31.0))   # 煙囪（底 f, 半長, 半寬, z）→（頂）：往後傾
MAINMAST = (-34.0, Z02, 35.0)
AFT_DIR = (-41.0, -36.5, 3.0, Z02, 19.0)       # 後部指揮所
AA25 = [(10.0, 17.3, None), (0.5, 17.6, None), (-52.0, 17.5, None), (-58.0, 17.3, None)]   # 25 mm 三聯（每舷，鏡像；None = 甲板）
CATAPULTS = [(-116.0, 12.0), (-116.0, -12.0)]
CRANE = (-128.5, 0.0)


def superstructure(B, detail):
    blk, oval, level, frum, ell, mast, cut, pg = B.blk, B.oval, B.level, B.frum, B.ell, B.mast, B.cut, B.pg
    def funnel(n, dark=True):
        (fb, rfb, rxb, zb), (ft, rft, rxt, zt) = FUNNEL
        lerp = lambda t: (fb + (ft - fb) * t, rfb + (rft - rfb) * t, rxb + (rxt - rxb) * t, zb + (zt - zb) * t)
        if dark:
            a, b_ = lerp(0.0), lerp(0.93)
            frum(ell(0, a[0], a[2], a[1], n), ell(0, b_[0], b_[2], b_[1], n), a[3], b_[3], HAZE)
            c = lerp(1.0)
            frum(ell(0, b_[0], b_[2], b_[1], n), ell(0, c[0], c[2], c[1], n), b_[3], c[3], DARK, cols={'t': C_TOP})
        else:
            a, c = lerp(0.0), lerp(1.0)
            frum(ell(0, a[0], a[2], a[1], n), ell(0, c[0], c[2], c[1], n), a[3], c[3], HAZE, cols={'t': C_TOP})
    if detail < 2:
        if detail == 1:
            level(L01, 7.8, Z01); level(L02, Z01, Z02)
            for f0, f1, w, z0, z1 in TOWER[::2]: blk(-w, w, f0, f1, z0, z1 if z1 > 20 else 22.0, 0, top=C_DECKB)
            f0, f1, w, z0, z1 = BRIDGE; blk(-w, w, f0, f1, 27.0, z1, 0, top=C_DECKB)
            funnel(6, False)
            f, z0, z1 = MAINMAST; mast(f, z0, z1, 0.8)
            f0, f1, w, z0, z1 = AFT_DIR; blk(-w, w, f0, f1, z0, z1, 0, top=C_DECKB)
            for f, x in CATAPULTS: blk(x - 0.6, x + 0.6, f - 8.0, f + 9.0, zd(f), zd(f) + 1.2, 0, DARK)
        else:
            level([(-44, 9.0), (-34, 15.0), (-4, 15.0), (7.5, 6.0)], 7.8, Z02)
            blk(-6.0, 6.0, -11.0, 3.0, Z02, 33.5, 0, top=C_DECKB)
            funnel(4, False)
        for T in TURRETS + SEC3:
            D = TUR if T in TURRETS else TUR15
            oval(T['f'], D['rb'], D['rb'], T['z0'], T['zr'], top=C_DECKB, n=6 if detail else 4)
        return
    B.WALLTEX[0] = True
    level(L01, 7.8, Z01, inset=0.1)
    level(L02, Z01, Z02, inset=0.15)
    for f0, f1, w, z0, z1 in TOWER2:
        blk(-w, w, f0, f1, z0, z1, 0, top=C_DECKB, inset=0.15 if z1 - z0 > 1 else 0)
    f0, f1, w, z0, z1 = BRIDGE
    blk(-w, w, f0, f1, z0, z0 + 1.2, 0.0)
    blk(-w, w, f0, f1, z0 + 1.2, z0 + 2.1, 0.0, DARK)                   # 窗帶
    blk(-w, w, f0, f1, z0 + 2.1, z1, 0, top=C_DECKB, inset=0.15)
    for f0, f1, w, z0, z1 in TOPS:
        blk(-w, w, f0, f1, z0, z1, 0, top=C_DECKB)
    f0, f1, w, z0, z1 = AFT_DIR
    blk(-w, w, f0, f1, z0, z1, 0, top=C_DECKB, inset=0.15)
    B.WALLTEX[0] = False
    f0, f1, w, z0, z1 = WINGS
    for x0, x1, f0_, f1_, z0_, z1_ in ANNEX: blk(x0, x1, f0_, f1_, z0_, z1_, 0, top=C_DECKB)
    w0 = TOWER2[-1][2]
    for s in (-1, 1): blk(min(s * w0, s * w), max(s * w0, s * w), f0, f1, z0, z1, 0, top=C_DECKB)
    f0, f1, w, z0, z1 = RF15                                            # 射擊指揮所 + 15 m 測距儀（兩臂不穿房）
    blk(-w, w, f0, f1, z0, z1, 0, top=0x99, inset=0.2)
    fm = (f0 + f1) / 2
    for s in (-1, 1): blk(min(s * w, s * 7.5), max(s * w, s * 7.5), fm - 0.5, fm + 0.5, z0 + 1.6, z0 + 2.4)
    blk(-1.3, 1.3, fm - 0.6, fm + 0.6, z1, z1 + 2.0, 0, DARK)                 # 二一號電探
    mast(fm, z1 + 2.0, 43.5, 0.45)
    funnel(8)
    f, z0, z1 = MAINMAST                                                # 後檣 + 桁
    mast(f, z0, z1, 0.7)
    blk(-4.5, 4.5, f - 0.25, f + 0.25, 30.0, 30.3, 0)
    f0, f1, w, z0, z1 = AFT_DIR                                         # 後部 10 m 測距儀
    fm = (f0 + f1) / 2
    blk(-2.0, 2.0, fm - 1.3, fm + 1.3, z1, z1 + 2.2, 0, top=0x99)
    for s in (-1, 1): blk(min(s * 2.0, s * 5.0), max(s * 2.0, s * 5.0), fm - 0.4, fm + 0.4, z1 + 1.0, z1 + 1.7)
    if not B.WRECK:
        for f, x, z in AA25:
            z = zd(f) if z is None else z
            B.quad40(f, x, z, detail); B.quad40(f, -x, z, detail)
    for f, x in CATAPULTS:                                              # 艦艉：彈射器 + 零式觀測機、起重機
        z = zd(f)
        blk(x - 0.5, x + 0.5, f - 8.0, f + 9.0, z, z + 1.2, 0, DARK)
        if not B.WRECK: B.kingfisher(f + 1.5, x, z + 1.2)
    f, x = CRANE
    z = zd(f)
    blk(-0.9, 0.9, f - 0.9, f + 0.9, z, 15.0, 0)
    pg([(-0.3, f, 14.5), (0.3, f, 14.5), (0.3, f + 14.0, 17.0), (-0.3, f + 14.0, 17.0)], (0, 0, 1), HAZE)
    pg([(-0.3, f, 14.5), (0.3, f, 14.5), (0.3, f + 14.0, 17.0), (-0.3, f + 14.0, 17.0)], (0, 0, -1), DARK)
    cut()
    for T in TURRETS + SEC3:                                            # 座圈（不轉）畫在船身
        D = TUR if T in TURRETS else TUR15
        oval(T['f'], D['rb'], D['rb'], T['z0'], T['zr'], top=C_DECKB, n=8 if D is TUR else 6)
