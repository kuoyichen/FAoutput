#!/usr/bin/env python3
"""v6 (Kuoyi 2026-12-28 穿透): the folding panels' root caps (s3_fold, x = +-(H - OVERLAP), facing inboard) are only
needed when the wing is folded.  In the spread static part (fold_static rewrites the panel part in place; the folded
pose is a separate twin) the cap is replaced by `38 rel` over it, so it can no longer paint over the stub wing.
usage: cap_skip.py IN.SH OUT.SH fold_caps.json"""
import json, struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections
src, dst, cj = sys.argv[1:4]
d = bytearray(open(src, 'rb').read())
pe, opt, secs = pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE')
for at, n in json.load(open(cj))['caps']:
    o = code['ro'] + at
    assert d[o] == 0xFC and struct.unpack_from('<HH', d, o + 1) == (0x661, 152) and n == 15 + 2 * d[o + 14], hex(at)
    d[o:o + 3] = b'\x38' + struct.pack('<h', n - 3)
open(dst, 'wb').write(d)
print(f'{dst}: spread panel root caps skipped at', [hex(a) for a, n in json.load(open(cj))['caps']])
