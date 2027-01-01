#!/usr/bin/env python3
"""_A7.PIC + rocket-pod front picture (Kuoyi 2026-12-27 "火箭筒前面有孔洞"): the A-4 LAU-61 tube mouths (a4_pic.lau)
painted into a free white block of _A7.PIC at a7_stores.LAU_UV (u 220..251, v 480..519 counted from the bottom row;
no face of A7_5 maps there).  usage: python3 a7_pic.py IN.PIC OUT.PIC"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'a4'))
import a4_pic
a4_pic.LAU_UV = (220, 480, 251, 519)
b = bytearray(open(sys.argv[1], 'rb').read())
fmt, w, h, po, ps = struct.unpack('<HIIII', b[:18])
assert fmt == 0 and ps == w * h
ro, rs = struct.unpack('<II', b[0x22:0x2a])
offs = struct.unpack('<%dI' % h, b[ro:ro + rs]) if rs == 4 * h else [po + i * w for i in range(h)]
out, n = a4_pic.lau(b, offs, h, 0)
open(sys.argv[2], 'wb').write(out); print(sys.argv[2], n, 'texels')
