#!/usr/bin/env python3
"""F-14 main wheels show the ventral fins / intake bottoms painted over them (Kuoyi 2026-12-23, all F-14s, both sides).

Cause: the main gear units (L 0x3366, R 0x33d6 in F14.SH) are children of small x-plane nodes deep inside the body
subtree of node 0x1043 (L intake-bottom plane).  That node draws A = the whole body (gear included) and then
B = the L intake bottom + ventral fin group when the eye is below; node 0x1068 does the same for the R group inside A.
So from below / outboard-below the fins and bottoms are painted after (over) the wheels.

Fix (bytecode only, no x86 logic, only standard F0 trampolines `68 VA 68 THUNK C3` with relocations):
  * the two gear units are taken out of their old place (their x-plane node child -> an existing 1E);
  * node 0x1043 becomes an F0 trampoline into a new block placed before the signature:
        NR: 06 planeR  A = NL       B = gearR      (value >= 0 -> body first, gear after)
        BACK: F0 trampoline to the old node + 18 (the code after the node goes on as before)
        NL: 06 planeL  A = NODE     B = gearL ; 1E
        NODE: copy of node 0x1043 with its children through trampolines ; 1E
    planeR value = (x - X0) - K (up - UP0)   (eye outboard on the right, or below -> gear after the body)
    planeL value = (-x - X0) - K (up - UP0)
  * the file is then packed tight (sh_pack_tight.py) so it stays < 65,536 bytes.
Usage: python3 f14_gear_order.py IN.SH OUT.SH        env K, X0, UP0 (defaults 3, 26, -12)
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sh_subdivide import pe_sections, insert_blocks

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
NODE_L = bytes.fromhex('0600d9eb0f00b4810b0018fb1000')          # node 0x1043 without its two rel16 fields
GEAR_NODES = {'L': struct.pack('<hhhhhh', -16384, 24, 0, 0, 0, 0),   # x-plane nodes whose A child is a gear unit
              'R': struct.pack('<hhhhhh', 16384, -24, 0, 0, 0, 0)}


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def find_one(c, pat, start=0):
    hits = [i for i in range(start, len(c) - len(pat)) if c[i:i + len(pat)] == pat]
    assert len(hits) == 1, (pat.hex(), [hex(h) for h in hits])
    return hits[0]


def thunk_of(c):
    """do_start_interp thunk VA used by the existing F0 trampolines (most common `68 x 68 T C3` T)."""
    from collections import Counter
    cnt = Counter()
    for i in range(len(c) - 11):
        if c[i] == 0xF0 and c[i + 1] == 0 and c[i + 2] == 0x68 and c[i + 7] == 0x68 and c[i + 12] == 0xC3:
            cnt[struct.unpack_from('<I', c, i + 8)[0]] += 1
    return cnt.most_common(1)[0][0]


def build(d, K=3.0, X0=26, UP0=-12):
    pe, secs, code, c = code_of(d)
    va = code['va']; tail = c.rfind(SIG); assert tail > 0
    n = find_one(c, NODE_L)
    A = n + 16 + struct.unpack_from('<h', c, n + 14)[0]; B = n + 18 + struct.unpack_from('<h', c, n + 16)[0]
    gear = {}
    for s, pat in GEAR_NODES.items():
        g = find_one(c, b'\x06\x00' + pat)
        ga = g + 16 + struct.unpack_from('<h', c, g + 14)[0]
        # the gear unit ends with 1E; point the old child at that 1E (an empty subtree)
        e = ga
        while not (c[e] == 0x1E and c[e + 1] == 0x1E): e += 1
        gear[s] = (g, ga, e + 1)
    thunk = thunk_of(c)
    L = 18 + 13 + 19 + 19 + 13 * 4                  # NR, BACK, NL+1E, NODE+1E, 4 trampolines
    # thunk VA lies after the signature -> moves by L when the blocks are inserted
    T = thunk + L
    tr = lambda tgt: b'\xf0\x00\x68' + struct.pack('<I', va + tgt) + b'\x68' + struct.pack('<I', T) + b'\xc3'
    c16 = lambda v: max(-32767, min(32767, int(round(v))))
    C = 8000
    # block layout (offsets inside the block)
    NR = 0; BACK = 18; NL = BACK + 13; NODE = NL + 19; TA = NODE + 19; TB = TA + 13; TGL = TB + 13; TGR = TGL + 13
    assert TGR + 13 == L
    def node06(at, nx, dx, nu, du, nf, df, a, b):
        return b'\x06\x00' + struct.pack('<6h', nx, dx, nu, du, nf, df) + struct.pack('<hh', a - (at + 16), b - (at + 18))
    blk = bytearray()
    # planeR: (x - X0) - K (up - UP0) = C x + (-K C) up  with d = (-X0, -UP0)
    blk += node06(NR, c16(C), -X0, c16(-K * C), -UP0, 0, 0, NL, TGR)
    blk += tr(n + 18)
    blk += node06(NL, c16(-C), X0, c16(-K * C), -UP0, 0, 0, NODE, TGL) + b'\x1e'
    blk += bytes(c[n:n + 14]) + struct.pack('<hh', TA - (NODE + 16), TB - (NODE + 18)) + b'\x1e'
    blk += tr(A) + tr(B) + tr(gear['L'][1]) + tr(gear['R'][1])
    assert len(blk) == L
    rel = [BACK + 3, BACK + 8] + [t + k for t in (TA, TB, TGL, TGR) for k in (3, 8)]
    out = bytearray(insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk), extra_relocs=rel, extra_abs=[n + 3, n + 8]))
    ro = code['ro']
    site = b'\xf0\x00\x68' + struct.pack('<I', va + tail + NR) + b'\x68' + struct.pack('<I', T) + b'\xc3'
    out[ro + n:ro + n + 13] = site
    out[ro + n + 13:ro + n + 18] = b'\x1e' * 5
    for s, (g, ga, e1) in gear.items():
        struct.pack_into('<h', out, ro + g + 14, e1 - (g + 16))
    return bytes(out)


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    K = float(os.environ.get('K', 3)); X0 = int(os.environ.get('X0', 26)); UP0 = int(os.environ.get('UP0', -12))
    out = build(open(src, 'rb').read(), K, X0, UP0)
    if not os.environ.get('NOPACK'):
        from sh_pack_tight import pack
        out = pack(out)
        assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out); print('wrote', dst, len(out))
