#!/usr/bin/env python3
"""F-16XL high-G wingtip vapour lines from the tip TRAILING edge (Kuoyi 2026-12-29 "翼端高G白線位置錯誤，應該從翼端後緣拉出，
目前從翼端前緣拉出").  FA starts its white lines at the two wingtip points of the SH header CE block (CODE+0x12 = CE 00,
p = CODE+0x14, points at p+0x0E / p+0x1A, 3 int32 (x, up, fwd) x 256).  The XL still had the stock F-16 tips (-+51, 1, -23),
which on the cranked arrow sit ahead of the tip; the XL tip trailing edge is f16_xl.TIP_TE (48, fwd -41) at up 1.
Signs of x are kept as stored.   usage: f16xl_vapor.py IN.SH OUT.SH [x,up,fwd]"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import sh_subdivide as SS


def main(src, dst, pt='48,1,-41'):
    x, up, fwd = map(int, pt.split(','))
    d = bytearray(open(src, 'rb').read())
    _, _, secs = SS.pe_sections(d); ro = next(s for s in secs if s['name'] == 'CODE')['ro']
    assert d[ro + 0x12:ro + 0x14] == b'\xce\x00', 'no CE header'
    for o in (0x0E, 0x1A):
        a = ro + 0x14 + o; old = struct.unpack_from('<3i', d, a)
        sx = -1 if old[0] < 0 else 1
        struct.pack_into('<3i', d, a, sx * x * 256, up * 256, fwd * 256)
        print('tip', [v / 256 for v in old], '->', (sx * x, up, fwd))
    open(dst, 'wb').write(d)


if __name__ == '__main__':
    main(*sys.argv[1:])
