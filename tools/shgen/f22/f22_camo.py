#!/usr/bin/env python3
"""F-22 top camouflage (ATF_10): dark grey patches on the spine, wings and stabilators and the white outline of the
air-refuelling door behind the cockpit, after Kuoyi's top-view photo (2026-11-29).

How: every top-facing body-grey face (colour 154, outward normal up > 0.3) of the main LOD gets UVs from a top-down
projection into one of two free PIC rectangles:
  * FUS  (|x| <= 20, whole length)  -> u 207..255 (u 205/206 = edge of the 3rd AB flame frame), v 387..511
  * WING (|x| >= 15.5, mirrored)    -> u 152..209, v 79..173  (wings, flaperons, stabilators)
The rectangles are painted from one world-space pattern (MASK, built from the photo, symmetric), so the two maps meet
without a seam.  Texel 255 = transparent (the face's own Gouraud grey shows), PATCH = dark grey, WHITE = door lines.
A face that keeps its length (already textured with u16 UVs) is rewritten in place; a longer one (untextured or u8
UVs) becomes `38 rel` to a new block [F6 shades for vertices that had none][face][38 back].
Usage: imported by f22.py (camo(d, pb) -> new file bytes; pb = PIC bytearray, painted in place)
"""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import sh_bsp
from sh_subdivide import pe_sections, main_lod, parse_face, insert_blocks

BODY = 154
PATCH, WHITE = 156, 47
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
#        x0,   x1,   f0,  f1,  u0,  u1,  v0,  v1      (f1 -> v0: forward is up in the PIC)
FUS = (-20.0, 20.0, -72.0, 117.0, 207, 255, 387, 511)
WING = (15.5, 69.0, -72.0, 34.0, 152, 209, 79, 173)
MASK = os.path.join(HERE, 'f22_camo_mask.npy')     # bool [f, x] grid, x -75..75, f 125..-80, 0.5 unit steps


def uv_of(m, x, f):
    x0, x1, f0, f1, u0, u1, v0, v1 = m
    if m is WING: x = abs(x)
    return (u0 + (x - x0) * (u1 - u0) / (x1 - x0), v0 + (f1 - f) * (v1 - v0) / (f1 - f0))


def world_of(m, u, v):
    x0, x1, f0, f1, u0, u1, v0, v1 = m
    return (x0 + (u - u0) * (x1 - x0) / (u1 - u0), f1 - (v - v0) * (f1 - f0) / (v1 - v0))


# white refuelling-door marking (photo: door fwd ~14..23 on the spine, pointed aft; bracket ahead of it)
def door_lines():
    L = []
    L += [((-2.2, 22), (2.2, 22)), ((-2.2, 22), (-2.2, 16.5)), ((2.2, 22), (2.2, 16.5)),
          ((-2.2, 16.5), (0, 14)), ((2.2, 16.5), (0, 14))]                   # door, arrow tip aft
    L += [((-4, 27), (4, 27)), ((-1.2, 27), (-1.2, 22)), ((1.2, 27), (1.2, 22))]   # bracket ahead of it
    return L


def paint(pb):
    fmt, w, h = struct.unpack_from('<HII', pb, 0)
    rt = struct.unpack_from('<I', pb, 0x22)[0]
    row = lambda v: struct.unpack_from('<I', pb, rt + 4 * (h - 1 - v))[0]   # rows stored bottom-up
    M = np.load(MASK)
    def dark(x, f):
        i = int(round((125 - f) / 0.5)); j = int(round((x + 75) / 0.5))
        return 0 <= i < M.shape[0] and 0 <= j < M.shape[1] and M[i, j]
    lines = door_lines()
    for m in (FUS, WING):
        x0, x1, f0, f1, u0, u1, v0, v1 = m
        for v in range(v0, v1 + 1):
            for u in range(u0, u1 + 1):
                x, f = world_of(m, u + 0.5, v + 0.5)
                pb[row(v) + u] = PATCH if dark(x, f) else 0xFF
        if m is FUS:                                       # 1-texel white lines, sampled along each segment
            for (ax, af), (bx, bf) in lines:
                for t in np.linspace(0, 1, 60):
                    u, v = uv_of(FUS, ax + (bx - ax) * t, af + (bf - af) * t)
                    pb[row(int(v)) + int(u)] = WHITE


def faces(c):
    _, tree = sh_bsp.parse(bytes(c))
    out = {}
    def walk(items):
        for x in items:
            if x[0] == 'face': out.setdefault(x[1], x[2])
            elif x[0] == 'node': walk(x[5]); walk(x[6])
            elif x[0] == 'call': walk(x[2])
    walk(tree)
    return out


def normal(P):
    P = np.array(P, float); n = np.zeros(3)
    for i in range(len(P)): n += np.cross(P[i], P[(i + 1) % len(P)])
    L = np.linalg.norm(n)
    return n / L if L else None


def camo(d, pb, log=print):
    d = bytearray(d)
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    o0, n0, _, e = main_lod(c)[0]
    shaded = set(); p = e
    while c[p] == 0xF6: shaded.add(struct.unpack_from('<H', c, p + 1)[0]); p += 7
    tail = c.find(SIG)
    blk = bytearray(); fix = []          # (face offset, block offset of its replacement)
    n_in = n_out = 0
    for o, P in sorted(faces(c).items()):
        F = parse_face(c, o)
        if not F or F['col'] & 0xFF != BODY or len(P) != F['n']: continue
        N = normal(P)
        if N is None or N[1] <= 0.3 or min(p[1] for p in P) < -3: continue
        xs = [p[0] for p in P]
        if min(xs) >= 15.5 or max(xs) <= -15.5: m = WING
        elif max(abs(x) for x in xs) <= 20: m = FUS
        else: continue
        uv = [tuple(int(round(t)) for t in uv_of(m, p[0], p[2])) for p in P]
        fl = (F['fl'] & ~0x101) | 0x04 | 0x08 | 0x80 | 0x02
        body = struct.pack('<HH', fl, F['col']) + bytes(c[o + 5:o + 5 + len(F['head']) - 4])
        body += bytes([F['n']])
        body += b''.join(struct.pack('<H', i) for i in F['idx']) if fl & 0x400 else bytes(F['idx'])
        body += b''.join(struct.pack('<HH', *t) for t in uv)
        new = b'\xFC' + body
        if len(new) == F['end'] - o:
            c[o:F['end']] = new; n_in += 1
            continue
        sh = b''
        if F['fl'] & 0x02 == 0 and o0 < o:                 # flat before: give its unshaded vertices this face's shade
            nn = tuple(int(round(127 * k)) for k in N)     # F6 normal order is (x, up, fwd), like N
            for i in F['idx']:
                if i not in shaded: sh += struct.pack('<BHBbbb', 0xF6, i, BODY, *nn)
        assert F['end'] - o >= len(TRAMP), hex(o)
        at = len(blk)
        blk += sh + new
        fix.append((o, at, len(blk), F['end']))
        blk += bytes(len(TRAMP))                            # back to the face end, written below
        n_out += 1
    # CODE is > 32 KB, so `38 rel16` can't reach the block: F0 trampolines `push VA; push do_start_interp; ret`
    L = len(blk); tk = thunk(c) + L                         # the thunk sits after the signature: moves by L
    va = code['va']; relocs = []
    def tramp(buf, pos, tgt, rel_at):
        buf[pos:pos + len(TRAMP)] = TRAMP
        struct.pack_into('<I', buf, pos + 3, va + tgt); struct.pack_into('<I', buf, pos + 8, tk)
        relocs.extend([rel_at + 3, rel_at + 8])
    for o, at, j, end in fix:
        tramp(c, o, tail + at, o - tail)
        tramp(blk, j, end, j)
    log(f'camo: {n_in} faces re-pointed in place, {n_out} moved to a {L}-byte block')
    paint(pb)
    return insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)


TRAMP = bytes([0xF0, 0x00, 0x68, 0, 0, 0, 0, 0x68, 0, 0, 0, 0, 0xC3])


def thunk(c):
    """do_start_interp thunk VA: the second push of the existing F0 `push next; push thunk; ret` tails."""
    from collections import Counter
    k = Counter(struct.unpack_from('<I', c, q + 6)[0] for q in range(len(c) - 11)
                if c[q] == 0x68 and c[q + 5] == 0x68 and c[q + 10] == 0xC3)
    return k.most_common(1)[0][0]
