#!/usr/bin/env python3
"""SH 的 UV 有沒有超出它的 PIC（v 超出高度 = 遊戲裡讀到圖外，變破洞；SHIN_2 船身中段就是這樣）。
用法：python3 uv_check.py X.SH _X.PIC [...成對]"""
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'invincible'))
from sh_view import load, run
bad = 0
args = sys.argv[1:]
for sh, pic in zip(args[::2], args[1::2]):
    d = open(pic, 'rb').read(); w, h = struct.unpack_from('<II', d, 2)
    c = load(sh); mu = mv = 0; n = 0
    for st in (0x7c, 0x5a):
        try: fs = run(c, (-900, 300, 200), st); break
        except Exception: fs = []
    for P, col, nrm, pt, fl, uv in fs:
        if uv is None: continue
        for u, v in uv:
            mu = max(mu, u); mv = max(mv, v)
            if u > w - 1 or v > h - 1: n += 1
    ok = n == 0
    bad += not ok
    print(f'{"OK  " if ok else "FAIL"} {os.path.basename(sh)} PIC {w}x{h} max u {mu} v {mv} out {n}')
sys.exit(1 if bad else 0)
