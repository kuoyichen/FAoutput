"""FA.EXE (on top of FA_MT9): loadout screen shows at most 6 hardpoints, so planes with more weapon
hardpoints (B-17: 11, B-24: 7 shown) no longer overflow the screen (Kuoyi 2026-12-14).
usage: python fa_loadout_cap.py FA_MT9.EXE FA_LD1.EXE [MAX]      (MAX default 6)

Why (stock FA.EXE, loadout screen 0x4197D0):
- The loop 0x41A0D8..0x41A329 walks the PT hardpoints (count byte [0x50D31D]) and puts every shown one
  (all but flag 8 + non-JT default, i.e. sensors/ECM) into stack arrays: item [ebp-0x2AC4+4k] (8 dwords)
  and hardpoint [ebp-0x2C+4k] (6 dwords), k = [ebp-0x2A6C].
- k = 6 writes the hardpoint index over [ebp-0x14] = internal fuel lbs (B-24: hp 7 -> "7 lbs"),
  k >= 8 over the item count [ebp-0x2AA4], k >= 10 over saved ebp / return address (B-17 crash).
  Stock aircraft never show more than 6.
Patch: at 0x41A0F1 jump to a cave in .pj (+0x180), before a hardpoint i is put in slot k:
  - k >= MAX -> skip it (continue the loop);
  - turret hardpoint (flag 0x800, AI gunner) -> R = later hardpoints that are neither turrets nor flag-8
    (bombs, pods, tanks...); skip the turret if k + R >= MAX, so the bomb bays always get a slot;
  - else the 2 original instructions.
Stock aircraft (<= 6 shown) are never affected. Skipped hardpoints keep their PT default load (turret
guns fire as before); B-24 shows 5 turrets + bomb bay, B-17 4 turrets + 2 bomb bays.
The CRC32 of the output is forged back to the input's CRC (same filler as the earlier builds).
"""
import sys, zlib
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
src, dst = sys.argv[1], sys.argv[2]
MAX = int(sys.argv[3]) if len(sys.argv) > 3 else 6
assert src.lower() != dst.lower() and 1 <= MAX <= 6
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
ks = Ks(KS_ARCH_X86, KS_MODE_32)
asm = lambda code, at: bytes(ks.asm(code, at)[0])
off = lambda va: va - 0x401000 + 0x400
PJ_VA, PJ_RAW = 0x5C2000, 0x142600
assert d[PJ_RAW + 0x100:PJ_RAW + 0x103] == bytes.fromhex('0fb68c'), 'needs FA_MT9 (.pj section)'
CAVE = PJ_VA + 0x180
co = PJ_RAW + 0x180
if d[co:co + 0x80] != bytes(0x80): sys.exit('cave not empty (already patched?)')
o = off(0x41A0F1)
old = bytes.fromhex('8b8594d5ffff' 'c784853cd5ffffffffffff')  # mov eax,[ebp-0x2a6c]; mov [ebp+eax*4-0x2ac4],-1
assert d[o:o + len(old)] == old, d[o:o + len(old)].hex()
cave = asm(f"""
    push ecx
    push edx
    mov eax, dword ptr [ebp - 0x2a6c]
    cmp eax, {MAX}
    jge skip
    mov ecx, dword ptr [ebp - 0x2ae0]
    lea edx, [ecx + ecx*2]
    shl edx, 3
    add edx, dword ptr [0x50d31e]
    test word ptr [edx], 0x800
    je show
    xor eax, eax
    movzx ecx, byte ptr [0x50d31d]
    sub ecx, dword ptr [ebp - 0x2ae0]
    dec ecx
cnt:
    test ecx, ecx
    jle counted
    add edx, 24
    test word ptr [edx], 0x808
    jne next
    inc eax
next:
    dec ecx
    jmp cnt
counted:
    add eax, dword ptr [ebp - 0x2a6c]
    cmp eax, {MAX}
    jge skip
show:
    mov eax, dword ptr [ebp - 0x2a6c]
    mov dword ptr [ebp + eax*4 - 0x2ac4], 0xffffffff
    pop edx
    pop ecx
    jmp 0x41A102
skip:
    pop edx
    pop ecx
    jmp 0x41A0D8
""", CAVE)
assert len(cave) <= 0x80
d[co:co + len(cave)] = cave
j = asm(f'jmp {CAVE:#x}', 0x41A0F1)
d[o:o + len(old)] = j + b'\x90' * (len(old) - len(j))
# CRC filler (same place as crc_match.py): 4 zero bytes in .text slack
pos = 0x400 + 0xe7b6c + 0x10

def forge(data, pos, target):
    data = bytearray(data); data[pos:pos + 4] = b'\0\0\0\0'
    base = zlib.crc32(bytes(data)); cols = []
    for i in range(32):
        t = bytearray(data); t[pos + i // 8] ^= 1 << (i % 8); cols.append(zlib.crc32(bytes(t)) ^ base)
    basis = {}
    for i in range(32):
        v, m = cols[i], 1 << i
        for b in range(31, -1, -1):
            if not (v >> b) & 1: continue
            if b in basis: v ^= basis[b][0]; m ^= basis[b][1]
            else: basis[b] = (v, m); break
    v, m = base ^ target, 0
    for b in range(31, -1, -1):
        if (v >> b) & 1: v ^= basis[b][0]; m ^= basis[b][1]
    assert v == 0
    for i in range(32):
        if (m >> i) & 1: data[pos + i // 8] ^= 1 << (i % 8)
    return data
d = forge(d, pos, crc0)
assert zlib.crc32(d) == crc0
open(dst, 'wb').write(d)
print('ok', dst, 'crc %08x' % crc0)
