#!/usr/bin/env python3
"""F-22 (FA stock F22.SH, a YF-22-like shape) -> production F-22 outline.  Step 1 (F22_1).

Production changes (vs YF-22) applied as vertex warps in every LOD (absolute-coordinate buffers only):
  1. wing outboard of x=17 stretched x K (span 126 -> 136 = 13.6 m at FA's 10 units/m): LE sweep 45 -> 42 deg
  2. vertical tails 20 % smaller about their root (tip up 36 -> 30; total height 18 -> 16.7 ft class)
  3. (F22_1 shortened the nose; dropped in ATF_1: the stock length 189 = 18.9 m is already the F-22's)
  3b. vertical tails re-swept to the Lockheed 3-view (ATF_1): side view root LE -11 -> -16 (TE -55 kept),
      tip LE -24 -> -35, tip TE -37 -> -51
  4. dorsal speed brake (YF-22 only) never opens: _PLbrake F0 pushes retargeted to the closed branch
  5. wingtip contrail points (CE) and F2 bbox x follow the new tips
  6. canopy lower and smaller (ATF_2 peak 12, ATF_3 peak 14), rear canopy and spine ridge lowered to the real
     F-22 side profile (fwd 51: 12 -> 9, fwd 27: 8 -> 6); sill and windscreen base unchanged; all LODs
  7. (ATF_2) stock nose seams: vertex (+-5, 80, 5) sits on the long nose-side edge (+-5,99,0)-(+-5,68,8) of
     faces 0x1444 / 0x1202 (T-junction -> thin crack).  The two small faces that used it are merged into one
     triangle on that edge (0xF6B / 0xF45 take the far vertex, 0x11B4 / 0x1188 are skipped).
Normals / plane points of moved faces are recomputed with sh_renormal.
Usage: python3 f22_outline.py F22.SH out.SH
"""
import os, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections
import sh_renormal

K_WING, S_TAIL, NOSE0, NOSE_K = 1.10, 0.80, 70, 1.0
ABS_BUFS = [0x80, 0x323c, 0x3337, 0x3433, 0x352e, 0x3631, 0x39a4, 0x3c12, 0x472f, 0x48ce, 0x4b83]
BRAKE_PUSH = [(0x256d, 0x3584, 0x3595), (0x4267, 0x527e, 0x528f)]   # F0, open-branch VA -> closed-branch VA


def sgn(v): return -1 if v < 0 else 1


# canopy (ATF_3): (fwd, up) -> new up for |x| <= 5, fwd 48..84 (main LOD keys, then LOD2 / LOD3 keys).
# Peak 15 -> 13 (ATF_2 12, ATF_3 14, Kuoyi on ATF_3: one lower), rear canopy / spine start 12 -> 9.
CANOPY = {(74, 11): 10, (73, 11): 10, (70, 13): 12, (67, 15): 13, (61, 15): 13, (57, 14): 11, (55, 13): 11,
          (51, 12): 9, (52, 11): 8,
          (70, 15): 13, (63, 13): 12, (76, 11): 10, (53, 11): 9}
# exact-coordinate moves (x, fwd, up): spine ridge lowered to the real profile (main, LOD2, LOD3); nose-tip top
# verts (+-2,106,1) sat 0.7 above the edge tip-(3,98,2) / tip-(-4,98,2) of side faces 0x1F45 / 0x2790 -> a
# sliver hole (Kuoyi's "nose crack").  Made exactly collinear: (+-4,97,2) and midpoint (+-2,107,0).
MOVE = {(0, 27, 8): (0, 27, 6), (0, 30, 7): (0, 30, 5), (0, 40, 8): (0, 40, 6),
        (2, 106, 1): (2, 107, 0), (-2, 106, 1): (-2, 107, 0), (3, 98, 2): (4, 97, 2), (-4, 98, 2): (-4, 97, 2)}
# main-LOD vertex overrides (buffer index -> x, fwd, up): wing-root diagonal cracks.  The fuselage top faces
# meet the wing-root strip along (18,34,1)-(14,-11,4) [right] / (-19,33,1)-(-15,-11,5) [left], but the inboard
# side of each seam bends through (15,-3,4) / (-15,-2,4), 0.6-0.8 above the straight edge -> a thin hole (stock,
# made worse when the tail sweep moved (14,-11,4) to -16).  Made exactly collinear; the fin root keeps its own
# vertex 96 at -16.
IDX = {188: (14, -14, 5), 95: (15, -2, 4), 93: (-16, 0, 4)}
NOSE_TJ = [(0xF6B, 1, 25, 46, 0x11B4), (0xF45, 2, 23, 35, 0x1188)]   # face, index slot, old vertex, new, face to skip


def warp(x, f, u):
    ax = abs(x)
    if (x, f, u) in MOVE:
        return MOVE[(x, f, u)]
    if ax <= 5 and 48 <= f <= 84 and (f, u) in CANOPY:
        u = CANOPY[(f, u)]
    if ax > 17 and -41 <= f <= 40 and -6 <= u <= 3:                       # wing
        x = sgn(x) * round(17 + (ax - 17) * K_WING)
    elif ax >= 13 and u >= 8 and f < 0:                                    # vertical tail
        x = sgn(x) * round(14 + (ax - 14) * S_TAIL); u = round(3 + (u - 3) * S_TAIL)
    if f > NOSE0: f = round(NOSE0 + (f - NOSE0) * NOSE_K)
    if (ax >= 13 and u >= 8 and f < 0) or (ax == 14 and (f, u) == (-11, 4)):
        f = tail_sweep(f, u)
    return x, f, u


TAIL_OLD = ((-11, -55), (-24, -37))     # (LE, TE) at root (up 2.5) and tip (up 29), after S_TAIL
TAIL_NEW = ((-16, -55), (-35, -51))


def tail_sweep(f, u):
    t = min(1.0, max(0.0, (u - 2.5) / 26.5))
    lerp = lambda a, b: a + (b - a) * t
    le0, te0 = lerp(TAIL_OLD[0][0], TAIL_OLD[1][0]), lerp(TAIL_OLD[0][1], TAIL_OLD[1][1])
    le1, te1 = lerp(TAIL_NEW[0][0], TAIL_NEW[1][0]), lerp(TAIL_NEW[0][1], TAIL_NEW[1][1])
    s_ = (f - le0) / (te0 - le0)
    return round(le1 + s_ * (te1 - le1))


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
            if o == 0x80 and i in IDX:
                struct.pack_into('<3h', c, p, *IDX[i])
    for fo, k, old, new, skip in NOSE_TJ:
        assert c[fo] == 0xFC and c[fo + 1:fo + 3] == b'\x63\x02' and c[fo + 14] == 3 and c[fo + 15 + k] == old
        c[fo + 15 + k] = new
        assert c[skip] == 0xFC and c[skip + 14] == 3 and old in bytes(c[skip + 15:skip + 18])
        c[skip:skip + 18] = b'\x38' + struct.pack('<h', 15) + b'\x1e' * 15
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
