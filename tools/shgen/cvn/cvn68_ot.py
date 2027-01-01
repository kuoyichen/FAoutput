#!/usr/bin/env python3
"""~CVN68T.OT: the CVN68 island object (factory ~NIMZT.OT with the new names). FA_HJ16 (FA_BIG/fa_cvn68_attach.py)
spawns it for cvn68.NT like the stock ~nimzt.OT for nimz.NT. usage: python3 cvn68_ot.py OUT.OT"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
t = open(os.path.join(HERE, 'ref', 'stock_NIMZT.OT'), encoding='latin-1', newline='').read()
sys.path.insert(0, HERE)
import nimz_geom as G
N = G.CVN                                  # CVN=65 -> ~CVN65T.OT (Enterprise island)
for a, b in (('string "Tower"', f'string "CVN-{N} Tower"'), ('string "Eisenhower Tower"', f'string "CVN-{N} {G.NAME} Tower"'),
             ('string "~NIMZT.OT"', f'string "~CVN{N}T.OT"'), ('string "nimzt.SH"', f'string "cvn{N}t.SH"')):
    assert a in t, a
    t = t.replace(a, b)
open(sys.argv[1], 'w', encoding='latin-1', newline='').write(t)
print(sys.argv[1])
