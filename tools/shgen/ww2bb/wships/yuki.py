"""雪風（陽炎型驅逐艦，1945 年 樣子：2 番砲塔撤去改 25 mm 三連裝、13 號 / 22 號電探）。
量自 ref/YUKI_color.webp 的 1945 圖（俯視：艦艉 px 58、艦艏 px 1135 = 118.5 m、中線 y 1125.5；側視：水線 y 946，同比例）。
武器：50 口徑三年式 12.7 cm 連裝 x2（1 番前、3 番後）、九二式 61 cm 四連裝魚雷 x2、25 mm 機銃多座。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from wgeom import *

NAME, LONG, YEAR = 'YUKI', 'Yukikaze (Kagero Class DD, 1945)', 1945
PICNAME, PICNAME_A = '_YUKI.PIC', '_YUKI_A.PIC'
COLORS = dict(haze='ijn')
TEAK = False
DECKZONES = [(-99, 99, 'dgrey')]
HULL_RED = 0xb1

HD = [(-59.25, 0.0), (-58.5, 2.2), (-56.3, 2.9), (-53.3, 3.7), (-48.0, 4.5), (-40.0, 4.95), (-30.0, 5.4), (-15.0, 5.45),
      (10.0, 5.45), (20.0, 5.35), (28.0, 5.05), (35.0, 4.6), (41.5, 4.1), (47.4, 3.25), (53.3, 2.05), (56.3, 1.4), (59.25, 0.0)]
ZD = [(-59.25, 3.3), (-30, 3.3), (0, 3.4), (14.0, 3.5), (15.0, 5.5), (40, 5.7), (59.25, 6.4)]
RAKE, OVERHANG = 0.035, 0.012
ZN = 1.4
DECK_NS, DECK_ROWS = 4, 48
HULL_NS, HULL_ROWS = 4, 40
WALL_V0 = DECK_NS * DECK_ROWS
HULL_V0 = WALL_V0 + 64
PIC_H = HULL_V0 + HULL_NS * HULL_ROWS
WALL_F0, WALL_Z0 = -45.0, 3.0
REF_SIDE = dict(img='/mnt/project-files/ww2ship/ref/YUKI_color.webp', stern=40, bow=1100, wl=946)
REF_TOP = dict(img='/mnt/project-files/ww2ship/ref/YUKI_color.webp', stern=58, bow=1135, yc=1125.5, wood=False)

TYPES = {
    'g127': tur(1.75, 2.5, 2.4, 2.5, nb=2, gs=1.1, gl=3.6, gr=0.16, elmax=55, trate=12, erate=12, rmax=50000, surf=0, rb=2.0),
}
MOUNTS = [
    ('1', 'g127', 38.3, 0.0, 5.75, 5.85, 0, 150, 0),
    ('3', 'g127', -38.7, 0.0, 5.0, 5.1, 180, 150, 0),
]
SS = [
    ('box', -1.6, 1.6, -42.0, -21.0, 3.3, 5.0),                                 # 後部甲板室（3 番砲 + 25 mm 台）
    ('aa', -26.0, 0.0, 5.0, 1.2),                                               # 2 番砲跡 25 mm 三連裝
    ('pole', -23.5, 0.0, 5.0, 13.8, 0.35), ('yard', -23.5, 11.5, 1.6),         # 後檣
    ('tt', -15.6, 0.0, 3.3, 4, 8.0),
    ('lvl', [(-11.0, 2.6), (-3.0, 2.6), (13.5, 2.8)], 3.4, 5.3),                # 中央甲板室
    ('fun', -7.5, 1.6, 1.1, 5.3, -8.3, 1.5, 1.0, 10.8, dict(band=0.6)),
    ('tt', 4.8, 0.0, 5.3, 4, 8.0),
    ('cyl', -1.5, 0.0, 5.3, 7.2, 0.9),                                          # 探照燈台
    ('aa', -1.5, 0.0, 7.2, 1.1),
    ('fun', 10.0, 1.7, 1.2, 5.3, 9.4, 1.6, 1.1, 11.7, dict(band=0.6)),
    ('aa', 13.0, 2.6, 5.5, 0.9, dict(d=2)), ('aa', 13.0, -2.6, 5.5, 0.9, dict(d=2)),
    ('lvl', [(15.0, 2.6), (19.5, 2.4), (21.5, 1.6)], 5.5, 8.6),                 # 艦橋下部
    ('bridge', -1.7, 1.7, 16.8, 21.0, 8.6, 10.8),
    ('dir', 18.4, 0.0, 10.8, 1.0, 1.0, 1.2, 2.2),                               # 測距儀
    ('box', -0.6, 0.6, 18.0, 18.8, 12.0, 12.8, dict(ramp='dark', d=2)),        # 22 號電探
    ('tri', 16.0, 10.8, 22.0, 0.9, dict(zl=8.6, w=0.45)),
    ('yard', 16.0, 18.0, 2.4),
    ('aa', 25.0, 0.0, 5.6, 1.0, dict(d=2)),                                     # 艦橋前 25 mm 連裝
    ('box', -1.2, -0.4, -57.5, -52.0, 3.3, 3.9, dict(ramp='dark', d=2)),       # 爆雷投下軌條
    ('box', 0.4, 1.2, -57.5, -52.0, 3.3, 3.9, dict(ramp='dark', d=2)),
]
NT = dict(base='FLETCH', short='Yukikaze', long='Yukikaze (Kagero Class DD, 1945)', year=1945, ntname='YUKI.NT',
          types={'g127': ('C_105.JT', 1500, '12.7cm twin')}, aa=('M1939.JT', 2000, '25mm'), tt=('MK14.JT', 4, '61cm TT quad'),
          see=('VIS360.SEE', 'TU160R.SEE'))
finish(globals())
