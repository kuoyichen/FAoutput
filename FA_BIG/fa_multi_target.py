"""FA.EXE: secondary weapons (turrets / gunners) pick their own targets (Kuoyi 2026-12-09).
Never touches the input file.   usage: python fa_multi_target.py FA.EXE OUT.EXE

How FA aims weapons (msg 5 of _GVProc, 0x4736F0; same code for aircraft gunners):
  - the main weapon fires at the unit's main target (word 0x50CF6E);
  - every SECONDARY hardpoint (NT/PT hardpoint flag bit 2, e.g. $a) runs its own
    aim/fire state machine 0x4C4700(0, ...) with its own target word (entry +0xF; +0xD is its retarget time;
    entry i = 0x50CE80 + [0x50CF94] + i*0x11, count byte [0x50D31D]).
  - a secondary hardpoint with no target searches with 0x4C4100 (call at 0x4C49CD). That
    search returns the unit's MAIN target whenever it is valid and within 20000 ft, so every
    turret ends up on the same target until it dies.
Fix (code in a new PE section ".mt", RWX, appended at the end of the file):
  1. 0x4C49CD: secondary hardpoints (arg0 == 0) skip that shortcut and run the full search
     (0x4C4182; it saves/restores the main target itself). Main weapons are unchanged.
  2. 0x4C4686 (full-search scorer 0x4C4390, best score 0x58F0F8): while a secondary is
     searching, a candidate that is the unit's main target or already the target of another
     hardpoint of this unit (entry +0xF) gets +0x02000000 (~131,000 ft) on its score for EACH
     hardpoint already on it (main weapon counts as one; at most 16), and a candidate that is
     not an air target gets +0x30000000 (see 5), so turrets share the aircraft in reach evenly
     (MT4 log: the leftovers all doubled up on the nearest one) and only then go for
     ground/sea targets. (MT2 had only a flat taken-penalty, so turrets spread onto runways and
     cities.) When there is only one enemy they all still shoot at it.
  5. Weapon fit (same test as FA's weapon picker 0x4C52D0): a candidate whose typedef +0xD
     has bits 0xC000 (air target) needs weapon PROJ flag 0x10000, any other target needs
     0x20000; candidates the turret's weapon cannot attack are skipped. The +0x30000000
     ground penalty applies only to weapons that can hit BOTH, so AA guns stay on aircraft
     while ship-only weapons (Harpoon, big guns) spread over ships (e.g. Iowa vs destroyers).
  4. Range: a candidate farther than the searching hardpoint's weapon Targeting max range
     (JT PROJ22, typedef +0xD7, 24.8 ft; 0 = no limit) is skipped (-> 0x4C46B4), and the
     0x4C4100 fallback (main target) is only kept when it is within that range too, so a
     turret does not sit on a target it cannot reach (MT5 log: 40mm on aircraft 33-50k ft out).
  6. 0x4C4774 (every run of a hardpoint's aim state machine 0x4C4700, after its held target
     passed the alive check): for a SECONDARY hardpoint whose held target is now farther than
     its weapon's Targeting max range, the target is dropped (-> 0x4C4788, state 0), so the
     turret searches again this run and picks something in reach.
  3. 0x4C45BD: the scorer takes a candidate at once, without a score, when it is the unit's
     ORDERED target (0x4644F0, e.g. the mission's attack order; flag 0x546B98) or attacks
     what the unit protects (0x546B8C). While a secondary searches, that shortcut is skipped
     so the penalties above apply (MT3's log: every turret drifted back to the ordered
     target this way). Main weapons still use it. If the full
     search finds nothing (e.g. a Defend-only unit), the old 0x4C4100 result (the main
     target) is used, as before.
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

# ---- new section header
pe = struct.unpack_from('<I', d, 0x3C)[0]
nsec = struct.unpack_from('<H', d, pe + 6)[0]
optsz = struct.unpack_from('<H', d, pe + 20)[0]
sh = pe + 24 + optsz
names = [bytes(d[sh + 40*i: sh + 40*i + 8]).rstrip(b'\0') for i in range(nsec)]
if b'.mt' in names: sys.exit('already patched (.mt section exists)')
last = sh + 40*(nsec - 1)
lva, lvs = struct.unpack_from('<II', d, last + 8)
hdr_end = sh + 40*(nsec + 1)
first_raw = min(struct.unpack_from('<I', d, sh + 40*i + 20)[0] or 1 << 30 for i in range(nsec))
assert hdr_end <= first_raw and d[sh + 40*nsec: hdr_end] == bytes(40), 'no room for a section header'
salign, falign = struct.unpack_from('<II', d, pe + 24 + 32)
VA = (max(lva + lvs, struct.unpack_from('<I', d, pe + 24 + 56)[0]) + salign - 1) // salign * salign
BASE = 0x400000 + VA
raw = (len(d) + falign - 1) // falign * falign
d += bytes(raw - len(d))
RAWSZ = 0x400
MT_ON, MT_MAIN, MT_HP = BASE + 0x1F0, BASE + 0x1F4, BASE + 0x1F8
W, FULL, PEN, BYP, HOLD = BASE, BASE + 0xA0, BASE + 0xC0, BASE + 0x1A0, BASE + 0x200

w = asm(f"""
    cmp byte ptr [esp + 0x40], 0
    jne 0x4C4100
    mov word ptr [{MT_HP:#x}], bp
    mov ax, word ptr [0x50CF6E]
    mov word ptr [{MT_MAIN:#x}], ax
    mov byte ptr [{MT_ON:#x}], 1
    call {FULL:#x}
    mov byte ptr [{MT_ON:#x}], 0
    test ax, ax
    je fallback
    ret
fallback:
    call 0x4C4100
    test ax, ax
    je out
    push ecx
    push edx
    push ebx
    push edi
    movzx ebx, ax
    push ebx
    mov ecx, dword ptr [ebx*4 + 0x553848]
    add ecx, 0x11
    push ecx
    push 0x50CE91
    call 0x4C66CC
    mov ebx, eax
    movzx ecx, word ptr [{MT_HP:#x}]
    mov edx, ecx
    shl ecx, 4
    add ecx, edx
    add ecx, dword ptr [0x50CF94]
    mov ecx, dword ptr [ecx + 0x50CE80]
    test ecx, ecx
    je keep
    mov ecx, dword ptr [ecx + 0xD7]
    test ecx, ecx
    jle keep
    cmp ebx, ecx
    jle keep
    pop eax
    xor eax, eax
    jmp fin
keep:
    pop eax
fin:
    pop edi
    pop ebx
    pop edx
    pop ecx
out:
    ret
""", W)
full = asm("""
    sub esp, 8
    push esi
    push edi
    jmp 0x4C4182
""", FULL)
pen = asm(f"""
    cmp byte ptr [{MT_ON:#x}], 0
    je done
    push ecx
    push edx
    movzx ecx, word ptr [{MT_HP:#x}]
    mov edx, ecx
    shl ecx, 4
    add ecx, edx
    add ecx, dword ptr [0x50CF94]
    mov edx, dword ptr [ecx + 0x50CE80]
    test edx, edx
    je air
    mov ecx, dword ptr [edx + 0xD7]
    test ecx, ecx
    jle rng_ok
    cmp dword ptr [esp + 0x1C], ecx
    jg skip
rng_ok:
    mov ecx, dword ptr [edi + 5]
    test word ptr [ecx + 0xD], 0xC000
    je gnd
    test dword ptr [edx + 0xA6], 0x10000
    je skip
    jmp air
gnd:
    test dword ptr [edx + 0xA6], 0x20000
    je skip
    test dword ptr [edx + 0xA6], 0x10000
    je air
    add esi, 0x30000000
    jmp air
skip:
    pop edx
    pop ecx
    jmp 0x4C46B4
air:
    cmp bp, word ptr [{MT_MAIN:#x}]
    jne nomain
    add esi, 0x02000000
nomain:
    movzx ecx, byte ptr [0x50D31D]
    cmp ecx, 15
    jbe cnt_ok
    mov ecx, 15
cnt_ok:
    mov edx, dword ptr [0x50CF94]
    add edx, 0x50CE8F
lp:
    dec ecx
    js clean
    cmp bp, word ptr [edx]
    jne nx
    add esi, 0x02000000
nx:
    add edx, 0x11
    jmp lp
clean:
    pop edx
    pop ecx
done:
    mov eax, dword ptr [0x58F0F8]
    jmp 0x4C468B
""", PEN)
byp = asm(f"""
    cmp byte ptr [{MT_ON:#x}], 0
    jne 0x4C45D7
    mov al, byte ptr [0x546B98]
    jmp 0x4C45C2
""", BYP)
hold = asm(f"""
    cmp byte ptr [esp + 0x3C], 0
    jne orig
    push ecx
    push edx
    movzx ecx, bp
    mov edx, ecx
    shl ecx, 4
    add ecx, edx
    add ecx, dword ptr [0x50CF94]
    mov edx, dword ptr [ecx + 0x50CE80]
    test edx, edx
    je ok
    mov edx, dword ptr [edx + 0xD7]
    test edx, edx
    jle ok
    push edx
    lea ecx, [esi + 0x11]
    push ecx
    push 0x50CE91
    call 0x4C66CC
    pop edx
    cmp eax, edx
    jle ok
    pop edx
    pop ecx
    jmp 0x4C4788
ok:
    pop edx
    pop ecx
orig:
    mov al, byte ptr [esi]
    cmp al, 2
    je 0x4C477E
    jmp 0x4C477A
""", HOLD)
assert len(hold) <= 0x100, len(hold)
assert len(w) <= 0xA0 and len(full) <= 0x20 and len(pen) <= 0x1A0 - 0xC0 and len(byp) <= 0x1F0 - 0x1A0, (len(w), len(full), len(pen), len(byp))
sec = bytearray(RAWSZ)
sec[0:len(w)] = w; sec[0xA0:0xA0+len(full)] = full; sec[0xC0:0xC0+len(pen)] = pen; sec[0x1A0:0x1A0+len(byp)] = byp; sec[0x200:0x200+len(hold)] = hold
d += sec
struct.pack_into('<8sIIIIIIHHI', d, sh + 40*nsec, b'.mt', 0x1000, VA, RAWSZ, raw, 0, 0, 0, 0, 0xE0000020)
struct.pack_into('<H', d, pe + 6, nsec + 1)
struct.pack_into('<I', d, pe + 24 + 56, VA + salign)          # SizeOfImage

def put(va, old, new):
    o = off(va); old = bytes.fromhex(old)
    assert d[o:o+len(old)] == old, (hex(va), d[o:o+len(old)].hex())
    assert len(new) == len(old)
    d[o:o+len(new)] = new
put(0x4C49CD, 'e82ef7ffff', asm(f'call {W:#x}', 0x4C49CD))
put(0x4C4686, 'a1f8f05800', asm(f'jmp {PEN:#x}', 0x4C4686))
put(0x4C45BD, 'a0986b5400', asm(f'jmp {BYP:#x}', 0x4C45BD))
put(0x4C4774, '8a063c027404', asm(f'jmp {HOLD:#x}', 0x4C4774) + b'\x90')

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
print(f'{dst}: secondary weapons pick their own targets (.mt at {BASE:#x}), crc {crc0:#010x} kept')
