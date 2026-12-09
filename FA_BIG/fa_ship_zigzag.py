"""FA.EXE: ships zigzag while they attack (Kuoyi 2026-12-09). Never touches the input file.
usage: python fa_ship_zigzag.py FA.EXE OUT.EXE      (input must already have fa_gv_attack_move.py)

fa_gv_attack_move.py made attacking units follow their route (0x474455 -> jmp 0x47450C,
route follower 0x473DE0). The route follower leaves a type-1 "go to point" command in the
working copy 0x50CEB8: +1 X (ft), +6 alt, +0xB Z, +0x10 speed, end after 10 s or 500 ft.
New attack code (0x474455, in the old dead "face target, speed 0" block):
  call 0x473DE0; no route -> old no-route code 0x474519; not a ship (typedef class high
  byte [0x50D276] & 0x20 = $2000) -> done; else jmp CAVE.
CAVE (0x4E8BBC, 68 free bytes after .text, after fa_self_draw's cave): shift the route point
sideways by half its distance (perpendicular (-dz, dx)/2 = 26.6 deg off the route line),
to the left or right by bit 0x20 of the mission clock in seconds (word 0x5528E0), so every
attacking ship swings ~27 deg port/starboard of its route in ~32 s legs, all ships in step.
The CRC32 of the output is forged back to the input's CRC (4 spare bytes after .text).
"""
import sys, zlib, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
off = lambda va: va - 0x401000 + 0x400
ks = Ks(KS_ARCH_X86, KS_MODE_32)
asm = lambda code, at: bytes(ks.asm(code, at)[0])
SITE, SITE_END, CAVE, CAVE_END = 0x474455, 0x474492, 0x4E8BBC, 0x4E8C00
LEG_BIT = 0x20

o = off(SITE)
if d[o:o+5] != b'\xe9' + struct.pack('<i', 0x47450C - (SITE + 5)):
    sys.exit('input does not have fa_gv_attack_move.py (or already has the zigzag)')
assert d[off(CAVE):off(CAVE_END)] == bytes(CAVE_END - CAVE), 'cave not free'

site = asm(f"""
    call 0x473DE0
    test al, al
    je 0x474519
    test byte ptr [0x50D276], 0x20
    je 0x4740B1
    jmp {CAVE:#x}
""", SITE)
cave = asm(f"""
    mov eax, dword ptr [0x50CE99]
    sar eax, 8
    sub eax, dword ptr [0x50CEC3]
    sar eax, 1
    mov ecx, dword ptr [0x50CEB9]
    mov edx, dword ptr [0x50CE91]
    sar edx, 8
    sub ecx, edx
    sar ecx, 1
    test byte ptr [0x5528E0], {LEG_BIT:#x}
    je L1
    neg eax
    neg ecx
L1:
    add dword ptr [0x50CEB9], eax
    add dword ptr [0x50CEC3], ecx
    jmp 0x4740B1
""", CAVE)
assert len(site) <= SITE_END - SITE and len(cave) <= CAVE_END - CAVE, (len(site), len(cave))
d[o:o+len(site)] = site
d[o+len(site):off(SITE_END)] = b'\x90' * (SITE_END - SITE - len(site))
d[off(CAVE):off(CAVE)+len(cave)] = cave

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
print(f'{dst}: ships zigzag while attacking, crc {crc0:#010x} kept')
