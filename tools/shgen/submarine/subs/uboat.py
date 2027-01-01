# U-boat VIIC：SUB_GEOM=subs/uboat.py python3 sub_build.py OUT VER
# 量自 ref/UBOAT_line.jpg（側 + 俯視：艦艉 px 5、艦艏 px 545 = 67.1 m）。單位 0.4 m。
# 艦橋（含 Wintergarten 機砲台）、8.8 cm 甲板砲在艦橋前。
NAME = 'UBOAT'
ASM = 'uboat.asm'
ST = [(-84, 1, 1, 4), (-75, 4, 2, 4), (-55, 7, 2, 5), (-20, 8, 3, 5), (15, 8, 3, 5), (45, 6, 2, 5), (70, 3, 2, 5), (84, 0, 0, 6)]
TOWER = [(0, 8), (2, 6), (3, 2), (3, -8), (2, -12), (-2, -12), (-3, -8), (-3, 2), (-2, 6)]
TOWZ = 5
TOW_TOP = 14
PERI = (-1, 1, -2, 0, 24)
GUN_F = 20
HDR_R, HDR_EXT, HDR_BOX = 100, (16, 26, 170), (11, 26, 88)
F2_HULL = (8, -4, 6, -84, 84)
F2_ALL = (9, 0, 24, -84, 84)
