#!/usr/bin/env python3
"""F16XL_10 / F16D (Kuoyi 2026-12-29 "中隊徽大小參考我給你的 F16.SH 套用到 D XL"): copy the fin squadron badge of his
hand-tuned F16.SH (src/F16_kuoyi4.SH = F16_34 + badge verts up 15..21 / fwd -35..-49 + 2 UV bytes) into another F-16 SH
that has the same badge faces (E0 slots, faces 0x39ce L / 0x3b1a R, own vertices). Copies the 4+4 vertex coords and the
whole two faces (plane distance + UVs); asserts the faces / vertex x match.   usage: f16_badge_ref.py REF.SH IN.SH OUT.SH"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, parse_face


def badge(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); ro = code['ro']; c = d[ro:ro + code['vs']]
    out = []
    for fo in (0x39ce, 0x3b1a):
        assert c[fo - 4:fo - 2] == b'\xe0\x00', hex(fo)
        f = parse_face(c, fo); assert f['fl'] == 0x76c and len(f['idx']) == 4, f
        out.append((ro, f))
    return out


def main(ref, src, dst):
    r = open(ref, 'rb').read(); d = bytearray(open(src, 'rb').read())
    for (rr, rf), (dr, df) in zip(badge(r), badge(d)):
        assert rf['idx'] == df['idx'], (rf['idx'], df['idx'])
        for i in df['idx']:
            p, q = rr + 0x86 + 6 * i, dr + 0x86 + 6 * i
            assert r[p:p + 2] == d[q:q + 2]                 # same x (fin side)
            d[q:q + 6] = r[p:p + 6]
        assert rf['end'] - rf['o'] == df['end'] - df['o']
        d[dr + df['o']:dr + df['end']] = r[rr + rf['o']:rr + rf['end']]   # whole face: plane word + UVs
        print([struct.unpack_from('<3h', d, dr + 0x86 + 6 * i) for i in df['idx']], list(d[dr + df['end'] - 8:dr + df['end']]))
    open(dst, 'wb').write(d)


if __name__ == '__main__':
    main(*sys.argv[1:4])
