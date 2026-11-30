#!/usr/bin/env python3
"""F23.PT for the YF-23 from Kuoyi's F22.PT (same flight model, stores and systems).
Changes: names YF-23A / YF-23A Black Widow II / F23.PT, shape f23.SH (YF23_n.SH with its texture renamed _F23.PIC),
year 1990 (first flight).  Shadow stays f22_s.SH for now.
Also: f23_sh(in.SH, out.SH) renames the texture reference _ATF.PIC -> _F23.PIC (same length) so the YF-23 and the
F-22 can both be installed.
Usage: python3 f23_pt.py F22.PT F23.PT [YF23_n.SH F23.SH]
"""
import sys


def pt(src, dst):
    raw = open(src, 'rb').read(); nl = '\r\n' if b'\r\n' in raw else '\n'
    t = raw.decode('latin1').replace('\r\n', '\n')
    rep = [(':ot_names\n\tstring "F-22A"\n\tstring "F-22A Raptor"\n\tstring "F22.PT"\n',
            ':ot_names\n\tstring "YF-23A"\n\tstring "YF-23A Black Widow II"\n\tstring "F23.PT"\n'),
           (':shape\n\tstring "atf.SH"\n', ':shape\n\tstring "f23.SH"\n'),
           ('    dword 0\n    dword 2004\n', '    dword 0\n    dword 1990\n')]
    for a, b in rep:
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    open(dst, 'wb').write(t.replace('\n', nl).encode('latin1'))


def f23_sh(src, dst):
    d = open(src, 'rb').read(); n = d.count(b'_ATF.PIC'); assert n
    open(dst, 'wb').write(d.replace(b'_ATF.PIC', b'_F23.PIC')); return n


if __name__ == '__main__':
    pt(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 4: print('texture refs renamed:', f23_sh(sys.argv[3], sys.argv[4]))
