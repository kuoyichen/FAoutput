#!/usr/bin/env python3
"""F35C tailhook, the F/A-18 way (Kuoyi 2026-12-03: "add the arresting hook, same as the F18").

F18.SH draws its hook only while _PLhook == 1: an F0 block compares the variable with 1 and either goes on to a
`12` call of the hook part or jumps past it.  The hook part is one flat textured quad (both faces, colour 0, so
the PIC's 255 is see-through) in the x = 0 plane, from the pivot under the tail down and aft to the hook point;
its texture is a grey bar with the hook at the end (_F18.PIC u 42..94, v 33..45).

Here the block is a boxed object for f35_order: `F0 x86` (cmp word [_PLhook], 1; jne skip; push part; push
do_start_interp; ret; skip: push end; push do_start_interp; ret), the part = `82` vertices + 2 faces + `00 00`,
end = `00 00`.  F35C_6: no texture (FA never showed the textured quads here): two crossed solid red quads (x = 0
plane and a cross-quad x -1..1) so it shows from the side and from behind.

Usage: imported by f35a.py (add_hook(d, pic) -> (new file, {('call', block address): box (x, fwd, up)})).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..')):
    if p not in sys.path: sys.path.insert(0, p)
from sh_subdivide import pe_sections, insert_blocks
from f35_imports import thunks
from f18g_growler import SIG

HOOK_SLOT = 480                       # 4 vertex slots in the boxed objects' scratch range (stores, ctl parts)
# F35C_3 (Kuoyi on F35C_2's solid bar: "the hook is bad, use the F18 texture form; the start position is wrong too",
# with two photos: the F-35C hook hangs from the belly just behind the main gear, about 55 deg down, its tip a little
# above the wheels' bottom).  Measured on the side photo with the nose (fwd 95) and the main legs (fwd ~-3): pivot
# fwd -21 on the belly (up -14), tip 7 aft and 9 down (up -23; wheels touch at -25.5)
PIVOT = (-21, -14)                    # (fwd, up)
# quad (fwd, up) like F18.SH's: 1 wide at the pivot, 2 wide at the hook point
QUAD = [(0, 0), (-1, 0), (-7, -9), (-5, -9)]
# F35C_6 (Kuoyi 2026-12-04): the F18-textured quads never showed in FA (F35C_4/_5: invisible, a 3x test only
# flickered), while the plain red test quads of F35C_4D1 did: "I like the red hook, make it that way, no texture".
# So the two crossed quads are solid colour HOOK_COL, lit, no texture.
HOOK_COL = 161                        # red (palette 161 = 61, 3, 3)
HOOK_X = 0
CROSS_W = 1                           # crossing quad: x -1 .. 1
CROSS_TIP = (-6, -9)                  # its centre line pivot -> hook point (fwd, up)


def _face(P, idx, uv, nrm):
    """solid face: flags 0x661 = u16 index (0x400), byte plane point (0x200), normal (0x40), lit (0x20)"""
    fl, col = 0x661, HOOK_COL                             # u16 index, byte plane point, normal, lit
    b = b'\xFC' + struct.pack('<HH', fl, col) + struct.pack('<hhh', *nrm)
    x, f, u = P[0]
    b += struct.pack('<bbb', x, u, f) + bytes([len(P)]) + b''.join(struct.pack('<H', i) for i in idx)
    return b


def add_hook(d, pb):
    import f35a
    d = bytearray(d)
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    va = code['va']
    tail = bytes(c).find(SIG)
    T = thunks(bytes(d))
    hook_t, interp_t = T['_PLhook'], T['do_start_interp']
    uv = None
    # geometry (x, fwd, up)
    K = int(os.environ.get('F35_HOOK_SCALE', '1'))          # debug: a bigger hook
    P = [(HOOK_X, PIVOT[0] + K * df, PIVOT[1] + K * du) for df, du in QUAD]
    idx = [HOOK_SLOT + k for k in range(4)]
    # F35C_4 (Kuoyi on F35C_3: "the hook does not show"): the x = 0 quad is edge-on from the chase view behind,
    # so a second quad crosses it (width along x, CROSS_W), the same bar seen from behind / above
    (f0, u0_) = PIVOT; (f1, u1_) = (f0 + K * CROSS_TIP[0], u0_ + K * CROSS_TIP[1])
    w = CROSS_W * K
    Q = [(w, f0, u0_), (-w, f0, u0_), (-w, f1, u1_), (w, f1, u1_)]
    dl = (f1 - f0, u1_ - u0_); ln = (dl[0] ** 2 + dl[1] ** 2) ** .5
    nq = (0, int(round(32767 * -dl[0] / ln)), int(round(32767 * dl[1] / ln)))   # (x, up, fwd), perpendicular to the bar
    idq = [HOOK_SLOT + 4 + k for k in range(4)]
    part = struct.pack('<BBHH', 0x82, 0, 8, HOOK_SLOT * 8) + b''.join(struct.pack('<hhh', *p) for p in P + Q)
    part += _face(P, idx, uv, (32767, 0, 0)) + _face(P[::-1], idx[::-1], uv, (-32767, 0, 0))
    part += _face(Q, idq, uv, nq) + _face(Q[::-1], idq[::-1], uv, tuple(-v for v in nq))
    part += b'\x00\x00'
    # x86 (addresses filled below)
    x86 = lambda part_va, end_va: (b'\x66\x83\x3d' + struct.pack('<I', va + hook_t) + b'\x01' + b'\x75\x0b'
                                   + b'\x68' + struct.pack('<I', part_va) + b'\x68' + struct.pack('<I', va + interp_t) + b'\xc3'
                                   + b'\x68' + struct.pack('<I', end_va) + b'\x68' + struct.pack('<I', va + interp_t) + b'\xc3')
    n = 2 + len(x86(0, 0))
    end = n; part_at = end + 2
    # thunks sit after the signature: they move by the block length when the block goes in, but the relocs
    # below are new entries (insert_blocks shifts only the old ones), so write the moved addresses
    L = part_at + len(part)
    L += L % 2
    hook_t += L; interp_t += L
    blk = b'\xf0\x00' + (lambda b: b.replace(b'\x01\x75\x0b', b'\x01\x90\x90', 1) if os.environ.get('F35_HOOK_ALWAYS') else b)(x86(va + tail + part_at, va + tail + end)) + b'\x00\x00' + part
    blk += b'\x00' * (L - len(blk))
    # relocs: the five dwords (cmp operand, part, interp, end, interp)
    rel = [5, 13, 18, 24, 29]
    for r in rel:
        v = struct.unpack_from('<I', blk, r)[0]
        assert va <= v < va + len(c) + L, hex(v)
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), rel)
    lo = (HOOK_X - CROSS_W - 0.5, min(p[1] for p in P + Q) - 0.5, min(p[2] for p in P + Q) - 0.5)
    hi = (HOOK_X + CROSS_W + 0.5, max(p[1] for p in P + Q) + 0.5, max(p[2] for p in P + Q) + 0.5)
    print(f'hook: {L} bytes at {tail:#x}')
    return out, {('call', tail): (lo, hi)}
