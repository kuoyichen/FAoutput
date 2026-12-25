#!/usr/bin/env python3
"""Kuoyi's F15E_14 hand edit (repo SH/F15E.SH md5 21d82e19) differs from the f15e build.sh output in 7 CFT bytes
(coordinates one unit off). Apply them to any SH built with f15e_stores.py (F-15EX): each entry = 24 bytes of
build-output context (the byte to change is the 13th) and the new value; every context must match exactly once.
usage: f15e_hand14.py IN.SH OUT.SH"""
import sys
PATCH = [
    ('61069d00f91ee47b54f714012204e101e201e801e701fc61', 35),
    ('61069d00977f0000350a15fc2204e201e301e901e801fc61', 35),
    ('fc61069d00ab7fe1f630ff16fafa04e801e901ef01ee01fc', 251),
    ('61069d0007e1e47b54f7ec012204e701e801e201e101fc61', 35),
    ('61069d0069800000350aebfc2204e801e901e301e201fc61', 35),
    ('01fc61069d00888d3c39f5fdeafffa04ed01ee01e801e701', 235),
    ('fc61069d005580e1f630ffeafafa04ee01ef01e901e801fc', 251)
]
d = bytearray(open(sys.argv[1], 'rb').read())
for ctx, v in PATCH:
    c = bytes.fromhex(ctx); k = d.find(c)
    assert k >= 0 and d.find(c, k + 1) < 0, ctx
    d[k + 12] = v
open(sys.argv[2], 'wb').write(d)
print(sys.argv[2], len(PATCH), 'bytes (F15E_14 CFT hand edit)')
