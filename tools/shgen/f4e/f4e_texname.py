#!/usr/bin/env python3
"""F-4E texture name: every E2 texture name _f4j.PIC -> _f4e.PIC (same length, in place).
Kuoyi 2026-12-24: "貼圖從 _F4J.PIC 複製為 _F4E.PIC 等等還要改" (own PIC, starts as a copy of _F4J.PIC).
Usage: python3 f4e_texname.py IN.SH OUT.SH"""
import re, sys
d = bytearray(open(sys.argv[1], 'rb').read())
hits = [m.start() for m in re.finditer(rb'(?i)_f4j\.pic\0', d)]
assert hits, 'no _f4j.PIC name'
for o in hits: d[o:o + 8] = b'_f4e.PIC'
open(sys.argv[2], 'wb').write(d)
print(f'texture name -> _f4e.PIC at {len(hits)} places')
