#!/usr/bin/env python3
"""A7_3 crash fix (found 2026-12-26 by fa_render on Kuoyi's edited A7 = A7_2): skip an untextured zero-area "line"
face of the main LOD (all corners on one line).  FA's flat filler can run outside the screen on such a face: after
Kuoyi lowered the windscreen base to up 9, the black line face 0x1451 [(2,40,9) (0,40,9) (-2,40,9)] made the filler
write colour 160 over the SH's own F6 table when seen from straight ahead (az 180 el 0, 110 ft), and the next frame
crashed (bad bytecode).  The stock A7 has the same line at up 11 and did not trip it there.  The line draws nothing
(0 px difference in every view), so it is skipped: its first 3 bytes become `38 rel16` to the byte after the face.
The wingtip edge lines 0xd92 / 0xda4 / 0x3328 / 0x333d (also zero-area) do show as a 1 px edge and are kept.
Usage: python3 a7_linefix.py IN.SH OUT.SH
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [SG, os.path.join(SG, 'a4')]
from sh_subdivide import pe_sections
from a4_ctl import parse_face

FACES = (0x1451,)


def fix(d):
    d = bytearray(d)
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = d[code['ro']:code['ro'] + code['vs']]
    for o in FACES:
        f = parse_face(c, o)
        assert f['fl'] & 4 == 0 and len(f['idx']) == 3, hex(o)
        d[code['ro'] + o:code['ro'] + o + 3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3))
    return bytes(d)


if __name__ == '__main__':
    open(sys.argv[2], 'wb').write(fix(open(sys.argv[1], 'rb').read()))
    print('wrote', sys.argv[2])
