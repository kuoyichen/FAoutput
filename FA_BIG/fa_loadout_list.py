"""FA.EXE (on top of FA_LD1): loadout screen store list 250 -> 500 files (Kuoyi 2026-12-14).
usage: python fa_loadout_list.py FA_LD1.EXE FA_LD2.EXE [MAX]      (MAX default 500, <= 512)

Why (stock FA.EXE, loadout screen 0x4197D0):
- The list of stores you can drag onto a hardpoint is every *.JT, *.SEE, *.GAS, *.ECM (cwd/LIBs, then
  types\\) found by 0x4A5540(prefix, ext, buf, &count, 250).  buf = 250 x 13-byte names allocated at
  0x419947 (mov ecx,0xcb2), count [ebp-0x2B2C].  Once 250 names are in, nothing more is added.
  JKP601 + factory already hold 238 JT/SEE; with 34 WWII gun/rocket JTs no .GAS (drop tank) or .ECM
  ever gets into the list, so tanks can't be loaded on any aircraft.
- Four stack arrays are indexed by store number and sized for 250 dwords:
  [ebp-0x2F1C] (per-store flag), [ebp-0x330C] (typedef ptr), [ebp-0x3704] and [ebp-0x2A04]
  (the two filtered/sorted index lists, also passed by pointer to the sort 0x41C700).
Patch:
  - buffer size 0xcb2 -> MAX*13, the 8 push 250 -> MAX;
  - the 4 arrays move to static memory past the end of the .pj section (virtual size 0x1000 -> 0x3000,
    arrays at 0x5C3000.., zero-filled, no file growth; .pj+0x200 is the projectile pool, keep out): every [ebp+r*4-X] -> [r*4+ABS] and lea r,[ebp-X] -> mov r,ABS,
    same instruction lengths.  The loadout screen is not re-entrant, so static arrays are safe.
The CRC32 of the output is forged back to the input's CRC (same filler as the earlier builds).
"""
import sys, zlib, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
src, dst = sys.argv[1], sys.argv[2]
MAX = int(sys.argv[3]) if len(sys.argv) > 3 else 500
assert src.lower() != dst.lower() and 250 <= MAX <= 512
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
ks = Ks(KS_ARCH_X86, KS_MODE_32)
asm = lambda code, at: bytes(ks.asm(code, at)[0])
off = lambda va: va - 0x401000 + 0x400
# FA_LD1 check: loadout cap jmp at 0x41A0F1
assert d[off(0x41A0F1)] == 0xE9, 'needs FA_LD1 (fa_loadout_cap.py)'

# .pj section header: grow virtual size
pe = struct.unpack_from('<I', d, 0x3C)[0]
nsec = struct.unpack_from('<H', d, pe + 6)[0]
sec0 = pe + 24 + struct.unpack_from('<H', d, pe + 20)[0]
for i in range(nsec):
    h = sec0 + 40 * i
    if d[h:h + 8].rstrip(b'\0') == b'.pj':
        va = struct.unpack_from('<I', d, h + 12)[0]
        assert va == 0x1C2000 and struct.unpack_from('<I', d, h + 8)[0] == 0x1000, 'unexpected .pj'
        struct.pack_into('<I', d, h + 8, 0x3000)
        assert i == nsec - 1
assert struct.unpack_from('<I', d, pe + 24 + 56)[0] == 0x1C3000
struct.pack_into('<I', d, pe + 24 + 56, 0x1C5000)  # SizeOfImage

# 512 dwords each, in the NEW virtual space 0x5C3000..0x5C5000.  NOT inside the old .pj 0x1000: .pj+0x200..
# 0x5C2FAC is the projectile pool of fa_projectile_slots.py (FA_LD2_1 put the arrays there -> crash 0x4628C6).
ARR = {0x2F1C: 0x5C3000, 0x330C: 0x5C3800, 0x3704: 0x5C4000, 0x2A04: 0x5C4800}

def patch(va, old_asm, new_asm):
    o = off(va); old = asm(old_asm, va); new = asm(new_asm, va)
    assert d[o:o + len(old)] == old, (hex(va), old_asm, d[o:o + len(old)].hex(), old.hex())
    assert len(new) <= len(old), (hex(va), new_asm)
    d[o:o + len(old)] = new + b'\x90' * (len(old) - len(new))

patch(0x419947, 'mov ecx, 0xcb2', f'mov ecx, {MAX * 13:#x}')
for va in (0x419b01, 0x419b29, 0x419b51, 0x419b79, 0x419ba1, 0x419bcc, 0x419bf7, 0x419c22):
    patch(va, 'push 0xfa', f'push {MAX:#x}')

# [ebp + r*4 - X] accesses
ACC = [
    (0x419c93, 'mov dword ptr [{m}], 0', 'eax', 0x2F1C),
    (0x419ed1, 'mov dword ptr [{m}], eax', 'ecx', 0x3704),
    (0x419eef, 'mov dword ptr [{m}], eax', 'ecx', 0x2A04),
    (0x419f30, 'mov dword ptr [{m}], eax', 'ecx', 0x2A04),
    (0x419f58, 'mov dword ptr [{m}], eax', 'ecx', 0x330C),
    (0x419fb8, 'mov dword ptr [{m}], eax', 'ecx', 0x2F1C),
    (0x419fc5, 'cmp dword ptr [{m}], 0', 'eax', 0x2F1C),
    (0x419fe8, 'mov dword ptr [{m}], eax', 'ecx', 0x2F1C),
    (0x41a1a2, 'mov eax, dword ptr [{m}]', 'eax', 0x3704),
    (0x41a1af, 'cmp dword ptr [{m}], ecx', 'eax', 0x330C),
    (0x41a1c2, 'mov eax, dword ptr [{m}]', 'eax', 0x3704),
    (0x41a20b, 'mov eax, dword ptr [{m}]', 'eax', 0x2A04),
    (0x41a218, 'cmp dword ptr [{m}], ecx', 'eax', 0x330C),
    (0x41a22b, 'mov eax, dword ptr [{m}]', 'eax', 0x2A04),
    (0x41a537, 'mov eax, dword ptr [{m}]', 'eax', 0x2F1C),
    (0x41a88a, 'mov eax, dword ptr [{m}]', 'eax', 0x2F1C),
    (0x41b7ee, 'mov eax, dword ptr [{m}]', 'eax', 0x330C),
    (0x41ba3d, 'cmp dword ptr [{m}], 0', 'eax', 0x2F1C),
    (0x41ba6e, 'mov eax, dword ptr [{m}]', 'eax', 0x2F1C),
]
for va, tmpl, r, x in ACC:
    patch(va, tmpl.format(m=f'ebp + {r}*4 - {x:#x}'), tmpl.format(m=f'{r}*4 + {ARR[x]:#x}'))
for va, r, x in ((0x41a02b, 'eax', 0x3704), (0x41a048, 'eax', 0x2A04), (0x41a06e, 'ecx', 0x3704),
                 (0x41a08d, 'ecx', 0x2A04), (0x41b15d, 'eax', 0x3704), (0x41b1b4, 'eax', 0x2A04)):
    patch(va, f'lea {r}, [ebp - {x:#x}]', f'mov {r}, {ARR[x]:#x}')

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
print('ok', dst, 'max', MAX, 'crc %08x' % crc0)
