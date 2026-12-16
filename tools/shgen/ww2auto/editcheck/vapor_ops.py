#!/usr/bin/env python3
"""vapor_ops.py IN.SH OUT.SH   (Kuoyi 2026-12-16: wingtip white lines; v2 after the FA.EXE.11280/12832 crashes)
FA.EXE draws the high-G wingtip vapour trails only when the SH bytecode runs op D0 00 <side> 00 (side 0 / 1):
handler 0x4D47B8 -> 0x49FD90(side, ..., object); strength (|G-1| - 3) / 3, full at 7 G.  u2_core/ww2auto never
emitted them.  The trail start points come from the header CE block (ce_tips.py).

The ops take the place of the header name op `42 00 "f51.asm" 00` (copies a name to 0x51CF48, never read), same
file size.  WHERE they run matters:
  v1 (PR #717) put D0 straight after CE, BEFORE the header C8 LOD ops.  C8 (0x4D416C) sets the rasteriser
  callback [0x58F0E0]; before it the trail polygon was drawn with the callback the PREVIOUS object left, which
  did not clip: dumps 11280 (BF109F4) / 12832 (KI45) show a 2,064-row span list running from 0x556D68 over the
  texture descriptor at 0x55BDE2 (row table 0x55BE02, height 0x55BDE6), so the next textured face read a bad
  row -> c0000005 in 0x4CA8A1 / 0x4CA3AB.  Stock SHs run D0 deep inside the near LOD, after C8.
  v2 (this): header 7A 78 C8 C8 A6 move up into the name op's bytes and the D0 pair sits right after A6,
  just before E2 (texture): every C8 branch lands on the D0 pair (C8 targets were E2), A6 skip target kept.
  Padding = op 70 (2-byte no-op), not B2 (B2 rewrites [0x515EEE], the detail level, which differs in nested
  object draws, 0x4D0845).  Odd padding = 42 00 00 (empty name)."""
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from sh_subdivide import pe_sections
D0 = b'\xd0\x00\x00\x00\xd0\x00\x01\x00'
LEN = {0x7A: 10, 0x78: 12, 0xC8: 8, 0xA6: 6}

def _fill(n):
    if n % 2: return b'\x42\x00\x00' + b'\x70\x00' * ((n - 3) // 2)
    return b'\x70\x00' * (n // 2)

def patch(b):
    b = bytearray(b)
    code = next(s for s in pe_sections(b)[2] if s['name'] == 'CODE'); ro = code['ro']
    q = ro + 0x12 if b[ro + 0x0E] == 0xF2 else ro + 0x0E
    if b[q:q + 2] != b'\xce\x00': return None, 'no CE block'
    o = q + 0x28
    if b[o] == 0x42:                                   # untouched: name op
        e = b.index(0, o + 2) + 1; L = e - o; was = 'name op'
    elif b[o:o + 8] == D0:                             # v1 layout: D0 pair + B2/42 padding right after CE
        e = o + 8
        while b[e] in (0xB2, 0x70) and b[e + 1] == 0: e += 2
        if b[e] == 0x42: e = b.index(0, e + 2) + 1
        L = e - o; was = 'v1 D0'
    else:
        p = o
        while b[p] in LEN: p += LEN[b[p]]
        if b[p:p + 8] == D0: return None, 'already patched'
        return None, 'unknown header op %02x at CODE+%s' % (b[o], hex(o - ro))
    if L < 8: return None, 'header slot too short (%d)' % L
    p = e; ops = []                                    # header ops up to the texture op E2
    while b[p] in LEN:
        if b[p + 1] != 0: return None, 'bad op word at CODE+%s' % hex(p - ro)
        ops.append(p); p += LEN[b[p]]
    if b[p:p + 2] != b'\xe2\x00' or not ops: return None, 'no 7A..A6 block before E2 (op %02x)' % b[p]
    E2 = p; blk = bytearray(b[e:E2])
    for a in ops:                                      # relative targets
        k = a - e; op = b[a]
        if op == 0xC8: rel = a + 8 + struct.unpack_from('<h', b, a + 6)[0]
        elif op == 0xA6: rel = a + 6 + struct.unpack_from('<h', b, a + 2)[0]
        else: continue
        if rel == E2: continue                         # keeps pointing at the slot before E2 = the D0 pair
        if e <= rel < E2: continue                     # inside the moved block: moves with it
        f = 6 if op == 0xC8 else 2
        struct.pack_into('<h', blk, k + f, struct.unpack_from('<h', blk, k + f)[0] + L)
    b[o:E2] = bytes(blk) + D0 + _fill(L - 8)
    return bytes(b), '%s %d bytes at CODE+%s -> header ops moved up, D0 x2 before E2 (CODE+%s)' % (was, L, hex(o - ro), hex(E2 - L - ro))

if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    out, msg = patch(open(src, 'rb').read())
    print('vapor_ops:', msg)
    if out is None: sys.exit(0 if msg == 'already patched' else 1)
    open(dst, 'wb').write(out)
