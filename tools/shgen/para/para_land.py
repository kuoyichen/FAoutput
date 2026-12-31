#!/usr/bin/env python3
"""PARA_3: the paratrooper turns into FA's running man (RUNNER.NT) when it lands. SH-only, no EXE patch.

Input = PARA.SH from para_eject.py (factory EJECT.SH locked to the chute pose).
Its first F0 (CODE 0x35) runs at the start of every draw. Its `cmp word [_PLstate],0x22 / jmp` (10 bytes at
VA 0x103E, already made a plain jump by para_eject) becomes `call sub / jmp 0x1057`; the sub sits before the
signature and only uses fixed FA.EXE addresses:
  obj  = [0x553848 + word[0x580BEC]*4]             drawn object (the PARA projectile)
  skip if age = word[0x5528C8] - word[obj+0xE8] >= 1000 qs  (already landed)
  surf = 0x4ABAB0(0, 0, &obj.pos, 0, 0, 3)            ground / deck height under it (ft<<8)
  if obj.y - surf <= 30 ft (feet are 11 ft below the origin):
     0x47CEB0([0x4EB608], "runner.NT", side obj+9, &spawn(x, surf, z), &goal(x+-100 ft, surf, z+-100 ft),
              life 15..24)  = the stock spawner FA uses for crew running from a wrecked vehicle (0x47D0F0)
     word[obj+0xE8] = clock - 2000  -> _PROJProc removes it quietly next frame (age > removal 400; damage 0,
              so 0x4C15D0 does no blast) instead of the landing explosion.
The sub first checks the first bytes of 0x4ABAB0 / 0x47CEB0, so web viewers (no FA.EXE behind the SH) skip it.
--quiet (PARA_4, Kuoyi 2026-12-31: spawning the runner broke the cockpit view on landing): no runner, only the
quiet expiry, so the paratrooper just vanishes at the ground instead of exploding.
usage: para_land.py [--quiet] SH/PARA.SH OUT.SH
"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

QUIET = "--quiet" in sys.argv
if QUIET: sys.argv.remove("--quiet")
src, dst = sys.argv[1:3]
d = bytearray(open(src, 'rb').read())
pe, opt, secs = pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE')
c = bytearray(d[code['ro']:code['ro'] + code['vs']])
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
tail = c.rfind(SIG)
VA = lambda off: code['va'] + off
HOOK = 0x103E - code['va']
assert c[HOOK:HOOK+10] == bytes.fromhex('66833df648000022eb0f'), c[HOOK:HOOK+10].hex()

SPAWN = """
    sub esp, 24
    mov eax, dword ptr [esi + 0x11]
    mov dword ptr [esp], eax
    mov dword ptr [esp + 12], eax
    mov dword ptr [esp + 4], ebx
    mov dword ptr [esp + 16], ebx
    mov eax, dword ptr [esi + 0x19]
    mov dword ptr [esp + 8], eax
    mov dword ptr [esp + 20], eax
    mov ecx, 200
    mov eax, 0x4562F0
    call eax
    movsx eax, ax
    sub eax, 100
    shl eax, 8
    add dword ptr [esp + 12], eax
    mov ecx, 200
    mov eax, 0x4562F0
    call eax
    movsx eax, ax
    sub eax, 100
    shl eax, 8
    add dword ptr [esp + 20], eax
    mov ecx, 10
    mov eax, 0x4562F0
    call eax
    movsx eax, ax
    add eax, 15
    push eax
    lea eax, [esp + 16]
    push eax
    lea eax, [esp + 8]
    push eax
    movzx eax, byte ptr [esi + 9]
    push eax
    push 0x4F81C4
    push dword ptr [0x4EB608]
    mov eax, 0x47CEB0
    call eax
    add esp, 24
"""
ASM = """
    pushad
    cmp dword ptr [0x4ABAB0], 0x6630EC83
    jne done
    cmp dword ptr [0x47CEB0], 0x0824448B
    jne done
    movzx eax, word ptr [0x580BEC]
    mov esi, dword ptr [0x553848 + eax*4]
    test esi, esi
    je done
    mov ax, word ptr [0x5528C8]
    sub ax, word ptr [esi + 0xE8]
    cmp ax, 1000
    jae done
    push 3
    push 0
    push 0
    lea eax, [esi + 0x11]
    push eax
    push 0
    push 0
    mov ebx, 0x4ABAB0
    call ebx
    mov ebx, eax
    mov ecx, dword ptr [esi + 0x15]
    sub ecx, eax
    cmp ecx, 0x1E00
    jg done
{SPAWN}    movzx eax, word ptr [0x580BEC]
    mov esi, dword ptr [0x553848 + eax*4]
    mov ax, word ptr [0x5528C8]
    sub ax, 2000
    mov word ptr [esi + 0xE8], ax
done:
    popad
    ret
"""
ASM = ASM.replace("{SPAWN}", "" if QUIET else SPAWN)
ks = Ks(KS_ARCH_X86, KS_MODE_32)
sub, _ = ks.asm(ASM, 0)
sub = bytes(sub)
# position-independent: all absolutes are FA.EXE addresses, calls are through registers
blk = sub + b'\x90' * ((-len(sub)) % 4)
out = insert_blocks(d, pe, secs, code, bytearray(c), tail, blk)
# patch the hook (in place; before the insertion point so offsets unchanged)
pe2, _, secs2 = pe_sections(out)
code2 = next(s for s in secs2 if s['name'] == 'CODE')
ro = code2['ro']
sub_va = VA(tail)
call_at = VA(HOOK)
rel = sub_va - (call_at + 5)
jmp_from = call_at + 7
hook = b'\xE8' + struct.pack('<i', rel) + b'\xEB' + bytes([0x1057 - jmp_from]) + b'\x90' * 3
out[ro + HOOK: ro + HOOK + 10] = hook
# drop the base relocation of the old cmp operand (VA 0x1041), it now lies inside the call
rel_s = next(s for s in secs2 if s['name'] == '.reloc')
rdir = pe2 + 24 + 96 + 8 * 5
rva, rsz = struct.unpack_from('<II', out, rdir)
p = rel_s['ro'] + (rva - rel_s['va']); end = p + rsz; hit = 0
while p < end:
    page, sz = struct.unpack_from('<II', out, p)
    if sz < 8: break
    for k in range((sz - 8) // 2):
        e = struct.unpack_from('<H', out, p + 8 + 2 * k)[0]
        if e >> 12 and page + (e & 0xFFF) == 0x1041:
            struct.pack_into('<H', out, p + 8 + 2 * k, 0); hit += 1
    p += sz
assert hit == 1, hit
open(dst, 'wb').write(out)
print(dst, len(out), 'bytes, sub', len(sub), 'B at VA', hex(sub_va))
