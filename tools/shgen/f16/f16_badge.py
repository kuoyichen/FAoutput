#!/usr/bin/env python3
"""F16_33 (Kuoyi 2026-12-29 "機尾中隊徽調整後太小，調大 拉到垂尾的中間"): the fin squadron badge (E0 insignia slots 0 / 1,
faces at CODE 0x39ce L / 0x3b1a R, own vertices 303-306 L (x 0) / 319-322 R (x 1)) had shrunk to 9 x 8 units with his
fin edits. New badge = parallelogram on the fixed fin, swept like the leading edge (shear 0.9 fwd per up):
bottom up 15 fwd -33..-44, top up 28 fwd -45..-56 (fin: root LE (-29,12), hinge (-45,11) -> top (-54,35) / (-60,33)),
UVs = the whole 128 x 128 picture mapped onto the sheared rectangle (u along the swept chord, v up), mirrored on the right
so the art reads the same way it did. usage: f16_badge.py IN.SH OUT.SH"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, parse_face

SHEAR, U0, U1, B, T = 0.9, -44, -33, 15, 28
FL, FR = 0x39ce, 0x3b1a
NEW = {'L': [(-44, B), (-33, B), (-33 - SHEAR * (T - B), T), (-44 - SHEAR * (T - B), T)],   # aft-bot, front-bot, front-top, aft-top
       'R': [(-33, B), (-44, B), (-44 - SHEAR * (T - B), T), (-33 - SHEAR * (T - B), T)]}   # front-bot, aft-bot, aft-top, front-top


def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); ro = code['ro']
    c = d[ro:ro + code['vs']]
    assert c[0x80] == 0x82 and struct.unpack_from('<HH', c, 0x82) == (458, 0)
    for sd, fo, x in (('L', FL, 0), ('R', FR, 1)):
        assert c[fo - 4:fo - 2] == b'\xe0\x00'
        f = parse_face(c, fo); assert f['fl'] == 0x76c and len(f['idx']) == 4, f
        for i, (fw, up) in zip(f['idx'], NEW[sd]):
            fw = round(fw); p = ro + 0x86 + 6 * i
            assert struct.unpack_from('<h', d, p)[0] == x
            struct.pack_into('<3h', d, p, x, fw, up)
        uvat = f['end'] - 8
        for k, (fw, up) in enumerate(NEW[sd]):
            w = round(fw) + SHEAR * (up - B)                       # swept chord coordinate
            t = (w - U0) / (U1 - U0)                                # 0 aft .. 1 front
            u = 2 + 123 * ((1 - t) if sd == 'L' else t)
            v = 2 + 123 * (up - B) / (T - B)
            u = min(max(u, 0), 127)
            assert 0 <= u < 256 and 0 <= v < 256, (sd, k, fw, up, u, v)
            d[ro + uvat + 2 * k] = round(u); d[ro + uvat + 2 * k + 1] = round(v)
        print(sd, [(round(fw), up) for fw, up in NEW[sd]], list(d[ro + uvat:ro + uvat + 8]))
    open(dst, 'wb').write(d)


if __name__ == '__main__':
    main(*sys.argv[1:3])
