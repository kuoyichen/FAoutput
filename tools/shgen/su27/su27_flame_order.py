#!/usr/bin/env python3
"""SU27F afterburner flames no longer paint over the tail cone (Kuoyi 2026-12-30: "某個角度 尾錐會被後燃器焰穿透").

The F-14-style flame block (82 buffer at CODE 0x8f59, then 8 two-sided cross-plane sections: right engine
0x8fbf 0x9046 0x91db 0x9262, left 0x90cd 0x9154 0x92e9 0x9370, 1E at 0x93f7) draws BOTH flames at one point of the
tree.  From the side / rear-side (eye below ~10 deg) FA calls it after the nacelles and the tail cone, so the FAR
flame was painted over the tail cone (stinger, x +-3, fwd -46..-81) that stands between the engines.

Fix: the first section becomes `38` to a block before the CODE signature:
    10 00 node on the plane x = 0 (n1 = 32767; draw-order trace in fa_render: eye on the left -> B then A), 1E
    A: left-flame sections + copies of the stinger's right-facing faces, 1E
    B: right-flame sections + copies of the stinger's left-facing faces, 1E
so the order is always far flame -> stinger side facing the eye -> near flame (the copies facing away are culled).
Stinger copies = LOD 0 faces with all points |x| <= 3 and fwd <= -46 (sides, bottom, tip cap), assigned by normal
x sign (centroid x when the normal x is 0).  Section bytes are copied verbatim (their node / 48 offsets are relative).
usage: su27_flame_order.py IN.SH OUT.SH"""
import os, struct, sys, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, insert_blocks, parse_face
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
BUF, END = 0x8f59, 0x93f7
RIGHT, LEFT = (0x8fbf, 0x9046, 0x91db, 0x9262), (0x90cd, 0x9154, 0x92e9, 0x9370)
STINGER = {0x7680: 1, 0x7695: 1, 0x79fb: 1, 0x7a10: 1, 0x7bb1: 1, 0x7bc6: 1, 0x2d51: 1, 0x2d9a: 1, 0x2db1: 1, 0x2de1: 1, 0x2e2a: 1, 0x2f6e: 1,
           0x76ad: -1, 0x76c2: -1, 0x7a28: -1, 0x7a3d: -1, 0x7bde: -1, 0x7bf3: -1, 0x2be4: -1, 0x2cf9: -1, 0x2d25: -1, 0x2e73: -1, 0x2eba: -1, 0x2f2f: -1}


def section(c, q):
    assert c[q] == 0x40 and c[q + 1] == 0
    f = parse_face(c, q + 4 + struct.unpack_from('<h', c, q + 4)[0]); j = f['end']; assert c[j] == 0x48
    return q + 4 + struct.unpack_from('<h', c, j + 2)[0] + j - q


def main(src, dst):
    d = bytearray(open(src, 'rb').read()); pe, opt, secs = pe_sections(bytes(d))
    code = next(s for s in secs if s['name'] == 'CODE')
    room = min(s['va'] for s in secs if s['va'] > code['va']) - code['va'] - code['vs']
    if room < 2400:   # grow_vas BEFORE reading CODE (it rewrites the import-thunk addresses inside CODE)
        from f18g_growler import grow_vas
        d = bytearray(grow_vas(bytes(d), 0x1000)); pe, opt, secs = pe_sections(bytes(d))
        code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    assert c[BUF] == 0x82 and struct.unpack_from('<HH', c, BUF + 2) == (16, 4272) and c[END] == 0x1E
    sec = {}
    q = RIGHT[0]
    while q < END:
        e = section(c, q); sec[q] = bytes(c[q:e]); q = e
    assert q == END and set(sec) == set(RIGHT + LEFT), [hex(x) for x in sec]
    st = {}
    for p, side in STINGER.items():
        f = parse_face(c, p); assert f, hex(p); st.setdefault(side, bytearray()).extend(c[p:f['end']])
    A = b''.join(sec[q] for q in LEFT) + bytes(st[1]) + b'\x1e'
    B = b''.join(sec[q] for q in RIGHT) + bytes(st[-1]) + b'\x1e'
    tail = bytes(c).find(SIG)
    node = bytearray(b'\x10\x00' + struct.pack('<4h', 32767, 0, 0, 0))
    a_at, b_at = 14 + 1, 14 + 1 + len(A)                         # offsets in the block
    node += struct.pack('<h', a_at - 12) + struct.pack('<h', b_at - 14)   # rel = target - end of the field
    blob = bytes(node) + b'\x1e' + A + B
    c[RIGHT[0]:RIGHT[0] + 3] = b'\x38' + struct.pack('<h', tail - (RIGHT[0] + 3))
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert len(blob) + 64 < nxt - code['va'] - len(c), 'no room'
    out = insert_blocks(d, pe, secs, code, c, tail, blob)
    assert len(out) < 65536
    open(dst, 'wb').write(out)
    print(dst, 'flame block split by side, block %d B, size %d' % (len(blob), len(out)))


if __name__ == '__main__':
    main(*sys.argv[1:3])
