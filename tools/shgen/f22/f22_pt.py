#!/usr/bin/env python3
"""F22_1.PT: Kuoyi's F22.PT + two underwing hardpoint pairs for f22_stores.py (flags/size bytes as F18.PT hp6/hp7).
  hp8 inner (28, -8, 2) x2, default F500.GAS      hp9 outer (42, -6, -2) x2, default AIM120.JT
Usage: python3 f22_pt.py F22.PT F22_1.PT
"""
import re, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from f22_stores import PT

HP = [(8, '$7e5', 54, 'F500.GAS'), (9, '$5e5', 46, 'AIM120.JT')]


def main(src, dst):
    raw = open(src, 'rb').read(); nl = '\r\n' if b'\r\n' in raw else '\n'
    t = raw.decode('latin1').replace('\r\n', '\n')
    t, n = re.subn(r'(\n\s*byte )8(\n\s*ptr hards)', r'\g<1>10\2', t); assert n == 1
    add = ''
    for k, fl, sz, name in HP:
        x, u, f = PT[k]
        add += (f';-------- hardpoint {k}\n    word {fl}\n    word {x}\n    word {u}\n    word {f}\n' + '    word 0\n' * 4 +
                f'\tptr defaultTypeName{k}\n    byte {sz}\n    word 2\n    byte 4\n')
    i = t.index(':env'); t = t[:i] + add + t[i:]
    names = ''.join(f':defaultTypeName{k}\n\tstring "{name}"\n' for k, _, _, name in HP)
    i = t.rindex('\tend'); t = t[:i] + names + t[i:]
    open(dst, 'wb').write(t.replace('\n', nl).encode('latin1'))


if __name__ == '__main__':
    main(*sys.argv[1:3])
