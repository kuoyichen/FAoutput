#!/usr/bin/env python3
"""E-2D: swap the E-2C's 4-blade stopped-prop part for an 8-blade NP2000 part.

The E2C prop logic (e2c_props.py, rotor_stop) draws one blade part through two C4 records
(left hub (-32,-2,36), right hub (34,-2,36)); roll = spin angle.  This tool appends a new 8-blade
part at the end of CODE (before the signature) and repoints both C4 rel16s at it.  Everything
else (stop/spin state, blur disc, wing fold, gear) is untouched.

Usage: e2d_props.py IN.SH OUT.SH        (IN = an E2C build with the props, e.g. E2C_6)
"""
import math, struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f14_nose import face_bytes

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
C4S = (0x8f8b, 0x8f9b)            # blade C4 records (left, right hub) in E2C_5/E2C_6
OLD_PART = 0x8fb2                 # 4-blade part they point at
NB = 8
SLOT = 460                        # 112 verts -> 460..571 (parts reload their own slots)
HDR = (200, 100, 200)
COL, TIPCOL = 159, 0xBC          # black blades, thin yellow-orange tip band
# NP2000 scimitar blade: (r, half chord, centreline sweep toward +x for the blade pointing up), r 20.5 = 4.1 m
OUT = [(4, 1.2, 0), (7, 1.6, 0), (11, 1.7, 0.6), (15, 1.5, 1.8), (18, 1.2, 3.0), (19.6, 0.9, 3.8), (20.6, 0.6, 4.4)]


def blade_part():
    V, F = [], []
    for k in range(NB):
        a = 2 * math.pi * k / NB; ca, sa = math.cos(a), math.sin(a)
        def P(r, w): return (round(r * sa + w * ca), 0, round(r * ca - w * sa))   # (x, fwd, up), prop plane
        L = [P(r, s - w) for r, w, s in OUT]; R = [P(r, s + w) for r, w, s in OUT]
        base = len(V); V += L + R
        n = len(OUT); l = list(range(base, base + n)); r = list(range(base + n, base + 2 * n))
        for i in range(n - 1):
            q = [l[i], l[i + 1], r[i + 1], r[i]]
            col = TIPCOL if i == n - 2 else COL
            F.append((q, col)); F.append((q[::-1], col))
    return V, F


def part_bytes():
    V, F = blade_part()
    b = bytearray(struct.pack('<BBHH', 0x82, 0, len(V), SLOT * 8) + b''.join(struct.pack('<3h', *v) for v in V))
    nf = 0
    for q, col in F:
        pts = [V[i] for i in q]
        if len(set(pts)) < 3: continue
        b += face_bytes(0x661, col, [SLOT + i for i in q], pts); nf += 1
    return bytes(b + b'\x00\x00'), len(V), nf


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    for a in C4S:
        assert c[a] == 0xC4 and a + 16 + struct.unpack_from('<h', c, a + 14)[0] == OLD_PART, hex(a)
    tail = bytes(c).find(SIG)
    part, nv, nf = part_bytes()
    blk = struct.pack('<3h', *HDR) + part          # C4 range header sits right before the part
    new = tail + 6
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert code['va'] + code['vs'] + len(blk) <= nxt, 'no VA room'
    for a in C4S:
        rel = new - (a + 16); assert -32768 <= rel < 32768
        struct.pack_into('<h', c, a + 14, rel)
    out = insert_blocks(d, pe, secs, code, c, tail, blk, ())
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: {NB} blades, {nv} verts, {nf} faces, part at 0x{new:x}, {len(out)} B')


if __name__ == '__main__':
    main()
