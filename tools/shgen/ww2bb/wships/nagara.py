"""長良（長良型輕巡洋艦，1942 年 樣子）。
量自 ref/NAGARA_color.png（Kolyadko 側 + 俯視：艦艉 px 55、艦艏 px 895 = 162.2 m，俯視中線 y 311.5，側視水線 y 223）。
武器：50 口徑三年式 14 cm 單裝 x7（1、2 前甲板，3、4 艦橋兩側，5、6、7 後部）、61 cm 連裝魚雷 x4、25 mm、彈射器 + 水上機。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from wgeom import *

NAME, LONG, YEAR = 'NAGARA', 'Nagara Class CL (1942)', 1942
PICNAME, PICNAME_A = '_NAGARA.PIC', '_NAGARW.PIC'
COLORS = dict(haze='ijn')
TEAK = True
HULL_RED = 0xb1

HD = [(-81.1, 0.0), (-80.3, 2.6), (-77.0, 3.9), (-68.0, 5.3), (-55.0, 6.4), (-35.0, 7.0), (-10.0, 7.1), (15.0, 7.1),
      (30.0, 6.8), (45.0, 5.9), (58.0, 4.6), (68.0, 3.2), (76.0, 1.8), (81.1, 0.0)]
ZD = [(-81.1, 4.1), (-61.5, 4.2), (-60.5, 6.4), (-25.1, 6.4), (-25.0, 3.9), (32.4, 3.9), (33.5, 6.4), (60, 6.8), (81.1, 7.7)]
RAKE, OVERHANG = 0.03, 0.012
ZN = 1.8
DECK_NS, DECK_ROWS = 6, 48
HULL_NS, HULL_ROWS = 6, 40
WALL_V0 = DECK_NS * DECK_ROWS
HULL_V0 = WALL_V0 + 64
PIC_H = HULL_V0 + HULL_NS * HULL_ROWS
WALL_F0, WALL_Z0 = -60.0, 4.0
REF_SIDE = dict(img='/mnt/project-files/ww2ship/ref/NAGARA_color.png', stern=57, bow=893, wl=223)
REF_TOP = dict(img='/mnt/project-files/ww2ship/ref/NAGARA_color.png', stern=55, bow=895, yc=311.5, nearest=False)

TYPES = {
    'g14': tur(1.1, 1.6, 1.4, 1.9, nb=1, gl=5.0, gr=0.15, elmax=30, trate=10, erate=10, rmax=50000, surf=0, rb=1.1),
}
MOUNTS = [
    ('1', 'g14', 59.2, 0.0, 6.6, 6.7, 0, 150, 0),
    ('2', 'g14', 52.5, 0.0, 6.5, 7.4, 0, 150, 0),
    ('3', 'g14', 37.0, 4.7, 6.4, 6.5, 0, 180, 0), ('4', 'g14', 37.0, -4.7, 6.4, 6.5, 0, 180, 0),
    ('5', 'g14', -29.0, 0.0, 6.4, 6.5, 0, 150, 0),
    ('6', 'g14', -45.5, 0.0, 6.4, 6.5, 180, 150, 0),
    ('7', 'g14', -57.6, 0.0, 6.4, 6.5, 180, 150, 0),
]
SS = [
    ('lvl', [(-25.0, 5.6), (0.0, 5.8), (32.0, 5.4)], 3.9, 6.4),                  # 中央甲板室
    ('fun', -4.6, 2.2, 1.5, 6.4, -4.8, 2.1, 1.4, 15.1, dict(band=1.0)),
    ('fun', 8.5, 2.3, 1.6, 6.4, 8.3, 2.2, 1.5, 15.1, dict(band=1.0)),
    ('fun', 20.1, 2.1, 1.5, 6.4, 19.9, 2.0, 1.4, 15.1, dict(band=1.0)),
    ('boat', 1.5, 4.4, 6.4, 6.0, 1.6, dict(white=1, tcol=0x5c)), ('boat', 1.5, -4.4, 6.4, 6.0, 1.6, dict(white=1, tcol=0x5c)),
    ('tt', 27.6, 4.6, 3.9, 2, 7.0), ('tt', 27.6, -4.6, 3.9, 2, 7.0),
    ('lvl', [(39.5, 3.6), (46.0, 3.4), (49.0, 2.0)], 6.4, 9.2),                   # 艦橋
    ('lvl', [(40.5, 2.8), (46.0, 2.7), (48.5, 1.6)], 9.2, 11.6),
    ('box', 2.8, 3.6, 41.0, 44.0, 9.2, 10.4, dict(d=2)),
    ('bridge', -2.0, 2.0, 42.0, 47.5, 11.6, 13.4),
    ('dir', 44.5, 0.0, 13.4, 1.1, 1.1, 1.4, 2.4),
    ('tri', 41.0, 13.4, 25.6, 1.2, dict(zl=9.2, w=0.5)),
    ('box', -2.2, 2.2, 40.5, 41.5, 17.5, 18.2, dict(d=2)),
    ('yard', 41.0, 21.0, 3.0),
    ('cyl', -36.5, 0.0, 6.4, 8.6, 1.2),                                           # 彈射器台
    ('cat', -36.5, 0.0, 8.6, 10.0), ('plane', -36.5, 0.0, 9.6),
    ('tri', -50.0, 6.4, 26.0, 1.4, dict(zl=6.4, w=0.5)),
    ('aa', 32.0, 3.2, 6.4, 0.9, dict(d=2)), ('aa', 32.0, -3.2, 6.4, 0.9, dict(d=2)),
    ('aa', -20.0, 3.5, 6.4, 1.0), ('aa', -20.0, -3.5, 6.4, 1.0),
]
NT = dict(base='ALBY', short='Nagara', long='Nagara Class CL (1942)', year=1942, ntname='NAGARA.NT', hp=1800,
          types={'g14': ('C_105.JT', 1500, '14cm')}, aa=('M1939.JT', 2000, '25mm twin'), tt=('MK14.JT', 2, '61cm TT twin'),
          see=('VIS360.SEE', 'TU160R.SEE'))
finish(globals())
