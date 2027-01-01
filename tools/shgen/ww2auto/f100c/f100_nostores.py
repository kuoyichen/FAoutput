#!/usr/bin/env python3
"""F100C_8: switch off the ww2auto store slots (tanks hp3 at x ±26, AIM-9B hp4 at ±37) so f100_stores.py can draw
the PT stores with pylons instead.  Each ww2auto slot routine (store_x86) starts
    pushfd; pushad; mov edi, SPIN_TBL+i; mov byte [edi], <default kind>; movzx ecx, word [0x580bec]; test ecx, ecx; jz fin
-> default kind 0 and `xor ecx, ecx` (5 nops): the routine always leaves kind 0, so the bytecode resumes past every
store C4 (nothing drawn).  And the slot's leading `F0 00` becomes `38 rel16` straight to the end of its C4 list, so the
x86 never runs and no tree walker (f18_stores.place_units, sh_bsp) sees the old store parts: f100_stores.py reuses
their bytes.  Same length, no relocation touched.  usage: f100_nostores.py IN.SH OUT.SH"""
import re, struct, sys
d = bytearray(open(sys.argv[1], 'rb').read())
pat = re.compile(rb'\x9c\x60\xbf....\xc6\x07(.)\x0f\xb7\x0d\xec\x0b\x58\x00\x85\xc9', re.S)
hits = [m.start() for m in pat.finditer(d)]
assert len(hits) == 4, hits
for i in hits:
    d[i + 9] = 0
    d[i + 10:i + 17] = b'\x31\xc9' + b'\x90' * 5
    s0 = i - 2; assert d[s0:s0 + 2] == b'\xf0\x00'
    j = next(j for j in range(i, i + 400) if d[j] == 0xC4 and d[j + 1] == 0 and d[j + 16] == 0x38)
    end = j + 19 + struct.unpack_from('<h', d, j + 17)[0]           # L_end: where every kind's C4 continues
    assert all(d[k + 16] == 0x38 and k + 19 + struct.unpack_from('<h', d, k + 17)[0] == end for k in range(j, end - 1, 19)), 'C4 list'
    d[s0:s0 + 3] = b'\x38' + struct.pack('<h', end - (s0 + 3))
    print('slot routine at file %#x: off, bytecode jumps %#x -> %#x' % (i, s0, end))
open(sys.argv[2], 'wb').write(d)
