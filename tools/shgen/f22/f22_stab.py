#!/usr/bin/env python3
"""F-22 horizontal stabilator planform after the production F-22 top view (Kuoyi 2026-12-01).

The stock shape (YF-22) has a 4-sided stabilator: root LE (+-18,-33), short tip (+-47, -57..-62), one straight
trailing edge to the root at (+-19,-72).  The real one is 5-sided: swept LE to a streamwise tip chord, then a
chevron trailing edge (outer part swept forward to an apex, inner part swept back to the root):

    root LE (18,-34)  tip LE (44,-54)  tip TE (44,-67)  TE apex (28,-73)  root TE (18,-63)   (x, fwd), mirrored

Main LOD (290-vertex buffer at CODE 0x80, vertex = x, fwd, up):
  * right stabilator = pentagon [191 158 160 192 193] (top + bottom) + triangle [158 159 161] (top + bottom).
    160/161 -> tip LE, 192 -> tip TE, 193 -> apex, 191 -> a point on the inner TE (root TE 158 .. apex), so the
    faces keep their length and are rewritten in place.
  * left stabilator = quad [262 263 264 265] (top + bottom).  262 -> apex, 263 -> tip TE, 264 -> tip LE, and the
    existing fuselage vertex 234 (-19,-63) becomes the root TE: each quad becomes a 5-index face, too long for
    its place, so it moves to a block behind an F0 trampoline (as in f22_camo).
  * textured faces (ATF camo) get their UVs again from f22_camo's top projection.
LOD2 (76 vertices at the second target-0 buffer): only the tips move (64/66 left, 68/69 right). LOD3 unchanged.
Run after f22_camo (it finds faces anywhere in CODE, camo's block included).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, parse_face, insert_blocks, FACE_OPS
import f22_camo

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
UP = 1
MAIN = {   # index: (old (x, fwd, up), new (x, fwd))
    160: ((43, -54, 1), (44, -54)), 161: ((43, -54, 1), (44, -54)),
    192: ((47, -57, 1), (44, -67)), 193: ((47, -63, 1), (28, -73)), 191: ((19, -72, 1), (23, -68)),
    264: ((-47, -57, 1), (-44, -54)), 263: ((-47, -62, 1), (-44, -67)), 262: ((-19, -72, 1), (-28, -73)),
}
LOD2 = {64: ((-47, -62, 2), (-44, -67)), 66: ((-47, -57, 2), (-44, -54)),
        68: ((46, -57, 2), (44, -54)), 69: ((47, -63, 2), (44, -67))}
LEFT, ROOT_TE_L = {262, 263, 264, 265}, 234
MOVED = set(MAIN)


def _faces(c, V):
    """Every real face in CODE that uses only main-LOD vertices (main buffer indices < 290)."""
    out = []
    for o in range(0x80 + 6 + 6 * 290, len(c) - 8):
        if c[o] != 0xFC: continue
        f = parse_face(c, o)
        if not f or f['end'] > len(c) or f['fl'] & 0xF000 or (f['fl'] & 0xFF) not in FACE_OPS: continue
        if max(f['idx']) >= 290 or len(set(f['idx'])) != f['n']: continue
        out.append(f)
    return out


def _uv(P):
    return [tuple(int(round(t)) for t in f22_camo.uv_of(f22_camo.WING, x, fw)) for x, fw, _ in P]


def _encode(f, idx, uv):
    fl = f['fl']
    b = b'\xFC' + struct.pack('<HH', fl, f['col']) + bytes(f['head'][4:]) + bytes([len(idx)])
    b += b''.join(struct.pack('<H', i) for i in idx) if fl & 0x400 else bytes(idx)
    if fl & 4:
        b += b''.join(bytes(t) for t in uv) if fl & 0x100 else b''.join(struct.pack('<HH', *t) for t in uv)
    return b


def stab(d, log=print):
    d = bytearray(d)
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    assert c[0x80] == 0x82 and struct.unpack_from('<H', c, 0x82)[0] == 290
    def setv(base, table):
        for i, (old, new) in table.items():
            p = base + 6 + 6 * i
            assert struct.unpack_from('<hhh', c, p) == old, ('stab vertex', hex(base), i)
            struct.pack_into('<hhh', c, p, new[0], new[1], old[2])
    lod2 = next(o for o in range(0x100, len(c) - 6) if c[o] == 0x82 and c[o + 1] == 0
                and struct.unpack_from('<HH', c, o + 2) == (76, 0))
    V = [struct.unpack_from('<hhh', c, 0x80 + 6 + 6 * i) for i in range(290)]
    faces = _faces(c, V)
    setv(0x80, MAIN); setv(lod2, LOD2)
    V = [struct.unpack_from('<hhh', c, 0x80 + 6 + 6 * i) for i in range(290)]
    tail = c.find(SIG); blk = bytearray(); fix = []
    n_in = n_out = 0
    for f in faces:
        idx = f['idx']
        if set(idx) == LEFT:                                   # left quad -> 5-gon with 234 between 262 and 265
            k = next(j for j in range(4) if {idx[j], idx[(j + 1) % 4]} == {262, 265})
            idx = idx[:k + 1] + [ROOT_TE_L] + idx[k + 1:]
        elif not MOVED & set(idx):
            continue
        uv = _uv([V[i] for i in idx]) if f['fl'] & 4 else None
        new = _encode(f, idx, uv)
        o = f['o']
        if len(new) == f['end'] - o:
            c[o:f['end']] = new; n_in += 1; continue
        assert f['end'] - o >= len(f22_camo.TRAMP), hex(o)
        at = len(blk); blk += new; fix.append((o, at, len(blk), f['end'])); blk += bytes(len(f22_camo.TRAMP))
        n_out += 1
    assert n_out == 2, n_out
    L = len(blk); tk = f22_camo.thunk(c) + L; va = code['va']; relocs = []
    def tramp(buf, pos, tgt, rel_at):
        buf[pos:pos + len(f22_camo.TRAMP)] = f22_camo.TRAMP
        struct.pack_into('<I', buf, pos + 3, va + tgt); struct.pack_into('<I', buf, pos + 8, tk)
        relocs.extend([rel_at + 3, rel_at + 8])
    for o, at, j, end in fix:
        tramp(c, o, tail + at, o - tail)
        tramp(blk, j, end, j)
    log(f'stab: {n_in} faces rewritten in place, {n_out} moved to a {L}-byte block')
    return insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
