#!/usr/bin/env python3
"""B-17 fin with the long curved dorsal fillet (three-view outline, 17 points along the top edge).

The stock A47 fin is a flat two-sided plate at x = 0 drawn by two face runs in the main LOD
(+x side 0x9c9..0xa6d, -x side 0x1a6a..0x1b0e).  Each run is replaced by a jump (`38 rel16`) to a new block:
82 load of the new plate (top edge from the three-view, bottom edge 2 units under the fuselage top so it
grows out of the fuselage), the plate as vertical strips (every quad has two vertical sides, so it is flat
and convex: no twisted faces), then a jump back to the node after the run.  Flat olive faces (0x69).
Usage: python3 b17_fin.py in.SH out.SH painted.PIC
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f14_nose import face_bytes
from b17_morph import ENV_NEW, env

# top edge (fwd, up), measured on the three-view side view: fillet from the spine, fin LE, rounded top, TE
# B17_15: fillet raised to Kuoyi's 2026-12-10 three-view (ref + 4 ahead of f -90, blended into the old fin by -110)
TOP = [(-42, 14.4), (-51, 15.3), (-62, 17.0), (-73, 18.5), (-84, 19.9), (-95, 21.0), (-104, 23.2), (-110, 25.8),
       (-115, 29.5), (-120, 35.0), (-125, 42.0), (-130, 46.6), (-134, 47.8), (-138, 46.0),
       (-141, 13), (-148, 12.5), (-155, 12)]
# (-138, 46) -> (-141, 13) is the rudder hinge: the stock rudder (animated part, slots 277..) covers the plate
# behind it; the last two strips fill under the rudder down into the fuselage
RUNS = ((0x9c9, 0xa6e, +1), (0x1a6a, 0x1b0f, -1))
SLOT = 820
OLIVE = 0x69
FL = 0x5ED                      # same face type as the stock rudder (textured, u8 UVs, u16 indices)
PATCH = None                    # (u, v) of a solid olive 10x10 texel patch in the painted PIC


def plate():
    V = []
    for f, u in TOP:
        bot = min(env(ENV_NEW, f)[0] - 2, u - 1)
        V.append((0, f, u)); V.append((0, f, bot))
    return V


def uvs(V, q):
    fs = [v[1] for v in V]; us = [v[2] for v in V]
    return [(PATCH[0] + 1 + int(7 * (V[i][1] - min(fs)) / (max(fs) - min(fs))),
             PATCH[1] + 1 + int(7 * (V[i][2] - min(us)) / (max(us) - min(us)))) for i in q]


def block(sign, back_to, base):
    """block placed at absolute CODE offset `base`; returns bytes"""
    V = plate(); b = bytearray()
    b += b'\x82\x00' + struct.pack('<HH', len(V), SLOT * 8) + b''.join(struct.pack('<3h', *[int(round(t)) for t in v]) for v in V)
    for k in range(len(TOP) - 1):
        q = [2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1]          # top_k, top_k+1, bot_k+1, bot_k
        P = [V[i] for i in q]
        fb = face_bytes(FL, OLIVE, [SLOT + i for i in q], P, uvs(V, q))
        if (struct.unpack_from('<h', fb, 5)[0] > 0) != (sign > 0):
            q = q[::-1]; fb = face_bytes(FL, OLIVE, [SLOT + i for i in q], [V[i] for i in q], uvs(V, q))
        b += fb
    b += b'\x38' + struct.pack('<h', back_to - (base + len(b) + 3))
    return bytes(b)


def main():
    global PATCH
    src, dst, pic = sys.argv[1:4]
    from f18m import pic_load
    _, _, t = pic_load(pic); ok = np.isin(t, [OLIVE, 0x6A])
    PATCH = next((x, y) for y in range(t.shape[0] - 10) for x in range(t.shape[1] - 10) if ok[y:y + 10, x:x + 10].all())
    print('olive texture patch', PATCH)
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    sig = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1]); tail = c.rfind(sig)
    blk = bytearray()
    for start, end, sign in RUNS:
        assert c[start] == 0xFC and c[end] in (0x6C, 0x06), (hex(start), hex(end))
        base = tail + len(blk)
        blk += block(sign, end, base)
        c[start] = 0x38; struct.pack_into('<h', c, start + 1, base - (start + 3))
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk))
    assert len(out) < 65536
    open(dst, 'wb').write(out); print('fin block', len(blk), 'wrote', dst, len(out))


if __name__ == '__main__':
    main()
