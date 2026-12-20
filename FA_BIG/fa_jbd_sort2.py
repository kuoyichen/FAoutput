"""FA.EXE JB2: the Nimitz JBDs get their own depth-sort entries WITHOUT changing NIMZT.SH (Kuoyi 2026-12-20: from
the side the plane on the catapult is drawn through the raised JBD; NIMZT_29, which carried its own JBD shapes, hung FA).
Never touches the input file.
usage: python fa_jbd_sort2.py IN.EXE OUT.EXE      (input: FA_HG4 = HG4 + TR4b + HC3, or FA_HC3B)

FA has no depth buffer: objects are sorted by the distance of their origin (0x4D0494) and painted far to near. The JBDs
are drawn inside the island object NIMZT (origin far from the catapults), so a nearer plane always covers them.
Patch: after the stock insert (0x4A7CC1) a cave (.nz+0x400; the raw data grows 0x400 -> 0x800):
  if the entry just added is this object's and its shape is a CVN island (texture name "_CVNnnT.PIC": "T.PI" at shape+0x84; was "ZT.P" at +0x82 for NIMZT before NIMZ_36):
    once per loaded shape: find the island's JBD call for catapult 0 (F0 00 51 B9 00000000 B8 LOG FF D0 59 50 68
    THUNK C3, relocated by FA) and build 4 small shapes in .nz DATA (+0x100 = .nz+0x900, 64 B each): the island's
    14-byte header (bias 0, radius 16), its E2 texture op, a copy of that call with ecx = k, end. They run the
    island's own JBD logic and pose blocks.
    every frame: for each JBD, world = island pos + R(island hdg/pitch/roll) * plate centre (FA matrix 0x4D5E58),
    insert(small shape k, world, island angles / index / flags / class) -> FA culls and SORTS it at the plate; then the
    entry's relative position (+0x0A..+0x0E, +0x12..+0x1A) is copied from the island entry -> drawn at the island
    origin (the pose blocks are in island-local coordinates).
  The island still draws its own JBD copy first (painted before nearer objects); the sorted copy paints over it in
  the right order. Plate centres (island-local F2 x, up, fwd) come from tools/shgen/cvn/nimzt_build.jbd_key_point.
Data: .nz DATA+0xC0 cached shape, +0xC4 built flag; +0x100 the 4 shapes.  The CRC32 is forged back to the input's."""
import sys, zlib, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

KEYS = [(-157, 18, 564), (-405, 18, 539), (-534, 18, -356), (-642, 18, -573)]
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
h = hdrs[b'.nz']
vs, va, rs, ro = struct.unpack_from('<IIII', d, h + 8)
assert ro + rs == len(d), '.nz must be the last section in the file'
if rs < 0x800:
    d += bytes(0x800 - rs); rs = 0x800; struct.pack_into('<I', d, h + 16, rs)
BASE = 0x400000 + va
CAVE, CO = BASE + 0x400, ro + 0x400
DATA = BASE + 0x800
CS, BUILT, MINI, KEYT = DATA + 0xC0, DATA + 0xC4, DATA + 0x100, CAVE + 0x380
assert d[CO:ro + 0x800] == bytes(ro + 0x800 - CO), '.nz+0x400 not free'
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
    cmp dword ptr [ebp + 0x84], 0x49502E54
    jne done
    cmp ebp, dword ptr [{CS:#x}]
    je cached
    mov dword ptr [{CS:#x}], ebp
    mov byte ptr [{BUILT:#x}], 0
    lea esi, [ebp + 0x80]
    lea edx, [ebp + 0x7FE0]
scan:
    cmp dword ptr [esi], 0xB95100F0
    jne snext
    cmp dword ptr [esi + 4], 0
    jne snext
    cmp word ptr [esi + 0xD], 0xD0FF
    jne snext
    cmp byte ptr [esi + 0x16], 0xC3
    je found
snext:
    inc esi
    cmp esi, edx
    jb scan
    jmp cached
found:
    xor edx, edx
build:
    mov edi, edx
    shl edi, 6
    add edi, {MINI:#x}
    push esi
    mov esi, ebp
    mov ecx, 14
    rep movsb
    mov word ptr [edi - 12], 0
    mov word ptr [edi - 10], 16
    lea esi, [ebp + 0x7C]
    mov ecx, 16
    rep movsb
    pop esi
    push esi
    mov ecx, 23
    rep movsb
    pop esi
    mov byte ptr [edi - 19], dl
    mov word ptr [edi], 0
    inc edx
    cmp edx, 4
    jb build
    mov byte ptr [{BUILT:#x}], 1
cached:
    cmp byte ptr [{BUILT:#x}], 0
    je done
    mov eax, dword ptr [{LISTP:#x}]
    mov edi, dword ptr [eax - 4]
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
    imul edx, edx, 12
    add edx, {KEYT:#x}
    xor ebx, ebx
rloop:
    movsx eax, word ptr [esp + ebx*2]
    imul eax, dword ptr [edx]
    mov ecx, eax
    movsx eax, word ptr [esp + ebx*2 + 6]
    imul eax, dword ptr [edx + 4]
    add ecx, eax
    movsx eax, word ptr [esp + ebx*2 + 12]
    imul eax, dword ptr [edx + 8]
    add ecx, eax
    sar ecx, 7
    add ecx, dword ptr [esi + ebx*4 + 0x11]
    mov dword ptr [esp + ebx*4 + 0x18], ecx
    inc ebx
    cmp ebx, 3
    jb rloop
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
    mov eax, dword ptr [esp + 0x14 + 36]
    shl eax, 6
    add eax, {MINI:#x}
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
assert len(cave) <= 0x380, len(cave)
d[CO:CO + len(cave)] = cave
kt = b''.join(struct.pack('<3i', *k) for k in KEYS)
d[CO + 0x380:CO + 0x380 + len(kt)] = kt
d[off(HOOK):off(HOOK) + 6] = b'\xe9' + struct.pack('<i', CAVE - (HOOK + 5)) + b'\x90'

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
print(f'{dst}: JB2 cave {CAVE:#x} ({len(cave)} B), shapes {MINI:#x}, crc {crc0:#010x} kept')
