#!/usr/bin/env python3
"""F-14 swept wing root painted over the glove / pylon from slightly below (Kuoyi 2026-12-20), in-place version.

1. The glove chooser x86 (f14_glove_order.py) draws wing-then-body when eye.up < -|eye.x|/2 (about 27 deg below).
   This changes that threshold to eye.up < -|eye.x|/2**SHIFT (default 3 = about 7 deg below), in both choosers,
   by rewriting 6 bytes each (`mov ebx,eax; sar ebx,1; neg ebx` -> `imul ebx,eax,-1; sar ebx,SHIFT`).  (F14_30)
2. The right glove shoulder AIM-9 (store stub `push 0x00020207`) lives in the right-wing group, so in that order
   the body covered it from the right side (Kuoyi, F14_30).  The right chooser's BELOW sequence
   `12 TB; 12 TA; 38 BACK` now jumps to a new BYTECODE-ONLY block (no x86, no relocations):
       12 TB;  6C eye.x >= 0 ? [12 TA; 1E] then [12 stub; 1E] : the other way round;  38 BACK
   so from the right the AIM-9 is drawn again after the body, from the left before it (body still covers it).
   (Stub is stateless: it only reads the station table and picks a branch.)  Disable with env NO_AIM9=1.
No x86 is added (f14_wing_shallow.py / F14_29 computed the do_start_interp thunk PC-relative: FA leaves the thunk
area zero and only patches relocated `push THUNK`, so it ran into zeros).
usage: python3 f14_wing_below.py IN.SH OUT.SH [SHIFT]
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sh_subdivide import pe_sections, insert_blocks

STUB_SIG = bytes.fromhex('f0006807020200e84801000046011400')


def threshold(d, sh):
    old = bytes.fromhex('0fbf0daccd510089c3d1fbf7db39d9')
    new = bytes.fromhex('0fbf0daccd51006bd8ffc1fb%02x39d9' % sh)
    assert len(old) == len(new)
    n = d.count(old); assert n == 2, n
    return bytearray(d.replace(old, new))


def aim9_redraw(d):
    pe, opt, secs = pe_sections(bytes(d))
    code = next(s for s in secs if s['name'] == 'CODE')
    va = code['va']; c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])); assert tail > 0
    sites = []
    for n in range(0x1000, 0x1100):     # glove chooser trampolines: left node first, then right
        if c[n] == 0xF0 and c[n + 1] == 0 and c[n + 2] == 0x68 and c[n + 7] == 0x68 and c[n + 12] == 0xC3:
            t = struct.unpack_from('<I', c, n + 3)[0] - va - 79
            if 0 < t < len(c) - 100 and c[t] == 0xF0 and c[t + 26] == 0x06 and c[t + 44] == 0xF0: sites.append(t)
    assert len(sites) == 2, sites
    at = sites[1]
    TA, TB, BACK, BELOW = at, at + 13, at + 44, at + 57
    rel = lambda p, k: p + k + struct.unpack_from('<h', c, p + 2 if k == 4 else p + 1)[0]
    assert c[BELOW] == 0x12 and rel(BELOW, 4) == TB and c[BELOW + 4] == 0x12 and rel(BELOW + 4, 4) == TA
    assert c[BELOW + 8] == 0x38 and rel(BELOW + 8, 3) == BACK
    stub = [i for i in range(len(c)) if c[i:i + 16] == STUB_SIG]; assert len(stub) == 1, stub
    stub = stub[0]
    b = bytearray(); base = tail
    def r16(v): assert -32768 <= v < 32768, v; return struct.pack('<h', v)
    def call12(t): p = base + len(b); b.extend(b'\x12\x00' + r16(t - (p + 4)))
    call12(TB)
    p6 = base + len(b); b.extend(b'\x6c\x00\x06\x00\x00\x00\x00\x00\x00\x00')     # eye.x >= 0: A then B
    p = base + len(b); b.extend(b'\x38' + r16(BACK - (p + 3)))
    A = base + len(b); call12(TA); b.extend(b'\x1e')
    B = base + len(b); call12(stub); b.extend(b'\x1e')
    struct.pack_into('<hh', b, p6 - base + 6, A - (p6 + 8), B - (p6 + 10))
    c[BELOW:BELOW + 3] = b'\x38' + r16(base - (BELOW + 3))                             # old BELOW -> new block
    out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(b))
    assert len(out) < 65536, len(out)
    return out, len(b)


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    sh = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    d = threshold(open(src, 'rb').read(), sh); L = 0
    if not os.environ.get('NO_AIM9'): d, L = aim9_redraw(d)
    open(dst, 'wb').write(d); print('wrote', dst, len(d), 'shift', sh, 'aim9 block', L, 'B')
