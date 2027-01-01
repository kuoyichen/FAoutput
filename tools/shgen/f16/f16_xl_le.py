#!/usr/bin/env python3
"""F-16XL wing leading edge with LE_N extra points per side (Kuoyi 2026-12-29: "XL 主翼前緣多加十個點，我要拉曲線").

The stock-outline XL wing (f16_xl.py) has one straight leading-edge strip per panel.  Here each wing surface (upper /
lower, right / left) is redrawn from its own vertex table: the leading edge is ONE line at mid thickness (up 1) from the
root (16, 34) through LE_N points (the crank (34, -15) is one of them, LE_IN on the 70 deg inboard part, the rest on
the outboard part) to the tip (48, -29); upper (up 2) and lower (up 0) surfaces close onto it, so the old leading-edge
strips are no longer needed.  Kuoyi drags the points (SH editor) to curve the edge: every surface is fans of triangles
(from the root hinge point A for the inboard part, from the outer hinge point Q for the outboard part), so any curve
that each fan point still sees stays convex-safe.

Faces replaced (F16_8 offsets, run after f16_ctl in build_xl.sh):
  upper quad 0x40fe / 0x4535 and lower quad 0x417c / 0x450c -> `6E` call of a block (82 table at slot XSLOT +
  triangles + 1E) + `38` over the old face (the f16_ctl hook form: rel32, so it can run last); leading-edge strips 0x4127 0x4163 / 0x4471 0x448a and outboard triangles 0x40b8 0x4140 / 0x44a3 0x44e9
  skipped.  Textures: per surface the least-squares affine (x, fwd) -> UV of the faces it replaces.
usage: f16_xl_le.py IN.SH OUT.SH"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [SG, os.path.join(SG, 'f15')]
import numpy as np
from sh_subdivide import pe_sections, insert_blocks
from f15_ctl import parse_face, plane_of
from f18_gear import shrink_reloc
from f18g_growler import grow_vas

LE_N = int(os.environ.get('LE_N', '10'))
LE_IN = int(os.environ.get('LE_IN', '7'))         # points on the inboard edge, the last one = the crank
ROOT, CRANK, TIP = (16, 34), (34, -15), (48, -29)
XSLOT = 600                                        # same scratch slots as the f16_ctl hooks (each block loads its own)
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
SIDES = {1: dict(up=0x40fe, lo=0x417c, upx=[0x40b8], lox=[0x4140], skip=[0x4127, 0x4163]),
         -1: dict(up=0x4535, lo=0x450c, upx=[0x44a3], lox=[0x44e9], skip=[0x4471, 0x448a])}


def le_points(s):
    P = [ROOT]
    for k in range(1, LE_IN + 1):
        t = k / LE_IN; P.append((ROOT[0] + t * (CRANK[0] - ROOT[0]), ROOT[1] + t * (CRANK[1] - ROOT[1])))
    m = LE_N - LE_IN
    for k in range(1, m + 1):
        t = k / (m + 1); P.append((CRANK[0] + t * (TIP[0] - CRANK[0]), CRANK[1] + t * (TIP[1] - CRANK[1])))
    P.append(TIP)
    return [(s * round(x), round(f), 1) for x, f in P]


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x1000:
        d = bytearray(grow_vas(d, 0x1000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    n, t = struct.unpack_from('<HH', c, 0x82); assert c[0x80] == 0x82 and t == 0
    V = {i: struct.unpack_from('<3h', c, 0x86 + 6 * i) for i in range(n)}
    tail = bytes(c).find(SIG)
    blk = bytearray(); patches = []
    for s, S in SIDES.items():
        L = le_points(s)
        for surf, up in (('up', 2), ('lo', 0)):
            f0 = parse_face(c, S[surf]); assert f0['fl'] & 0x400 and f0['fl'] & 4 and f0['fl'] & 0x200
            P = [V[i] for i in f0['idx']]
            A = next(p for p in P if abs(p[0]) == 14 and p[1] == -34)
            Q = next(p for p in P if abs(p[0]) == 36 and p[1] == -35)
            R = next(p for p in P if abs(p[0]) == 15 and p[1] == 34)
            assert A[2] == Q[2] == R[2] == up, (A, Q, R)
            # texture: affine (x, fwd) -> uv over the faces this surface replaces
            X, U = [], []
            for o in [S[surf]] + S[surf + 'x']:
                f = parse_face(c, o)
                for i, uv in zip(f['idx'], f['uv']): X.append((V[i][0], V[i][1], 1)); U.append(uv)
            M = np.linalg.lstsq(np.array(X, float), np.array(U, float), rcond=None)[0]
            pts = [A, Q, R] + L                      # slots XSLOT + 0 .. : A, Q, R, L0 .. L(N+1)
            ia, iq, ir = 0, 1, 2; il = lambda k: 3 + k
            tris = [(ia, ir, il(0))] + [(ia, il(k), il(k + 1)) for k in range(LE_IN)] + [(ia, il(LE_IN), iq)] + \
                   [(iq, il(k), il(k + 1)) for k in range(LE_IN, LE_N + 1)]
            at = len(blk)
            b = bytearray(struct.pack('<BBHH', 0x82, 0, len(pts), XSLOT * 8))
            for p in pts: b += struct.pack('<3h', *p)
            ref = (0, 1 if up else -1, 0)
            for tri in tris:
                T = [pts[k] for k in tri]
                nrm, pt = plane_of(T, ref, True)
                # winding like the stock wing quads: in (x, fwd) clockwise for the upper surface, counter-clockwise lower
                cr = np.cross(np.subtract(T[1], T[0]), np.subtract(T[2], T[0]))      # (x, fwd, up) frame
                if (cr[2] < 0) != bool(up): tri = (tri[0], tri[2], tri[1]); T = [pts[k] for k in tri]
                h = bytearray(c[f0['o']:f0['o'] + 5])
                h += struct.pack('<3h', *[round(v) for v in nrm]) + struct.pack('<3b', *[round(v) for v in pt])
                h += bytes([3]) + b''.join(struct.pack('<H', XSLOT + k) for k in tri)
                for p in T:
                    u, v = np.array([p[0], p[1], 1.0]) @ M
                    h += struct.pack('<HH', max(0, round(u)), max(0, round(v)))
                b += h
            b += b'\x1e'                                   # return to the `6E` call
            blk += b
            patches.append((f0['o'], f0['end'], at))
        for o in S['upx'] + S['lox'] + S['skip']:
            f = parse_face(c, o); c[o:o + 3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3))
    for o, end, at in patches:          # `6E 00 rel32` call (no rel16 reach limit) + `38` over the rest of the old face
        assert end - o >= 9
        c[o:o + 9] = b'\x6e\x00' + struct.pack('<i', (tail + at) - (o + 6)) + b'\x38' + struct.pack('<h', end - (o + 9))
    room = nxt - code['va'] - len(c); assert len(blk) <= room, (len(blk), room)
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk))
    out = shrink_reloc(out)
    assert len(out) < int(os.environ.get('SH_MAX', '65536')), len(out)   # F16XL_6: shcompact runs at the end
    open(dst, 'wb').write(out)
    print(f'{dst}: leading edge {LE_N} points per side, block {len(blk)} B, file {len(out)} B')


if __name__ == '__main__':
    main()
