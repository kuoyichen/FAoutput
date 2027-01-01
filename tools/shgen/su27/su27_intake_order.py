#!/usr/bin/env python3
"""SU27F intake mouths no longer show through the LERX / fuselage top (Kuoyi 2026-12-30: "進氣口黑色還是會穿透機身").

Cause: the black textured intake mouth faces 0x2ed1 / 0x2eec (LOD 0, cull normal lets them show below 20 deg from the
front, SU27F_3) are drawn by FA AFTER the fuselage-top / LERX strips (subtree starting at face 0x1faf: 0x1faf,
L strips 0x2385.., R strips 0x224d.., spine 0x2083..), so from the front 5-20 deg ABOVE they paint over the LERX top.
Simply drawing them earlier breaks the views from BELOW (lots of nacelle/belly faces are then drawn over them).

Fix = the mouths are drawn in two places, each culled for its own case:
  A  copies with the stock cull normal (front, below 20 deg) drawn just BEFORE face 0x1faf, so the strips cover them
     from above.  Node 0x1b18's branch (field 0x1b28, was -> 0x1faf) -> F0 far-jump stub S1 in the bytes of the
     degenerate face 0x6b7f (its first 3 bytes become `38` to its end) -> block before the CODE signature
     [A1, A2, F0 far jump -> 0x1faf].  (CODE is longer than rel16 reach; stubs `F0 00 68 <VA> 68 <thunk> C3` as in
     su27_stores.)
  B  the original faces stay where they are (late, right for views from below) but their cull normal becomes
     (0, -1, 0) through up -1 (the LERX underside), so FA draws them only while the eye is below the LERX.
usage: su27_intake_order.py IN.SH OUT.SH"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks, parse_face
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
MOUTHS, SITE, NODE_F, DEG = (0x2ed1, 0x2eec), 0x1faf, 0x1b28, 0x6b7f
THUNK = 0xdb49 - 0x1000          # do_start_interp import thunk (CODE offset, after the signature)


def stub(target_off, thunk_off): return b'\xf0\x00\x68' + struct.pack('<I', 0x1000 + target_off) + b'\x68' + struct.pack('<I', 0x1000 + thunk_off) + b'\xc3'


def main(src, dst):
    d = bytearray(open(src, 'rb').read()); pe, opt, secs = pe_sections(bytes(d))
    code = next(s for s in secs if s['name'] == 'CODE'); assert code['va'] == 0x1000
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG); assert tail > 0 and c[THUNK:THUNK + 2] == b'\xff\x25'
    F = {p: parse_face(c, p) for p in MOUTHS + (SITE, DEG)}
    assert all(F.values()) and F[DEG]['end'] - DEG >= 16, 'face layout changed'
    assert NODE_F + 2 + struct.unpack_from('<h', c, NODE_F)[0] == SITE
    blob = bytearray()
    for p in MOUTHS: blob += c[p:F[p]['end']]                     # A copies, stock cull normal
    L = len(blob) + 13
    srel = len(blob); blob += stub(SITE, THUNK + L)               # far jump back to 0x1faf (thunk moves by L)
    # S1 in the degenerate face 0x6b7f
    s1 = DEG + 3
    c[DEG:DEG + 3] = b'\x38' + struct.pack('<h', F[DEG]['end'] - (DEG + 3))
    c[s1:s1 + 13] = stub(tail, THUNK + L)
    struct.pack_into('<h', c, NODE_F, s1 - (NODE_F + 2))
    # B: original mouths visible only with the eye below up -1
    for p in MOUTHS:
        f = F[p]; assert f['fl'] & 0x60 and f['fl'] & 0x200
        struct.pack_into('<3h', c, p + 5, 0, -32767, 0)
        x, up, fw = struct.unpack_from('<3b', c, p + 11); struct.pack_into('<3b', c, p + 11, x, -1, fw)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert len(blob) + 64 < nxt - code['va'] - len(c), 'no room before the next section'
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blob), extra_relocs=[srel + 3, srel + 8], extra_abs=[s1 + 3, s1 + 8])
    assert len(out) < 65536
    open(dst, 'wb').write(out)
    print(dst, 'intake mouths: A before 0x%x (block %d B), B eye-below cull; size %d' % (SITE, len(blob), len(out)))


if __name__ == '__main__':
    main(*sys.argv[1:3])
