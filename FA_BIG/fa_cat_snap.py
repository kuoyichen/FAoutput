"""CS1 (Nimitz overhaul, 2026-12-20): AI aircraft launch exactly from the catapult point.

Kuoyi: after his launch the next (AI) plane launched from beside the catapult (between the bow cats), and the
JBD did not rise for it. FA's carrier take-off script 0x4BADB0 taxis the AI toward the cat point (carrier record
world +0xAA = F2 point 0x11) but stops as soon as it is within 0x7D00 (12.5 m; 0x9600 if +0xE8 == 0) at 0x4BB706,
turns to the cat heading (+0xBC) and, in state 8 (0x4BBA74), starts the stroke from wherever it stands.
Stock NIMZ is wide enough to hide that; our deck markings and JBDs (raise within 4.8 m of the point) show it.

Patch: state 8 entry 0x4BBA74 (mov al,[0x50CE90], 5 B) -> cave at .nz+0x7C0: for non-human aircraft
(0x50CE90 bit 0x80 clear) copy the cat point world x/z into the current-object copy 0x50CE91/0x50CE99 (y kept),
then the original instruction and jmp 0x4BBA79. Heading is already the cat heading there.
Apply after fa_jbd_sort2.py and fa_hangar_ground4.py (.nz raw 0x800). File CRC kept like the other FA_BIG patches.
Usage: python3 fa_cat_snap.py IN.EXE OUT.EXE
"""
import sys, zlib, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
pe = struct.unpack_from('<I', d, 0x3c)[0]
nsec = struct.unpack_from('<H', d, pe + 6)[0]
sh = pe + 24 + struct.unpack_from('<H', d, pe + 20)[0]
hdrs = {bytes(d[sh + 40 * i: sh + 40 * i + 8]).rstrip(b'\0'): sh + 40 * i for i in range(nsec)}
nvs, nva, nrs, nro = struct.unpack_from('<IIII', d, hdrs[b'.nz'] + 8)
assert nrs >= 0x800, 'apply after fa_jbd_sort2.py (.nz raw 0x800)'
off = lambda v: v - 0x401000 + 0x400
HOOK, BACK = 0x4BBA74, 0x4BBA79
CAVE = 0x400000 + nva + 0x7C0
assert d[off(HOOK):off(HOOK) + 5] == bytes.fromhex('a090ce5000'), 'state 8 entry not stock'
assert d[nro + 0x7C0:nro + 0x800] == bytes(0x40), '.nz+0x7C0 not free'
ks = Ks(KS_ARCH_X86, KS_MODE_32)
asm = f"""
    test byte ptr [0x50CE90], 0x80
    jne l_s
    mov eax, dword ptr [0x50D0B1]
    test eax, eax
    je l_s
    mov ecx, dword ptr [eax+0xAA]
    mov dword ptr [0x50CE91], ecx
    mov ecx, dword ptr [eax+0xB2]
    mov dword ptr [0x50CE99], ecx
l_s:
    mov al, byte ptr [0x50CE90]
    jmp {BACK:#x}
"""
cave = bytes(ks.asm('\n'.join(l.strip() for l in asm.splitlines() if l.strip()), CAVE)[0])
assert len(cave) <= 0x40, len(cave)
d[nro + 0x7C0:nro + 0x7C0 + len(cave)] = cave
d[off(HOOK):off(HOOK) + 5] = b'\xe9' + struct.pack('<i', CAVE - (HOOK + 5))
pos = 0x400 + 0xe7b6c + 0x10            # same CRC fix-up slot as the other FA_BIG patches
d[pos:pos + 4] = b'\0\0\0\0'
base = zlib.crc32(d); cols = []
for i in range(32):
    e = bytearray(d); e[pos + i // 8] ^= 1 << (i % 8); cols.append(zlib.crc32(e) ^ base)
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
assert zlib.crc32(d) == crc0
open(dst, 'wb').write(d)
print(f'{dst}: CS1 cave {CAVE:#x} ({len(cave)} B), crc {crc0:#010x} kept')
