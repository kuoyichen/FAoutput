#!/usr/bin/env python3
"""F-16 speed-brake draw order (Kuoyi 2026-12-28: open tail speed brakes show through the stabs / body).
Stock F16.SH draws both speed-brake switch gadgets (F0 cmp _PLbrake / 12 call open part, closed part) at the very end of the
innermost A child of the nozzle-face node chain (0x370c 0E ... 0x37eb 06: one nozzle side face per node B). So every nozzle
face whose node puts it after its A child is painted over the brake panels, which sit outside the nozzle.
Fix: end that A child before the gadgets (1E) and draw the gadgets right after the whole chain: the 38 jump that follows
node 0x370c now goes to a new block [gadget open, gadget closed, 38 -> old continuation].
Also narrows the OPEN panels (buf 15) so they no longer cut the stab roots (x 10): hinge outer x 11 -> 10, upper tip outer
x 10 -> 9 and upper tip inner x 7 -> 6 (keeps them 3 units wide = no thin twisted faces); closed panels unchanged.
usage: f16_brake_order.py IN.SH OUT.SH        (offsets of F16_6 = build6.sh output)"""
import sys, struct, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
CHAIN = 0x370c            # first node of the nozzle-face chain (0E, 14 bytes; its after-jump 38 at +14)
GADGETS = (0x3817, 0x383f)  # 12 calls: open part (_PLbrake == 1), closed part (== 0)
OPEN_BUF = (0x5372, 12)   # 82 of the open part, vertex count
h = lambda c, p: struct.unpack_from('<h', c, p)[0]
I = lambda c, p: struct.unpack_from('<I', c, p)[0]

def narrow(c):
    o, n = OPEN_BUF
    assert c[o] == 0x82 and struct.unpack_from('<H', c, o + 2)[0] == n
    for i in range(n):
        p = o + 6 + 6 * i; x, f, u = struct.unpack_from('<3h', c, p); s = 1 if x > 0 else -1
        nx = x
        if abs(x) == 11: nx = 10 * s
        elif abs(x) == 10 and u > 0: nx = 9 * s
        elif abs(x) == 7 and f == -54 and u > 0: nx = 6 * s
        struct.pack_into('<h', c, p, nx)

def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); va = code['va']
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).rfind(SIG); assert tail > 0
    assert c[CHAIN] == 0x0E and c[CHAIN + 14] == 0x38
    cont = CHAIN + 14 + 3 + h(c, CHAIN + 15)
    gad = []
    for k in GADGETS:
        s = k - 23
        assert c[s:s + 5] == b'\xf0\x00\x66\x83\x3d' and c[s + 10:s + 13] == b'\x75\x11\x68' and c[k] == 0x12 and c[k + 4:k + 7] == b'\xf0\x00\x68', hex(k)
        assert I(c, s + 13) == va + k and I(c, s + 30) == va + k + 17
        gad.append(dict(s=s, var=I(c, s + 5), imm=c[s + 9], thunk=I(c, s + 18), tgt=k + 4 + h(c, k + 2)))
    assert gad[1]['s'] == gad[0]['s'] + 40 and c[gad[1]['s'] + 40] == 0x1E      # the two gadgets end that A child
    L = 40 * len(gad) + 3
    b0 = tail; blk = bytearray(); rel = []
    for g in gad:
        P = b0 + len(blk)
        blk += b'\xf0\x00\x66\x83\x3d' + struct.pack('<I', g['var'] + L) + bytes([g['imm']]) + b'\x75\x11'
        blk += b'\x68' + struct.pack('<I', va + P + 23) + b'\x68' + struct.pack('<I', g['thunk'] + L) + b'\xc3'
        blk += b'\x12\x00' + struct.pack('<h', g['tgt'] - (P + 27))
        blk += b'\xf0\x00\x68' + struct.pack('<I', va + P + 40) + b'\x68' + struct.pack('<I', g['thunk'] + L) + b'\xc3'
        rel += [P - tail + o for o in (5, 13, 18, 30, 35)]
    P = b0 + len(blk); blk += b'\x38' + struct.pack('<h', cont - (P + 3))
    assert len(blk) == L
    struct.pack_into('<h', c, CHAIN + 15, b0 - (CHAIN + 17))                   # after the chain -> new block
    c[gad[0]['s']] = 0x1E                                                       # old place: A child ends here
    narrow(c)
    out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk), extra_relocs=rel)
    _, _, s2 = pe_sections(out)
    cs = next(s for s in s2 if s['name'] == 'CODE')
    assert cs['va'] + cs['vs'] <= min(s['va'] for s in s2 if s['va'] > cs['va']), 'CODE overlaps next section'
    open(dst, 'wb').write(out); print('brake gadgets moved after the nozzle chain (+%d B) ->' % L, dst, len(out))

if __name__ == '__main__':
    main(*sys.argv[1:3])
