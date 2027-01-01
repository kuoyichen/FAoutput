#!/usr/bin/env python3
"""ce_tips.py IN.SH OUT.SH   (Kuoyi 2026-12-16 F86F: jets must trail the white wingtip vapour lines)
FA draws its high-G wingtip vapour lines from the two points in the SH header CE block (CODE+0x14 +0x0E / +0x1A,
3 int32 (x, up, fwd) x256, skill/SH_edit_note.MD s12).  ww2auto inherits F51.SH's (+-39, -2, 10) = mid-wing; this
puts them on the real wing tips: the outermost vertex (|x| within 1.5 units of the max) that lies furthest aft,
read from the drawn flight-state faces (flowdump)."""
import sys, os, json, struct, subprocess, tempfile
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', '..'))
from sh_subdivide import pe_sections
src, dst = sys.argv[1:3]
tf = tempfile.mktemp(suffix='.json')
subprocess.run(['node', os.path.join(H, '..', 'flowdump.cjs'), src, tf, 'flight', '0', '90'], check=True, capture_output=True)
d = json.load(open(tf)); os.remove(tf)
P = np.unique(np.array([p for f in d['faces'] if f['P'] for p in f['P'] if p], float), axis=0)   # (x, fwd, up)
b = bytearray(open(src, 'rb').read())
code = next(x for x in pe_sections(b)[2] if x['name'] == 'CODE'); p = code['ro'] + 0x14
assert b[p - 2:p] == b'\xce\x00', 'no CE block at CODE+0x12'
for off, sx in ((0x0E, -1), (0x1A, 1)):
    Q = P[P[:, 0] * sx >= np.abs(P[:, 0]).max() - 1.5]; x, fw, up = Q[np.argmin(Q[:, 1])]
    struct.pack_into('<3i', b, p + off, int(x) * 256, int(up) * 256, int(fw) * 256)
    print('tip', 'L' if sx < 0 else 'R', (int(x), int(up), int(fw)))
open(dst, 'wb').write(b)
