#!/usr/bin/env python3
"""CVN64.NT + ~CVN64T.OT: the Kitty Hawk NT (repo NT/KITT.NT: the stock-hull hardpoints, one primary) and the factory
island object ~KITTT.OT with CVN64 names. The ship is USS Constellation CV-64; the file is CVN64 because FA.EXE r15+
(fa_cvn68_attach.py) spawns the island ~CVNnnT.OT, the catapult officer and the tractors only for nimz.NT and for NT
names that start with "cvn". usage: python3 cvn64_nt.py KITT.NT STOCK_KITTT.OT OUT_DIR"""
import os, sys

def sub(t, pairs):
    for a, b in pairs:
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    return t

def main(nt, ot, outd):
    t = open(nt, encoding='latin-1', newline='').read()
    t = sub(t, (('string "Kitty Hawk Class CV"', 'string "Kitty Hawk Class CV-64 Constellation"'), ('string "Kitty Hawk"', 'string "CV-64 Constellation"'),
                ('string "KITT.NT"', 'string "CVN64.NT"'), ('string "kitt.SH"', 'string "cvn64.SH"')))
    open(os.path.join(outd, 'CVN64.NT'), 'w', encoding='latin-1', newline='').write(t)      # commissioned 1961 like Kitty Hawk
    o = open(ot, encoding='latin-1', newline='').read()
    o = sub(o, (('string "Kitty Hawk Tower"', 'string "CV-64 Constellation Tower"'), ('string "KittyHawk Twr"', 'string "CV-64 Tower"'),
                ('string "~KITTT.OT"', 'string "~CVN64T.OT"'), ('string "kittt.SH"', 'string "cvn64t.SH"')))
    open(os.path.join(outd, '~CVN64T.OT'), 'w', encoding='latin-1', newline='').write(o)
    print(outd, 'CVN64.NT ~CVN64T.OT')

if __name__ == '__main__':
    main(*sys.argv[1:4])
