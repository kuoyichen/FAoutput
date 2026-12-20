"""FA.EXE ground sweep from just above the object (Kuoyi 2026-12-20, Nimitz hangar). Never touches the input file.
usage: python fa_hangar_ground.py FA.EXE OUT.EXE        (input: r13 LD2 or later, needs the .mt section)

0x4ABAB0 finds the surface under an object with the collision sweep 0x42B800 from y = 30000 ft down to -100 ft,
and 0x42B800 keeps the hit closest to the START (0x42CE3C..: smallest |hit - start|) = the HIGHEST box. So anything
under a flight deck (a carrier hangar) is "on the deck": the plane pops up through it.
Patch: the call at 0x4ABBD0 goes to a cave (.mt + 0x340) that
  1. sweeps from (object y + 2 m) down: the highest surface BELOW the object (hangar floor under the deck),
  2. if that misses (hit above the start, no hit, or a hit at or below 1 ft: the sea under a ship, sea-level ground,
     or the -100 ft end), runs the stock sweep from 30000 ft, so crashes into the ground are unchanged.
In every normal case (nothing above the object) both sweeps return the same surface.
HG3 (Kuoyi 2026-12-20: planes put on the Nimitz often started in the hangar under the catapult): the surface found
by step 1 is only kept when it lies within 4 m of the object's LAST surface (cache obj+0x2F, esi = the object
passed to 0x4ABAB0); otherwise (a fresh object whose start height is below the deck, a teleport) the stock sweep
from 30000 ft decides = the flight deck. A plane only reaches the hangar by riding an elevator down (its surface
follows the platform a little per frame) and then stays there. No object (esi = 0): as HG2.
The CRC32 of the output is forged back to the input's CRC (4 spare bytes after .text)."""
import sys, zlib, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

FLOOR = 0x100                      # HG2: a hit at or below 1 ft (sea / sea-level ground) -> stock sweep. HG1 accepted the
                                   # sea under a ship, so objects spawned at y = 0 (island, crew, tractors) dropped into the water
NEAR = 40 << 8                     # HG3: keep the below-surface only within 4 m (40 units) of the object's last surface
MARGIN = 0x1400                    # 20 world units (<<8) = 2 m: above the resting origin, far below a hangar ceiling
src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
pe = struct.unpack_from('<I', d, 0x3c)[0]; n = struct.unpack_from('<H', d, pe + 6)[0]
so = pe + 24 + struct.unpack_from('<H', d, pe + 20)[0]
secs = {}
for k in range(n):
    s = d[so + 40 * k:so + 40 * k + 40]
    secs[bytes(s[:8]).rstrip(b'\0')] = struct.unpack_from('<IIII', s, 8)
assert b'.mt' in secs, 'needs the .mt section (FA_MT7 or later)'
vs, va, rs, ro = secs[b'.mt']
CAVE, co = 0x400000 + va + 0x340, ro + 0x340
if d[co:co + 0xC0] != bytes(0xC0): sys.exit('cave .mt+0x340 not free (already patched?)')
off = lambda v: v - 0x401000 + 0x400
CALL = 0x4ABBD0
assert d[off(CALL):off(CALL) + 5] == b'\xe8' + struct.pack('<i', 0x42B800 - (CALL + 5)), 'unexpected bytes at 0x4ABBD0'
assert d[off(0x4ABB6A):off(0x4ABB72)] == bytes.fromhex('c744242800307500')       # start y = 30000 ft (stock)

# inside the cave: esp = E - 0x3c, E = 0x4ABAB0's frame (pos ptr [E+0x48], start y [E+0x28], hit y [E+0x34])
ks = Ks(KS_ARCH_X86, KS_MODE_32)
src_asm = f"""
    mov eax, dword ptr [esp+0x84]
    mov eax, dword ptr [eax+4]
    add eax, {MARGIN:#x}
    mov dword ptr [esp+0x64], eax
    mov dword ptr [esp+0x70], 0x7fffffff
    mov ecx, 14
copy:
    push dword ptr [esp+0x38]
    loop copy
    call {0x42B800:#x}
    mov eax, dword ptr [esp+0x70]
    cmp eax, dword ptr [esp+0x64]
    jg miss
    cmp eax, {FLOOR:#x}
    jle miss
    test esi, esi
    jz keep
    sub eax, dword ptr [esi+0x2F]
    cdq
    xor eax, edx
    sub eax, edx
    cmp eax, {NEAR:#x}
    jg miss
keep:
    mov eax, dword ptr [esp+0x70]
    ret 0x38
miss:
    mov dword ptr [esp+0x64], 0x753000
    jmp {0x42B800:#x}
"""
cave = bytes(ks.asm(src_asm, CAVE)[0])
assert len(cave) <= 0xC0, len(cave)
d[co:co + len(cave)] = cave
d[off(CALL):off(CALL) + 5] = b'\xe8' + struct.pack('<i', CAVE - (CALL + 5))

pos = 0x400 + 0xe7b6c + 0x10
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
print(f'{dst}: HG3 ground sweep from object +{MARGIN / 256:.0f} units, kept within {NEAR >> 8} of the last surface (cave {CAVE:#x}, {len(cave)} B), crc {crc0:#010x} kept')
