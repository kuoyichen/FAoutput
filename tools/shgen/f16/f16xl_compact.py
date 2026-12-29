#!/usr/bin/env python3
"""shcompact for the F-16XL after f16xl_split.py (F16XL_6): remove_dead/tools/shcompact.py, then the elevon / rudder
CTL entry table is fixed too.  Its entries hold the address of every moving vertex / plane field as int16 relative to
the CTL data base B (f8_ctl layout: B + 272 = 78 entries of 16 B, then the CTL x86); shcompact does not know that table,
so without this a hole closed between B and the hooks at the CODE tail made the CTL write the wrong bytes (verify.py
x86 mismatches on the 4 hook F0s; F16XL_5 compacted had the same 240).
usage: python3 f16xl_compact.py IN.SH OUT.SH"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', '..', 'remove_dead', 'tools'), os.path.dirname(HERE)]
import shcompact as C
from sh_subdivide import pe_sections
import f16xl_split as SP

src, dst = sys.argv[1:3]
P = C.plan(src)
c = P['c']
site0 = SP.SITES['R'][0]; assert c[site0] == 0x6E
h0 = site0 + 6 + struct.unpack_from('<i', c, site0 + 2)[0]
CTLa = h0 + 7 + struct.unpack_from('<i', c, h0 + 3)[0]
NE = 78; B = CTLa - 16 * NE - 272
assert bytes(c[CTLa:CTLa + 40]) == SP.asm(SP.ctl_src(272 + 16 * NE, NE))[:40], 'CTL layout'
out, st, m = C.compact(P)
out = bytearray(out)
_, _, secs = pe_sections(out); cs = next(s for s in secs if s['name'] == 'CODE')
nB = m(B); nfix = 0
for i in range(NE):
    e = list(struct.unpack_from('<hBBh5h', c, B + 272 + 16 * i))
    na = m(B + e[0]) - nB
    assert -32768 <= na < 32768
    if na != e[0]: nfix += 1
    e[0] = na
    struct.pack_into('<hBBh5h', out, cs['ro'] + nB + 272 + 16 * i, *e)
open(dst, 'wb').write(out)
print(os.path.basename(src), len(P['d']), '->', len(out), st, 'ctl entries fixed', nfix)
