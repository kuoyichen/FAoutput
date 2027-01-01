"""fa_fill_fix.py IN.EXE OUT.EXE  -  FA.EXE flat polygon filler stack-leak fix (test build FL1, Kuoyi 2026-12-30).

FA.EXE's untextured polygon filler 0x4C6ECC (pushal on entry) pushes eax/ecx/edx/edi per scanline at 0x4C728F; at
0x4C72DA `jl 0x4C7341` (span width < 0: thin / twisted face after eye-space rounding) skips the 4 pops, so 16 bytes
stay on the stack and the final popal/ret at 0x4C734D returns into the vertex table (0x5170A8 -> c0000005 /
c000001D at FA.EXE+0x1170AA/AB; F16I.SH store face dumps 6556/7020, also the old Su-27 "twisted face" crashes).
Fix: jl -> 0x4C732B (pop edi/edx/ecx/eax, step the edges, next scanline) = that one scanline is not drawn.
One byte: file offset of VA 0x4C72DB, 0x65 -> 0x4F. The CRC32 is forged back to the input's like FA_BIG/crc_match.py.
"""
import sys, zlib
src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
off = lambda va: va - 0x401000 + 0x400
P = off(0x4C72D7)
assert d[P:P + 5] == bytes.fromhex('83f9007c65'), 'unexpected bytes %s (already patched?)' % d[P:P + 5].hex()
assert d[off(0x4C732B):off(0x4C732B) + 4] == bytes.fromhex('5f5a5958'), 'pop sequence not at 0x4C732B'
d[P + 4] = 0x4F
pos = 0x400 + 0xE7B6C + 0x10
d[pos:pos + 4] = b'\0\0\0\0'
base = zlib.crc32(bytes(d)); cols = []
for i in range(32):
    e = bytearray(d); e[pos + i // 8] ^= 1 << (i % 8); cols.append(zlib.crc32(bytes(e)) ^ base)
basis = {}
for i in range(32):
    v, m = cols[i], 1 << i
    for b in range(31, -1, -1):
        if not (v >> b) & 1: continue
        if b in basis: v ^= basis[b][0]; m ^= basis[b][1]
        else: basis[b] = (v, m); break
v, m = base ^ crc0, 0
for b in range(31, -1, -1):
    if (v >> b) & 1: v ^= basis[b][0]; m ^= basis[b][1]
assert v == 0
for i in range(32):
    if (m >> i) & 1: d[pos + i // 8] ^= 1 << (i % 8)
assert zlib.crc32(bytes(d)) == crc0
open(dst, 'wb').write(d)
print('patched file offset 0x%X: 65 -> 4F, CRC32 kept %08X' % (P + 4, crc0))
