#!/usr/bin/env python3
"""F-15C spine re-drawn with a texture, so f15c_camo2.py can paint the stripe behind the cockpit (Kuoyi 2026-12-24).

The spine between the intakes (canopy rear -> fwd -11, |x| <= 9) is 14 untextured Gouraud triangles (flags 0x263); a
face record cannot grow in place, so each run of consecutive spine faces is replaced by `6E 00 rel32` (call) +
`38 rel16` (skip the old bytes) and the called block, appended before the CODE signature like f15_ctl's hooks, holds
the same faces as textured faces (flags 0x2ee like the u16-UV textured body faces next to them: Gouraud + texture, so 0xFF
texels show the old grey shading) with u16 UVs into the spine block = the last BH rows of the PIC, a top view
(u = (F1 - fwd) * D, v = (x - X0) * D).  Same vertices, same draw position, nothing else changes.
f15c_camo2.py appends and paints that block; this script runs last in build.sh (after f15_ctl) and only reads the PIC
height.  CODE grows ~430 B (the file must stay < 65,536 B).
usage: f15_spine.py IN.SH PIC OUT.SH
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))

X0, F1, D = -10.0, 60.0, 2           # block: fwd 60 .. -11.5, x -10 .. 10.5, 2 texels per unit
BW, BH = 143, 41
OLD_FL, NEW_FL = 0x263, 0x2ee
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])


def uv_of(x, fwd, v0):
    return (F1 - fwd) * D, v0 + (x - X0) * D


def texel_to_model(u, v):
    """texel (u, v) inside the block -> (x, fwd) of its centre"""
    return X0 + (v + 0.5) / D, F1 - (u + 0.5) / D


def block_rect(img):
    """(u0, v0, w, h) of the spine block when it is appended under the picture img"""
    return 0, img.shape[0], BW, BH


def spine_faces(c, faces):
    """the spine faces among fexp's faces (main LOD, main buffer)"""
    import numpy as np
    out = []
    for f in faces:
        if f['lod'] != 0 or f['uv'] or f['col'] != 151 or f['buf'] != 0 or f['fl'] != OLD_FL: continue
        P = np.array(f['P'])
        if len(P) != 3: continue
        if abs(P[:, 0]).max() <= 9 and P[:, 1].min() >= -12 and P[:, 1].max() <= 60 and P[:, 2].min() >= 4:
            n = struct.unpack_from('<3h', c, f['o'] + 5)      # stored (x, up, fwd)
            if n[1] > 0.3 * 32767: out.append(f)
    return sorted(out, key=lambda f: f['o'])


def main(src, pic, dst):
    sys.path.insert(0, os.path.join(HERE, '..', 'f15e'))
    from f15i_look import node, read_pic
    from f15_ctl import parse_face
    from sh_subdivide import pe_sections, insert_blocks
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    assert code['ro'] == 0x400
    W, Hh, _ = read_pic(open(pic, 'rb').read())
    v0 = Hh - BH
    F = spine_faces(c, node('fexp.cjs', src))
    assert len(F) == 14, len(F)
    groups = []
    for f in F:
        if groups and groups[-1][-1]['end'] == f['o']: groups[-1].append(f)
        else: groups.append([f])
    tail = bytes(c).find(SIG); assert tail > 0
    blk = bytearray(); starts = []
    for g in groups:
        starts.append(len(blk))
        for f in g:
            pf = parse_face(c, f['o']); assert pf['end'] == f['end'] and pf['uv'] is None and not pf['fl'] & 0x400
            b = bytearray(c[f['o']:pf['ci']]); struct.pack_into('<H', b, 1, NEW_FL)
            b += bytes([len(pf['idx'])] + pf['idx'])
            for p in f['P']:
                u, v = uv_of(p[0], p[1], v0)
                b += struct.pack('<HH', min(max(round(u), 0), BW - 1), min(max(round(v), v0), Hh - 1))
            blk += b
        blk += b'\x1e'
    for g, at in zip(groups, starts):
        o, end = g[0]['o'], g[-1]['end']
        assert end - o >= 9
        pat = b'\x6e\x00' + struct.pack('<i', (tail + at) - (o + 6)) + b'\x38' + struct.pack('<h', end - (o + 9))
        c[o:o + len(pat)] = pat
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk))
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(F)} spine faces in {len(groups)} hooks -> textured (block {len(blk)} B, rows {v0}-{Hh - 1}), file {len(out)} B')


if __name__ == '__main__':
    main(*sys.argv[1:4])
