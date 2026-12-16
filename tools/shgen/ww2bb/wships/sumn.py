"""USS Allen M. Sumner 級驅逐艦（1944-45，USS Soley DD-707 的樣子，海霧灰）。
量自 ref/SUMNER_line.jpg（側 + 俯視，俯視艦艉 px 32、艦艏 px 615 = 114.8 m）、ref/SUMNER_color.jpg（艦艏 px 88 在左、艦艉 px 701、水線 y 301）。
武器：5"/38 雙聯 x3（51、52 前，53 艦艉）、21" 五聯裝魚雷 x2、40 mm 四聯 x2 + 雙聯 x2、20 mm。
NT 用原廠同名 ALLENMS.NT（蓋掉），SH = SUMN.SH（8.3：SUMN_A.SH）。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from wgeom import *

NAME, LONG, YEAR = 'SUMN', 'Allen M. Sumner Class DD (1944)', 1944
PICNAME, PICNAME_A = '_SUMN.PIC', '_SUMN_A.PIC'
COLORS = dict(haze='us_haze')
TEAK = False
DECKZONES = [(-99, 99, 'dgrey')]

HD = [(-57.4, 0.0), (-57.0, 3.0), (-54.5, 4.6), (-50.0, 5.6), (-43.0, 6.1), (-30.0, 6.35), (-15.0, 6.4), (0.0, 6.4),
      (10.0, 6.25), (20.0, 5.9), (30.0, 5.2), (40.0, 4.3), (48.0, 3.1), (54.0, 1.6), (57.4, 0.0)]
ZD = [(-57.4, 2.5), (-45, 2.6), (-30, 2.85), (-15, 3.25), (0, 3.65), (15, 4.2), (30, 4.9), (45, 5.6), (57.4, 6.6)]
RAKE, OVERHANG = 0.04, 0.01
ZN = 1.4
DECK_NS, DECK_ROWS = 4, 48
HULL_NS, HULL_ROWS = 4, 40
WALL_V0 = DECK_NS * DECK_ROWS
HULL_V0 = WALL_V0 + 64
PIC_H = HULL_V0 + HULL_NS * HULL_ROWS
WALL_F0, WALL_Z0 = -45.0, 3.0
REF_SIDE = dict(img='/mnt/project-files/ww2ship/ref/SUMNER_color.jpg', stern=701, bow=88, wl=301, blank=[(114, 272, 151, 291)])

TYPES = {
    'g5t': tur(2.3, 3.0, 3.2, 2.9, nb=2, gs=1.5, gl=3.9, gr=0.17, elmax=85, trate=25, erate=15, rmax=60000, surf=0, rb=2.6),
}
MOUNTS = [
    ('51', 'g5t', 38.7, 0.0, 5.5, 5.6, 0, 150, 0),
    ('52', 'g5t', 30.2, 0.0, 7.4, 7.5, 0, 150, 0),
    ('53', 'g5t', -40.1, 0.0, 2.6, 2.75, 180, 150, 0),
]
SS = [
    ('lvl', [(6.0, 4.4), (24.0, 4.6), (34.0, 3.2)], 4.2, 7.4),                  # 前甲板室（01）
    ('lvl', [(13.0, 3.6), (19.5, 3.6), (21.0, 2.4), (26.0, 2.0)], 7.4, 9.0),   # 02
    ('bridge', -2.2, 2.2, 14.5, 21.0, 9.0, 10.8),
    ('dir', 17.0, 0.0, 10.8, 1.3, 1.5, 1.9, 2.8),                               # Mk 37
    ('box', -1.0, 1.0, 16.6, 17.4, 12.7, 14.0, dict(ramp='dark', d=2)),        # Mk 12/22
    ('tri', 11.8, 9.0, 26.0, 1.1, dict(zl=7.4, w=0.5)),
    ('yard', 11.8, 21.0, 3.4),
    ('box', -1.8, 1.8, 11.4, 11.9, 23.0, 24.3, dict(ramp='dark', d=2)),        # SK 對空雷達
    ('aa', 9.8, 3.3, 7.4, 1.0, dict(d=2)), ('aa', 9.8, -3.3, 7.4, 1.0, dict(d=2)),   # 40 mm 雙聯
    ('fun', 7.9, 2.2, 1.45, 7.4, 7.6, 2.1, 1.35, 14.5, dict(band=0.8)),
    ('lvl', [(-18.4, 4.2), (-8.0, 4.2), (4.6, 3.4)], 3.6, 5.6),                # 中央甲板室
    ('fun', -5.6, 2.0, 1.4, 5.6, -5.9, 1.9, 1.3, 13.2, dict(band=0.8)),
    ('tt', 1.4, 0.0, 5.6, 5, 7.2),
    ('cyl', -12.5, 3.8, 5.6, 6.4, 1.5), ('cyl', -21.0, -3.8, 5.6, 6.4, 1.5),
    ('aa', -12.5, 3.8, 6.4, 1.3), ('aa', -21.0, -3.8, 6.4, 1.3),              # 40 mm 四聯
    ('boat', -13.0, -4.2, 5.6, 6.0, 1.8, dict(white=1, tcol=0x5c)),
    ('lvl', [(-35.5, 3.6), (-27.0, 4.0), (-18.4, 3.8)], 3.0, 5.1),             # 後甲板室
    ('tt', -29.9, 0.0, 5.1, 5, 7.2, dict(d=2)),
    ('dir', -24.0, 0.0, 5.1, 0.8, 0.8, 1.2, 0.0),                               # Mk 51
    ('aa', -50.0, 3.0, 2.5, 0.8, dict(d=2)), ('aa', -50.0, -3.0, 2.5, 0.8, dict(d=2)),   # 艦艉 20 mm
    ('box', -2.6, -0.8, -56.5, -52.5, 2.5, 3.3, dict(ramp='dark', d=2)),       # 深水炸彈架
    ('box', 0.8, 2.6, -56.5, -52.5, 2.5, 3.3, dict(ramp='dark', d=2)),
]
NT = dict(base='ALLENMS', short='Allen M. Sumner', long='Allen M. Sumner Class DD (1944)', year=1944, ntname='ALLENMS.NT',
          types={'g5t': ('C_105.JT', 1500, '5in/38 twin')}, aa=('M1939.JT', 2000, '40mm'), tt=('MK14.JT', 5, '21in TT quint'),
          see=('VIS360.SEE', 'TU160R.SEE'))
finish(globals())
