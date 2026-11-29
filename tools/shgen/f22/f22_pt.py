#!/usr/bin/env python3
"""ATF_1.PT: the game's F22.PT (PT/F22.PT, shape atf.SH) with its two external wing stations moved onto the
f22_stores pylons.  Game file: hp7 $225 (30,-7,-2) x4 and hp8 $224 (34,-7,-2) x4, no default load (dword 0).
New: hp7 inner $7e5 (28,-8,2) x2, hp8 outer $5e5 (42,-6,-2) x2 (flags/size as F18.PT hp6/hp7, which carry
tanks / missiles), still no default load, so AI F-22s stay clean and the pylons stay hidden until loaded.
Usage: python3 f22_pt.py PT/F22.PT ATF_1.PT
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from f22_stores import PT

HP = {7: ('$7e5', 54), 8: ('$5e5', 46)}


def main(src, dst):
    raw = open(src, 'rb').read(); nl = '\r\n' if b'\r\n' in raw else '\n'
    t = raw.decode('latin1').replace('\r\n', '\n')
    for k, (fl, sz) in HP.items():
        x, u, f = PT[k]
        pat = re.compile(r';-------- hardpoint %d\n(.*?)(?=;-------- hardpoint|:env)' % k, re.S)
        m = pat.search(t); assert m and 'dword 0' in m.group(1), k
        new = (f';-------- hardpoint {k}\n    word {fl}\n    word {x}\n    word {u}\n    word {f}\n' + '    word 0\n' * 4 +
               f'    dword 0\n    byte {sz}\n    word 2\n    byte 4\n')
        t = t[:m.start()] + new + t[m.end():]
    open(dst, 'wb').write(t.replace('\n', nl).encode('latin1'))


if __name__ == '__main__':
    main(*sys.argv[1:3])
