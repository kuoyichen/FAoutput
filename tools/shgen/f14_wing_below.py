#!/usr/bin/env python3
"""F-14 swept wing root painted over the glove / pylon from slightly below (Kuoyi 2026-12-20), in-place version.

The glove chooser x86 (f14_glove_order.py) draws wing-then-body when eye.up < -|eye.x|/2 (about 27 deg below).
This tool only changes that threshold to eye.up < -|eye.x|/2**SHIFT (default 3 = about 7 deg below), in both
choosers, by rewriting 6 bytes each (`mov ebx,eax; sar ebx,1; neg ebx` -> `imul ebx,eax,-1; sar ebx,SHIFT`).
No new code, no new relocations, same file size (f14_wing_shallow.py / F14_29 hung FA in the external view).
usage: python3 f14_wing_below.py IN.SH OUT.SH [SHIFT]
"""
import sys
src, dst = sys.argv[1:3]
sh = int(sys.argv[3]) if len(sys.argv) > 3 else 3
d = bytearray(open(src, 'rb').read())
old = bytes.fromhex('0fbf0daccd510089c3d1fbf7db39d9')
new = bytes.fromhex('0fbf0daccd51006bd8ffc1fb%02x39d9' % sh)
assert len(old) == len(new)
n = d.count(old); assert n == 2, n
open(dst, 'wb').write(d.replace(old, new)); print('wrote', dst, 'choosers', n, 'shift', sh)
