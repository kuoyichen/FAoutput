"""FA.EXE (on top of FA_MT7): aircraft gunners - SECONDARY hardpoints of planes pick and fire at their own
targets, like ship turrets (Kuoyi 2026-12-10, B-17 turrets).  Never touches the input file.
usage: python fa_plane_gunners.py FA_MT7.EXE OUT.EXE

Why: the per-hardpoint secondary loop (state machine 0x4C4700(0, ...), with MT7's target spreading) is only
run by _GVProc msg 5 (0x47390F..0x47398A, ships / ground vehicles).  Aircraft fire only the selected weapon at
the main target (0x417027 -> 0x4C2170), so PT primary/secondary flags did nothing for bomber gunners.
Fix: the plane per-object proc 0x462E70 joins player / AI paths at 0x463036 (`mov al, [0x50CE80]`, 5 bytes).
That instruction becomes `call PG` (.mt + 0x280):
    PG: local object only (owner [0x50CE90]&0x7F == [0x4EB608] or [0x50D271]&8, the same test as 0x462F80),
        then the copy of the GV loop: every SECONDARY hardpoint (flag 2) runs 0x4C4700(0, ...) with its own
        target / timers (entry +0xA/+0xB/+0xD/+0xF); hold-fire flag 0x2000 in [0x50CE81] clears them;
        then the replaced `mov al, [0x50CE80]`, ret.
Ships and ground vehicles run exactly the same code as in MT7 (nothing of theirs is changed).
PT side: the gun hardpoints that should act as gunners need the secondary flag (e.g. $808 -> $80a).
The CRC32 of the output is forged back to the input's CRC.
"""
import sys, zlib, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
ks = Ks(KS_ARCH_X86, KS_MODE_32)
asm = lambda code, at: bytes(ks.asm(code, at)[0])
off = lambda va: va - 0x401000 + 0x400

pe = struct.unpack_from('<I', d, 0x3C)[0]
nsec = struct.unpack_from('<H', d, pe + 6)[0]
optsz = struct.unpack_from('<H', d, pe + 20)[0]
sh = pe + 24 + optsz
secs = {bytes(d[sh + 40*i: sh + 40*i + 8]).rstrip(b'\0'): struct.unpack_from('<IIII', d, sh + 40*i + 8) for i in range(nsec)}
assert b'.mt' in secs, 'needs FA_MT7 (.mt section)'
vs, va, rs, ro = secs[b'.mt']
PG = 0x400000 + va + 0x280
assert d[ro + 0x280: ro + 0x400] == bytes(0x180), 'cave .mt+0x280 not free (already patched?)'

pg = asm(f"""
    pushad
    movzx eax, byte ptr [0x50CE90]
    and eax, 0x7F
    cmp eax, dword ptr [0x4EB608]
    je go
    test byte ptr [0x50D271], 8
    je skip
go:
    sub esp, 0x20
    mov esi, 0xffffffff
    mov edi, 0x2000
    mov dword ptr [esp + 0x18], 0x7fffffff
    xor ebx, ebx
next:
    lea eax, [esp + 0x18]
    push 0xff
    push 7
    push eax
    call 0x452F80
    mov word ptr [esp + 0xc], ax
    cmp ax, si
    je done
    lea eax, [esp + 0x14]
    lea ecx, [esp + 0x10]
    movsx edx, word ptr [esp + 0xc]
    push eax
    push ecx
    push edx
    call 0x452770
    mov ecx, dword ptr [esp + 0x14]
    test byte ptr [ecx], 2
    je next
    test dword ptr [0x50CE81], edi
    mov eax, dword ptr [esp + 0x10]
    je fire
    mov word ptr [eax + 0xf], bx
    mov eax, dword ptr [esp + 0x10]
    mov byte ptr [eax + 0xa], bl
    jmp next
fire:
    add eax, 0xf
    lea ecx, [esp + 0xc]
    push eax
    mov eax, dword ptr [esp + 0x14]
    add eax, 0xd
    push eax
    mov eax, dword ptr [esp + 0x18]
    add eax, 0xb
    push eax
    mov eax, dword ptr [esp + 0x1c]
    add eax, 0xa
    push eax
    push ecx
    push ebx
    call 0x4C4700
    jmp next
done:
    add esp, 0x20
skip:
    popad
    mov al, byte ptr [0x50CE80]
    ret
""", PG)
assert len(pg) <= 0x180, len(pg)
d[ro + 0x280: ro + 0x280 + len(pg)] = pg

o = off(0x463036)
assert d[o:o + 5] == bytes.fromhex('a080ce5000'), d[o:o + 5].hex()
d[o:o + 5] = asm(f'call {PG:#x}', 0x463036)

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
print(f'{dst}: plane gunners ({len(pg)} B at {PG:#x}), crc {crc0:#010x} kept')
