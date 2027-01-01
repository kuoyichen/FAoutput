#!/usr/bin/env python3
"""A-6E TRAM turret (Kuoyi 2026-12-27: "在GB下面加1個TRAM轉塔，拿b17的砲塔來做，小小的一個").

The small B-17 ball turret shape (tools/shgen/b17/b17_guns.py ball(): rings on the skin and below it, pole at the
bottom), scaled down and hung under the A-6E nose ahead of the nose gear: centre fwd 50, rings (up, r) -8.5/2.6 (just inside the belly skin),
-10.5/2.6, -12/1.8, pole -12.6.  Grey housing, dark sensor ball below it.

Draw order: the main LOD root gadget (F0 push <body> ; push thunk ; ret) is pointed at one 06 plane node with the
nose belly tangent plane through the turret top (outward normal down): eye below -> body first, turret on top;
eye above -> turret first, the body covers it.  B branch = turret faces, A branch = goto the old body.
Usage: python3 a6_tram.py IN.SH OUT.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [HERE, SG]
from sh_subdivide import pe_sections, insert_blocks, main_lod
from f18g_growler import grow_vas
from f14_nose import face_bytes
import numpy as np

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
SLOT = 760
CF = 48                                   # turret centre fwd (A6_12: 2 units aft)
# A6_11 (Kuoyi 14:41) removed the upper band; A6_12 (14:48): band back, all white, the lower part kept
RINGS = [(-8.5, 2.6), (-10.5, 2.6), (-12, 1.8)]   # (up, radius); first = just inside the belly skin
POLE = -12.6
SEG = 8
GREY, DARK = 149, 144   # A6_14 (Kuoyi 15:14): upper housing grey again, lower ball white
FL = 0x261                                # flat colour, normal (byte point), back-face culled
PLANE_N = (0, -1, 0.1)                    # (x, up, fwd) belly tangent, outward
PLANE_P = (0, -9, CF)


def ball():
    V = []
    for u, r in RINGS:
        for k in range(SEG):
            a = 2 * math.pi * (k + 0.5) / SEG
            V.append((round(r * math.sin(a)), u, CF + round(r * math.cos(a), 1)))
    V.append((0, POLE, CF))
    F = []
    for i in range(len(RINGS) - 1):
        col = GREY if i == 0 else DARK                    # grey housing, dark sensor ball below
        for k in range(SEG):
            a, b = i * SEG + k, i * SEG + (k + 1) % SEG
            F.append(([a, b, b + SEG], col)); F.append(([a, b + SEG, a + SEG], col))
    p = len(V) - 1; i = (len(RINGS) - 1) * SEG
    for k in range(SEG): F.append(([i + k, i + (k + 1) % SEG, p], DARK))
    return V, F


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    o0, n, _, e = main_lod(c)[0]; R = e
    while c[R] == 0xF6: R += 7
    assert c[R:R + 3] == b'\xf0\x00\x68' and c[R + 7] == 0x68 and c[R + 12] == 0xC3, hex(R)
    old_body, thunk_va = struct.unpack_from('<I', c, R + 3)[0], struct.unpack_from('<I', c, R + 8)[0]
    V, F = ball()
    # vertices as integers (x, fwd, up); keep the fractional fwd by rounding
    Vi = [(int(round(x)), int(round(f)), int(round(u))) for x, u, f in V]
    cen = np.array([0, CF, (RINGS[0][0] + POLE) / 2])
    fb = bytearray()
    for q, col in F:
        Q = [Vi[i] for i in q]
        nn = np.zeros(3)
        for k in range(3): nn += np.cross(Q[k], Q[(k + 1) % 3])
        if np.dot(nn, np.mean(Q, 0) - cen) > 0: q = q[::-1]; Q = Q[::-1]
        fb += face_bytes(FL, col, [SLOT + i for i in q], Q)
    base_va = 0x1000 + tail
    blk = bytearray(); relocs = []
    blk += b'\x82\x00' + struct.pack('<HH', len(Vi), SLOT * 8) + b''.join(struct.pack('<3h', *v) for v in Vi)
    po = len(blk); turret = po + 19
    goto = turret + len(fb) + 1
    Ln = math.sqrt(sum(t * t for t in PLANE_N)); nv = [int(round(t * 32000 / Ln)) for t in PLANE_N]
    dd = [int(round(-t)) for t in PLANE_P]
    blk += struct.pack('<BB6h', 0x06, 0, nv[0], dd[0], nv[1], dd[1], nv[2], dd[2])
    blk += struct.pack('<hh', goto - (po + 16), turret - (po + 18)) + b'\x1e'
    blk += fb + b'\x1e'
    assert len(blk) == goto
    blk += b'\xf0\x00\x68'; relocs.append(len(blk)); blk += struct.pack('<I', old_body)
    blk += b'\x68'; relocs.append(len(blk)); blk += struct.pack('<I', thunk_va) + b'\xc3'
    struct.pack_into('<I', blk, relocs[1], thunk_va + len(blk))     # the thunk after the signature moves by the block
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    o = bytearray(insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs))
    pe2, _, secs2 = pe_sections(o); code2 = next(s for s in secs2 if s['name'] == 'CODE')
    assert struct.unpack_from('<I', o, code2['ro'] + R + 3)[0] == old_body
    struct.pack_into('<I', o, code2['ro'] + R + 3, base_va)
    assert len(o) <= 65024, len(o)
    open(dst, 'wb').write(o)
    print('TRAM turret', len(Vi), 'verts', len(F), 'faces, block', len(blk), 'slots', SLOT, '..', SLOT + len(Vi) - 1,
          'root', hex(R), 'wrote', dst, len(o))


if __name__ == '__main__':
    main()
