#!/usr/bin/env python3
"""KUZN.NT：原版 KUZN.NT（"Adm. Kuznetsov"，$288331 = 攔阻 0x80000 + 甲板滑跑起飛 0x200000，_CARRIERProc，外形 kuzn.SH）
只改 14 個掛點的位置，對到新 KUZN.SH 上的實際位置（world = vu*4，x 右舷 / up / fwd）；武器種類、數量、射界照原版：
4 座卡什坦（每座 AAA30.JT 機砲 + SA19.JT 9M311 飛彈）在舷外平台、4 組 SEA_SPAR.JT（克林諾克垂直發射）在艏艉甲板邊、
SSN9.JT（花崗岩代用）在滑跳甲板前段的發射艙蓋中央。旗標原本就有 0x80000 攔阻 → 一般艦載機可攔阻降落。
用法：python3 kuzn_nt.py 原KUZN.NT 輸出.NT"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kuzn_geom as G
from kuzn_build import kashtan_pos

ZD = G.ZD
K1, K2, K3, K4 = (kashtan_pos(-1, 150), kashtan_pos(1, 100), kashtan_pos(-1, -315), kashtan_pos(1, -300))
gun = lambda p: (int(round(p[0] * 4)), (ZD + 1) * 4, int(round(p[1] * 4)))
vls = lambda x, f: (int(round(x * 4)), ZD * 4 + 4, int(round(f * 4)))
gf0, gf1, gx0, gx1 = G.GRANIT
POS = [gun(K2), gun(K1), vls(30, 300), vls(-30, 300), vls((gx0 + gx1) / 2, (gf0 + gf1) / 2),
       gun(K4), gun(K3), gun(K2), gun(K1), vls(55, -350), vls(-40, -350), gun(K4), gun(K3), (0, 0, 0)]

t = open(sys.argv[1], 'rb').read().decode('latin-1')
assert '$288331' in t and 'string "kuzn.SH"' in t
blocks = t.split(';-------- hardpoint ')
assert len(blocks) == 15, len(blocks)
for k in range(14):
    b = blocks[k + 1]
    ln = b.split('\r\n')
    assert ln[0] == str(k) and ln[1].startswith('    word $'), ln[:3]
    for j, v in enumerate(POS[k]): ln[2 + j] = '    word %d' % v
    blocks[k + 1] = '\r\n'.join(ln)
t = ';-------- hardpoint '.join(blocks)
# 視角（Kuoyi 2026-12-07：移到艦橋上，往前、往後看都不被擋）：主塔桅頂上 (x 67.5, f -67, z ZD+108 vu)
sys.path.insert(0, __import__('os').path.dirname(__file__)); from nt_eye import set_eye
t = set_eye(t, 270, 604, -268)
open(sys.argv[2], 'wb').write(t.encode('latin-1'))
for k, p in enumerate(POS): print(k, p)
