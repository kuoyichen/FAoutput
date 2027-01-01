#!/usr/bin/env python3
"""F-14 radome: single-colour (Gouraud) faces -> plain grey textured faces (Kuoyi 2026-12-27).

Kuoyi: the radome is drawn as single-colour Gouraud faces (colour 152, flag 0x02, per-vertex F6 shades), so under the
sun it shines differently from the textured forward fuselage right behind it.  Make the radome a plain grey texture.

What it does (F14.SH; the radome is the face run of one block: `82 load; F6 shades; FC faces; 00`):
  * every untextured face of the blocks whose untextured faces all have their plane point at fwd >= FWD_MIN (default 91:
    the radome block and the small chin block under it) becomes textured: flags &~0x03 | 0x104 (u8 UVs, like the factory
    0x774 faces), its UVs a small polygon inside a uniform grey patch of the PIC (default the 8x8 colour-152 patch
    at u151 v118 of _F14.PIC = the radome's old colour, so no PIC change is needed; 153 at u17 v32 read darker than
    the fuselage behind it in fa_render);
  * the Gouraud flag 0x02 is dropped from those faces (opaque texels hide the underlay anyway), so the F6 shade records
    of vertices that no remaining 0x02 face in the whole SH uses are dropped too: that pays for most of the UV bytes;
  * the rebuilt block is written back in place; what does not fit goes into a continuation block before the signature,
    reached by a standard F0 trampoline (`68 VA 68 THUNK C3` + relocations, followed by 1E), ending with the block's 00;
  * the file is then packed tight (sh_pack_tight.py) and must stay < 65,536 bytes.
--unlit N (F14_39, Kuoyi: "改為單色，但不反光"): the same faces keep their single colour but become unlit
(flags &~0x22 | 0x01, the black-nose lighting rule of F14W v13), colour N; flags/colour bytes only, file size unchanged.
Usage: python3 f14_nose_tex.py IN.SH OUT.SH [--patch U,V] [--fwd-min N] [--unlit N]   (fwd-min default 91)
"""
import argparse, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sh_subdivide import insert_blocks
from sh_scale import walk
from f14_gear_order import code_of, thunk_of, SIG


def face_len(c, p):
    fl = struct.unpack_from('<H', c, p + 1)[0]
    q = p + 5
    if fl & 0x60: q += 6 + (3 if fl & 0x200 else 6)
    n = c[q]; q += 1
    idx = [struct.unpack_from('<H', c, q + 2 * k)[0] for k in range(n)] if fl & 0x400 else list(c[q:q + n])
    q += n * (2 if fl & 0x400 else 1)
    uvat = q
    if fl & 0x04: q += n * (2 if fl & 0x100 else 4)
    return fl, n, idx, uvat, q


def build(d, patch=(151, 118), fwd_min=91, unlit=None):
    pe, secs, code, c = code_of(d)
    va = code['va']; tail = c.rfind(SIG); assert tail > 0
    ops, unk, c4t = walk(bytearray(c), follow_jcc=True)
    keys = sorted(ops)
    # all faces of the SH and which vertices 0x02 faces use
    faces = {p: face_len(c, p) for p, t in ops.items() if t == 'FC'}
    # radome blocks: `82; F6*; FC*; 00` whose untextured faces all have their plane point at fwd >= fwd_min
    blocks = []
    for i, p in enumerate(keys):
        if ops[p] != '82': continue
        j = i + 1; items = []
        while j < len(keys) and ops[keys[j]] in ('F6', 'FC'): items.append(keys[j]); j += 1
        if j >= len(keys) or ops[keys[j]] != '00' or not items: continue
        flat = [q for q in items if ops[q] == 'FC' and not faces[q][0] & 0x04]
        if not flat: continue
        def fwd(q):
            fl = faces[q][0]
            return struct.unpack_from('<b', c, q + 13)[0] if fl & 0x200 else struct.unpack_from('<h', c, q + 15)[0]
        if all(faces[q][0] & 0x60 and fwd(q) >= fwd_min for q in flat): blocks.append((items, keys[j], set(flat)))
    assert blocks
    conv = set().union(*(b[2] for b in blocks))
    keep_g = set()
    for q, (fl, n, idx, uvat, e) in faces.items():
        if q not in conv and fl & 0x02: keep_g.update(idx)
    u0, v0 = patch
    assert 0 <= u0 and u0 + 8 <= 256 and 0 <= v0 and v0 + 8 <= 256, 'u8 UVs: the patch must lie inside u,v 0..255'
    pic_poly = lambda n: [(int(round(u0 + 3.5 + 2.5 * math.cos(2 * math.pi * k / n))),
                           int(round(v0 + 3.5 + 2.5 * math.sin(2 * math.pi * k / n)))) for k in range(n)]
    if unlit is not None:                              # F14_39 mode: flat colour, no lighting (flags &~0x22 | 0x01)
        out = bytearray(d); ro = code['ro']
        for q in conv:
            fl = faces[q][0]
            struct.pack_into('<HH', out, ro + q + 1, (fl & ~0x22) | 0x01, unlit)
        return bytes(out), dict(blocks=len(blocks), faces=len(conv), unlit=unlit)
    stats = dict(blocks=len(blocks), faces=len(conv), f6_dropped=0, cont=0)
    writes = []; cont = bytearray(); sites = []
    for items, end, _ in blocks:
        out_items = []
        for q in items:
            if ops[q] == 'F6':
                if struct.unpack_from('<H', c, q + 1)[0] in keep_g: out_items.append(bytes(c[q:q + 7]))
                else: stats['f6_dropped'] += 1
                continue
            fl, n, idx, uvat, e = faces[q]
            b = bytearray(c[q:e])
            if q in conv:
                struct.pack_into('<H', b, 1, (fl & ~0x03) | 0x104)
                b += bytes(sum(pic_poly(n), ()))
            out_items.append(bytes(b))
        s = items[0]; room = end + 2 - s                 # old body [s, end+2) incl. the 00 00 return
        body = b''.join(out_items) + b'\x00\x00'
        if len(body) <= room:
            writes.append((s, body + b'\x1e' * (room - len(body)))); continue
        k = 0; used = 0                                  # prefix in place + trampoline + 1E, rest before the signature
        while used + len(out_items[k]) + 14 <= room: used += len(out_items[k]); k += 1
        sites.append((s, room, b''.join(out_items[:k]), len(cont)))
        cont += b''.join(out_items[k:]) + b'\x00\x00'
    out = bytearray(d); ro = code['ro']
    if cont:
        L = len(cont); stats['cont'] = L; T = thunk_of(c) + L
        absl = [x for s, room, pre, off in sites for x in (s + len(pre) + 3, s + len(pre) + 8)]
        out = bytearray(insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(cont), extra_relocs=[], extra_abs=absl))
        for s, room, pre, off in sites:
            blob = pre + b'\xf0\x00\x68' + struct.pack('<I', va + tail + off) + b'\x68' + struct.pack('<I', T) + b'\xc3\x1e'
            writes.append((s, blob + b'\x1e' * (room - len(blob))))
    for s, b in writes: out[ro + s:ro + s + len(b)] = b
    return bytes(out), stats


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--patch', default='151,118'); ap.add_argument('--fwd-min', type=int, default=91)
    ap.add_argument('--unlit', type=int, help='instead of a texture: flat palette colour N with lighting off (no size change)')
    a = ap.parse_args()
    out, st = build(open(a.src, 'rb').read(), tuple(map(int, a.patch.split(','))), a.fwd_min, a.unlit)
    if a.unlit is None:
        from sh_pack_tight import pack
        out = pack(out)
    assert len(out) < 65536, len(out)
    open(a.dst, 'wb').write(out); print('wrote', a.dst, len(out), st)
