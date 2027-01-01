#!/usr/bin/env python3
"""F-4J right stabilator seen through the fin (Kuoyi 2026-12-24).
Stock F4J.SH: the fin sits in node 3209 A (right outer wing side), the right stab (two-sided pair 9747/9774) in 3209 B,
so from upper-left the fin is painted first and the right stab over it. Fix: skip the pair in place (48 jump) and draw it
next to the fin core: node 3254 (6C eye-x / 0) A child -> new 6C eye-x node, A = original fin core, B = stab pair,
i.e. eye on the left: stab then fin, eye on the right: fin then stab. Run after f4j_flap_order.py (same offsets).
usage: f4j_stab_order.py IN.SH OUT.SH"""
import sys, struct, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections, insert_blocks
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
NODE = 3254                 # 6C var 6 (eye x) val 0 inside 3209 A
STAB = (9747, 9801)         # right stab face pair (two-sided), main-buffer slots
h = lambda c, p: struct.unpack_from('<h', c, p)[0]

def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).rfind(SIG); assert tail > 0
    assert c[NODE] == 0x6C and h(c, NODE + 2) == 6 and h(c, NODE + 4) == 0
    a0, b0 = STAB
    assert c[a0] == 0xFC and c[a0 + 27] == 0xFC and c[b0:b0 + 2] == b'\x1e\x1e', 'stab faces not where expected'
    faces = bytes(c[a0:b0])
    fin = NODE + 8 + h(c, NODE + 6)                       # original A child (fin core)
    p = tail                                              # new 6C node at tail
    blk = bytearray(b'\x6c\x00\x06\x00\x00\x00')
    blk += struct.pack('<h', fin - (p + 8))               # A = fin core
    blk += struct.pack('<h', (p + 12) - (p + 10))         # B = after the node's own 00 00 end
    blk += b'\x00\x00' + faces + b'\x00\x00'
    struct.pack_into('<h', c, NODE + 6, p - (NODE + 8))   # 3254 A -> new node
    c[a0:a0 + 4] = b'\x48\x00' + struct.pack('<h', b0 - (a0 + 4))
    out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk))
    _, _, s2 = pe_sections(out)
    cs = next(s for s in s2 if s['name'] == 'CODE')
    assert cs['va'] + cs['vs'] <= min(s['va'] for s in s2 if s['va'] > cs['va'])
    open(dst, 'wb').write(out); print('inserted', len(blk), 'bytes at', tail, '->', dst, len(out))

if __name__ == '__main__':
    main(*sys.argv[1:3])
