"""FA.EXE (on top of FA_MT8): more projectile slots, so bullets stop vanishing when many guns fire
(Kuoyi 2026-12-11: with B-17 gunners firing, his own gun used ammo but no bullet came out).
usage: python fa_projectile_slots.py FA_MT8.EXE FA_MT9.EXE [POOL [CAP [RESERVE [COOL]]]]
       defaults POOL 350, CAP 150, RESERVE 20, COOL 2

Why (stock FA.EXE):
- Fire 0x4C2170 takes the ammo first (0x4527F0, JT perRound), then creates JT burst projectile objects
  through 0x4C0A90; a failed create is ignored -> ammo gone, no bullet.
- 0x4C0A90 caps live projectiles (guns + missiles + bombs) at 87 per side (word [0x58F114 + 2*side bit7],
  `cmp ..., 0x57` at 0x4C0AEC; dec only when a projectile dies, 0x4C3CCF). Friendly gunners share the
  player's 87.  T12_4 (.50 cal) = 6 objects per shot, so a B-17's 9 guns fill it at once.
- The objects come from a pool of 175 preallocated objects (0x44B9B0 at mission start, table 0x5445A0..
  0x544C76, 10-byte records: +0 object id, +6 free-after mission second, +8 byte). A freed slot waits
  5 s (0x44BAC2 `add ax, 5`) before reuse.
- BUG: the side counter is increased BEFORE taking a pool slot; when the pool is empty (0x4C0B17) the
  function returns without decreasing it, so the side loses one slot for the rest of the mission.
Patch:
1. Pool table moved to the new section .pj with POOL records; the 9 base and 9 end references are patched.
2. Cap check 0x4C0AE1..0x4C0B07 -> call CAP: local shots (a1 == [0x4EB608], as stock) may have CAP live
   projectiles per side when the shooter is the player ([0x520A1C]), CAP - RESERVE for everybody else,
   so the player always has RESERVE slots of his own.
3. Pool-empty exit 0x4C0B19 -> LEAK: decrease the side counter again, then return 0 as before.
4. Slot reuse delay 5 s -> COOL s.
Each preallocated object takes one of the 900 object slots (stock 175, now POOL) and ~370 B of the object
pool (1.5 MB since FA_BIG). The CRC32 of the output is forged back to the input's CRC.
"""
import sys, zlib, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
src, dst = sys.argv[1], sys.argv[2]
POOL = int(sys.argv[3]) if len(sys.argv) > 3 else 350
CAP = int(sys.argv[4]) if len(sys.argv) > 4 else 150
RES = int(sys.argv[5]) if len(sys.argv) > 5 else 20
COOL = int(sys.argv[6]) if len(sys.argv) > 6 else 2
assert src.lower() != dst.lower() and 175 <= POOL <= 600 and 0 < RES < CAP and 2 * CAP <= POOL and 1 <= COOL <= 5
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
ks = Ks(KS_ARCH_X86, KS_MODE_32)
asm = lambda code, at: bytes(ks.asm(code, at)[0])
off = lambda va: va - 0x401000 + 0x400

pe = struct.unpack_from('<I', d, 0x3C)[0]
nsec = struct.unpack_from('<H', d, pe + 6)[0]
optsz = struct.unpack_from('<H', d, pe + 20)[0]
sh = pe + 24 + optsz
names = [bytes(d[sh + 40*i: sh + 40*i + 8]).rstrip(b'\0') for i in range(nsec)]
assert b'.mt' in names, 'needs FA_MT8'
if b'.pj' in names: sys.exit('already patched (.pj section exists)')
hdr_end = sh + 40*(nsec + 1)
first_raw = min(struct.unpack_from('<I', d, sh + 40*i + 20)[0] or 1 << 30 for i in range(nsec))
assert hdr_end <= first_raw and d[sh + 40*nsec: hdr_end] == bytes(40), 'no room for a section header'
salign = struct.unpack_from('<I', d, pe + 24 + 32)[0]
falign = struct.unpack_from('<I', d, pe + 24 + 36)[0]
VA = struct.unpack_from('<I', d, pe + 24 + 56)[0]
raw_end = max(struct.unpack_from('<I', d, sh + 40*i + 20)[0] + struct.unpack_from('<I', d, sh + 40*i + 16)[0]
              for i in range(nsec))
assert raw_end == len(d) and len(d) % falign == 0, 'unexpected data after the last section'
CODE = 0x400000 + VA                  # code at .pj + 0
TBL = CODE + 0x200                    # pool table (zero-filled virtual part)
RAW = 0x200
VSIZE = (0x200 + POOL * 10 + salign - 1) // salign * salign
OLD, OLDEND = 0x5445A0, 0x544C76
CNT = 0x58F114

cap = asm(f"""
    mov eax, dword ptr [esp + 0xc4]
    cmp eax, edx
    jne inc_it
    mov eax, {CAP}
    push edx
    mov dx, word ptr [esp + 0xd8]
    cmp dx, word ptr [0x520A1C]
    pop edx
    je have
    mov eax, {CAP - RES}
have:
    push ebx
    movsx ebx, word ptr [ecx*2 + {CNT:#x}]
    cmp ebx, eax
    pop ebx
    jge full
inc_it:
    inc word ptr [ecx*2 + {CNT:#x}]
    xor eax, eax
    ret
full:
    mov eax, 1
    ret
""", CODE)
LEAK = CODE + 0x100
leak = asm(f"""
    movzx ecx, byte ptr [esp + 0xcc]
    shr ecx, 7
    dec word ptr [ecx*2 + {CNT:#x}]
    xor ax, ax
    jmp 0x4C1104
""", LEAK)
assert len(cap) <= 0x100 and len(leak) <= 0x100
code = bytearray(RAW); code[:len(cap)] = cap; code[0x100:0x100 + len(leak)] = leak

def put(va, old_hex, new):
    o = off(va); old = bytes.fromhex(old_hex)
    assert d[o:o + len(old)] == old, (hex(va), d[o:o + len(old)].hex())
    assert len(new) <= len(old)
    d[o:o + len(old)] = new + b'\x90' * (len(old) - len(new))

# 2. cap check: 0x4C0AE1 mov eax,[esp+0xc0] .. inc word [...] (ends before push 0x64 at 0x4C0B07)
o = off(0x4C0AE1)
assert d[o:o + 7] == bytes.fromhex('8b8424c0000000') and d[off(0x4C0AEC):off(0x4C0AEC) + 9] == bytes.fromhex('66833c4d14f1580057')
blk = asm(f"""
    call {CODE:#x}
    test eax, eax
    je ok
    xor ax, ax
    jmp 0x4C1104
ok:
""", 0x4C0AE1)
assert len(blk) <= 0x4C0B07 - 0x4C0AE1
d[o:off(0x4C0B07)] = blk + b'\x90' * (0x4C0B07 - 0x4C0AE1 - len(blk))
# 3. pool-empty exit
put(0x4C0B19, '6633c0e9e3050000', asm(f'jmp {LEAK:#x}', 0x4C0B19))
# 4. reuse delay
put(0x44BAC2, '66050500', asm(f'add ax, {COOL}', 0x44BAC2))
# 1. pool table
def imm(va, old, new, ilen):
    o = off(va); k = bytes(d[o:o + ilen]).find(struct.pack('<I', old))
    assert k >= 0, (hex(va), d[o:o + ilen].hex())
    d[o + k:o + k + 4] = struct.pack('<I', new)
for va in (0x44B9C8, 0x44BA41, 0x44BAA0, 0x4C3AF3, 0x4C3D0A, 0x4C3D71, 0x4C3DDE, 0x4C5273):
    imm(va, OLD, TBL, 5)
for va in (0x44B9EE, 0x44BA6B, 0x44BAB3, 0x4C3C21, 0x4C3D69, 0x4C3DC4, 0x4C3E99, 0x4C52BA):
    imm(va, OLDEND, TBL + POOL * 10, 6)

# section .pj (RWX code + zeroed table)
struct.pack_into('<8sIIIIIIHHI', d, sh + 40*nsec, b'.pj', VSIZE, VA, RAW, len(d), 0, 0, 0, 0, 0xE0000060)
struct.pack_into('<H', d, pe + 6, nsec + 1)
struct.pack_into('<I', d, pe + 24 + 56, VA + VSIZE)
d += code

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
print(f'{dst}: pool {POOL}, cap {CAP}/side (AI {CAP - RES}), reuse {COOL} s, leak fixed, .pj at {CODE:#x}, crc {crc0:#010x} kept')
