#!/usr/bin/env python3
"""Move a whole SH model by a whole number of SH units (in place, file size unchanged).

Made for CVN64 (2026-12-26): FA.EXE r15+ spawns the island of every cvnNN.NT at the Nimitz island spot (F2 360, 0, -195),
but the factory Kitty Hawk island (KITTT.SH) belongs at the Kitty spot (F2 300, 0, -190). Shifting the island geometry
by (-15, 0, +1) units puts it back where the stock Kitty Hawk has it, with no EXE change.

Same walk as sh_scale.py (every branch, C4 part, F0 push target). Translated:
  * 82 vertices (x, fwd, up)
  * FC plane points (i8 when flag 0x200; error if the moved point leaves -128..127)
  * 06 node d1..d3 and 0C/0E/10 node d1/d2 (plane offsets: v = n . (eye + d), so d -= shift)
  * 6C node with var 6/8/10 (eye x/up/fwd compared with a coordinate): val += shift
  * C4 part positions, 7A points
  * F2 collision bbox (+4 x shift, F2 units) and radius (+ |shift|); SHs with F2 entries are refused
  * header radius CODE+4 and extents CODE+8 grow by |shift|
Normals and C4 part ranges do not change.
usage: python3 sh_shift.py IN.SH OUT.SH DX DUP DFWD"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections
from sh_scale import walk


def shift_code(c, s, f2k=4, verbose=True):
    """s = (x, up, fwd) in SH units; f2k = F2 units per SH unit"""
    c = bytearray(c)
    sx, su, sf = s
    ops, unk, c4t = walk(c, follow_jcc=True)
    if unk and verbose: print('not decoded (wrong branch guesses, e.g. a C8 target inside an operand):', [hex(u) for u in unk])

    def add(p, d):
        v = struct.unpack_from('<h', c, p)[0] + d
        assert -32768 <= v <= 32767, hex(p)
        struct.pack_into('<h', c, p, v)
    grow = max(abs(sx), abs(su), abs(sf))
    add(4, grow)
    for i in range(3): add(8 + 2 * i, (abs(sx), abs(su), abs(sf))[i])
    stat = dict(v=0, pt=0, node=0, eye=0, c4=0, f2=0)
    for p, t in sorted(ops.items()):
        if t == '82':
            n = struct.unpack_from('<H', c, p + 2)[0]
            for k in range(n):
                q = p + 6 + 6 * k; add(q, sx); add(q + 2, sf); add(q + 4, su)
            stat['v'] += n
        elif t == 'FC':
            fl = struct.unpack_from('<H', c, p + 1)[0]
            if not fl & 0x60: continue
            q = p + 11
            if fl & 0x200:
                pt = struct.unpack_from('<3b', c, q); new = (pt[0] + sx, pt[1] + su, pt[2] + sf)
                assert max(abs(v) for v in new) <= 127, (hex(p), pt, new)
                struct.pack_into('<3b', c, q, *new)
            else:
                add(q, sx); add(q + 2, su); add(q + 4, sf)
            stat['pt'] += 1
        elif t == '06':
            add(p + 4, -sx); add(p + 8, -su); add(p + 12, -sf); stat['node'] += 1
        elif t in ('0C', '0E', '10'):
            a, b = {'0C': (su, sf), '0E': (sx, sf), '10': (sx, su)}[t]
            add(p + 4, -a); add(p + 8, -b); stat['node'] += 1
        elif t == '6C':
            var = struct.unpack_from('<h', c, p + 2)[0]
            if var in (6, 8, 10): add(p + 4, {6: sx, 8: su, 10: sf}[var]); stat['eye'] += 1
        elif t == 'C4':
            add(p + 2, sx); add(p + 4, su); add(p + 6, sf); stat['c4'] += 1
        elif t == '7A':
            add(p + 2, sx); add(p + 4, sf); add(p + 6, su)
        elif t == 'F2':
            f2 = p + 4 + struct.unpack_from('<h', c, p + 2)[0]
            r = struct.unpack_from('<i', c, f2)[0]
            struct.pack_into('<i', c, f2, r + f2k * grow * 256)
            for i, d in enumerate((sx, sx, su, su, sf, sf)): add(f2 + 4 + 2 * i, f2k * d)
            assert not c[f2 + 16] & 0x80, 'F2 entries (deck/wire boxes, points) are not moved: only for SHs without them'
            stat['f2'] += 1
    if verbose: print('shifted', s, stat, 'parts', len(c4t))
    return bytes(c)


def shift_file(d, s):
    from kc135_refuel import check_relocs
    d = bytearray(d)
    pe, opt, secs = pe_sections(d); code = next(x for x in secs if x['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    c2 = shift_code(c, s)
    check_relocs(bytes(d), pe, code, c2)
    d[code['ro']:code['ro'] + code['vs']] = c2
    return bytes(d)


if __name__ == '__main__':
    a = sys.argv[1:]
    open(a[1], 'wb').write(shift_file(open(a[0], 'rb').read(), tuple(int(v) for v in a[2:5])))
