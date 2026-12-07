"""FA.EXE: draw your own SHIP / vehicle in the forward (cockpit) view (Kuoyi 2026-12-07). Never touches the input.
usage: python fa_self_draw.py FA.EXE OUT.EXE

Camera mode 0 (forward/cockpit view) sets camera flag 0x20 (0x40E170, copied to 0x573322), and the object draw
loop then skips the object the camera belongs to (0x4A7C6D: flag 0x20 and object id == [0x573324] -> 0x4A7CC1),
so an aircraft does not see its own body from the cockpit. Viewing from a ship (NT eye +0x9C/+0x9E/+0xA0) the
whole ship vanished forward (only the aircraft on deck were drawn); the rear view (mode 1) has no flag 0x20.
Fix: the skip only applies when the object is an aircraft (typedef [[0x553848+id*4]+5] first byte = 5, as in every
.PT; NT vehicles/ships are 3). 23 bytes at 0x4A7C6D -> jmp to a cave after .text (0x4E8B80, 128 free bytes; the
section's VirtualSize is raised to 0xE7C00 so the cave is mapped as code). CRC32 forged back like the other patches.
"""
import sys, zlib, struct
src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
off = lambda va: va - 0x401000 + 0x400
SITE, BACK, SKIP, CAVE = 0x4A7C6D, 0x4A7C84, 0x4A7CC1, 0x4E8B80
OLD = bytes.fromhex('f60522335700' '20' '740e' '668b742412' '663b3524335700' '743d')
o = off(SITE)
if d[o] == 0xE9: sys.exit('already patched')
assert d[o:o + len(OLD)] == OLD, d[o:o + len(OLD)].hex()
rel = lambda at, to: struct.pack('<i', to - (at + 5))
c = bytearray()
def emit(b): c.extend(b)
emit(bytes.fromhex('f6052233570020'))                    # test byte [0x573322], 0x20
emit(b'\x0f\x84' + struct.pack('<i', 0))                  # je BACK   (patched below)
j1 = len(c) - 4
emit(bytes.fromhex('668b742412'))                        # mov si, [esp+0x12]
emit(bytes.fromhex('663b3524335700'))                    # cmp si, [0x573324]
emit(b'\x0f\x85' + struct.pack('<i', 0)); j2 = len(c) - 4  # jne BACK
emit(bytes.fromhex('56'))                                # push esi
emit(bytes.fromhex('0fb7f6'))                            # movzx esi, si
emit(bytes.fromhex('8b34b548385500'))                    # mov esi, [esi*4 + 0x553848]
emit(bytes.fromhex('8b7605'))                            # mov esi, [esi+5]
emit(bytes.fromhex('803e05'))                            # cmp byte [esi], 5
emit(bytes.fromhex('5e'))                                # pop esi
emit(b'\x0f\x85' + struct.pack('<i', 0)); j3 = len(c) - 4  # jne BACK (not an aircraft: draw it)
emit(b'\xe9' + struct.pack('<i', 0)); j4 = len(c) - 4      # jmp SKIP
for j, to in ((j1, BACK), (j2, BACK), (j3, BACK), (j4, SKIP)):
    struct.pack_into('<i', c, j, to - (CAVE + j + 4))
assert len(c) <= 128
oc = off(CAVE)
assert d[oc:oc + len(c)] == bytes(len(c)), 'cave not free'
d[oc:oc + len(c)] = c
d[o:o + len(OLD)] = b'\xe9' + rel(SITE, CAVE) + b'\x90' * (len(OLD) - 5)
# .text VirtualSize -> raw size so the cave is inside the mapped code
pe = struct.unpack_from('<I', d, 0x3C)[0]; sec = pe + 24 + struct.unpack_from('<H', d, pe + 20)[0]
assert d[sec:sec + 5] == b'.text'
vs, rs = struct.unpack_from('<I', d, sec + 8)[0], struct.unpack_from('<I', d, sec + 16)[0]
if vs < 0xE7C00: struct.pack_into('<I', d, sec + 8, 0xE7C00)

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
print(f'{dst}: own ship/vehicle drawn in the forward view, crc {crc0:#010x} kept')
