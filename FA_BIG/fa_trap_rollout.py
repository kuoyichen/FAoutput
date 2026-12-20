"""FA.EXE: a trapped plane rolls on ~2 s / ~90 m while the wire pays out, instead of stopping dead
(Kuoyi 2026-12-20, Nimitz overhaul).  Never touches the input file.
usage: python fa_trap_rollout.py IN.EXE OUT.EXE   (input: FA_HG2 or any r13+ build)

Stock (player): 0x4166E5 runs the flight model; then, hook down + on a carrier deck, the sweep 0x42B800 at 0x416781
looks for the wire boxes 0x12..0x15. A hit plays the trap sound, grades the landing ([0x50D0F3]) and at 0x4168A2
switches the plane to state 0x16 (0x464300) = carrier autopilot, which holds it still on the deck at once.
Patch (code + data in a new section .nz, RWX):
  A. 0x4167AA (wire hit): if a trap is already running -> skip; else remember the speed V0, the clock T0 and the
     wire, then run the stock sound + grading.
  B. 0x4168A2: the switch to state 0x16 is deferred (jmp 0x4168B6).
  C. 0x4166E5 call flight model -> call ROLL: after the flight model, while a trap runs, speed is SET to
     V0 * (T - t) / T (forced, so throttle/brakes cannot shorten or lengthen it) -> constant pull-back, distance = V0 * T / 2.
     TR4 (Kuoyi: TR3's x3 movement made the plane jump forward at the catch): T is set per trap so the plane rolls
     DIST = 900 world units (= 90 m in the deck's 0.1 m scale; FA's physics moves 1 unit per ft): T = 2 * DIST / V0,
     140 kt -> 7.6 s on the FA clock, clamped 2..12 s; speed only ever falls from the touchdown speed
     (default 2.5 s: 236 ft/s = 140 kt -> 295 ft = 90 m, 2.9 G). At t >= T: stock switch to state 0x16 (0x464300 ecx 0x16, 0x416470 ecx 1), then
     the rest of the frame is skipped like the stock trap path. Clock going back (new mission) or a stale trap
     (t > 8 s) clears it.
TR5 (Kuoyi: AI planes still stop dead at the trap): AI (and autopilot) landings never reach the wire sweep; the
carrier landing state machine switches them to state 0x16 at touchdown (0x4BC41E player-autoland / 0x4BC44F AI, both
'mov ecx,0x16; call 0x464300; jmp 0x4BC37A'). Those now jump to a cave: if no trap is running, it takes the same
single trap slot for the current object ([0x4F6FBC]) with MODE = 1 and does NOT switch state (the plane stays in
its touchdown state 0x13, whose handler then finds the slot busy for this plane and does nothing). TR5b: these paths
leave the state machine at its exit 0x4BD14F - 0x4BC37A is its re-dispatch loop: with the state unchanged it spun
forever (Kuoyi: the game froze when an AI plane caught a wire); the wire is the
last one the hook (40 units behind the origin) has passed, from the along-lane distance to F2 point 0x13 (template
[0x50D0B1] +0xC8, landing heading +0xDA). ROLL forces the speed only while the flight model runs for that object,
and at t >= T switches it to state 0x16 (stock: holds, then taxis). Another plane while the slot is busy: stock stop.
The wire drawing in NIMZ.SH follows PIDX, so it works for AI traps unchanged.
Data for shapes (wire drawing in NIMZ.SH): NZ_DATA + 0 byte trap running, +1 byte wire id (0x12..0x15),
+4 V0, +8 T0, +12 u16 player object index, +16 dword pay-out (0..T ticks, frozen at the end), +28 T (TR4).
The CRC32 of the output is forged back to the input's CRC."""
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
names = [bytes(d[sh + 40 * i: sh + 40 * i + 8]).rstrip(b'\0') for i in range(nsec)]
assert b'.mt' in names and b'.pj' in names, 'needs r13 (MT + PJ)'
if b'.nz' in names: sys.exit('already patched (.nz section exists)')
hdr_end = sh + 40 * (nsec + 1)
first_raw = min(struct.unpack_from('<I', d, sh + 40 * i + 20)[0] or 1 << 30 for i in range(nsec))
assert hdr_end <= first_raw and d[sh + 40 * nsec: hdr_end] == bytes(40), 'no room for a section header'
salign = struct.unpack_from('<I', d, pe + 24 + 32)[0]
falign = struct.unpack_from('<I', d, pe + 24 + 36)[0]
VA = struct.unpack_from('<I', d, pe + 24 + 56)[0]
raw_end = max(struct.unpack_from('<I', d, sh + 40 * i + 20)[0] + struct.unpack_from('<I', d, sh + 40 * i + 16)[0]
              for i in range(nsec))
assert raw_end == len(d) and len(d) % falign == 0, 'unexpected data after the last section'
BASE = 0x400000 + VA
RAW, VSIZE = 0x800, 0x1000                    # TR5: raw 0x800 (0x180..0x400 = hangar cull cave, 0x400.. = TR5 AI cave)
DATA = BASE + 0x800
FLAG, WIRE, V0, T0, PIDX, PAY = DATA, DATA + 1, DATA + 4, DATA + 8, DATA + 12, DATA + 16
SX, SZ = DATA + 20, DATA + 24                 # TR3: player x / z before the flight model (TR4: unused)
TT = DATA + 28                                # TR4: this trap's roll-out time (ticks)
MODE = DATA + 2                               # TR5: 0 = player wire sweep trap, 1 = landing state machine (AI) trap
CUR = 0x4F6FBC                                # TR5: index of the object being updated (0x4628B0)
AI_TRAP = True
WIRE_OFS = [-165, -60, 55, 169]               # TR5: wires 0x12..0x15 along the landing lane from point 0x13 (world units)
DIST = 900                                    # TR4: roll-out length in world units (deck scale 0.1 m -> 90 m)
PX, PZ = 0x50CE91, 0x50CE99                   # player scratch object +0x11 / +0x19 (world x / z << 8)
CLOCK, SPEED = 0x552928, 0x50CEB4

def expect(va, hexs):
    assert d[off(va):off(va) + len(hexs) // 2] == bytes.fromhex(hexs), (hex(va), d[off(va):off(va) + 12].hex())

expect(0x4167AA, '6aff6a006a00')                       # push -1 / push 0 / push 0
expect(0x4167B0, '6a00')
expect(0x4168A2, 'b916000000e8')                       # mov ecx, 0x16 / call 0x464300
expect(0x4168B6, 'e8')                                 # call 0x4BEB90
expect(0x4166E5, 'e8' + struct.pack('<i', 0x47B020 - 0x4166EA).hex())
for va in (0x4BC41E, 0x4BC44F):
    expect(va, 'b916000000e8' + struct.pack('<i', 0x464300 - (va + 10)).hex() + 'e9' + struct.pack('<i', 0x4BC37A - (va + 15)).hex())

A = BASE
cave_a = asm(f"""
    cmp byte ptr [{FLAG:#x}], 0
    jne skip
    mov byte ptr [{FLAG:#x}], 1
    mov byte ptr [{MODE:#x}], 0
    mov ax, word ptr [esp + 0x14]
    mov byte ptr [{WIRE:#x}], al
    mov eax, dword ptr [{SPEED:#x}]
    mov dword ptr [{V0:#x}], eax
    mov eax, dword ptr [{CLOCK:#x}]
    mov dword ptr [{T0:#x}], eax
    mov dword ptr [{PAY:#x}], 0
    push edx
    push ecx
    mov ecx, dword ptr [{V0:#x}]
    sar ecx, 8
    cmp ecx, 40
    jge vok
    mov ecx, 40
vok:
    mov eax, {2 * DIST * 256}
    cdq
    idiv ecx
    cmp eax, 512
    jge tlo
    mov eax, 512
tlo:
    cmp eax, 3072
    jle thi
    mov eax, 3072
thi:
    mov dword ptr [{TT:#x}], eax
    pop ecx
    pop edx
    mov ax, word ptr [0x520A1C]
    mov word ptr [{PIDX:#x}], ax
    push -1
    push 0
    push 0
    jmp 0x4167B0
skip:
    jmp 0x4168B6
""", A)
R = A + ((len(cave_a) + 15) & ~15)
cave_r = asm(f"""
plain:
    call 0x47B020
    cmp byte ptr [{FLAG:#x}], 0
    jne running
    ret
running:
    push eax
    cmp byte ptr [{MODE:#x}], 0
    je mine
    mov ax, word ptr [{CUR:#x}]
    cmp ax, word ptr [{PIDX:#x}]
    jne notmine
mine:
    mov eax, dword ptr [{CLOCK:#x}]
    sub eax, dword ptr [{T0:#x}]
    js stale
    cmp eax, 4096
    ja stale
    cmp eax, dword ptr [{TT:#x}]
    jae fire
    mov dword ptr [{PAY:#x}], eax
    push edx
    push ecx
    mov ecx, dword ptr [{TT:#x}]
    sub ecx, eax
    mov eax, dword ptr [{V0:#x}]
    sar eax, 8
    imul eax, ecx
    shl eax, 8
    cdq
    idiv dword ptr [{TT:#x}]
    mov dword ptr [{SPEED:#x}], eax
    pop ecx
    pop edx
    pop eax
    ret
stale:
    mov byte ptr [{FLAG:#x}], 0
notmine:
    pop eax
    ret
fire:
    mov byte ptr [{FLAG:#x}], 0
    push dword ptr [{TT:#x}]
    pop dword ptr [{PAY:#x}]
    cmp byte ptr [{MODE:#x}], 0
    je pfire
    pop eax
    pushad
    mov ecx, 0x16
    call 0x464300
    popad
    ret
pfire:
    pop eax
    add esp, 4
    mov ebp, eax
    mov ecx, 0x16
    call 0x464300
    mov ecx, 1
    call 0x416470
    jmp 0x4168B6
""", R)
I = BASE + 0x400
cave_i = asm(f"""
    cmp byte ptr [{FLAG:#x}], 0
    je take
    cmp byte ptr [{MODE:#x}], 0
    je stock
    mov ax, word ptr [{CUR:#x}]
    cmp ax, word ptr [{PIDX:#x}]
    jne stock
    jmp 0x4BD14F
stock:
    mov ecx, 0x16
    call 0x464300
    jmp 0x4BC37A
take:
    pushad
    sub esp, 20
    mov byte ptr [{FLAG:#x}], 1
    mov byte ptr [{MODE:#x}], 1
    mov ax, word ptr [{CUR:#x}]
    mov word ptr [{PIDX:#x}], ax
    mov eax, dword ptr [{SPEED:#x}]
    mov dword ptr [{V0:#x}], eax
    mov eax, dword ptr [{CLOCK:#x}]
    mov dword ptr [{T0:#x}], eax
    mov dword ptr [{PAY:#x}], 0
    mov ecx, dword ptr [{V0:#x}]
    sar ecx, 8
    cmp ecx, 40
    jge vok2
    mov ecx, 40
vok2:
    mov eax, {2 * DIST * 256}
    cdq
    idiv ecx
    cmp eax, 512
    jge tlo2
    mov eax, 512
tlo2:
    cmp eax, 3072
    jle thi2
    mov eax, 3072
thi2:
    mov dword ptr [{TT:#x}], eax
    mov byte ptr [{WIRE:#x}], 0x12
    mov esi, dword ptr [0x50D0B1]
    test esi, esi
    jz done
    push 0
    push 0
    movzx eax, word ptr [esi + 0xda]
    push eax
    lea eax, [esp + 12]
    push eax
    mov eax, 0x4D5E58
    call eax
    mov eax, dword ptr [{PX:#x}]
    sub eax, dword ptr [esi + 0xc8]
    sar eax, 8
    movsx ecx, word ptr [esp + 12]
    imul eax, ecx
    mov ebx, eax
    mov eax, dword ptr [{PX + 4:#x}]
    sub eax, dword ptr [esi + 0xcc]
    sar eax, 8
    movsx ecx, word ptr [esp + 14]
    imul eax, ecx
    add ebx, eax
    mov eax, dword ptr [{PZ:#x}]
    sub eax, dword ptr [esi + 0xd0]
    sar eax, 8
    movsx ecx, word ptr [esp + 16]
    imul eax, ecx
    add ebx, eax
    sar ebx, 15
    sub ebx, 40
    mov al, 0x12
    cmp ebx, {WIRE_OFS[1]}
    jl wset
    inc al
    cmp ebx, {WIRE_OFS[2]}
    jl wset
    inc al
    cmp ebx, {WIRE_OFS[3]}
    jl wset
    inc al
wset:
    mov byte ptr [{WIRE:#x}], al
done:
    add esp, 20
    popad
    jmp 0x4BD14F
""", I)
code = bytearray(RAW)
code[I - BASE:I - BASE + len(cave_i)] = cave_i
assert I - BASE + len(cave_i) <= 0x800 and R - BASE + len(cave_r) <= 0x180
code[0:len(cave_a)] = cave_a
code[R - BASE:R - BASE + len(cave_r)] = cave_r
assert R - BASE + len(cave_r) <= 0x180 and RAW <= 0x800

# hooks
d[off(0x4167AA):off(0x4167AA) + 6] = b'\xe9' + struct.pack('<i', A - (0x4167AA + 5)) + b'\x90'
d[off(0x4168A2):off(0x4168A2) + 2] = b'\xeb' + bytes([0x4168B6 - 0x4168A4])
d[off(0x4166E5):off(0x4166E5) + 5] = b'\xe8' + struct.pack('<i', R - (0x4166E5 + 5))
if AI_TRAP:
    for va in (0x4BC41E, 0x4BC44F):
        d[off(va):off(va) + 10] = b'\xe9' + struct.pack('<i', I - (va + 5)) + b'\x90' * 5

struct.pack_into('<8sIIIIIIHHI', d, sh + 40 * nsec, b'.nz', VSIZE, VA, RAW, len(d), 0, 0, 0, 0, 0xE0000060)
struct.pack_into('<H', d, pe + 6, nsec + 1)
struct.pack_into('<I', d, pe + 24 + 56, VA + (VSIZE + salign - 1) // salign * salign)
d += code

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
print(f'{dst}: trap roll-out {DIST} units (T = 2 DIST / V0), .nz at {BASE:#x}, data {DATA:#x}, crc {crc0:#010x} kept')
