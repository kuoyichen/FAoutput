"""FC1 (Tiger's Claw CV-07, Kuoyi 2026-12-22): a FLYING carrier. An aircraft (PT) whose type flags have the carrier
'landable' bit 0x8000 becomes a carrier that other planes can land on, ride, and be launched from while it flies.
Test build, not on the FA.exe Rev list until Kuoyi confirms it in game. Base: FA_HJ21 (r15) or later.
usage: python3 fa_flying_carrier.py IN.EXE OUT.EXE

Stock FA only runs carrier logic for objects whose utilProc is _CARRIERProc (ship NTs). A PT runs _PLANEProc.
No stock PT has type flag 0x8000 (only carrier NTs: NIMZ/KITT $c8331, TICON $408131), and the landing sweep 0x42C9B0
already treats a class-4 (aircraft) target with 0x408000 as a landing surface (needs typedef flag 1, not 0x20000).

Patch (new section .fc, RWX):
  A. 0x463F57 (end of the per-message handler getter 0x463F30, esi = object, bl = message, eax = handler):
     for a PT (typedef byte 5) with flag 0x8000: message 0 -> M0, message 2 -> M2 (the plane's own handlers are kept in
     ORIG0 / ORIG2 and still run).
  B. M0 (init): plane init, then _CARRIERProc's init 0x4BDB30 (reads F2 points 0x11/0x13/0x17/0x18 + spots 0x19..,
     registers the object in the carrier registry 0x58B850, fills its world points).
  C. M2(1) (before the move): CAPTURE = carrier-local position of EVERY on-deck rider of this carrier (stock 0x4BD620
     only takes riders with speed 0, and then runs a ship-only sea-surface check that overrides the movement commands
     -> not used). M2(0) (after the move): stock 0x4BD620(0) puts the riders back at their local spots in the new
     carrier pose (full heading/pitch/roll matrix), turns them with the carrier, updates the world points. Then the
     plane's own message 2.
  D. Deck-relative speed: 0x4BEB39 (a plane becomes a new rider): if its carrier is a flying carrier, its speed is
     reduced by the carrier's speed (>= 0), so trap roll-out / taxi / catapult run relative to the deck; if the
     TR4b wire trap started this very frame for this plane, its V0 and roll-out time are corrected the same way.
     0x4BEB7C (rider leaves the deck: launched / rolled off): the carrier's speed is added back.
  E. Bridge view: fa_self_draw's cave (0x4E8BB7) hides the player's own PT in the cockpit view; a flying carrier is
     drawn like a ship, so the bridge view shows the deck.
  F. (FC2) AI terrain-ahead probe 0x42DF80 sweeps the surface 1000 ft ahead with exclude index 0, so a flying carrier
     (3,400 ft long, solid boxes) hit its OWN hull, raised the climb event 0x1000 and climbed at its max climb pitch
     (20 deg) forever (Kuoyi's recording 2026-12-22). 0x42E025 now calls AHEAD, which passes the current object
     [0x4F6FBC] as the exclude index (harmless for every other plane: they have no own boxes there).
  G. (FC3) Planes parked on the deck showed through the hull when seen from BELOW (Kuoyi 2026-12-23; a ship carrier
     is never seen from below). FA has no z-buffer: object insert 0x4D057C sorts objects by key = distance + SH
     size word [CODE+2] << 8 (bigger key = drawn first), and the carrier's big size draws it before its riders.
     0x4D06A7 now calls DECK: for an object draw (return 0x4A7CC1) or its shadow (0x4A7D43, object = [0x4F6FBC]) of a
     rider (table 0x58E870) of a flying carrier, when the eye is more than 2 ft below the rider (= below the deck),
     its key becomes the carrier's own key + 1 ft, so it is drawn just BEFORE the carrier and the hull covers it.
     Seen from above nothing changes.
  H. (FC4) Parked planes slid off a banking / pitching flying carrier (Kuoyi 2026-12-23): stock riders follow the
     carrier only while FA's own ground physics keeps them on the deck; on a tilted deck they slide (speed != 0 ->
     re-captured at the new spot) or lose ground contact and are dropped from the rider table (0x4BEB90 ->
     0x4BEB60). 0x4BEB90 (per-frame rider check of the simulated object, copy 0x50CE80) now starts in LOCK: a rider of
     a flying carrier that has stopped (speed 0) is LOCKED: every frame it is put back at its carrier-local spot with
     the full carrier matrix (0x411D40), its heading = carrier heading + its parked heading difference, its speed and
     vertical rates are zeroed and the ground / rider-removal check is skipped. It unlocks (stock behaviour again)
     as soon as its throttle goes above the lowest throttle seen while locked, i.e. when the pilot or the AI powers
     up to move. Lock records: 90 x 8 B at .fc+0x900 (obj idx, min throttle, last clock; a record older than 1 s is
     void, so a re-landing plane is never locked while rolling).
The CRC32 of the output is forged back to the input's CRC (like the other FA_BIG patches)."""
import sys, zlib, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
ks = Ks(KS_ARCH_X86, KS_MODE_32)
asm = lambda code, at: bytes(ks.asm('\n'.join(l.split(';')[0].strip() for l in code.splitlines() if l.split(';')[0].strip()), at)[0])
off = lambda va: va - 0x401000 + 0x400

pe = struct.unpack_from('<I', d, 0x3C)[0]
nsec = struct.unpack_from('<H', d, pe + 6)[0]
sh = pe + 24 + struct.unpack_from('<H', d, pe + 20)[0]
names = [bytes(d[sh + 40 * i: sh + 40 * i + 8]).rstrip(b'\0') for i in range(nsec)]
if b'.fc' in names: sys.exit('already patched (.fc section exists)')
assert b'.nz' in names, 'base must be an .nz build (FA_HJ21 or later)'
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
RAW, VSIZE = 0x800, 0x1000
ORIG0, ORIG2 = BASE + 0x3F0, BASE + 0x3F4
# TR4b trap data (fa_trap_rollout.py, .nz DATA = 0x5C5800)
TR_FLAG, TR_V0, TR_T0, TR_PIDX, TR_TT, TR_DIST = 0x5C5800, 0x5C5804, 0x5C5808, 0x5C580C, 0x5C581C, 900
CLOCK, CUR, OBJS, SPEED = 0x552928, 0x4F6FBC, 0x553848, 0x50CEB4

def expect(va, hexs):
    assert d[off(va):off(va) + len(hexs) // 2] == bytes.fromhex(hexs), (hex(va), d[off(va):off(va) + 12].hex())

expect(0x463F49, '85c0750a538b4605ff507d83c4045e5bc20800')   # getter tail
expect(0x4BEB39, '56894e02516880ce5000e868ffffff66a1bc6f4f006689065ec3')
expect(0x4BEB7C, '66c7000000c3')
expect(0x4BD620, '668b0dbc6f4f00')
expect(0x4BDB30, '81ec74010000')
expect(0x4E8BAD, '803e055e0f85cdf0fbffe905f1fbff')     # fa_self_draw cave: PT -> skip own object in the cockpit view
expect(0x4BEAB0, '5333c056')
expect(0x4BD2D0, '66a128b85800')
expect(0x4D06A7, '813d84865100048c51007205e9d7000000')   # insert: list full? -> DECK
expect(0x4BEB90, '56a171d25000f6c480')                # rider check: push esi; mov eax,[0x50D271]; test ah,0x80
expect(0x411D40, '83ec14')
expect(0x42E025, '6a006a00e882da07002bf8')           # terrain-ahead probe: push 0 (?), push 0 (exclude idx), call 0x4ABAB0
assert d[off(0x5C5000):off(0x5C5000) + 1] != b'\0', '.nz not a TR build?'

L = {'get': BASE + 0x0, 'm0': BASE + 0x40, 'm2': BASE + 0x80, 'capture': BASE + 0xc0, 'flycar': BASE + 0x140, 'radd': BASE + 0x180, 'rrem': BASE + 0x240, 'self': BASE + 0x280, 'ahead': BASE + 0x2C0, 'deck': BASE + 0x400, 'lock': BASE + 0x520}
LOCKS, THR = BASE + 0x900, 0x50D072
CH = {}
CH["get"] = f"""
    mov ecx, dword ptr [esi + 5]
    test ecx, ecx
    je gout
    cmp byte ptr [ecx], 5
    jne gout
    test byte ptr [ecx + 0xA], 0x80
    je gout
    cmp bl, 0
    je g0
    cmp bl, 2
    jne gout
    mov dword ptr [{ORIG2:#x}], eax
    mov eax, {L["m2"]:#x}
    jmp gout
g0:
    mov dword ptr [{ORIG0:#x}], eax
    mov eax, {L["m0"]:#x}
gout:
    pop esi
    pop ebx
    ret 8
"""
CH["m0"] = f"""
    mov eax, dword ptr [{ORIG0:#x}]
    test eax, eax
    je m0c
    push dword ptr [esp + 16]
    push dword ptr [esp + 16]
    push dword ptr [esp + 16]
    push dword ptr [esp + 16]
    call eax
    add esp, 16
m0c:
    push eax
    mov eax, 0x4BDB30
    call eax
    pop eax
    ret
"""
CH["m2"] = f"""
    cmp byte ptr [esp + 4], 0
    jne m2b
    mov byte ptr [0x58B820], 0
    push 0
    mov eax, 0x4BD620
    call eax
    add esp, 4
    jmp m2c
m2b:
    call {L["capture"]:#x}
m2c:
    mov eax, dword ptr [{ORIG2:#x}]
    test eax, eax
    je m2r
    jmp eax
m2r:
    ret
"""
CH["capture"] = f"""
    pushad
    mov cx, word ptr [{CUR:#x}]
    mov eax, 0x4BD2D0
    call eax
    test eax, eax
    je cdone
    mov ebp, eax
    mov esi, 0x58E870
cloop:
    cmp dword ptr [esi + 2], ebp
    jne cnext
    movzx eax, word ptr [esi]
    test eax, eax
    je cnext
    cmp ax, word ptr [{CUR:#x}]
    je cnext
    mov edx, dword ptr [eax*4 + {OBJS:#x}]
    test edx, edx
    je cnext
    mov al, byte ptr [edx + 0x10]
    and eax, 0x7f
    cmp eax, dword ptr [0x4EB608]
    jne cnext
    test byte ptr [edx + 1], 4
    je cnext
    push esi
    push ebp
    push edx
    mov eax, 0x4BEAB0
    call eax
cnext:
    add esi, 0x18
    cmp esi, 0x58F0E0
    jb cloop
    mov ax, word ptr [0x50CE9D]
    mov word ptr [0x58B824], ax
cdone:
    popad
    ret
"""
CH["flycar"] = f"""
    xor eax, eax
    test ecx, ecx
    je fr
    movzx eax, word ptr [ecx + 0xE6]
    mov eax, dword ptr [eax*4 + {OBJS:#x}]
    test eax, eax
    je fr
    push ecx
    mov ecx, dword ptr [eax + 5]
    test ecx, ecx
    je fno
    cmp byte ptr [ecx], 5
    jne fno
    test byte ptr [ecx + 0xA], 0x80
    je fno
    pop ecx
    ret
fno:
    pop ecx
    xor eax, eax
fr:
    ret
"""
CH["radd"] = f"""
    push esi
    mov dword ptr [esi + 2], ecx
    push ecx
    push 0x50CE80
    mov eax, 0x4BEAB0
    call eax
    mov ax, word ptr [{CUR:#x}]
    mov word ptr [esi], ax
    mov ecx, dword ptr [esi + 2]
    call {L["flycar"]:#x}
    test eax, eax
    je adone
    mov edx, dword ptr [eax + 0x34]
    sub dword ptr [{SPEED:#x}], edx
    jns aspd
    mov dword ptr [{SPEED:#x}], 0
aspd:
    cmp byte ptr [{TR_FLAG:#x}], 0
    je adone
    mov ecx, dword ptr [{CLOCK:#x}]
    cmp ecx, dword ptr [{TR_T0:#x}]
    jne adone
    mov cx, word ptr [{CUR:#x}]
    cmp cx, word ptr [{TR_PIDX:#x}]
    jne adone
    mov ecx, dword ptr [{TR_V0:#x}]
    sub ecx, edx
    cmp ecx, 0x2800
    jge av0
    mov ecx, 0x2800
av0:
    mov dword ptr [{TR_V0:#x}], ecx
    sar ecx, 8
    mov eax, {2 * TR_DIST * 256}
    cdq
    idiv ecx
    cmp eax, 512
    jge atlo
    mov eax, 512
atlo:
    cmp eax, 3072
    jle athi
    mov eax, 3072
athi:
    mov dword ptr [{TR_TT:#x}], eax
adone:
    pop esi
    ret
"""
CH["rrem"] = f"""
    push ecx
    push edx
    mov ecx, dword ptr [eax + 2]
    mov word ptr [eax], 0
    push eax
    call {L["flycar"]:#x}
    test eax, eax
    je rdone
    mov edx, dword ptr [eax + 0x34]
    add dword ptr [{SPEED:#x}], edx
rdone:
    pop eax
    pop edx
    pop ecx
    ret
"""
CH["self"] = f"""
    push esi
    movzx esi, si
    mov esi, dword ptr [esi*4 + {OBJS:#x}]
    mov esi, dword ptr [esi + 5]
    test byte ptr [esi + 0xA], 0x80
    pop esi
    jne 0x4A7C84
    jmp 0x4A7CC1
"""
CH["ahead"] = f"""
    pop ecx
    push 0
    movzx edx, word ptr [{CUR:#x}]
    push edx
    push ecx
    jmp 0x4ABAB0
"""
CH["deck"] = f"""
    pushad
    mov eax, dword ptr [0x51CDD4]
    mov edx, dword ptr [eax + 4]
    cmp edx, 0x4A7CC1
    je dobj
    cmp edx, 0x4A7D43
    jne dout
    movzx ecx, word ptr [{CUR:#x}]
    jmp dhave
dobj:
    movzx ecx, word ptr [eax + 0x24]
dhave:
    test ecx, ecx
    je dout
    mov esi, 0x58E870
dlp:
    cmp word ptr [esi], cx
    je dfnd
    add esi, 0x18
    cmp esi, 0x58F0E0
    jb dlp
    jmp dout
dfnd:
    mov edx, dword ptr [esi + 2]
    test edx, edx
    je dout
    movzx edx, word ptr [edx + 0xE6]
    mov edi, dword ptr [edx*4 + {OBJS:#x}]
    test edi, edi
    je dout
    mov ebx, dword ptr [edi + 5]
    test ebx, ebx
    je dout
    cmp byte ptr [ebx], 5
    jne dout
    test byte ptr [ebx + 0xA], 0x80
    je dout
    mov esi, dword ptr [ecx*4 + {OBJS:#x}]
    test esi, esi
    je dout
    mov eax, dword ptr [esi + 0x15]
    sub eax, 0x200
    cmp dword ptr [0x51831A], eax
    jge dout
    mov ebx, dword ptr [ebx + 0xF]
    test ebx, ebx
    je dout
    mov eax, dword ptr [0x518316]
    sub eax, dword ptr [edi + 0x11]
    cdq
    xor eax, edx
    sub eax, edx
    mov ebp, eax
    mov eax, dword ptr [0x51831A]
    sub eax, dword ptr [edi + 0x15]
    cdq
    xor eax, edx
    sub eax, edx
    mov ecx, eax
    mov eax, dword ptr [0x51831E]
    sub eax, dword ptr [edi + 0x19]
    cdq
    xor eax, edx
    sub eax, edx
    cmp ebp, ecx
    jae dk1
    xchg ebp, ecx
dk1:
    cmp eax, ebp
    jae dk2
    xchg eax, ebp
dk2:
    shr ebp, 2
    add eax, ebp
    shr ecx, 2
    add eax, ecx
    movzx ebx, word ptr [ebx + 2]
    shl ebx, 8
    add eax, ebx
    add eax, 0x100
    mov word ptr [esp + 16], ax
    shr eax, 16
    mov word ptr [esp + 8], ax
dout:
    popad
    cmp dword ptr [0x518684], 0x518C04
    jb 0x4D06B8
    jmp 0x4D078F
"""
CH["lock"] = f"""
    pushad
    movzx ecx, word ptr [{CUR:#x}]
    test ecx, ecx
    je lorig
    mov esi, 0x58E870
llp:
    cmp word ptr [esi], cx
    je lfnd
    add esi, 0x18
    cmp esi, 0x58F0E0
    jb llp
    jmp lorig
lfnd:
    mov edx, dword ptr [esi + 2]
    test edx, edx
    je lorig
    movzx edx, word ptr [edx + 0xE6]
    mov edi, dword ptr [edx*4 + {OBJS:#x}]
    test edi, edi
    je lorig
    mov ebx, dword ptr [edi + 5]
    test ebx, ebx
    je lorig
    cmp byte ptr [ebx], 5
    jne lorig
    test byte ptr [ebx + 0xA], 0x80
    je lorig
    mov eax, esi
    sub eax, 0x58E870
    xor edx, edx
    mov ebp, 3
    div ebp
    lea ebp, [eax + {LOCKS:#x}]
    mov eax, dword ptr [{CLOCK:#x}]
    cmp word ptr [ebp], cx
    jne lnew
    mov edx, eax
    sub edx, dword ptr [ebp + 4]
    cmp edx, 0x100
    ja lnew
    movsx edx, word ptr [{THR:#x}]
    movsx ebx, word ptr [ebp + 2]
    cmp edx, ebx
    jg lunlock
    mov word ptr [ebp + 2], dx
    jmp lhold
lnew:
    cmp dword ptr [{SPEED:#x}], 0
    jne lunlock
    mov word ptr [ebp], cx
    mov dx, word ptr [{THR:#x}]
    mov word ptr [ebp + 2], dx
lhold:
    mov dword ptr [ebp + 4], eax
    push 0x50CE91
    push dword ptr [esi + 0xE]
    push dword ptr [esi + 0xA]
    push dword ptr [esi + 6]
    push edi
    call 0x411D40
    mov ax, word ptr [edi + 0x1D]
    add ax, word ptr [esi + 0x12]
    mov word ptr [0x50CE9D], ax
    xor eax, eax
    mov dword ptr [{SPEED:#x}], eax
    mov dword ptr [0x50CFFF], eax
    mov dword ptr [0x50D007], eax
    popad
    ret
lunlock:
    mov word ptr [ebp], 0
lorig:
    popad
    push esi
    mov eax, dword ptr [0x50D271]
    jmp 0x4BEB96
"""
blob = bytearray(RAW)
for n, t in CH.items():
    c = asm(t, L[n]); o = L[n] - BASE
    nxt = min([L[m] - BASE for m in L if L[m] > L[n]] + [0x3F0 if o < 0x3F0 else RAW])
    assert o + len(c) <= nxt, (n, len(c))
    blob[o:o + len(c)] = c
code = blob.rstrip(b'\0')

d[off(0x463F57):off(0x463F57) + 5] = b'\xe9' + struct.pack('<i', L['get'] - (0x463F57 + 5))
d[off(0x4BEB39):off(0x4BEB39) + 5] = b'\xe9' + struct.pack('<i', L['radd'] - (0x4BEB39 + 5))
d[off(0x4E8BB7):off(0x4E8BB7) + 5] = b'\xe9' + struct.pack('<i', L['self'] - (0x4E8BB7 + 5))
d[off(0x42E025):off(0x42E025) + 9] = b'\xe8' + struct.pack('<i', L['ahead'] - (0x42E025 + 5)) + b'\x90' * 4
d[off(0x4D06A7):off(0x4D06A7) + 17] = b'\xe9' + struct.pack('<i', L['deck'] - (0x4D06A7 + 5)) + b'\x90' * 12
d[off(0x4BEB90):off(0x4BEB90) + 6] = b'\xe9' + struct.pack('<i', L['lock'] - (0x4BEB90 + 5)) + b'\x90'
d[off(0x4BEB7C):off(0x4BEB7C) + 6] = b'\xe9' + struct.pack('<i', L['rrem'] - (0x4BEB7C + 5)) + b'\x90'

struct.pack_into('<8sIIIIIIHHI', d, sh + 40 * nsec, b'.fc', VSIZE, VA, RAW, len(d), 0, 0, 0, 0, 0xE0000060)
struct.pack_into('<H', d, pe + 6, nsec + 1)
struct.pack_into('<I', d, pe + 24 + 56, VA + (VSIZE + salign - 1) // salign * salign)
d += blob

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
print(f'{dst}: FC4 flying carrier, .fc at {BASE:#x} ({len(code)} B), ' + ', '.join(f'{k} {v:#x}' for k, v in L.items())
      + f', crc {crc0:#010x} kept')
