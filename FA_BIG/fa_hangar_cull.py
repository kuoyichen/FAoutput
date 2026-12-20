"""FA.EXE: aircraft inside a hangar are not drawn through its roof (Kuoyi 2026-12-20, Nimitz hangar; TICON had the same).
Never touches the input file.
usage: python fa_hangar_cull.py IN.EXE OUT.EXE      (input: a build with the .nz section, e.g. FA_TR3)

FA draws every object as a separate shape, depth sorted by object; there is no depth buffer, so a plane parked under a
flight deck (or any roof) is painted on top of the deck when it lies nearer to the eye than the carrier's centre.
Patch: the object pass 0x4A7A40, right after its distance cull (0x4A7B20), jumps to a cave in .nz (+0x180):
  for an aircraft (class byte 4), the player's own too (HC2: Kuoyi saw his own plane in the hangar from outside):
    roof(P) = 0x4ABAB0 surface sweep at (P.x, 28672 ft, P.z) with no object (no cache): the HIGHEST landing surface
              (deck, roof, terrain) over P - the same sweep FA uses to put objects on the ground.
    obj covered    = roof(obj) > obj y + 30 units (the plane origin is ~2 m over its floor, a hangar is ~8 m high);
                     an object more than 120 units over its own cached surface (obj+0x2F) is flying: never covered.
    camera covered = roof(eye) > eye y + 5 units   (computed once per eye position)
    drawn if covered(obj) == covered(eye), and when both are covered, if the two roofs are within 20 units
    (the same deck): from the flight deck the hangar planes vanish, inside the hangar they are drawn and the planes up
    on the deck are hidden instead.
  HC3 (Kuoyi: from the hangar he still saw the island, crew, catapult steam through the deck): while the eye is
  covered, EVERY object (any class) is drawn only if it is covered by the same roof: the carrier itself (its origin
  is under its own deck) and the hangar contents stay, everything on the deck or outside is hidden. With the eye
  outside, only aircraft are tested (non-aircraft are drawn at once: no extra sweeps).
  HC4 (Kuoyi: catapult steam and the stock catapult crewman still showed in the hangar): the object pass also draws
  inline 0x17-byte records (shape, x y z, angles: effects, attached objects) on its index-0 path 0x4A7C26; with the
  eye covered they get the same roof test (record skipped = advance the list pointer by 0x17, continue at 0x4A7D48).
  HC5 (Kuoyi: HC4 still showed the steam and the yellow crewman): those are entries of FA's effect / attached-shape
  table 0x53DAE8 (0x66 B each: type, attach idx +4, x y z +6/+0xA/+0xE, angles), drawn by 0x4431B0 at the end of
  the object pass; its insert call 0x4432A9 (push ecx; call 0x4D057C, 9 args already pushed) jumps to a cave that
  applies the same roof test while the eye is covered (hidden = drop the 9 args, continue at 0x4432AF).
World units here are the shapes' units (ft for FA's physics; 0.1 m for the carriers' deck scale).
Data: .nz DATA+0x40: eye x, y, z, eye roof.  The CRC32 of the output is forged back to the input's CRC."""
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
secs = {bytes(d[sh + 40 * i: sh + 40 * i + 8]).rstrip(b'\0'): struct.unpack_from('<IIII', d, sh + 40 * i + 8)
        for i in range(nsec)}
assert b'.nz' in secs, 'needs the .nz section (FA_TR1 or later)'
vs, va, rs, ro = secs[b'.nz']
BASE = 0x400000 + va
CAVE, CO = BASE + 0x180, ro + 0x180
DATA = BASE + 0x800 + 0x40
EX, EY, EZ, EROOF, PT = DATA, DATA + 4, DATA + 8, DATA + 12, DATA + 16        # PT: 3 dwords sweep point
if d[CO:ro + 0x400] != bytes(ro + 0x400 - CO): sys.exit('.nz+0x180 not free (already patched?)')

HOOK, BACK, SKIP = 0x4A7B20, 0x4A7B26, 0x4A7D48
EHOOK, EBACK, INSERT = 0x4432A9, 0x4432AF, 0x4D057C     # HC5: effect table loop (steam, catapult crewman)
assert d[off(EHOOK):off(EHOOK) + 6] == b'\x51\xe8' + struct.pack('<i', INSERT - (EHOOK + 6))
RHOOK, RBACK = 0x4A7C26, 0x4A7C2C              # HC4: the object list's inline records (effects, steam, attached crew)
assert d[off(RHOOK):off(RHOOK) + 6] == bytes.fromhex('8b74241c33db')
assert d[off(HOOK):off(HOOK) + 6] == bytes.fromhex('66a1c8285500'), d[off(HOOK):off(HOOK) + 6].hex()
assert d[off(0x4A7B1A):off(0x4A7B1A) + 6] == b'\x0f\x8f' + struct.pack('<i', SKIP - 0x4A7B20)
SWEEP, TOP = 0x4ABAB0, 0x7000000              # surface sweep; start height 28672 ft (<< 8), under the stock 30000
COVER, ECOVER, SAME, FLY = 30 << 8, 5 << 8, 20 << 8, 120 << 8

cave = asm(f"""
    pushad
    call eye
haveeye:
    xor ebx, ebx
    cmp byte ptr [esi], 4
    je air
    mov eax, dword ptr [{EROOF:#x}]
    mov edx, dword ptr [{EY:#x}]
    add edx, {ECOVER:#x}
    cmp eax, edx
    jle draw
    jmp sweep
air:
    mov eax, dword ptr [esi + 0x15]
    sub eax, dword ptr [esi + 0x2F]
    cmp eax, {FLY:#x}
    jg flying
sweep:
    mov eax, dword ptr [esi + 0x11]
    mov dword ptr [{PT:#x}], eax
    mov eax, dword ptr [esi + 0x19]
    mov dword ptr [{PT + 8:#x}], eax
    call roof
    mov ebp, eax
    mov edx, dword ptr [esi + 0x15]
    add edx, {COVER:#x}
    cmp eax, edx
    setg bl
flying:
    xor ecx, ecx
    mov eax, dword ptr [{EROOF:#x}]
    mov edx, dword ptr [{EY:#x}]
    add edx, {ECOVER:#x}
    cmp eax, edx
    setg cl
    cmp ebx, ecx
    jne hide
    test ebx, ebx
    je draw
    sub eax, ebp
    cdq
    xor eax, edx
    sub eax, edx
    cmp eax, {SAME:#x}
    jge hide
draw:
    popad
    mov ax, word ptr [0x5528C8]
    jmp {BACK:#x}
hide:
    popad
    jmp {SKIP:#x}
eye:
    mov eax, dword ptr [0x573328]
    cmp eax, dword ptr [{EX:#x}]
    jne neweye
    mov eax, dword ptr [0x57332C]
    cmp eax, dword ptr [{EY:#x}]
    jne neweye
    mov eax, dword ptr [0x573330]
    cmp eax, dword ptr [{EZ:#x}]
    je eyedone
neweye:
    mov eax, dword ptr [0x573328]
    mov dword ptr [{EX:#x}], eax
    mov dword ptr [{PT:#x}], eax
    mov eax, dword ptr [0x57332C]
    mov dword ptr [{EY:#x}], eax
    mov eax, dword ptr [0x573330]
    mov dword ptr [{EZ:#x}], eax
    mov dword ptr [{PT + 8:#x}], eax
    call roof
    mov dword ptr [{EROOF:#x}], eax
eyedone:
    ret
rec:
    mov esi, dword ptr [esp + 0x1c]
    xor ebx, ebx
    pushad
    call eye
    mov eax, dword ptr [{EROOF:#x}]
    mov edx, dword ptr [{EY:#x}]
    add edx, {ECOVER:#x}
    cmp eax, edx
    jle r_draw
    mov eax, dword ptr [esi + 4]
    mov dword ptr [{PT:#x}], eax
    mov eax, dword ptr [esi + 12]
    mov dword ptr [{PT + 8:#x}], eax
    call roof
    mov edx, dword ptr [esi + 8]
    add edx, {COVER:#x}
    cmp eax, edx
    jle r_hide
    sub eax, dword ptr [{EROOF:#x}]
    cdq
    xor eax, edx
    sub eax, edx
    cmp eax, {SAME:#x}
    jge r_hide
r_draw:
    popad
    jmp {RBACK:#x}
r_hide:
    popad
    lea eax, [esi + 0x17]
    mov dword ptr [esp + 0x1c], eax
    jmp {SKIP:#x}
eff:
    pushad
    call eye
    mov eax, dword ptr [{EROOF:#x}]
    mov edx, dword ptr [{EY:#x}]
    add edx, {ECOVER:#x}
    cmp eax, edx
    jle e_draw
    mov eax, dword ptr [edi + 6]
    mov dword ptr [{PT:#x}], eax
    mov eax, dword ptr [edi + 0xe]
    mov dword ptr [{PT + 8:#x}], eax
    call roof
    mov edx, dword ptr [edi + 0xa]
    add edx, {COVER:#x}
    cmp eax, edx
    jle e_hide
    sub eax, dword ptr [{EROOF:#x}]
    cdq
    xor eax, edx
    sub eax, edx
    cmp eax, {SAME:#x}
    jge e_hide
e_draw:
    popad
    push ecx
    call {INSERT:#x}
    jmp {EBACK:#x}
e_hide:
    popad
    add esp, 36
    nop
    nop
    nop
    jmp {EBACK:#x}
roof:
    mov dword ptr [{PT + 4:#x}], {TOP:#x}
    push 0
    push 0
    push 0
    push {PT:#x}
    push 0
    push 0
    call {SWEEP:#x}
    ret
""", CAVE)
assert CO + len(cave) <= ro + 0x400, len(cave)
d[CO:CO + len(cave)] = cave
d[off(HOOK):off(HOOK) + 6] = b'\xe9' + struct.pack('<i', CAVE - (HOOK + 5)) + b'\x90'
assert cave.count(bytes.fromhex('8b74241c31db60')) == 1
REC = CAVE + cave.index(bytes.fromhex('8b74241c31db60'))
d[off(RHOOK):off(RHOOK) + 6] = b'\xe9' + struct.pack('<i', REC - (RHOOK + 5)) + b'\x90'
sig = [k for k in range(len(cave) - 11) if cave[k:k + 2] == b'\x60\xe8' and cave[k + 6:k + 11] == b'\xa1' + struct.pack('<I', EROOF)]
assert len(sig) == 2                           # rec's and eff's 'pushad; call eye; mov eax, [EROOF]': eff is the last
EFF = CAVE + sig[-1]
d[off(EHOOK):off(EHOOK) + 6] = b'\xe9' + struct.pack('<i', EFF - (EHOOK + 5)) + b'\x90'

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
print(f'{dst}: hangar cull cave {CAVE:#x} ({len(cave)} B), data {DATA:#x}, crc {crc0:#010x} kept')
