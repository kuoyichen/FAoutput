#!/usr/bin/env python3
"""F-22 wing trailing edge and clipped aft wingtip (Kuoyi 2026-12-01, from the production F-22 top view).

The real wing ends in a short streamwise tip chord whose aft corner is cut off at about 40 deg, and the flaperon
trailing edge (swept forward about 16 deg) runs straight into that cut.  The stock shape (after f22_outline) has a
square aft tip corner at (+-69, -27) and the flaperons reach x 64.

Measured on the photo (x, fwd, same scale as the stabilators in f22_stab): tip TE corner (68, -20), cut to the
flaperon TE end (58, -29); flaperon TE (25, -39) -> (58, -29) = 16.5 deg.

Changes (vertex = x, fwd, up), run right after f22_outline:
  * main LOD: tip TE corner 245 / 136 -> fwd -20; hinge-tip point 246 252 / 134 140 -> x 62 / 61 (on the cut);
    the two small corner triangles behind the hinge (246 245 247 and 245 252 247, mirrored 134 135 136 and
    136 135 140) are skipped (`38` over the face, as in f22_outline).  The left wing insignia decal (266..269,
    x 66..50) moves 4 inboard so it stays inside the cut.
  * flaperon buffers (11 vertices each, two per side): outer hinge end -> (62, -26) / (61, -26), outer TE end ->
    (58, -29) / (57, -29), so the flaperon's outer edge lies on the cut.
  * LOD2 / LOD3: the tip TE corners move to fwd -20.
Normals are recomputed with sh_renormal.
"""
import os, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import sh_renormal
from sh_subdivide import pe_sections, parse_face, FACE_OPS

# Kuoyi's hand edit F22_21 (2026-12-01): tip TE corner fwd -23, hinge-tip point (64, -27), flaperon TE end (61, -30)
MAIN = {245: ((-69, -27), (-69, -23)), 246: ((-64, -26), (-64, -27)), 252: ((-64, -26), (-64, -27)),
        266: ((-66, -12), (-62, -12)), 267: ((-50, -12), (-46, -12)), 268: ((-50, -26), (-46, -26)),
        269: ((-66, -26), (-62, -26)),
        136: ((68, -27), (68, -23)), 134: ((63, -26), (64, -27)), 140: ((63, -26), (64, -27))}
SKIP = [{246, 245, 247}, {245, 252, 247}, {134, 135, 136}, {136, 135, 140}]
FLAPS = {   # (n, target index) of the buffer: {(x, fwd) old: new}; both flaperon buffers of a side get the same edit
    (11, 347): {(-64, -26): (-64, -27), (-63, -29): (-61, -30)},
    (11, 358): {(-64, -26): (-64, -27), (-64, -29): (-61, -30)},
    (11, 314): {(63, -26): (64, -27), (62, -29): (61, -30)},
    (11, 325): {(63, -26): (64, -27), (63, -29): (61, -30)},
}
LODS = {(76, 0): {(-69, -27): (-69, -23), (68, -26): (68, -23)},
        (30, 0): {(-66, -26): (-66, -23), (66, -26): (66, -23)}}


def _bufs(c):
    out = {}
    for o in range(0x80, len(c) - 6):
        if c[o] != 0x82 or c[o + 1] != 0: continue
        n, t = struct.unpack_from('<HH', c, o + 2)
        if t % 8 == 0 and (n, t // 8) in FLAPS or (n, t) in LODS:
            out.setdefault((n, t // 8) if (n, t // 8) in FLAPS else (n, t), o)
    return out


def wingtip(d, log=print):
    b = bytearray(d)
    pe, opt, secs = pe_sections(b); cs = next(s for s in secs if s['name'] == 'CODE')
    ro = cs['ro']; c = memoryview(b)[ro:ro + cs['vs']]
    assert c[0x80] == 0x82 and struct.unpack_from('<H', c, 0x82)[0] == 290
    V = [struct.unpack_from('<hhh', c, 0x86 + 6 * i) for i in range(290)]
    skipped = 0
    for o in range(0x86 + 6 * 290, len(c) - 8):
        if c[o] != 0xFC: continue
        f = parse_face(c, o)
        if not f or f['end'] > len(c) or f['fl'] & 0xF000 or (f['fl'] & 0xFF) not in FACE_OPS: continue
        if max(f['idx']) >= 290 or set(f['idx']) not in SKIP or f['n'] != 3: continue
        L = f['end'] - o
        c[o:f['end']] = b'\x38' + struct.pack('<h', L - 3) + b'\x1e' * (L - 3); skipped += 1
    assert skipped == 4, skipped
    for i, (old, new) in MAIN.items():
        p = 0x86 + 6 * i
        assert V[i][:2] == old, ('wing vertex', i, V[i])
        struct.pack_into('<hh', c, p, *new)
    bufs = _bufs(c); moved = 0
    for key, table in list(FLAPS.items()) + list(LODS.items()):
        o = bufs[key]; n = key[0]
        for k in range(n):
            p = o + 6 + 6 * k
            xy = struct.unpack_from('<hh', c, p)
            if xy in table: struct.pack_into('<hh', c, p, *table[xy]); moved += 1
    assert moved == 16, moved
    del c
    ta, tb, to = (tempfile.mktemp(suffix='.SH') for _ in range(3))
    open(ta, 'wb').write(d); open(tb, 'wb').write(b)
    sh_renormal.main(ta, tb, to); out = open(to, 'rb').read()
    for t in (ta, tb, to): os.remove(t)
    log(f'wingtip: {skipped} corner faces skipped, {len(MAIN)} main + {moved} part/LOD vertices moved')
    return out
