"""FA.EXE: the Nimitz JBDs get their own depth-sort entries (Kuoyi 2026-12-20: from the side the plane on the catapult
was drawn THROUGH the raised JBD; from straight behind it was fine).
Never touches the input file.
usage: python fa_jbd_sort.py IN.EXE OUT.EXE      (input: FA_HC3B = HG2 + TR4b + HC3)

FA has no depth buffer: the object pass 0x4A7A40 inserts each object as one entry (0x4D057C), the list is sorted by the
distance of the object ORIGIN (0x4D0494) and painted far to near. The JBDs were drawn inside the island object (NIMZT.SH,
origin at the island, far from the catapults), so a plane nearer than the island origin was always painted over them.
Patch: right after the stock insert (0x4A7CC1) a cave in .nz (+0x400; the section's raw size grows 0x400 -> 0x800):
  if the entry just added belongs to this object and its shape is NIMZT (texture name "_NIMZT.P" at shape+0x7E) and the
  shape holds the descriptor 'JBD1' (scanned once per loaded shape, cached at DATA+0x80):
    sets the descriptor flag (+4) -> the island's own JBD calls draw nothing (NIMZT_29+; older NIMZT have no 'JBD1');
    for each of the 4 JBDs: world = island pos + R(island hdg, pitch, roll) * plate centre (FA matrix 0x4D5E58),
    insert(MINI{k} shape, world, the island entry's angles / object index / flags / class) -> FA culls and SORTS it at
    the plate centre; then the new entry's relative position (+0x0A..+0x0E words, +0x12..+0x1A dwords) is copied from
    the island entry, so it is DRAWN at the island origin (the JBD geometry is in island-local coordinates).
  The MINI shapes run the same JLOG logic ([0x580BEC] = the island object, from the copied index).
Data: DATA+0x80 cached shape, +0x84 its descriptor (0 = none).  The CRC32 of the output is forged back to the input's."""
import sys, zlib, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
ks = Ks(KS_ARCH_X86, KS_MODE_32)
asm = lambda code, at: bytes(ks.asm('\n'.join(l.strip() for l in code.splitlines() if l.strip()), at)[0])
off = lambda va: va - 0x401000 + 0x400

pe = struct.unpack_from('<I', d, 0x3C)[0]
nsec = struct.unpack_from('<H', d, pe + 6)[0]
sh = pe + 24 + struct.unpack_from('<H', d, pe + 20)[0]
hdrs = {bytes(d[sh + 40 * i: sh + 40 * i + 8]).rstrip(b'\0'): sh + 40 * i for i in range(nsec)}
assert b'.nz' in hdrs, 'needs the .nz section (FA_TR1 or later)'
h = hdrs[b'.nz']
vs, va, rs, ro = struct.unpack_from('<IIII', d, h + 8)
assert ro + rs == len(d), '.nz must be the last section in the file'
if rs < 0x800:                                    # grow the raw data (DATA at +0x800 stays virtual / zero)
    d += bytes(0x800 - rs); rs = 0x800; struct.pack_into('<I', d, h + 16, rs)
BASE = 0x400000 + va
CAVE, CO = BASE + 0x400, ro + 0x400
DATA = BASE + 0x800 + 0x80
CS, CD = DATA, DATA + 4
if d[CO:ro + 0x800] != bytes(ro + 0x800 - CO): sys.exit('.nz+0x400 not free (already patched?)')

HOOK, BACK = 0x4A7CC1, 0x4A7CC7
assert d[off(HOOK):off(HOOK) + 6] == bytes.fromhex('66837c241200'), d[off(HOOK):off(HOOK) + 6].hex()
INSERT, MATRIX, OBJS, LISTP, LIST0 = 0x4D057C, 0x4D5E58, 0x553848, 0x518684, 0x51868C

cave = asm(f"""
    pushad
    movzx ebx, word ptr [esp + 0x32]
    test ebx, ebx
    jz done
    mov eax, dword ptr [{LISTP:#x}]
    cmp eax, {LIST0:#x}
    jbe done
    mov edi, dword ptr [eax - 4]
    cmp bx, word ptr [edi + 0x26]
    jne done
    mov ebp, dword ptr [edi + 6]
    sub ebp, 0xE
    cmp dword ptr [ebp + 0x7E], 0x4D494E5F
    jne done
    cmp dword ptr [ebp + 0x82], 0x502E545A
    jne done
    cmp ebp, dword ptr [{CS:#x}]
    je cached
    mov dword ptr [{CS:#x}], ebp
    mov dword ptr [{CD:#x}], 0
    lea ecx, [ebp + 0x80]
    lea edx, [ebp + 0x7FF0]
scan:
    cmp dword ptr [ecx], 0x3144424A
    je found
    inc ecx
    cmp ecx, edx
    jb scan
    jmp cached
found:
    mov dword ptr [{CD:#x}], ecx
cached:
    mov ebp, dword ptr [{CD:#x}]
    test ebp, ebp
    jz done
    mov byte ptr [ebp + 4], 1
    mov esi, dword ptr [ebx*4 + {OBJS:#x}]
    sub esp, 0x30
    movzx eax, word ptr [esi + 0x21]
    push eax
    movzx eax, word ptr [esi + 0x1F]
    push eax
    movzx eax, word ptr [esi + 0x1D]
    push eax
    lea eax, [esp + 12]
    push eax
    mov eax, {MATRIX:#x}
    call eax
    mov dword ptr [esp + 0x14], 0
kloop:
    mov edx, dword ptr [esp + 0x14]
    shl edx, 4
    lea edx, [ebp + edx + 8]
    movsx eax, word ptr [esp + 0]
    imul eax, dword ptr [edx + 4]
    mov ecx, eax
    movsx eax, word ptr [esp + 6]
    imul eax, dword ptr [edx + 8]
    add ecx, eax
    movsx eax, word ptr [esp + 12]
    imul eax, dword ptr [edx + 12]
    add ecx, eax
    sar ecx, 7
    add ecx, dword ptr [esi + 0x11]
    mov dword ptr [esp + 0x18], ecx
    movsx eax, word ptr [esp + 2]
    imul eax, dword ptr [edx + 4]
    mov ecx, eax
    movsx eax, word ptr [esp + 8]
    imul eax, dword ptr [edx + 8]
    add ecx, eax
    movsx eax, word ptr [esp + 14]
    imul eax, dword ptr [edx + 12]
    add ecx, eax
    sar ecx, 7
    add ecx, dword ptr [esi + 0x15]
    mov dword ptr [esp + 0x1C], ecx
    movsx eax, word ptr [esp + 4]
    imul eax, dword ptr [edx + 4]
    mov ecx, eax
    movsx eax, word ptr [esp + 10]
    imul eax, dword ptr [edx + 8]
    add ecx, eax
    movsx eax, word ptr [esp + 16]
    imul eax, dword ptr [edx + 12]
    add ecx, eax
    sar ecx, 7
    add ecx, dword ptr [esi + 0x19]
    mov dword ptr [esp + 0x20], ecx
    mov eax, dword ptr [{LISTP:#x}]
    mov dword ptr [esp + 0x24], eax
    movzx eax, word ptr [edi + 0x2E]
    push eax
    push dword ptr [edi + 0x2A]
    push dword ptr [edi + 0x26]
    movzx eax, word ptr [edi + 0x20]
    push eax
    movzx eax, word ptr [edi + 0x1E]
    push eax
    movzx eax, word ptr [edi + 0x22]
    push eax
    push dword ptr [esp + 0x38]
    push dword ptr [esp + 0x38]
    push dword ptr [esp + 0x38]
    mov eax, dword ptr [edx]
    sub eax, 0xE
    push eax
    mov eax, {INSERT:#x}
    call eax
    mov eax, dword ptr [{LISTP:#x}]
    cmp eax, dword ptr [esp + 0x24]
    je knext
    mov eax, dword ptr [eax - 4]
    mov ecx, dword ptr [edi + 0xA]
    mov dword ptr [eax + 0xA], ecx
    mov cx, word ptr [edi + 0xE]
    mov word ptr [eax + 0xE], cx
    mov ecx, dword ptr [edi + 0x12]
    mov dword ptr [eax + 0x12], ecx
    mov ecx, dword ptr [edi + 0x16]
    mov dword ptr [eax + 0x16], ecx
    mov ecx, dword ptr [edi + 0x1A]
    mov dword ptr [eax + 0x1A], ecx
knext:
    inc dword ptr [esp + 0x14]
    cmp dword ptr [esp + 0x14], 4
    jb kloop
    add esp, 0x30
done:
    popad
    cmp word ptr [esp + 0x12], 0
    jmp {BACK:#x}
""", CAVE)
assert CO + len(cave) <= ro + 0x800, len(cave)
d[CO:CO + len(cave)] = cave
d[off(HOOK):off(HOOK) + 6] = b'\xe9' + struct.pack('<i', CAVE - (HOOK + 5)) + b'\x90'

pos = 0x400 + 0xe7b6c + 0x10                  # CRC filler after .text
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
print(f'{dst}: JBD sort cave {CAVE:#x} ({len(cave)} B), data {DATA:#x}, crc {crc0:#010x} kept')
