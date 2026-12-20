#!/usr/bin/env python3
"""~CVN68T.OT: the CVN68 island object (factory ~NIMZT.OT with the new names). FA_HJ16 (FA_BIG/fa_cvn68_attach.py)
spawns it for cvn68.NT like the stock ~nimzt.OT for nimz.NT. usage: python3 cvn68_ot.py OUT.OT"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
t = open(os.path.join(HERE, 'ref', 'stock_NIMZT.OT'), encoding='latin-1', newline='').read()
for a, b in (('string "Tower"', 'string "CVN-68 Tower"'), ('string "Eisenhower Tower"', 'string "CVN-68 Nimitz Tower"'),
             ('string "~NIMZT.OT"', 'string "~CVN68T.OT"'), ('string "nimzt.SH"', 'string "cvn68t.SH"')):
    assert a in t, a
    t = t.replace(a, b)
open(sys.argv[1], 'w', encoding='latin-1', newline='').write(t)
print(sys.argv[1])
