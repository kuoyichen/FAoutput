"""F14_RS3 (Kuoyi 2026-12-01, the F22_33 fix for AI aircraft): both stabilator blocks call one shared routine STAB
(placed inside the right block, jumped over) that returns the pitch for the aircraft being drawn:
  * player: pitch stick + differential roll stick (as RS1/RS2);
  * AI: pitch from G (as before) + differential tail from the aircraft's bank-angle rate (F22_32/33 rule:
    word obj+0x21, 65536 = 360 deg, increasing = LEFT roll; clock dword 0x552928, 1/256 s), full ROLL (12.5 deg)
    at FULL_DPS deg/s, (old + new) / 2, reset when not drawn for 64/256 s, a second draw in the same tick reuses it.
Per-object state: TABLE entries x 4 B (+0 last bank word, +2 clock low byte, +3 deflection / 32 as signed byte),
index = object index & (TABLE - 1), in a zero area appended to the blocks.  Index collisions between two F-14s only
mix their tail motion.  The right block keeps the RS2 smoke code (ebp = obj, ebx = its call/pop base).
"""
import struct
from f22_stabmove_x86 import MAX_UP, MAX_DOWN, ROLL, K
import f14_smoke_x86 as SM

TABLE = 32
FULL_DPS = 45
KR = round(ROLL * 360 * 256 / (65536 * FULL_DPS))      # d = (old bank - new bank) x KR / dt

STAB = """
    stab:
        xor eax, eax
        xor ebp, ebp
        cmp dword ptr [0x51ce26], 0
        jle sx
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        je sx
        cmp cx, word ptr [0x553838]
        ja sx
        mov edx, dword ptr [ecx*4 + 0x553848]
        test edx, edx
        je sx
        cmp byte ptr [edx], 4
        jne sx
        mov ebp, edx
        cmp cx, word ptr [0x520a1c]
        jne ai
        mov eax, dword ptr [0x5451ec]
        imul eax, eax, {-MAX_UP}
        mov ecx, dword ptr [0x5451e8]
        imul ecx, ecx, {ROLL}
        imul ecx, edi
        add eax, ecx
        sar eax, 8
        jmp cl0
    ai:
        call t0
    t0:
        pop esi
        and ecx, {TMASK}
        lea esi, [esi + ecx*4 + {TB_T0}]
        mov al, byte ptr [0x552928]
        mov ah, byte ptr [esi + 2]
        mov byte ptr [esi + 2], al
        sub al, ah
        movzx ecx, al
        jecxz reuse
        mov ax, word ptr [esi]
        mov dx, word ptr [ebp + 0x21]
        mov word ptr [esi], dx
        sub ax, dx
        cwde
        cmp ecx, 64
        ja reset
        imul eax, eax, {KR}
        cdq
        idiv ecx
        cmp eax, {-ROLL}
        jge r1
        mov eax, {-ROLL}
    r1:
        cmp eax, {ROLL}
        jle r2
        mov eax, {ROLL}
    r2:
        movsx ecx, byte ptr [esi + 3]
        shl ecx, 5
        add eax, ecx
        sar eax, 1
        mov ecx, eax
        sar ecx, 5
        mov byte ptr [esi + 3], cl
        jmp dif
    reset:
        xor eax, eax
        mov byte ptr [esi + 3], al
        jmp dif
    reuse:
        movsx eax, byte ptr [esi + 3]
        shl eax, 5
    dif:
        imul eax, edi
        mov ecx, eax
        mov eax, dword ptr [ebp + 0x19b]
        sub eax, 256
        imul eax, eax, {-K}
        add eax, ecx
    cl0:
        cmp eax, {-MAX_UP}
        jge c1
        mov eax, {-MAX_UP}
    c1:
        cmp eax, {MAX_DOWN}
        jle sx
        mov eax, {MAX_DOWN}
    sx:
        ret
"""


def _fill(s, **kw):
    for k, v in dict(MAX_UP=MAX_UP, MAX_DOWN=MAX_DOWN, ROLL=ROLL, K=K, KR=KR, TMASK=TABLE - 1, **kw).items():
        s = s.replace('{-' + k + '}', str(-int(v))).replace('{' + k + '}', str(int(v)))
    return s


def _asm(ks, at_va, src_fn, labels):
    """Assemble until the given label addresses (found by marker search) settle.  src_fn(addr dict) -> source."""
    A = {k: at_va + 2 for k in labels}
    for _ in range(8):
        enc, _n = ks.asm(src_fn(A), at_va + 2); enc = bytes(enc)
        B = labels_fn(enc, at_va)
        if B == A: return enc, A
        A = B
    raise AssertionError('layout did not settle')


def labels_fn(enc, at_va):
    out = {}
    k = enc.find(b'\xe8\x00\x00\x00\x00')                 # first call $+5 = nx
    out['nx'] = at_va + 2 + k + 5
    k2 = enc.find(b'\xe8\x00\x00\x00\x00', k + 5)         # second = t0 inside STAB (right block only)
    out['t0'] = at_va + 2 + k2 + 5 if k2 >= 0 else None
    j = enc.find(b'\x90\x90\x90\x90\xcc')                 # DATA marker
    out['data'] = at_va + 2 + j if j >= 0 else None
    s = enc.find(b'\x31\xc0\x31\xed\x83\x3d')              # stab: xor eax,eax; xor ebp,ebp; cmp dword ptr
    out['stab'] = at_va + 2 + s if s >= 0 else None
    return out


STATE = {}


def x86_right(ks, at_va, c4_va, tk, code_va, table_va, with_smoke=True):
    smoke = SM.src(c4_va, 0x11111111, 0x22222222, code_va)
    # keep the smoke part from `xor ecx, ecx` after the C4 write (the stab compute is replaced)
    smoke = smoke[smoke.index('        xor ecx, ecx\n        test ebp, ebp'):]
    def src(A):
        nx, t0, data = A['nx'], A['t0'] or at_va, A['data'] or at_va
        sm = smoke.replace(str(0x22222222 - 0x11111111), 'X')  # not used: rebuilt below
        sm = SM.src(c4_va, nx, data, code_va)
        sm = sm[sm.index('        xor ecx, ecx\n        test ebp, ebp'):]
        if not with_smoke:                              # F14Wing: tails only, no smoke / sort-word code
            sm = sm[sm.index('    out:'):]
        return f"""
        pushfd
        pushad
        call nx
    nx:
        pop ebx
        jmp over
        nop
        nop
        nop
        nop
        int3
""" + _fill(STAB, TB_T0=table_va - t0) + f"""
    over:
        mov edi, -1
        call stab
        mov word ptr [ebx + {c4_va + 10 - nx}], ax
""" + sm
    enc, A = _asm(ks, at_va, src, ['nx', 't0', 'data', 'stab'])
    assert enc.count(b'\x68\x01\xff\xff\x7f') == 1 and enc.count(b'\x68\x02\xff\xff\x7f') == 1
    enc = enc.replace(b'\x68\x01\xff\xff\x7f', b'\x68' + struct.pack('<I', c4_va)).replace(b'\x68\x02\xff\xff\x7f', b'\x68' + struct.pack('<I', tk))
    k = A['data'] - (at_va + 2)
    assert enc[k:k + 5] == b'\x90\x90\x90\x90\xcc'
    enc = enc[:k] + bytes(4) + enc[k + 4:]              # DATA dword = 0 (largest projection scale seen)
    STATE['stab'] = A['stab']
    return b'\xf0\x00' + enc


def x86_left(ks, at_va, c4_va, tk):
    stab = STATE['stab']
    def src(A):
        nx = A['nx']
        return f"""
        pushfd
        pushad
        call nx
    nx:
        pop ebx
        mov edi, 1
        call {stab:#x}
        mov word ptr [ebx + {c4_va + 10 - nx}], ax
        popad
        popfd
        push 0x7fffff01
        push 0x7fffff02
        ret
"""
    enc, A = _asm(ks, at_va, src, ['nx'])
    enc = enc.replace(b'\x68\x01\xff\xff\x7f', b'\x68' + struct.pack('<I', c4_va)).replace(b'\x68\x02\xff\xff\x7f', b'\x68' + struct.pack('<I', tk))
    return b'\xf0\x00' + enc
