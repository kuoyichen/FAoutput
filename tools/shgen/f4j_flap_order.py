#!/usr/bin/env python3
"""F-4J flap draw order fix (Kuoyi 2026-12-23: right flap shows through the fuselage).
Stock F4J.SH draws the right flap-up part (12 call at 4106) inside the BSP side of node 3209 that holds the right outer wing,
so from upper-left it is painted after the fuselage. Both flap-down parts (calls 14002 left, 14289 right) sit after the
whole tree and are always painted last. Fix: move the three conditional flap gadgets (F0 cmp var / 12 call / F0 back)
into the 'outside the body side' branches: node 4747 B (x > 12, right) and node 4684 B (x < -13, left), drawn after
that branch's own faces. Old gadgets become `48` jumps over themselves.
usage: f4j_flap_order.py IN.SH OUT.SH"""
import sys, struct, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
R_NODE, L_NODE = 4747, 4684                 # 06 nodes: x>12 (right outside) / x<-13 (left outside); B = outside
GADGETS = {'R': [4106, 14289], 'L': [14002]}  # 12 calls of flap parts: right up, right down / left down
h = lambda c, p: struct.unpack_from('<h', c, p)[0]
I = lambda c, p: struct.unpack_from('<I', c, p)[0]

def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); va = code['va']
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).rfind(SIG); assert tail > 0
    gad = {}
    for side, calls in GADGETS.items():
        for k in calls:
            s = k - 23
            assert c[s:s + 5] == b'\xf0\x00\x66\x83\x3d' and c[s + 10:s + 13] == b'\x75\x11\x68' and c[k] == 0x12 and c[k + 4:k + 7] == b'\xf0\x00\x68', k
            assert I(c, s + 13) == va + k and I(c, s + 30) == va + k + 17
            gad[k] = dict(s=s, var=I(c, s + 5), imm=c[s + 9], thunk=I(c, s + 18), tgt=k + 4 + h(c, k + 2))
    for n in (R_NODE, L_NODE): assert c[n] == 0x06 and c[n + 1] == 0
    blocks = bytearray(); rel = []; L = None
    # lengths first: per side 4 (12 call) + 40 per gadget + 2 (00 00)
    L = sum(4 + 40 * len(v) + 2 for v in GADGETS.values())
    for side, node in (('R', R_NODE), ('L', L_NODE)):
        b0 = tail + len(blocks)
        borig = node + 18 + h(c, node + 16)
        blk = bytearray(b'\x12\x00' + struct.pack('<h', borig - (b0 + 4)))       # the branch's own faces first
        for k in GADGETS[side]:
            g = gad[k]; P = b0 + len(blk)
            blk += b'\xf0\x00\x66\x83\x3d' + struct.pack('<I', g['var'] + L) + bytes([g['imm']]) + b'\x75\x11'
            blk += b'\x68' + struct.pack('<I', va + P + 23) + b'\x68' + struct.pack('<I', g['thunk'] + L) + b'\xc3'
            blk += b'\x12\x00' + struct.pack('<h', g['tgt'] - (P + 27))
            blk += b'\xf0\x00\x68' + struct.pack('<I', va + P + 40) + b'\x68' + struct.pack('<I', g['thunk'] + L) + b'\xc3'
            rel += [P - tail + o for o in (5, 13, 18, 30, 35)]
        blk += b'\x00\x00'
        struct.pack_into('<h', c, node + 16, b0 - (node + 18))                     # node B -> new block
        blocks += blk
    assert len(blocks) == L
    for k, g in gad.items():                                                      # old gadgets: jump over
        s = g['s']; c[s:s + 4] = b'\x48\x00' + struct.pack('<h', 36)
    out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blocks), extra_relocs=rel)
    _, _, s2 = pe_sections(out)
    cs = next(s for s in s2 if s['name'] == 'CODE')
    assert cs['va'] + cs['vs'] <= min(s['va'] for s in s2 if s['va'] > cs['va']), 'CODE overlaps next section'
    open(dst, 'wb').write(out); print('inserted', L, 'bytes at', tail, '->', dst, len(out))

if __name__ == '__main__':
    main(*sys.argv[1:3])
