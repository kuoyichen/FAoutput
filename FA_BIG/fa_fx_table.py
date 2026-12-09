"""Bigger effect table (smoke puffs, missile trails, explosions): 100 -> N slots (default 300).
usage: python3 fa_fx_table.py FA.EXE FA_FX2.EXE [N [M]]
FA_FX1 = N 300. FA_FX2 (Kuoyi 2026-12-09: smoke now steady but short; raise slots AND the 352 draw limit) = N 1000, M 1500.
FA keeps every effect in one table at 0x53DAE8 (100 records x 0x66 bytes, end 0x5402C0; free = word +4 == 0xFFFF).
When it is full the spawner (0x443C60) recycles the oldest record, so ship funnel smoke (Kuoyi 2026-12-09, ESSEX_5)
vanished in combat. The table moves to a new zeroed section .fx; all 25 references are patched:
  14 x base 0x53DAE8 (loops, index = (p - base) / 0x66, id & 0x7FFF lookups), 4 x base+6 (position field),
  7 x end 0x5402C0 (loop ends), 1 x rep stosd count (clear at mission start).
Effect ids stay idx | 0x8000 (15 bits), no other code uses the count 100. The draw list (0x4D057C, 352 entries)
has its own bounds check, so a very busy sky drops far items instead of crashing. CRC of the file kept.
"""
import sys, zlib, struct
src, dst = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 300
M = int(sys.argv[4]) if len(sys.argv) > 4 else 0      # draw list entries (0 = keep FA's 350)
assert src.lower() != dst.lower() and 100 < N < 0x7FFF and (N * 0x66) % 4 == 0
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
off = lambda va: va - 0x401000 + 0x400
OLD, OLDEND, REC = 0x53DAE8, 0x5402C0, 0x66

pe = struct.unpack_from('<I', d, 0x3C)[0]
nsec = struct.unpack_from('<H', d, pe + 6)[0]
optsz = struct.unpack_from('<H', d, pe + 20)[0]
sh = pe + 24 + optsz
names = [bytes(d[sh + 40*i: sh + 40*i + 8]).rstrip(b'\0') for i in range(nsec)]
if b'.fx' in names: sys.exit('already patched (.fx section exists)')
hdr_end = sh + 40*(nsec + 1)
first_raw = min(struct.unpack_from('<I', d, sh + 40*i + 20)[0] or 1 << 30 for i in range(nsec))
assert hdr_end <= first_raw and d[sh + 40*nsec: hdr_end] == bytes(40), 'no room for a section header'
salign = struct.unpack_from('<I', d, pe + 24 + 32)[0]
VA = struct.unpack_from('<I', d, pe + 24 + 56)[0]          # SizeOfImage = first free RVA
assert VA % salign == 0
# draw list (0x4D057C): pointer array 0x51868C..0x518C04 (350 x 4) + entry buffer 0x518C04..0x51CD74 (0x30 bytes each).
# Only the reset at 0x4CDCC2.. and the add function use the fixed addresses; sort/draw walk [0x518680]..[0x518684].
DREC = 0x30
TBL = N * REC; TBL += (-TBL) % 16
SIZE = (TBL + (M * 4 + M * DREC if M else 0) + salign - 1) // salign * salign
NEW = 0x400000 + VA
PTRS = NEW + TBL; DATA = PTRS + 4 * M
struct.pack_into('<8sIIIIIIHHI', d, sh + 40*nsec, b'.fx', SIZE, VA, 0, 0, 0, 0, 0, 0, 0xC0000080)
struct.pack_into('<H', d, pe + 6, nsec + 1)
struct.pack_into('<I', d, pe + 24 + 56, VA + SIZE)

def imm(va, old, new, ilen):
    o = off(va); k = bytes(d[o:o + ilen]).find(struct.pack('<I', old))
    assert k >= 0, (hex(va), d[o:o + ilen].hex())
    d[o + k:o + k + 4] = struct.pack('<I', new)
BASE = (0x43DFB9, 0x43E256, 0x43E590, 0x442C03, 0x442C0F, 0x442DA1, 0x442DE2, 0x4430EA, 0x4431C7,
        0x443672, 0x443C61, 0x443C84, 0x444159, 0x444923)
POS = (0x433A08, 0x433E21, 0x43E71E, 0x43E725)
END = (0x442C20, 0x442DC7, 0x442DFC, 0x4432B2, 0x443C76, 0x443CE9, 0x44416F)
for va in BASE: imm(va, OLD, NEW, 7)
for va in POS: imm(va, OLD + 6, NEW + 6, 7)
for va in END: imm(va, OLDEND, NEW + N * REC, 6)
imm(0x442C08, (OLDEND - OLD) // 4, N * REC // 4, 5)
if M:
    for va in (0x4CDCCC, 0x4CDCD6, 0x4CDCE0): imm(va, 0x51868C, PTRS, 10)
    imm(0x4CDCC2, 0x518C04, DATA, 10)
    imm(0x4D06A7, 0x518C04, PTRS + 4 * M, 10)          # cmp [next ptr], end of pointer array
    imm(0x4D06BE, 0x51CD74, DATA + DREC * (M - 1), 6)  # cmp edi, last entry start (jbe)
# every remaining dword in the old table range must be a known byte coincidence (checked by disassembly:
# cmp imm 0x5400, call rel32 / push sequences), not a reference
COINCIDENCE = {0x409378, 0x40956B, 0x44E4C7, 0x465A77, 0x465F3E, 0x487F47, 0x489117}
t = d[0x400:0x400 + 0xE7C00]
for i in range(len(t) - 3):
    v = struct.unpack_from('<I', t, i)[0]
    assert not (OLD <= v < OLDEND) or 0x401000 + i in COINCIDENCE, ('left over reference', hex(0x401000 + i), hex(v))

pos = 0x400 + 0xe7b6c + 0x10
d[pos:pos+4] = b'\0\0\0\0'
base = zlib.crc32(d); cols = []
for i in range(32):
    e = bytearray(d); e[pos+i//8] ^= 1 << (i % 8); cols.append(zlib.crc32(e) ^ base)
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
    if (m >> i) & 1: d[pos+i//8] ^= 1 << (i % 8)
assert zlib.crc32(d) == crc0
open(dst, 'wb').write(d)
print(f'{dst}: effect table {N} slots at {NEW:#x}' + (f', draw list {M} at {PTRS:#x}/{DATA:#x}' if M else '') + f' (.fx {SIZE:#x}), crc {crc0:#010x} kept')
