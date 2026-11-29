#!/usr/bin/env python3
"""F-22 (FA stock F22.SH, a YF-22-like shape) -> production F-22 outline.  Step 1 (F22_1).

Production changes (vs YF-22) applied as vertex warps in every LOD (absolute-coordinate buffers only):
  1. wing outboard of x=17 stretched x K (span +8 %): leading-edge sweep 45 -> 42 deg
  2. vertical tails 20 % smaller about their root (tip up 36 -> 30; total height 18 -> 16.7 ft class)
  3. nose shortened (fwd > 70 compressed, tip 117 -> 112): length 64 -> 62 ft class
  4. dorsal speed brake (YF-22 only) never opens: _PLbrake F0 pushes retargeted to the closed branch
  5. wingtip contrail points (CE) and F2 bbox x follow the new tips
Normals / plane points of moved faces are recomputed with sh_renormal.
Usage: python3 f22_outline.py F22.SH out.SH
"""
import os, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections
import sh_renormal

K_WING, S_TAIL, NOSE0, NOSE_K = 1.08, 0.80, 70, 0.89
ABS_BUFS = [0x80, 0x323c, 0x3337, 0x3433, 0x352e, 0x3631, 0x39a4, 0x3c12, 0x472f, 0x48ce, 0x4b83]
BRAKE_PUSH = [(0x256d, 0x3584, 0x3595), (0x4267, 0x527e, 0x528f)]   # F0, open-branch VA -> closed-branch VA


def sgn(v): return -1 if v < 0 else 1


def warp(x, f, u):
    ax = abs(x)
    if ax > 17 and -41 <= f <= 40 and -6 <= u <= 3:                       # wing
        x = sgn(x) * round(17 + (ax - 17) * K_WING)
    elif ax >= 13 and u >= 8 and f < 0:                                    # vertical tail
        x = sgn(x) * round(14 + (ax - 14) * S_TAIL); u = round(3 + (u - 3) * S_TAIL)
    if f > NOSE0: f = round(NOSE0 + (f - NOSE0) * NOSE_K)
    return x, f, u


def build(d):
    d = bytearray(d)
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE'); ro = code['ro']
    c = memoryview(d)[ro:ro + code['vs']]
    for o in ABS_BUFS:
        assert c[o] == 0x82 and c[o + 1] == 0, hex(o)
        n = struct.unpack_from('<H', c, o + 2)[0]
        for i in range(n):
            p = o + 6 + 6 * i
            struct.pack_into('<3h', c, p, *warp(*struct.unpack_from('<3h', c, p)))
    for f0, old, new in BRAKE_PUSH:
        q = bytes(c[f0:f0 + 40]).find(b'\x68' + struct.pack('<I', old)); assert q > 0
        struct.pack_into('<I', c, f0 + q + 1, new)
    # CE wingtip points (x, up, fwd) x256 at CE+2+0xE / +0x1A
    tip = round(17 + (63 - 17) * K_WING)
    for o, s in ((0x12 + 2 + 0xE, -1), (0x12 + 2 + 0x1A, 1)):
        struct.pack_into('<i', c, o, s * tip * 256 - (0 if s > 0 else 256))
    f2 = 0x0E + 4 + struct.unpack_from('<h', c, 0x10)[0]
    struct.pack_into('<2h', c, f2 + 4, -tip - 1, tip)
    struct.pack_into('<h', c, f2 + 10, round(3 + 33 * S_TAIL))     # bbox up max follows the tail tip
    return bytes(d)


def main(src, out):
    A = open(src, 'rb').read()
    B = build(A)
    tmp = tempfile.mktemp(suffix='.SH'); open(tmp, 'wb').write(B)
    sh_renormal.main(src, tmp, out); os.remove(tmp)
    assert len(open(out, 'rb').read()) < 65536


if __name__ == '__main__':
    main(*sys.argv[1:3])
