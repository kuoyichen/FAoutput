#!/usr/bin/env python3
"""E-2D nose: the dark grey nose-tip block (4 faces, col 157) becomes black with a white cross.

The 4 solid faces at 0x3f25..0x3f79 (pyramid: base diamond x +-4, up -10..-4 at fwd 78, apex (0,80,-6))
are replaced by a 13-byte F0 trampoline to a new block holding the same 4 faces as textured faces
(planar front projection) on a black/white-cross patch painted into an unused corner of the PIC.
The SH gets its own texture name _e2d.PIC so the E-2C's _e2c.PIC stays untouched.

Usage: e2d_nose.py IN.SH IN.PIC OUT.SH OUT.PIC     (IN.SH = e2d_props.py output, IN.PIC = PIC/_E2C.PIC)
Env: E2D_NOSE_FL (face flag, default 0x7cd = textured u8 UV, no lighting)
"""
import os, re, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f14_nose import face_bytes
from f18_stores import find_thunk

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
FACES = (0x3f25, 0x3f3a, 0x3f4f, 0x3f64)
END = 0x3f79
OLD_COL = 157
FL = int(os.environ.get('E2D_NOSE_FL', '0x7cd'), 0)
# PIC patch: u0, v0, texels per SH unit; covers x -4..4, up -10..-4 (+1 texel margin)
U0, V0, K = 200, 0, 4
BLACK, WHITE = 160, 144
CROSS_C = (0, -7)          # cross centre (x, up) = diamond centre
ARM, BAR = 1.9, 0.35       # arm half-length, bar half-width (units)


def uv_of(x, up):
    return (U0 + 1 + round((x + 4) * K), V0 + 1 + round((-4 - up) * K))


def paint(pic):
    b = bytearray(pic)
    w, h = struct.unpack_from('<II', b, 2); rt = struct.unpack_from('<I', b, 0x22)[0]
    rows = [struct.unpack_from('<I', b, rt + 4 * r)[0] for r in range(h)]
    W, H = 8 * K + 3, 6 * K + 3
    for dv in range(H):
        for du in range(W):
            x = (du - 1 + 0.5) / K - 4; up = -4 - (dv - 1 + 0.5) / K
            cx, cu = x - CROSS_C[0], up - CROSS_C[1]
            white = (abs(cx) <= BAR and abs(cu) <= ARM) or (abs(cu) <= BAR and abs(cx) <= ARM)
            b[rows[h - 1 - (V0 + dv)] + U0 + du] = WHITE if white else BLACK
    return bytes(b)


def main():
    src, pic_in, dst, pic_out = sys.argv[1:5]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    VA = lambda o: code['va'] + o
    tail = bytes(c).find(SIG)
    thunk = find_thunk(c, tail)
    # read the 4 solid faces: FC fl col, normal 3h, plane pt 3b (0x200), n, idx u16 (0x400)
    blk = bytearray()
    verts = {}
    for o in FACES:
        fl, col = struct.unpack_from('<HH', c, o + 1)
        assert c[o] == 0xFC and col == OLD_COL and fl == 0x663, (hex(o), hex(fl), col)
        n = c[o + 1 + 4 + 6 + 3]
        idx = list(struct.unpack_from('<%dH' % n, c, o + 1 + 4 + 6 + 3 + 1))
        verts[o] = idx
    # vertex positions of the main buffer (82 at 0x80: n, slot*8, x fwd up)
    nv, s8 = struct.unpack_from('<HH', c, 0x80 + 2)
    P = {s8 // 8 + i: struct.unpack_from('<3h', c, 0x80 + 6 + 6 * i) for i in range(nv)}
    for o in FACES:
        idx = verts[o]
        pts = [P[i] for i in idx]                       # (x, fwd, up)
        uv = [uv_of(p[0], p[2]) for p in pts]
        assert all(v < 256 and u < 256 for u, v in uv)
        blk += face_bytes(FL, BLACK, idx, pts, uv)
    q = len(blk)
    blk += b'\xf0\x00\x68' + struct.pack('<I', VA(END)) + b'\x68' + struct.pack('<I', VA(thunk + 0)) + b'\xc3'
    relocs = [q + 3, q + 8]
    if len(blk) % 2: blk += b'\x00'
    L = len(blk)
    # thunk sits after tail -> moves by L; fix the block's thunk push
    struct.pack_into('<I', blk, q + 8, VA(thunk + L))
    c[FACES[0]:FACES[0] + 13] = b'\xf0\x00\x68' + struct.pack('<I', VA(tail)) + b'\x68' + struct.pack('<I', VA(thunk + L)) + b'\xc3'
    abs_ = [FACES[0] + 3, FACES[0] + 8]
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert code['va'] + code['vs'] + L <= nxt, 'no VA room'
    out = bytearray(insert_blocks(d, pe, secs, code, c, tail, bytes(blk), relocs, extra_abs=abs_))
    k = 0
    for m in re.finditer(rb'(?i)_e2c\.pic', out):
        out[m.start():m.end()] = b'_e2d.PIC'; k += 1
    assert len(out) < 65536
    open(dst, 'wb').write(out)
    open(pic_out, 'wb').write(paint(open(pic_in, 'rb').read()))
    print(f'{dst}: nose block {L} B, flag 0x{FL:x}, {k} texture names -> _e2d.PIC, {len(out)} B')


if __name__ == '__main__':
    main()
