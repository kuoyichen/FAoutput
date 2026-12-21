"""CV2 (NIMZ_36/37, 2026-12-21): our Nimitz-class carriers are their own ships (cvnNN.NT) and keep the Nimitz attachments.

Kuoyi keeps the stock Nimitz (nimz.NT, really CVN-69), so our ship is CVN68 (CVN68.NT, cvn68.SH, island cvn68t.SH via
~CVN68T.OT), and later CVN69..CVN83 follow the same pattern. FA.EXE spawns the carrier attachments only for the NT
named nimz.NT: 0x4BDCF1 does stricmp(current object's NT name, "nimz.NT") and, unless the mode is 3/0xC, walks the
name list at 0x50CBD0 (catguy.NT, mule_a/b/c.NT, ~nimzt.OT; offsets 0x50CBE8, headings 0x50CC08) and places each one.

Patch: 0x4BDCF1 -> jmp cave A (.mt+0x3A8, 88 B free after the HG helpers):
  name == "nimz.NT"               -> island ~nimzt.OT
  name starts with "cvn" (any case) -> island "~CVN" + name[3..4] + "T.OT" (cave B at .mt+0x1B8 copies the 2 digits)
  else skip (jmp 0x4BDE2E).
The loop reads a copy of the list at .nz+0x148 (LIST, entry 4 = island name set by the cave): 0x4BDD33 mov eax,[LIST],
0x4BDD40 mov ebp,LIST. Island name buffer "~CVN68T.OT" at .nz+0x160. Offsets/headings as stock (Nimitz island spot).
So every cvnNN.NT needs its own ~CVNNNT.OT. Apply last (after fa_cat_snap.py). File CRC kept.
CV3 (NIMZ_45, Kuoyi: "a block fell into the sea at the port quarter"): stock mule_c offset (-387, 0, -729) F2 = x -96.75 vu
lies off our narrower deck. cvnNN ships read their own offsets table OFS (.nz+0x3E2, 5 x 6 B: catguy, mule_a/b/c,
island; mule_c moved inboard by the island): 0x4BDD45 mov ebx,0x50CBEC -> mov ebx,[ebp+0x24] (ebp = LIST, LIST+0x24 =
table pointer + 4); cave A stores the stock 0x50CBEC there, cave B (cvn only) stores OFS+4. Stock nimz.NT unchanged.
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
LIST = 0x400000 + nva + 0x148; S_OT = LIST + 0x18; PTR = LIST + 0x24
OFS = 0x400000 + nva + 0x3E2
# F2 units (x, y, fwd) = vu x4. CV4 (NIMZ_47, Kuoyi's marked screenshots 2026-12-21): all three tractors moved
MULE_A = (148, 0, -584)                      # vu (37, -146): at the nose of the F-14 on spot 0x20, aft end of the island
MULE_B = (216, 0, -24)                       # vu (54, -6): forward of elevator 2, inboard of spot 0x1B
MULE_C = (232, 0, 704)                       # vu (58, 176): bow, ahead of the F-14 on spot 0x19, off the starboard cat track (inside the x+-62 deck box)
CAVE = 0x400000 + mva + 0x3A8; CAVB = 0x400000 + mva + 0x1B8
assert d[off(HOOK):off(HOOK) + 5] == bytes.fromhex('6878ee4e00'), 'name test not stock'
assert d[off(0x4BDD33):off(0x4BDD33) + 5] == bytes.fromhex('a1d0cb5000') and d[off(0x4BDD40):off(0x4BDD40) + 5] == bytes.fromhex('bdd0cb5000')
assert d[nro + 0x146:nro + 0x180] == bytes(0x3A), '.nz+0x146 not free'
assert d[mro + 0x1B8:mro + 0x1F0] == bytes(0x38), '.mt+0x1B8 not free'   # .mt+0x1F0.. = MT data
assert d[mro + 0x3A8:mro + 0x400] == bytes(0x58), '.mt+0x3A8 not free'
assert d[nro + 0x3E2:nro + 0x400] == bytes(0x1E), '.nz+0x3E2 not free'
assert d[off(0x4BDD45):off(0x4BDD45) + 5] == bytes.fromhex('bbeccb5000')
data = struct.pack('<6I', 0x50CA68, 0x50CA5C, 0x50CA50, 0x50CA44, 0x50CA38, 0) + b'~CVN68T.OT\0'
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
    mov dword ptr [{PTR:#x}], 0x50CBEC
    mov ecx, 0x50CA38
    je l_go
    mov eax, dword ptr [esp]
    mov ecx, {S_OT:#x}
    jmp {CAVB:#x}
l_go:
    mov dword ptr [{LIST + 16:#x}], ecx
    pop eax
    jmp {OK:#x}
l_no:
    pop eax
    jmp {SKIP:#x}
"""
ca = ks.asm('\n'.join(l.strip() for l in asm.splitlines() if l.strip()), CAVE)[0]
cave = bytes(ca)
import capstone                                  # label addresses inside cave A
ins = list(capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32).disasm(cave, CAVE))
GO = next(i.address for i in ins if i.mnemonic == 'mov' and i.op_str.startswith('dword ptr [0x') and i.op_str.endswith('ecx'))
NO = [i.address for i in ins if i.mnemonic == 'pop'][-1]
asmb = f"""
    mov edx, dword ptr [eax]
    shl edx, 8
    or edx, 0x20202000
    cmp edx, 0x6E766300
    jne {NO:#x}
    mov dx, word ptr [eax+3]
    mov word ptr [{S_OT + 4:#x}], dx
    mov dword ptr [{PTR:#x}], {OFS + 4:#x}
    jmp {GO:#x}
"""
caveb = bytes(ks.asm('\n'.join(l.strip() for l in asmb.splitlines() if l.strip()), CAVB)[0])
assert len(caveb) <= 0x38, len(caveb)
d[mro + 0x1B8:mro + 0x1B8 + len(caveb)] = caveb
assert len(cave) <= 0x58, len(cave)
d[mro + 0x3A8:mro + 0x3A8 + len(cave)] = cave
d[nro + 0x148:nro + 0x148 + len(data)] = data
def vfile(v):                                    # any section VA -> file offset
    for h in hdrs.values():
        vs_, va_, rs_, ro_ = struct.unpack_from('<IIII', d, h + 8)
        if va_ <= v - 0x400000 < va_ + rs_: return ro_ + v - 0x400000 - va_
tab = bytearray(d[vfile(0x50CBE8):vfile(0x50CBE8) + 30])
assert [struct.unpack_from('<3h', tab, o) for o in (6, 12, 18)] == [(292, 0, -408), (205, 0, -158), (-387, 0, -729)], 'stock mule offsets'
for o, v in ((6, MULE_A), (12, MULE_B), (18, MULE_C)): struct.pack_into('<3h', tab, o, *v)
d[nro + 0x3E2:nro + 0x400] = tab
d[off(0x4BDD45):off(0x4BDD45) + 5] = bytes.fromhex('8b5d246690')   # mov ebx,[ebp+0x24]; nop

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
print(f'{dst}: CV5 caves {CAVE:#x} ({len(cave)} B) + {CAVB:#x} ({len(caveb)} B), list {LIST:#x}, crc {crc0:#010x} kept')
