#!/usr/bin/env python3
"""Two-seat cockpit interior (Kuoyi 2026-12-29: "use F18.SH's two-seat cockpit"), after f16_var.py D (canopy aft).
F18.SH's two-pilot side picture (_F18.PIC u 110-221, v 344-382) and two-seat tub (u 39-150, v 243-273) are copied into
new rows of _F16.PIC (added at the top of the picture, so every old v stays valid: v counts from the bottom row).
Run last (after f16_ctl): the new faces go into dead bytes of the old gear part (see main).
The F-16 faces that showed the one-seat picture get them, with u16 UVs (v > 255), which makes them longer: each such
face record is replaced in place by a `38` jump to a block at the CODE tail that holds the new face(s) and jumps back.
  pilot billboard pair 0x3433 / 0x3456 (x = 0 plane, canopy profile)    -> F18 two-pilot picture
  cockpit floor 0x2e15 (up 7, sill to sill, rear seat to front seat)     -> F18 two-seat tub
  0x333b (slope from the rear seat up to the glass tip)                  -> flat near-black bulkhead (col 159)
usage: f16_twoseat.py IN.SH IN.PIC OUT.SH OUT.PIC [FLAGS]   (no D in FLAGS: SH copied unchanged, PIC still gets the rows)"""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from sh_subdivide import pe_sections, insert_blocks
from f14_nose import face_bytes
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))

# ---- picture
PIL_U, TUB_U = 16, 16              # where the F18 pictures go in the new band (u of their first column)
PAD = 6


def read_pic(b):
    w, h = struct.unpack_from('<II', b, 2); rt = struct.unpack_from('<I', b, 0x22)[0]
    rows = [struct.unpack_from('<I', b, rt + 4 * r)[0] for r in range(h)]
    return np.array([np.frombuffer(b[rows[h - 1 - v]:rows[h - 1 - v] + w], np.uint8) for v in range(h)])   # img[v][u]


def write_pic(src, img):
    h, w = img.shape
    hdr = bytearray(src[:64]); pix = img[::-1].tobytes()
    struct.pack_into('<IIII', hdr, 2, w, h, 64, len(pix))
    struct.pack_into('<III', hdr, 18, 0, 0, 0)
    struct.pack_into('<III', hdr, 30, 10 * (h + 1), 64 + len(pix), 4 * h)
    return bytes(hdr) + pix + b''.join(struct.pack('<I', 64 + r * w) for r in range(h))


def pictures(pic, f18):
    img = read_pic(pic); f = read_pic(f18); H0 = img.shape[0]
    pil = f[344:383, 110:222]; tub = f[243:274, 39:151]
    band = np.full((PAD + tub.shape[0] + PAD + pil.shape[0] + PAD, img.shape[1]), 255, np.uint8)
    tv = H0 + PAD; pv = tv + tub.shape[0] + PAD
    band[PAD:PAD + tub.shape[0], TUB_U:TUB_U + tub.shape[1]] = tub
    band[pv - H0:pv - H0 + pil.shape[0], PIL_U:PIL_U + pil.shape[1]] = pil
    return np.vstack([img, band]), tv, pv


# ---- faces
def rec(c, o):
    fl, col = struct.unpack_from('<HH', c, o + 1); p = o + 5
    if fl & 0x60: p += 6 + (3 if fl & 0x200 else 6)
    n = c[p]; p += 1
    idx = list(struct.unpack_from('<%dH' % n, c, p)) if fl & 0x400 else list(c[p:p + n]); p += n * (2 if fl & 0x400 else 1)
    if fl & 4: p += n * (2 if fl & 0x100 else 4)
    return fl, col, idx, p


def main(src, psrc, dst, pdst, flags='D', f18=os.path.join(REPO, 'PIC', '_F18.PIC')):
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).rfind(SIG)
    img, tv, pv = pictures(open(psrc, 'rb').read(), open(f18, 'rb').read())
    if 'D' not in flags:
        open(dst, 'wb').write(d); open(pdst, 'wb').write(write_pic(open(psrc, 'rb').read(), img))
        print('one-seat: SH unchanged, PIC rows', img.shape[0]); return
    # vertex slots -> positions of the main buffer (LOD 0 body buffer = first 82 after the texture names, slot 0)
    import subprocess, json, tempfile
    tj = tempfile.mktemp(suffix='.json')
    subprocess.run(['node', os.path.join(HERE, '..', 'f15', 'fexp.cjs'), src, tj], check=True)
    J = json.load(open(tj)); os.unlink(tj)
    FP = {f['o']: f['P'] for f in J if f.get('P')}                         # (x, fwd, up) per corner

    def U_pil(f, up): return (round(PIL_U + 137 - 110 + (42 - f) * 4.0), round(pv + (up - 4.5) * 4.5))
    def U_tub(x, f): return (round(TUB_U + 69.6 - 39 + (44 - f) * 4.1), round(tv + 15 + x * 3.75))
    jobs = []                                       # (start, end, new face bytes)
    # billboard pair
    for a in (0x3433, 0x3456):
        fl, col, idx, e = rec(c, a); assert fl == 0x74c and col == 0, hex(fl)
        jobs.append((a, e, face_bytes(0x64c, 0, idx, FP[a], [U_pil(p[1], p[2]) for p in FP[a]])))
    # floor
    fl, col, idx, e = rec(c, 0x2e15); assert fl == 0x344, hex(fl)
    jobs.append((0x2e15, e, face_bytes(0x244, 0, idx, FP[0x2e15], [U_tub(p[0], p[1]) for p in FP[0x2e15]])))
    # bulkhead
    fl, col, idx, e = rec(c, 0x333b); assert fl == 0x344, hex(fl)
    jobs.append((0x333b, e, face_bytes(0x261, 159, idx, FP[0x333b])))
    # merge adjacent jobs (the billboard pair) into one jump
    jobs.sort(); merged = []
    for a, e, b in jobs:
        if merged and merged[-1][1] == a: merged[-1] = (merged[-1][0], e, merged[-1][2] + b)
        else: merged.append((a, e, b))
    # the block goes into the dead bytes of the old left main-gear billboard part (f16_gear turned its 82 vertex table
    # into an F0 trampoline; the rest of that table and its 4 leg faces are never interpreted again): no file growth,
    # and it is within rel16 reach of the cockpit faces (the CODE tail is not, after the stores)
    OLD_L = 0x49f4
    assert c[OLD_L:OLD_L + 3] == b'\xf0\x00\xe8' and c[OLD_L + 12] == 0x68, 'run after f16_gear'
    E = OLD_L + 18; q = OLD_L + 6 + 6 * 9
    while c[q] == 0xFC: q = rec(c, q)[3]
    assert c[q] == 0x1E, hex(q); ROOM = q - E
    blk = bytearray()
    for a, e, b in merged:
        assert e - a >= 3
        at = E + len(blk)
        c[a:e] = b'\x38' + struct.pack('<h', at - (a + 3)) + b'\x00' * (e - a - 3)
        blk += b
        j = E + len(blk); blk += b'\x38' + struct.pack('<h', e - (j + 3))
    assert len(blk) <= ROOM, (len(blk), ROOM)
    c[E:E + len(blk)] = blk; c[E + len(blk):q] = b'\x00' * (q - E - len(blk))
    d[code['ro']:code['ro'] + code['vs']] = c; out = bytes(d)
    open(dst, 'wb').write(out)
    open(pdst, 'wb').write(write_pic(open(psrc, 'rb').read(), img))
    print('two-seat cockpit: %d faces, %d of %d dead B used ->' % (len(jobs), len(blk), ROOM), dst, len(out), '| PIC rows', img.shape[0])


if __name__ == '__main__':
    main(*sys.argv[1:])
