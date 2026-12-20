"""FA.EXE HG4: the hangar ground sweep only for objects that REACHED the hangar (Kuoyi 2026-12-20: with HG2 and HG3
the stock F-4B put on the Nimitz catapult started in the hangar under the deck; F-14/F-18 were fine).
Never touches the input file.
usage: python fa_hangar_ground4.py IN.EXE OUT.EXE     (input: FA_HC3B = HG2 + TR4b + HC3; moves the HG2 cave to .nz+0x2A0)

HG2 (fa_hangar_ground.py) sweeps from the object + 2 m down so a plane in a hangar stays on the hangar floor; an object
created lower than 2 m under the deck (the F-4B on the catapult) also lands on the hangar floor. HG3 compared with the
object's surface cache obj+0x2F, which FA seems to preset at creation (F-4B still in the hangar).
HG4 keeps its OWN memory: per object (index & 0x7F, from the sweep's first argument) the last surface it returned
and the game clock [0x552928] of that sweep (.nz DATA+0x200 = .nz+0xA00, 8 bytes per slot). The below-sweep hit is
kept only when the same object got a surface within 4 m of it during the last 2 s (riding an elevator down, taxiing
in the hangar); otherwise the stock sweep from 30000 ft decides (= the flight deck). Every result is recorded.
HG4b (Kuoyi: HG4 still put the F-4B in the hangar, r13 on deck): the player's sweeps pass index [0x4F6FBC], which is
0 when the player is the mission's first object, and HG4 treated index 0 as 'no object' (= HG2). Now the object
pointer (2nd argument; the player passes 0x50CE80) decides; a slot only counts once written (clock + 1 stored, 0 = empty).
HG4c (Kuoyi: HJ2 still put every F-4B, AI too, in the hangar): every aircraft's per-frame sweep passes 0x50CE80 (the
current-object copy) + index [0x4F6FBC]; the calls with object pointer 0 (placement, camera, ...) kept the below hit
as HG2 did -> pointer 0 = stock sweep.
HG4d: the camera clamp with the view position 0x573328 (0x4A980D, 0x4A9BD1, 0x4AAE2E) keeps the below hit again.
HG4e (Kuoyi: views still jumped to the deck once he taxied from the elevator into the hangar): other pointer-0 calls
(camera code 0x40E1CD / 0x40E680, ...) take positions near the aircraft. Every accepted per-object hangar hit writes a
'sighting' (x, z, clock + 1; .nz+0xE00, 32 x 16 B, slot index & 31); a pointer-0 sweep keeps its below hit when a
sighting less than 2 s old lies within 1000 units (100 m) in x and z (check subroutine in the old .mt+0x340 slot).
Mission placement has no sightings -> stock (planes start on the deck).
HG4g (Kuoyi: HJ5/HJ6 put F-4B/F6F/F8 in the hangar again; HJ3 had them on deck): the sighting test is OFF
(USE_SIG); pointer-0 sweeps keep the below hit only for the camera (return 0x40E1D2 / 0x40E685, or view position).
HG4h (dump FA_HJL, Kuoyi 2026-12-20): the 'hangar' F-4B sat at y 20 = the SEA under the hull. The sweep returns the
height of the object ORIGIN (surface + |F2 ymin|): sea = 20 for the F-4B (ymin -20), 17 for the F6F, 22 for the F-14.
At spawn (y 0) the below sweep starts at 0 + 20 and found the sea (20 <= 20) whenever |ymin| <= 20, and the old
FLOOR (1 unit) did not reject it; TAB then kept it alive (also via idx & 0x7F collisions with ships at sea).
FLOOR = 60 units: a below hit that low is never a hangar deck (Nimitz hangar floor = 96 + |ymin|) -> stock sweep.
HG4i (Kuoyi: 2nd F-4 dropped to the sea when it taxied to the catapult; plane riding an elevator UP fell into the sea
halfway): TAB slots were shared by every object with the same index & 0x7F (player idx ~490 -> also ships, effects).
Now a slot stores clock+1 (22 bits) | full index << 22 and only counts for the same index; only aircraft (class byte 4
of the object copy) use the below sweep and the memory; the dead sighting writes are gone; CLR clears TAB only.
HG4j: the PLAYER (idx == [0x520A1C]) owns TAB slot 0 alone; others use idx & 0x7F (0 -> 1), so no AI/ship can evict it.
HG4l: see REST below (remembered surface wins over a sea result while it is near).
HG4k (elevator ride UP, FA.DMP 2026-12-20): a STANDING aircraft is never lifted by FA (only 0x411910 on-ground test
sweeps it; 0x4A7530 / 0x416641 y = max(y, ground) do not run), so on a rising platform the F6F stayed at the hangar
floor height (113) while the ground went 113 -> 149, then fell. Now every aircraft object sweep raises pos y to the
result when the result is above y by at most LIFT and above FLOOR
(HG4n: never onto the sea - mission-editor planes placed at ground height on a carrier spawn at y 0 and FA moves
them to a parking spot only if they are still there; HJ12/13/14 lifted them onto the sea first). Was: at most NEAR (40 units; hangar floor -> flight deck is 104).
The CRC32 of the output is forged back to the input's."""
import sys, zlib, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

FLOOR, MARGIN, NEAR, FRESH = 60 << 8, 0x1400, 40 << 8, 512
src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
pe = struct.unpack_from('<I', d, 0x3c)[0]; n = struct.unpack_from('<H', d, pe + 6)[0]
so = pe + 24 + struct.unpack_from('<H', d, pe + 20)[0]
secs = {bytes(d[so + 40 * k:so + 40 * k + 8]).rstrip(b'\0'): struct.unpack_from('<IIII', d, so + 40 * k + 8) for k in range(n)}
assert b'.mt' in secs and b'.nz' in secs
vs, va, rs, ro = secs[b'.mt']
OLD, oco = 0x400000 + va + 0x340, ro + 0x340          # the HG2 cave (cleared)
nvs, nva, nrs, nro = secs[b'.nz']
assert nrs >= 0x400 and nvs >= 0xE00
CAVE, co = 0x400000 + nva + 0x2A0, nro + 0x2A0         # HG4b cave: free .nz raw after the HC3 cave (ends +0x289)
assert d[co:co + 0x160] == bytes(0x160), '.nz+0x2A0 not free'
TAB = 0x400000 + nva + 0xA00
LASTC = 0x400000 + nva + 0x8B0      # HG4f: clock of the previous sweep (clock went back = new mission -> clear TAB + SIG)
USE_SIG = False                     # HG4g: HJ5/HJ6 (sightings) put F-4B/F6F/F8 back in the hangar at the start -> off
SIGUSE = '    call {:#x}\n    test eax, eax\n    jnz done\n'.format(0x400000 + va + 0x340) if USE_SIG else ''
SIGCHK = OLD                       # sighting check subroutine in the old HG2 cave slot (.mt+0x340, 0xC0 B)
SIG, NSIG, SIGR = 0x400000 + nva + 0xE00, 32, 1000 << 8      # HG4e hangar sightings (x, z, clock+1), 16 B each
assert nvs >= 0x1000
off = lambda v: v - 0x401000 + 0x400
CALL, SWEEP, CLOCK, CAMPOS = 0x4ABBD0, 0x42B800, 0x552928, 0x573328
assert d[off(CALL):off(CALL) + 5] == b'\xe8' + struct.pack('<i', OLD - (CALL + 5)), 'needs the HG2 call at 0x4ABBD0'
d[off(CALL) + 1:off(CALL) + 5] = struct.pack('<i', CAVE - (CALL + 5))
d[oco:oco + 0xC0] = bytes(0xC0)          # (HG4e puts its sighting check here: SIGCHK)
ks = Ks(KS_ARCH_X86, KS_MODE_32)
# esp in the cave = 0x4ABAB0's entry esp - 0x78: [esp+0x7C] index, [esp+0x80] object ptr, [esp+0x84] pos ptr, [esp+0x64] start y, [esp+0x70] hit y
sig_asm = f"""
    mov ecx, {(NSIG - 1) * 16}
l_sig:
    mov edx, dword ptr [ecx+{SIG + 8:#x}]
    test edx, edx
    jz l_signext
    mov eax, dword ptr [{CLOCK:#x}]
    inc eax
    sub eax, edx
    cmp eax, {FRESH:#x}
    jae l_signext
    mov edx, dword ptr [esp+0x88]
    mov eax, dword ptr [edx]
    sub eax, dword ptr [ecx+{SIG:#x}]
    cdq
    xor eax, edx
    sub eax, edx
    cmp eax, {SIGR:#x}
    ja l_signext
    mov edx, dword ptr [esp+0x88]
    mov eax, dword ptr [edx+8]
    sub eax, dword ptr [ecx+{SIG + 4:#x}]
    cdq
    xor eax, edx
    sub eax, edx
    cmp eax, {SIGR:#x}
    ja l_signext
    mov eax, 1
    ret
l_signext:
    sub ecx, 16
    jns l_sig
    xor eax, eax
    ret
"""
sigc = bytes(ks.asm('\n'.join(l.strip() for l in sig_asm.splitlines() if l.strip()), SIGCHK)[0]) if USE_SIG else b''
ISCAM = SIGCHK + len(sigc)
import os
CAM = os.environ.get('HG_CAM', 'ret,pos').split(',')   # bisect builds: which camera ground checks keep the hangar floor
CLR_ON = os.environ.get('HG_CLR', '1') == '1'
cam_asm = "    mov eax, dword ptr [esp+0x7C]\n"
if 'ret' in CAM: cam_asm += "    cmp eax, 0x40E1D2\n    je l_r\n    cmp eax, 0x40E685\n    je l_r\n"
cam_asm += f"    cmp dword ptr [esp+0x88], {CAMPOS:#x}\n" if 'pos' in CAM else "    test esp, esp\n"   # ZF=0: no match
cam_asm += "l_r:\n    ret\n"
camc = bytes(ks.asm('\n'.join(l.strip() for l in cam_asm.splitlines() if l.strip()), ISCAM)[0])
CLR = ISCAM + len(camc)
clr_asm = f"""
    mov eax, dword ptr [{CLOCK:#x}]
    cmp eax, dword ptr [{LASTC:#x}]
    jae l_s
    push edi
    push ecx
    mov edi, {TAB:#x}
    mov ecx, 0x100
    xor eax, eax
    rep stosd
    pop ecx
    pop edi
    mov eax, dword ptr [{CLOCK:#x}]
l_s:
    mov dword ptr [{LASTC:#x}], eax
    ret
"""
clrc = bytes(ks.asm('\n'.join(l.strip() for l in clr_asm.splitlines() if l.strip()), CLR)[0])
SLOT = CLR + len(clrc)
slot_asm = """
    movzx ecx, word ptr [esp+0x80]
    mov edx, ecx
    shl edx, 22
    cmp cx, word ptr [0x520A1C]
    jne l_o
    xor ecx, ecx
    ret
l_o:
    and ecx, 0x7F
    jnz l_k
    inc ecx
l_k:
    ret
"""
slotc = bytes(ks.asm('\n'.join(l.strip() for l in slot_asm.splitlines() if l.strip()), SLOT)[0])
LIFT, RMIN = 100 << 8, 20 << 8     # HG4m: FA resets y to the hangar floor (113) while the platform is up to ~150+ -> 40 too small;
                                   # restore only on a sudden drop (> 20 below the remembered surface; a plane rolling off an edge falls slower)
REST = 0x400000 + nva + 0x6F0          # .nz+0x6F0 (raw; needs JB2 first: .nz raw 0x800; HG log code stays below it)
# HG4l (FA.DMP 23:22, elevator ride up): FA's 2nd on-ground sweep of the same tick got the standing plane's y reset to
# the hangar-floor height (113) by FA, so it found only the sea (17) and the plane fell. After a stock sweep, an
# aircraft whose own memory (same idx, <= 16 ticks old) is above the result AND above its y by at most NEAR keeps the
# remembered surface (the HG4k lift then puts it back on the platform). Frame here = cave + 4.
rest_asm = f"""
    mov ecx, dword ptr [esp+0x84]
    test ecx, ecx
    jz l_rr
    cmp byte ptr [ecx], 4
    jne l_rr
    movzx ecx, word ptr [esp+0x80]
    mov edx, ecx
    shl edx, 22
    cmp cx, word ptr [0x520A1C]
    jne l_ro
    xor ecx, ecx
    jmp l_rk
l_ro:
    and ecx, 0x7F
    jnz l_rk
    inc ecx
l_rk:
    xor edx, dword ptr [ecx*8+{TAB + 4:#x}]
    cmp edx, 0x400000
    jae l_rr
    test edx, edx
    jz l_rr
    neg edx
    add edx, dword ptr [{CLOCK:#x}]
    inc edx
    and edx, 0x3FFFFF
    cmp edx, 16
    jae l_rr
    mov eax, dword ptr [ecx*8+{TAB:#x}]
    cmp eax, dword ptr [esp+0x74]
    jle l_rr
    mov edx, dword ptr [esp+0x88]
    mov ecx, eax
    sub ecx, dword ptr [edx+4]
    cmp ecx, {RMIN:#x}
    jl l_rr
    cmp ecx, {LIFT:#x}
    jg l_rr
    mov dword ptr [esp+0x74], eax
l_rr:
    ret
"""
restc = bytes(ks.asm('\n'.join(l.strip() for l in rest_asm.splitlines() if l.strip()), REST)[0])
sigc = sigc + camc + clrc + slotc
assert nrs >= 0x800 and d[nro + 0x6F0:nro + 0x6F0 + len(restc)] == bytes(len(restc)), 'run fa_jbd_sort2.py first (.nz raw 0x800)'
d[nro + 0x6F0:nro + 0x6F0 + len(restc)] = restc
assert len(sigc) <= 0xC0, len(sigc)
LOG_ON = os.environ.get('HG_LOG') == '1'      # diagnostic build: last result per call site (apply after JB2: needs raw >= 0x800)
LOGA, LOGD = 0x400000 + nva + 0x600, 0x400000 + nva + 0xE00      # code .nz+0x600 (raw); .nz+0xE00: ring of 12 x 32 B PLAYER object sweeps (clock >= 64) (ret, idx<<16|clock&0xFFFF, x, y, z, below hit or 0x7fffffff, 0, final); frozen (SCR+0x10) when the player's final drops to <= FLOOR (y logged after the HG4k lift)
LOGCALL = f"    call {LOGA:#x}\n" if LOG_ON else ""
SCR = 0x400000 + nva + 0x8D0     # log build scratch: +0 below hit, +8 ring index, +0x10 frozen; per-slot (idx & 0x7F) 'last final above FLOOR' bytes at .nz+0xF80
STASH = f"    mov dword ptr [{SCR:#x}], eax\n" if LOG_ON else ""
CLRCALL = f"    call {CLR:#x}\n" if CLR_ON else ""
src_asm = f"""
{CLRCALL}    mov eax, dword ptr [esp+0x80]
    test eax, eax
    jz l_b
    cmp byte ptr [eax], 4
    jne miss
l_b:
    mov eax, dword ptr [esp+0x84]
    mov eax, dword ptr [eax+4]
    add eax, {MARGIN:#x}
    mov dword ptr [esp+0x64], eax
    call sweep
    mov eax, dword ptr [esp+0x70]
{STASH}    cmp eax, dword ptr [esp+0x64]
    jg miss
    cmp eax, {FLOOR:#x}
    jle miss
    cmp dword ptr [esp+0x80], 0
    jne obj
    call {ISCAM:#x}
    je done
    jmp miss
obj:
    call {SLOT:#x}
    xor edx, dword ptr [ecx*8+{TAB + 4:#x}]
    cmp edx, 0x400000
    jae miss
    test edx, edx
    jz miss
    neg edx
    add edx, dword ptr [{CLOCK:#x}]
    inc edx
    and edx, 0x3FFFFF
    cmp edx, {FRESH:#x}
    jae miss
    sub eax, dword ptr [ecx*8+{TAB:#x}]
    cdq
    xor eax, edx
    sub eax, edx
    cmp eax, {NEAR:#x}
    jg miss
    jmp record
miss:
    mov dword ptr [esp+0x64], 0x753000
    call sweep
    call {REST:#x}
record:
    mov eax, dword ptr [esp+0x80]
    test eax, eax
    jz done
    cmp byte ptr [eax], 4
    jne done
    call {SLOT:#x}
    mov eax, dword ptr [{CLOCK:#x}]
    inc eax
    and eax, 0x3FFFFF
    or eax, edx
    mov dword ptr [ecx*8+{TAB + 4:#x}], eax
    mov eax, dword ptr [esp+0x70]
    mov dword ptr [ecx*8+{TAB:#x}], eax
done:
    mov eax, dword ptr [esp+0x70]
    cmp eax, {FLOOR:#x}
    jle l_np
    mov ecx, dword ptr [esp+0x80]
    test ecx, ecx
    jz l_np
    cmp byte ptr [ecx], 4
    jne l_np
    mov edx, dword ptr [esp+0x84]
    mov ecx, eax
    sub ecx, dword ptr [edx+4]
    jle l_np
    cmp ecx, {LIFT:#x}
    jg l_np
    mov dword ptr [edx+4], eax
l_np:
{LOGCALL}    mov eax, dword ptr [esp+0x70]
    ret 0x38
sweep:
    mov dword ptr [esp+0x74], 0x7fffffff
    mov ecx, 14
copy:
    push dword ptr [esp+0x3C]
    loop copy
    call {SWEEP:#x}
    ret
"""
cave = bytes(ks.asm('\n'.join(l.strip() for l in src_asm.splitlines() if l.strip()), CAVE)[0])
assert len(cave) <= 0x160, len(cave)
d[co:co + len(cave)] = cave
if LOG_ON:
    assert nrs >= 0x800 and d[nro + 0x600:nro + 0x6F0] == bytes(0xF0), 'HG_LOG needs JB2 first (.nz raw 0x800, +0x600 free)'
    log_asm = f'''
    mov edx, dword ptr [esp+0x84]
    test edx, edx
    je l_x
    cmp byte ptr [edx], 4
    jne l_x
    mov ax, word ptr [esp+0x80]
    cmp ax, word ptr [0x520A1C]
    jne l_x
    cmp dword ptr [{CLOCK:#x}], 64
    jb l_x
    cmp dword ptr [{SCR + 0x10:#x}], 0
    jne l_x
    mov eax, dword ptr [{SCR + 8:#x}]
    xor edx, edx
    mov ecx, 12
    div ecx
    mov ecx, edx
    shl ecx, 5
    add ecx, {LOGD:#x}
    mov eax, dword ptr [esp+0x7C]
    mov dword ptr [ecx], eax
    mov eax, dword ptr [esp+0x80]
    shl eax, 16
    mov ax, word ptr [{CLOCK:#x}]
    mov dword ptr [ecx+4], eax
    mov edx, dword ptr [esp+0x88]
    mov eax, dword ptr [edx]
    mov dword ptr [ecx+8], eax
    mov eax, dword ptr [edx+4]
    mov dword ptr [ecx+12], eax
    mov eax, dword ptr [edx+8]
    mov dword ptr [ecx+16], eax
    mov eax, dword ptr [{SCR:#x}]
    mov dword ptr [ecx+20], eax
    mov dword ptr [ecx+24], 0
    mov eax, dword ptr [esp+0x74]
    mov dword ptr [ecx+28], eax
    inc dword ptr [{SCR + 8:#x}]
    mov dword ptr [{SCR:#x}], 0x7fffffff
    movzx ecx, byte ptr [esp+0x80]
    and ecx, 0x7F
    add ecx, {LOGD + 0x180:#x}
    cmp eax, {FLOOR:#x}
    setg dl
    jg l_keep
    cmp byte ptr [ecx], 0
    je l_keep
    mov dword ptr [{SCR + 0x10:#x}], 1
l_keep:
    mov byte ptr [ecx], dl
l_x:
    ret
'''
    logc = bytes(ks.asm('\n'.join(l.strip() for l in log_asm.splitlines() if l.strip()), LOGA)[0])
    assert len(logc) <= 0xF0, len(logc)
    d[nro + 0x600:nro + 0x600 + len(logc)] = logc
d[oco:oco + len(sigc)] = sigc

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
print(f'{dst}: HG4 cave {CAVE:#x} ({len(cave)} B), table {TAB:#x}, crc {crc0:#010x} kept')
