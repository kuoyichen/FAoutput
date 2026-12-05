#!/usr/bin/env python3
"""B-17 cockpit moved aft (Kuoyi 2026-12-06, B17_12): on the overlay with his nose drawing the A47 cockpit sat
~9 units (0.9 m) too far forward (windshield base fwd 40 vs 27 on the drawing).

Main LOD only.  The upper-body vertices of the cockpit (windshield, side windows, cabin-roof ring at fwd 22)
get new positions (NEW, x mirrored for the left side); the fwd-40 nose ring is untouched (the nose block uses
it).  The windshield's bottom-centre vertex 14 (a duplicate of ring vertex 153) moves up to the new windshield
base, so the nose deck between it and the ring needs one new triangle per side: the deck faces 0x1001 (R) /
0x2053 (L) become 13-byte F0 gotos to a block that draws the new triangle + the old face and goes back.
Every main-LOD face that uses a moved vertex gets its normal / plane point recomputed in place.
Run after b17_bay.py.  Usage: python3 b17_cockpit.py in.SH out.SH
"""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, insert_blocks, parse_face
from f18g_growler import grow_vas
from f14_nose import face_bytes
from b17_morph import walk

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
STOCK_F0 = 0x134d
# old (|x|, fwd, up) -> new (|x|, fwd, up); every main-buffer vertex at an old position (|x| <= 13) moves
NEW = {
    (0, 40, 11): None,              # ring vertex: only the duplicate 14 moves (see WS_BASE)
    (0, 37, 16): (0, 24, 17),       # windshield top centre
    (6, 34, 15): (6, 22, 16),       # windshield top corners
    (8, 34, 10): (8, 26, 12),       # windshield base corners
    (10, 27, 14): (10, 19, 14),     # side window top rear
    (11, 27, 11): (11, 19, 11),
    (12, 27, 9): (12, 19, 9),
    (0, 22, 18): (0, 14, 18),       # cabin roof ring
    (9, 22, 11): (9, 14, 11),
    (12, 22, 6): (12, 14, 6),
}
WS_BASE = (14, (0, 27, 14))         # vertex 14 (dup of ring 153) -> windshield base centre
DECK = {'R': 0x1001, 'L': 0x2053}   # deck triangles (ring top, ring side, windshield base corner)
EYE = (0, 15, 17)                   # PT cockpit eye (x, up, fwd), was (0, 20, 60): set in B17_N.PT by hand (run.sh)


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    thunk_va = struct.unpack_from('<I', c, STOCK_F0 + 0x12)[0]
    assert c[thunk_va - 0x1000:thunk_va - 0x1000 + 2] == b'\xff\x25'
    n = struct.unpack_from('<H', c, 0x82)[0]
    V = {i: list(struct.unpack_from('<3h', c, 0x86 + 6 * i)) for i in range(n)}
    V0 = {i: list(v) for i, v in V.items()}
    moved = {}
    for i, v in V.items():
        key = (abs(v[0]), v[1], v[2])
        if abs(v[0]) <= 13 and key in NEW and NEW[key]:
            x, f, u = NEW[key]; moved[i] = [x if v[0] >= 0 else -x, f, u]
    i, p = WS_BASE; assert V[i] == [0, 40, 11]; moved[i] = list(p)
    print('moved', len(moved), sorted(moved))
    for i, v in moved.items():
        V[i] = v; struct.pack_into('<3h', c, 0x86 + 6 * i, *v)
    # faces using moved verts (main buffer slots only): recompute normal + plane point in place
    rec = walk(c, [0x80]); nfix = 0
    for p, r in rec.items():
        if r[0] != 'FC' or r[1] is not None: continue
        if not all(s is not None and s[0] == 0x80 for s in r[2]): continue
        f = parse_face(c, p)
        if not set(f['idx']) & set(moved) or not f['fl'] & 0x60: continue
        old_n = struct.unpack_from('<3h', c, p + 5)
        nb = bytearray(face_bytes(f['fl'], f['col'], f['idx'], [V[i] for i in f['idx']], f['uv'] if f['fl'] & 4 else None))
        assert len(nb) == f['end'] - p and nb[:5] == c[p:p + 5], hex(p)
        nn = struct.unpack_from('<3h', nb, 5)
        if sum(a * b for a, b in zip(nn, old_n)) < 0:
            struct.pack_into('<3h', nb, 5, *[-a for a in nn])
        c[p:f['end']] = nb; nfix += 1
    print('faces renormalled', nfix)
    # deck triangles (block reached by F0 gotos)
    blk = bytearray(); relocs = []; extra_abs = []; base_va = 0x1000 + tail; L = {}
    for side, at in DECK.items():
        f = parse_face(c, at); assert len(f['idx']) == 3 and 153 in f['idx'] and f['end'] - at >= 13, hex(at)
        ring_side = [i for i in f['idx'] if V[i][1] == 40 and i != 153][0]
        corner = [i for i in f['idx'] if V[i][1] != 40][0]
        tri = [153, corner, WS_BASE[0]]
        P = [V[i] for i in tri]
        uv = None
        if f['fl'] & 4:      # texture: affine (x, fwd) -> uv fitted on the old deck triangle
            # texture u runs along fwd, v across (x 0 -> the ring top's v): the windshield base centre takes the
            # corner's u and the ring top's v
            # (texels at v >= 119 next to it are transparent in the PIC: stay inside the opaque deck patch)
            U = dict(zip(f['idx'], f['uv']))
            uv = [(U[153][0], U[corner][1] - 1), U[corner], (U[corner][0], U[corner][1] - 2)]
        nb = bytearray(face_bytes(f['fl'], f['col'], tri, P, uv))
        nn = np.array(struct.unpack_from('<3h', nb, 5), float)
        if nn[1] < 0: nb = bytearray(face_bytes(f['fl'], f['col'], tri[::-1], P[::-1], uv[::-1] if uv else None))
        L[side] = len(blk)
        blk += nb + c[at:f['end']]
        blk += b'\xf0\x00\x68'; relocs.append(len(blk)); blk += struct.pack('<I', 0x1000 + f['end'])
        blk += b'\x68'; relocs.append(len(blk)); blk += struct.pack('<I', thunk_va) + b'\xc3'
    for r in relocs:
        v = struct.unpack_from('<I', blk, r)[0]
        if v == thunk_va: struct.pack_into('<I', blk, r, v + len(blk))
    for side, at in DECK.items():
        c[at:at + 13] = b'\xf0\x00\x68' + struct.pack('<I', base_va + L[side]) + b'\x68' + struct.pack('<I', thunk_va + len(blk)) + b'\xc3'
        extra_abs += [at + 3, at + 8]
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs, extra_abs=extra_abs)
    assert len(out) < 65536
    open(dst, 'wb').write(out); print('cockpit block', len(blk), 'wrote', dst, len(out))


if __name__ == '__main__':
    main()
