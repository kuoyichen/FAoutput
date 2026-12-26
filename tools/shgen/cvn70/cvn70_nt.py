#!/usr/bin/env python3
"""CVN70.NT + ~CVN70T.OT: the Nimitz NT (repo NT/NIMZ.NT: the stock-hull hardpoints, one primary) and the factory island
object ~NIMZT.OT with CVN70 names. FA.EXE r15+ (fa_cvn68_attach.py) spawns ~CVN70T.OT, the catapult officer and the
tractors for any cvnNN.NT. usage: python3 cvn70_nt.py NIMZ.NT STOCK_NIMZT.OT OUT_DIR"""
import os, sys

def sub(t, pairs):
    for a, b in pairs:
        assert t.count(a) >= 1, a
        t = t.replace(a, b)
    return t

def main(nt, ot, outd):
    t = open(nt, encoding='latin-1', newline='').read()
    t = sub(t, (('string "Nimitz Class CVN"', 'string "Nimitz Class CVN-70"'), ('string "Nimitz"', 'string "CVN-70 Carl Vinson"'),
                ('string "NIMZ.NT"', 'string "CVN70.NT"'), ('string "nimz.SH"', 'string "cvn70.SH"')))
    eol = '\r\n' if '\r\n' in t else '\n'
    assert t.count('    dword 1975' + eol) == 1
    t = t.replace('    dword 1975' + eol, '    dword 1982' + eol)          # USS Carl Vinson commissioned 1982
    open(os.path.join(outd, 'CVN70.NT'), 'w', encoding='latin-1', newline='').write(t)
    o = open(ot, encoding='latin-1', newline='').read()
    o = sub(o, (('string "Eisenhower Tower"', 'string "CVN-70 Carl Vinson Tower"'), ('string "Tower"', 'string "CVN-70 Tower"'),
                ('string "~NIMZT.OT"', 'string "~CVN70T.OT"'), ('string "nimzt.SH"', 'string "cvn70t.SH"')))
    open(os.path.join(outd, '~CVN70T.OT'), 'w', encoding='latin-1', newline='').write(o)
    print(outd, 'CVN70.NT ~CVN70T.OT')

if __name__ == '__main__':
    main(*sys.argv[1:4])
