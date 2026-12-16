#!/usr/bin/env python3
"""vapor_ops.py IN.SH OUT.SH   (Kuoyi 2026-12-16: F86F pulled 5.2 G but drew no wingtip white lines)
FA.EXE draws the high-G wingtip vapour trails only when the SH bytecode runs op D0 00 <side> (side 0 / 1):
op handler 0x4D47B8 -> 0x49FD90(side, ..., object); strength (|G-1| - 3) / 3, full at 7 G.  Stock jets
(F14/F18/F22/M17/BAST) and even F51 have both ops in their tree, but the u2_core/ww2auto high LOD never emitted
them, so no ww2auto plane drew the lines.  The trail start points come from the header CE block (ce_tips.py).

Patch, same file size: the header name op `42 00 "f51.asm" 00` (op 42 = copy a name into 0x51CF48, which FA only
clears and never reads) right after the CE block runs on every draw (the stream starts at CODE+0x0E), so its
10 bytes become  D0 00 00 00  D0 00 01 00  B2 00.  B2 = [0x515EEE] = [0x515F02], which FA already does at draw
start (0x4D0BAC), so at the header it changes nothing; unlike the true no-op 70 it is known to our SH parsers."""
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from sh_subdivide import pe_sections
D0 = b'\xd0\x00\x00\x00\xd0\x00\x01\x00'

def patch(b):
    b = bytearray(b)
    code = next(s for s in pe_sections(b)[2] if s['name'] == 'CODE'); ro = code['ro']
    if b[ro + 0x0E] == 0xF2: q = ro + 0x12
    else: q = ro + 0x0E
    if b[q:q + 2] != b'\xce\x00': return None, 'no CE block'
    o = q + 2 + 0x26
    if b[o:o + 2] == D0[:2]: return None, 'already patched'
    if b[o:o + 2] != b'\x42\x00': return None, 'no name op after CE (%s)' % b[o:o + 2].hex()
    e = b.index(0, o + 2) + 1; L = e - o
    if L < 10: return None, 'name op too short'
    pad = L - 8
    if pad % 2 == 0: fill = b'\xb2\x00' * (pad // 2)
    else: fill = b'\x42\x00' + b'x' * (pad - 3) + b'\x00'
    b[o:e] = D0 + fill
    return bytes(b), 'name op %d bytes at CODE+%s -> D0 x2' % (L, hex(o - ro))

if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    out, msg = patch(open(src, 'rb').read())
    print('vapor_ops:', msg)
    if out is None: sys.exit(0 if msg == 'already patched' else 1)
    open(dst, 'wb').write(out)
