#!/usr/bin/env python3
"""ce_insert.py IN.SH OUT.SH   (Kuoyi 2026-12-16: wingtip white lines on every aircraft)
SHs built in the KIN/ALZ container (F6F, ZERO21/32/52, stock A-1/Alize) have no CE block after the F2 op, so FA
(0x49FD70 looks for CE at CODE+0x0E, or +0x12 after F2) uses the aircraft centre for both trails.  This inserts a
0x28-byte CE block at CODE+0x12 (swing pivot 0, coefficient 0, tips filled by ce_tips.py), shifts the F2 rel16 and
every relocation (sh_subdivide.insert_blocks).  The SH must already run D0 00 00/01 00 (F6F does; else vapor_ops).
Needs 0x28 free bytes in the CODE raw size (file size unchanged)."""
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from sh_subdivide import pe_sections, insert_blocks
src, dst = sys.argv[1:3]
d = bytearray(open(src, 'rb').read()); pe, opt, secs = pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE'); ro = code['ro']
c = bytearray(d[ro:ro + code['vs']])
assert c[0x0E] == 0xF2 and c[0x12:0x14] != b'\xce\x00', 'needs F2 at +0x0E and no CE'
L = 0x28
if code['vs'] + L > code['rs']: sys.exit('no room in CODE raw size (%d free)' % (code['rs'] - code['vs']))
h = struct.unpack_from('<h', c, 0x10)[0]
struct.pack_into('<h', c, 0x10, h + L)
out = insert_blocks(d, pe, secs, code, c, 0x12, b'\xce\x00' + bytes(0x26))
assert len(out) == len(d), (len(out), len(d))
open(dst, 'wb').write(out)
print('CE block inserted at CODE+0x12; F2 rel', h, '->', h + L)
