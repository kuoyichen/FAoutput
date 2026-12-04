#!/usr/bin/env python3
"""Shared helpers for F-22 moving control surfaces (f22_stabmove, f22_aileron).

A surface's faces may be drawn in place, or behind F0 far jumps (`F0 00 68 <VA> 68 <thunk> C3`) that f22_camo /
f22_stab added when a face grew (UVs, an extra corner), each jump block holding F6 shades + one face and jumping back.
walk() follows the bytecode as FA runs it and collects the surface's F6s and faces; a "region" is one such run, from
its first byte in the original code to the op after it (`cont`).

A region is replaced by writing only at its first byte:
  * hook: `F0 00 68 <block> 68 <thunk> C3` (13 bytes) -> block = x86 that writes the C4 rotation, C4, jump to cont
  * skip: `38 rel16` (3 bytes) to cont, or, for a far jump whose cont is out of rel16 reach, its target retargeted
Everything else stays, so every .reloc entry still points at a real address (FA's SH loader 0x41F0D0 resolves each
reloc value to a section: a reloc left on filler crashed F22_23/24).  Faces in place right after the written bytes
are filled with 1E (no reloc there) as before.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, parse_face, insert_blocks, FACE_OPS
import f22_camo

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
HEADER = bytes.fromhex('99004800f200')   # range header before a C4 target, as the stock gear parts


def is_jump(c, o):
    return c[o] == 0xF0 and c[o + 1] == 0 and c[o + 2] == 0x68 and c[o + 7] == 0x68 and c[o + 12] == 0xC3


def relocs_of(d):
    """CODE offsets that have a HIGHLOW .reloc entry."""
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    rel = next(s for s in secs if s['name'] == '.reloc')
    rdir = pe + 24 + 96 + 8 * 5; rva, rsz = struct.unpack_from('<II', d, rdir)
    R, p = set(), rel['ro'] + (rva - rel['va'])
    while p < rel['ro'] + (rva - rel['va']) + rsz:
        page, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e >> 12: R.add(page + (e & 0xFFF) - code['va'])
        p += sz
    return R


def face_at(c, o):
    if c[o] != 0xFC: return None
    f = parse_face(c, o)
    if not f or f['end'] > len(c) or f['fl'] & 0xF000 or (f['fl'] & 0xFF) not in FACE_OPS: return None
    return f


def walk(c, va, o, want, path=None):
    """Follow FC / F6 / F0 jumps from o while the faces satisfy want(face).
    Returns (items, cont, inplace_end): items = [('f6', off) | ('face', dict)], cont = where FA goes on,
    inplace_end = end of the faces lying back to back from o (for the 1E fill).  path collects visited offsets."""
    items, pend, inplace_end, contiguous = [], [], o, True
    t = o
    for _ in range(64):
        if path is not None: path.add(t)
        if c[t] == 0xF6:
            pend.append(t); t += 7; contiguous = False; continue
        f = face_at(c, t)
        if f is not None:
            if not want(f): break
            items += [('f6', p) for p in pend]; pend = []
            items.append(('face', f))
            if contiguous and t == inplace_end: inplace_end = f['end']
            t = f['end']; continue
        if is_jump(c, t):
            contiguous = False
            t = struct.unpack_from('<I', c, t + 3)[0] - va; continue
        break
    if pend: t = pend[0]
    return items, t, inplace_end


def regions(c, va, lo, hi, want):
    """Regions in [lo, hi): runs that start with a wanted face in place, or with a jump whose run has wanted faces;
    a candidate that another candidate's run passes through is not a start."""
    runs = {}
    for o in range(lo, hi - 13):
        f = face_at(c, o)
        if (f is not None and want(f)) or is_jump(c, o):
            path = set(); r = walk(c, va, o, want, path)
            if any(k == 'face' for k, _ in r[0]): runs[o] = (r, path)
    out = []
    for o, (r, path) in runs.items():
        if any(o2 != o and o in p2 for o2, (r2, p2) in runs.items()): continue
        out.append((o,) + r)
    return sorted(out)


def main_f6(c, i):
    """The F6 shade record of main vertex i in the list after the main 82 buffer (one per vertex)."""
    o = 0x86 + 6 * 290
    while c[o] == 0xF6:
        if struct.unpack_from('<H', c, o + 1)[0] == i: return o
        o += 7
    raise ValueError(f'no F6 for vertex {i}')


def part_bytes(c, V, items, slot0, to_local, nrm_local):
    """Range header + 82 + F6s + faces in the part frame (+1E).  V: slot -> world (x, fwd, up)."""
    faces = [x for k, x in items if k == 'face']
    used = sorted({i for f in faces for i in f['idx']})
    slot = {i: slot0 + k for k, i in enumerate(used)}
    L = {i: tuple(int(round(t)) for t in to_local(V[i])) for i in used}
    b = bytearray(HEADER); shaded = set()
    b += struct.pack('<BBHH', 0x82, 0, len(used), slot0 * 8) + b''.join(struct.pack('<hhh', *L[i]) for i in used)
    for k, x in items:
        if k == 'f6':
            i, col = struct.unpack_from('<HB', c, x + 1); n = struct.unpack_from('<bbb', c, x + 4)
            if i not in slot: continue
            nl = [max(-127, min(127, int(round(t)))) for t in nrm_local(n)]
            b += b'\xF6' + struct.pack('<HB', slot[i], col) + struct.pack('<bbb', *nl); shaded.add(i)
            continue
        f = x; fl = f['fl'] | 0x400
        assert fl & 0x60 and fl & 0x200, hex(fl)
        if fl & 2:                                       # Gouraud underlay: every vertex needs its F6 shade in this part,
            for i in f['idx']:                           # else the slot keeps another part's shade (ATF left stab, 2026-12-04)
                if i in shaded: continue
                o6 = main_f6(c, i)
                col = c[o6 + 3]; nl = [max(-127, min(127, int(round(t)))) for t in nrm_local(struct.unpack_from('<bbb', c, o6 + 4))]
                b += b'\xF6' + struct.pack('<HB', slot[i], col) + struct.pack('<bbb', *nl); shaded.add(i)
        n = struct.unpack_from('<hhh', f['head'], 4)
        nl = [max(-32767, min(32767, int(round(t)))) for t in nrm_local(n)]
        px, pf, pu = L[f['idx'][0]]
        b += b'\xFC' + struct.pack('<HH', fl, f['col']) + struct.pack('<hhh', *nl) + struct.pack('<bbb', px, pu, pf)
        b += bytes([f['n']]) + b''.join(struct.pack('<H', slot[i]) for i in f['idx'])
        if fl & 4:
            b += b''.join(bytes(t) for t in f['uv']) if fl & 0x100 else b''.join(struct.pack('<HH', *t) for t in f['uv'])
    b += b'\x1e'
    return bytes(b), slot0 + len(used)


class Patch:
    """Collects blocks (inserted before the CODE signature) and region hooks / skips; build() writes the file."""
    def __init__(s, d):
        import keystone
        s.ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
        s.d = bytearray(d)
        s.pe, s.opt, s.secs = pe_sections(s.d); s.code = next(x for x in s.secs if x['name'] == 'CODE')
        s.c = bytearray(s.d[s.code['ro']:s.code['ro'] + s.code['vs']]); s.va = s.code['va']
        s.tail = s.c.find(SIG); s.tk = f22_camo.thunk(s.c); s.R = relocs_of(s.d)
        s.blk = bytearray(); s.brel = []; s.hooks = []

    def block(s, x86fn, c4pos, c4rot, cont, part=None, part_at=None):
        """x86fn(ks, at_va, c4_va, tk) -> F0 bytes.  Appends F0 + C4 + jump to cont (+ part).  Returns (at, part_at)."""
        va, tail = s.va, s.tail
        at = tail + len(s.blk)
        n = 0
        for _ in range(4):
            n2 = len(x86fn(s.ks, va + at, va + at + n, s.tk))
            if n2 == n: break
            n = n2
        c4 = at + n; back = c4 + 16
        f0 = x86fn(s.ks, va + at, va + c4, s.tk); assert len(f0) == n
        if part is not None: part_at = back + 13 + len(HEADER)
        b = bytearray(f0)
        b += struct.pack('<BB6h', 0xC4, 0, *c4pos, *c4rot) + struct.pack('<h', part_at - (c4 + 16))
        b += b'\xf0\x00\x68' + struct.pack('<I', va + cont) + b'\x68' + struct.pack('<I', s.tk) + b'\xc3'
        if part is not None: b += part
        s.brel += [at - tail + n - 10, at - tail + n - 5, back - tail + 3, back - tail + 8]
        s.blk += b
        return at, part_at

    def data(s, n):
        """n zero bytes in the block area (runtime state); returns their CODE offset."""
        at = s.tail + len(s.blk); s.blk += bytes(n); return at

    def hook(s, region, at):
        o, items, cont, inplace_end = region
        s.hooks.append(('hook', o, at, inplace_end))

    def skip(s, region):
        o, items, cont, inplace_end = region
        s.hooks.append(('skip', o, cont, inplace_end))

    def build(s):
        c, va, tail, tk = s.c, s.va, s.tail, s.tk
        L = len(s.blk)
        for r in s.brel:
            if struct.unpack_from('<I', s.blk, r)[0] == tk: struct.pack_into('<I', s.blk, r, tk + L)
        new_abs, post = [], []
        for kind, o, x, inplace_end in s.hooks:
            if kind == 'skip' and is_jump(c, o) and not -32768 <= x - (o + 3) < 32768:
                assert (o + 3) in s.R and x < tail, hex(o)   # a far jump: retarget it, its relocs stay valid
                post.append((o + 3, va + x)); continue
            if kind == 'skip':
                assert not ({o, o + 1, o + 2} & {r + k for r in s.R for k in range(4)}), hex(o)
                was_jump = is_jump(c, o)
                c[o] = 0x38; struct.pack_into('<h', c, o + 1, x - (o + 3))
                if not was_jump: c[o + 3:inplace_end] = b'\x1e' * (inplace_end - o - 3)
                continue
            had = (o + 3) in s.R
            if had:                                   # an existing jump: keep its relocs; the insert moves tk by L
                assert (o + 8) in s.R and is_jump(c, o)
                c[o:o + 13] = b'\xf0\x00\x68' + struct.pack('<I', va + o) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
                post.append((o + 3, va + x))
            else:
                assert inplace_end - o >= 13, hex(o)
                assert not ({r + k for r in s.R for k in range(4)} & set(range(o, inplace_end))), hex(o)
                c[o:inplace_end] = (b'\xf0\x00\x68' + struct.pack('<I', va + x) + b'\x68' + struct.pack('<I', tk + L) + b'\xc3'
                                    + b'\x1e' * (inplace_end - o - 13))
                new_abs += [o + 3, o + 8]
        out = bytearray(insert_blocks(s.d, s.pe, s.secs, s.code, c, tail, bytes(s.blk), extra_relocs=s.brel, extra_abs=new_abs))
        pe, opt, secs = pe_sections(out); code = next(x for x in secs if x['name'] == 'CODE')
        for p, v in post: struct.pack_into('<I', out, code['ro'] + p, v)
        return bytes(out)
