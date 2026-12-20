"""CV1 (NIMZ_36, 2026-12-21): the overhauled Nimitz is its own ship, CVN68.NT, and keeps the Nimitz attachments.

Kuoyi keeps the stock Nimitz (nimz.NT, really CVN-69) in the game, so our ship was renamed CVN68 (CVN68.NT, cvn68.SH,
island cvn68t.SH via ~CVN68T.OT). FA.EXE spawns the carrier attachments only for the NT named nimz.NT: 0x4BDCF1 does
stricmp(current object's NT name, "nimz.NT") and, unless the mode is 3/0xC, walks the name list at 0x50CBD0
(catguy.NT, mule_a/b/c.NT, ~nimzt.OT; offsets 0x50CBE8, headings 0x50CC08) and places each one on the ship.

Patch: 0x4BDCF1 (the 0x26-byte name test) -> jmp to a cave in .mt+0x3A8 (88 B free after the HG helpers):
  name == "nimz.NT"  -> island ~nimzt.OT;  name == "cvn68.NT" -> island ~CVN68T.OT;  else skip (jmp 0x4BDE2E).
The loop reads a copy of the list in .nz+0x148 (LIST, entry 4 = island name set by the cave): 0x4BDD33 mov eax,[LIST],
0x4BDD40 mov ebp,LIST. Strings "cvn68.NT" / "~CVN68T.OT" at .nz+0x160. Everything else (offsets, headings) as stock.
Apply last (after fa_cat_snap.py). File CRC kept like the other FA_BIG patches.
Usage: python3 fa_cvn68_attach.py IN.EXE OUT.EXE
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
sec = lambda n: struct.unpack_from('<IIII', d, hdrs[n] + 8)          # vs, va, rs, ro
_, nva, nrs, nro = sec(b'.nz'); _, mva, mrs, mro = sec(b'.mt')
off = lambda v: v - 0x401000 + 0x400
HOOK, OK, SKIP = 0x4BDCF1, 0x4BDD17, 0x4BDE2E
STRICMP, NTNAME = 0x4D9660, 0x412030
LIST = 0x400000 + nva + 0x148; S_NT = LIST + 0x18; S_OT = S_NT + 9
CAVE = 0x400000 + mva + 0x3A8
assert d[off(HOOK):off(HOOK) + 5] == bytes.fromhex('6878ee4e00'), 'name test not stock'
assert d[off(0x4BDD33):off(0x4BDD33) + 5] == bytes.fromhex('a1d0cb5000') and d[off(0x4BDD40):off(0x4BDD40) + 5] == bytes.fromhex('bdd0cb5000')
assert d[nro + 0x146:nro + 0x180] == bytes(0x3A), '.nz+0x146 not free'
assert d[mro + 0x3A8:mro + 0x400] == bytes(0x58), '.mt+0x3A8 not free'
data = struct.pack('<6I', 0x50CA68, 0x50CA5C, 0x50CA50, 0x50CA44, 0x50CA38, 0) + b'cvn68.NT\0' + b'~CVN68T.OT\0'
assert len(data) <= 0x38
ks = Ks(KS_ARCH_X86, KS_MODE_32)
asm = f"""
    mov edx, 2
    mov ecx, dword ptr [0x50D26D]
    call {NTNAME:#x}
    push eax
    push 0x4EEE78
    push eax
    call {STRICMP:#x}
    add esp, 8
    test eax, eax
    mov ecx, 0x50CA38
    je l_go
    push {S_NT:#x}
    push dword ptr [esp+4]
    call {STRICMP:#x}
    add esp, 8
    test eax, eax
    mov ecx, {S_OT:#x}
    jne l_no
l_go:
    mov dword ptr [{LIST + 16:#x}], ecx
    pop eax
    jmp {OK:#x}
l_no:
    pop eax
    jmp {SKIP:#x}
"""
cave = bytes(ks.asm('\n'.join(l.strip() for l in asm.splitlines() if l.strip()), CAVE)[0])
assert len(cave) <= 0x58, len(cave)
d[mro + 0x3A8:mro + 0x3A8 + len(cave)] = cave
d[nro + 0x148:nro + 0x148 + len(data)] = data
d[off(HOOK):off(HOOK) + 5] = b'\xe9' + struct.pack('<i', CAVE - (HOOK + 5))
d[off(0x4BDD33) + 1:off(0x4BDD33) + 5] = struct.pack('<I', LIST)
d[off(0x4BDD40) + 1:off(0x4BDD40) + 5] = struct.pack('<I', LIST)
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
print(f'{dst}: CV1 cave {CAVE:#x} ({len(cave)} B), list {LIST:#x}, crc {crc0:#010x} kept')
