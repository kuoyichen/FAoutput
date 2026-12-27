#!/usr/bin/env python3
"""A-6A (A6V.PT, shape a8.SH) = the A-6E shape (A6.SH) wearing the stock A-6A texture.
Stock A6.SH and A8.SH differ only in the texture name (_a6.PIC -> _a8.PIC) and the asm name; _A8.PIC has the
same layout as _A6.PIC, so the same a6_pic.py fixes (nose wheel mirror, LAU block) apply to it.
usage: python3 a8_skin.py A6.SH _A8_stock.PIC OUTDIR   -> OUTDIR/A8.SH, OUTDIR/_A8.PIC"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a6_pic

sh, pic, out = sys.argv[1:4]
b = bytearray(open(sh, 'rb').read())
hits = [m.start() for m in re.finditer(rb'\xe2\x00_a6\.pic\x00', bytes(b), re.I)]
for h in hits: b[h + 4] = ord('8')
i = b.find(b'a6.asm')
if i >= 0: b[i + 1] = ord('8')
open(os.path.join(out, 'A8.SH'), 'wb').write(b)
p, n = a6_pic.patch(open(pic, 'rb').read())
open(os.path.join(out, '_A8.PIC'), 'wb').write(p)
print('A8.SH: %d texture names ->_a8.PIC; _A8.PIC %d texels' % (len(hits), n))
