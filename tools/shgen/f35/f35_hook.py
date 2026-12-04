#!/usr/bin/env python3
"""F35C tailhook, the F/A-18 way (Kuoyi 2026-12-03: "add the arresting hook, same as the F18").

F18.SH draws its hook only while _PLhook == 1: an F0 block compares the variable with 1 and either goes on to a
`12` call of the hook part or jumps past it.  The hook part is one flat textured quad (both faces, colour 0, so
the PIC's 255 is see-through) in the x = 0 plane, from the pivot under the tail down and aft to the hook point;
its texture is a grey bar with the hook at the end (_F18.PIC u 42..94, v 33..45).

Here the block is a boxed object for f35_order: `F0 x86` (cmp word [_PLhook], 1; jne skip; push part; push
do_start_interp; ret; skip: push end; push do_start_interp; ret), the part = `82` vertices + 2 faces + `00 00`,
end = `00 00`.  The texture is copied from _F18.PIC into a free area of the PIC.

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
HOOK_X = 0
CROSS_W = 1                           # crossing quad: x -1 .. 1
CROSS_TIP = (-6, -9)                  # its centre line pivot -> hook point (fwd, up)
F18_TEX = (40, 32, 96, 48)            # _F18.PIC area copied (u0, v0, u1, v1)
F18_UV = [(42, 33), (46, 45), (94, 45), (94, 33)]   # F18's corner UVs (same corner order as QUAD)


def _face(P, idx, uv, nrm):
    """colour-0 textured face: flags 0x64C = u16 index (0x400), byte plane point (0x200), normal (0x40), uv (0x04)"""
    fl = 0x64C
    b = b'\xFC' + struct.pack('<HH', fl, 0) + struct.pack('<hhh', *nrm)
    x, f, u = P[0]
    b += struct.pack('<bbb', x, u, f) + bytes([len(P)]) + b''.join(struct.pack('<H', i) for i in idx)
    return b + b''.join(struct.pack('<HH', *t) for t in uv)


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
    # texture: the F18 hook bar into a free area of this PIC
    u0, v0, u1, v1 = F18_TEX
    (fu, fv), = f35a.free_areas(c, pb, [(u1 - u0, v1 - v0)])
    G = f35a.pic_rows(bytearray(open(os.path.join(HERE, '..', '..', '..', 'PIC', '_F18.PIC'), 'rb').read()))
    Tm = f35a.pic_rows(pb)
    Tm[fv:fv + v1 - v0, fu:fu + u1 - u0] = G[v0:v1, u0:u1]
    f35a.write_pic(pb, Tm)
    uv = [(u - u0 + fu, v - v0 + fv) for u, v in F18_UV]
    # geometry (x, fwd, up)
    P = [(HOOK_X, PIVOT[0] + df, PIVOT[1] + du) for df, du in QUAD]
    idx = [HOOK_SLOT + k for k in range(4)]
    # F35C_4 (Kuoyi on F35C_3: "the hook does not show"): the x = 0 quad is edge-on from the chase view behind,
    # so a second textured quad crosses it (width along x, CROSS_W), the same bar seen from behind / above
    (f0, u0_), (f1, u1_) = PIVOT, (PIVOT[0] + CROSS_TIP[0], PIVOT[1] + CROSS_TIP[1])
    w = CROSS_W
    Q = [(w, f0, u0_), (-w, f0, u0_), (-w, f1, u1_), (w, f1, u1_)]
    dl = (f1 - f0, u1_ - u0_); ln = (dl[0] ** 2 + dl[1] ** 2) ** .5
    nq = (0, int(round(32767 * -dl[0] / ln)), int(round(32767 * dl[1] / ln)))   # (x, up, fwd), perpendicular to the bar
    idq = [HOOK_SLOT + 4 + k for k in range(4)]
    part = struct.pack('<BBHH', 0x82, 0, 8, HOOK_SLOT * 8) + b''.join(struct.pack('<hhh', *p) for p in P + Q)
    part += _face(P, idx, uv, (32767, 0, 0)) + _face(P[::-1], idx[::-1], uv[::-1], (-32767, 0, 0))
    part += _face(Q, idq, uv, nq) + _face(Q[::-1], idq[::-1], uv[::-1], tuple(-v for v in nq))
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
    blk = b'\xf0\x00' + x86(va + tail + part_at, va + tail + end) + b'\x00\x00' + part
    blk += b'\x00' * (L - len(blk))
    # relocs: the five dwords (cmp operand, part, interp, end, interp)
    rel = [5, 13, 18, 24, 29]
    for r in rel:
        v = struct.unpack_from('<I', blk, r)[0]
        assert va <= v < va + len(c) + L, hex(v)
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), rel)
    lo = (HOOK_X - CROSS_W - 0.5, min(p[1] for p in P + Q) - 0.5, min(p[2] for p in P + Q) - 0.5)
    hi = (HOOK_X + CROSS_W + 0.5, max(p[1] for p in P + Q) + 0.5, max(p[2] for p in P + Q) + 0.5)
    print(f'hook: {L} bytes at {tail:#x}, texture at u {fu} v {fv}')
    return out, {('call', tail): (lo, hi)}
