#!/usr/bin/env python3
"""Nose badge (FA unit nose art, SH op E0 slot 2 = NOSE##.PIC) on the right side of the F-22 nose.

Stock face (CODE 0x1369, verts 38..41 of the main buffer) is a 9 x 7.6 ft quad that stands up to 1.8 ft off the
nose side and past the chine. BADGE puts it flat on the nose-side plane (triangle (-5,99,0) (-5,68,8) (-9,73,2)),
about 5 x 5 ft, a little lower (bottom-aft corner on the chine vertex). Integer points chosen within 0.3 ft of
that plane (scratch badge_fit.py). Vertex order in the buffer is (x, fwd, up); corners keep their UV roles
(38 aft-low, 39 fwd-low, 40 fwd-high, 41 aft-high). Normals are recomputed with sh_renormal.
"""
import os, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import sh_renormal
from sh_subdivide import pe_sections

OLD = {38: (-11, 70, 2), 39: (-9, 79, 2), 40: (-5, 79, 8), 41: (-6, 70, 8)}
BADGE = {38: (-9, 73, 2), 39: (-8, 78, 2), 40: (-5, 78, 5), 41: (-6, 73, 6)}   # F22_18
BUF = 0x80          # main LOD vertex buffer (82 00, 290 verts, base 0)


def badge(d, verts=BADGE):
    pe, opt, secs = pe_sections(d); cs = next(s for s in secs if s['name'] == 'CODE')
    b = bytearray(d); o = cs['ro'] + BUF
    assert b[o] == 0x82 and b[o+1] == 0
    for i, v in verts.items():
        p = o + 6 + 6*i
        assert struct.unpack_from('<hhh', b, p) == OLD[i], ('badge vertex', i)
        struct.pack_into('<hhh', b, p, *v)
    ta, tb, to = (tempfile.mktemp(suffix='.SH') for _ in range(3))
    open(ta, 'wb').write(d); open(tb, 'wb').write(b)
    sh_renormal.main(ta, tb, to); out = open(to, 'rb').read()
    for t in (ta, tb, to): os.remove(t)
    return out


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    open(dst, 'wb').write(badge(open(src, 'rb').read())); print('wrote', dst)
