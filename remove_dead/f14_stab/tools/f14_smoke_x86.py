"""F14_RS2: the right stabilator block's x86 also makes the high-G wing-root smoke (lean port of f22_vapor.add_smoke
with F22_17's settings: clear Sidewinder smoke type 10, r 5 -> 18 (4.5 G) / 30 (6.5 G), life 0x60/256 s, sideways
spread, draw-sort push-back CODE+2 = 384 only while puffing, eye above the wing, main view only).
Both roots share one loop (x = +RX then -RX); data addressed from the stab code's call/pop base (no new relocs).
FA calls (stdcall): 0x4d5e58(&m, w1d, w1f, w21) matrix, 0x4d64d8(&v, &m) rotate, 0x443e80(-1, type, &pos, life, r0, r1, 0)."""
import struct
from f22_stabmove_x86 import MAX_UP, MAX_DOWN, ROLL, K

ROOT = (20, 7, 25)                  # right glove / fuselage junction, top (x, up, fwd)
G_LO, G_HI = 0x480, 0x680
PTYPE, R0, R1_LO, R1_HI, LIFE = 10, 5, 18, 30, 0x60
BIAS, EYE_UP = 384, 0
SPREAD_G0, SPREAD_KMAX, SPREAD_DIV, SPREAD_UP = 896, 1900, 4267, 77


def src(c4_va, nx_va, data_va, code_va):
    rx, ru, rf = ROOT
    return f"""
        pushfd
        pushad
        call nx
    nx:
        pop ebx
        jmp dd1
        nop
        nop
        nop
        nop
    dd1:
        xor eax, eax
        xor ebp, ebp
        cmp dword ptr [0x51ce26], 0
        jle wr
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        je wr
        cmp cx, word ptr [0x553838]
        ja wr
        mov edx, dword ptr [ecx*4 + 0x553848]
        test edx, edx
        je wr
        cmp byte ptr [edx], 4
        jne wr
        mov ebp, edx
        cmp cx, word ptr [0x520a1c]
        jne byg
        mov eax, dword ptr [0x5451ec]
        imul eax, eax, {-MAX_UP}
        mov ecx, dword ptr [0x5451e8]
        imul ecx, ecx, {-ROLL}
        add eax, ecx
        sar eax, 8
        jmp a0
    byg:
        mov eax, dword ptr [edx + 0x19b]
        sub eax, 256
        imul eax, eax, {-K}
    a0:
        cmp eax, {-MAX_UP}
        jge a1
        mov eax, {-MAX_UP}
    a1:
        cmp eax, {MAX_DOWN}
        jle wr
        mov eax, {MAX_DOWN}
    wr:
        mov word ptr [ebx + {c4_va + 10 - nx_va}], ax
        xor ecx, ecx
        test ebp, ebp
        je bias
        mov eax, dword ptr [ebp + 0x19b]
        mov esi, {R1_HI}
        cmp eax, {G_HI}
        jge go
        mov esi, {R1_LO}
        cmp eax, {G_LO}
        jl bias
    go:
        sub eax, {SPREAD_G0}
        jge sp0
        xor eax, eax
    sp0:
        cmp eax, {SPREAD_KMAX}
        jle sp1
        mov eax, {SPREAD_KMAX}
    sp1:
        imul dword ptr [ebp + 0x34]
        mov ecx, {SPREAD_DIV}
        idiv ecx
        sub esp, 0x60
        mov dword ptr [esp + 0x58], eax
        movsx eax, word ptr [ebp + 0x21]
        push eax
        movsx eax, word ptr [ebp + 0x1f]
        push eax
        movsx eax, word ptr [ebp + 0x1d]
        push eax
        lea eax, [esp + 0x0c]
        push eax
        mov eax, 0x4d5e58
        call eax
        mov edi, {rx}
    lp:
        mov eax, edi
        shl eax, 8
        mov dword ptr [esp + 0x40], eax
        mov dword ptr [esp + 0x44], {ru << 8}
        mov dword ptr [esp + 0x48], {rf << 8}
        mov eax, dword ptr [esp + 0x58]
        test edi, edi
        jge sg
        neg eax
    sg:
        mov dword ptr [esp + 0x4c], eax
        mov eax, dword ptr [esp + 0x58]
        imul eax, eax, {SPREAD_UP}
        sar eax, 8
        mov dword ptr [esp + 0x50], eax
        mov dword ptr [esp + 0x54], 0
        lea eax, [esp]
        push eax
        lea eax, [esp + 0x44]
        push eax
        mov eax, 0x4d64d8
        call eax
        lea eax, [esp]
        push eax
        lea eax, [esp + 0x50]
        push eax
        mov eax, 0x4d64d8
        call eax
        mov eax, dword ptr [ebp + 0x11]
        add dword ptr [esp + 0x40], eax
        mov eax, dword ptr [ebp + 0x15]
        add dword ptr [esp + 0x44], eax
        mov eax, dword ptr [ebp + 0x19]
        add dword ptr [esp + 0x48], eax
        push 0
        push esi
        push {R0}
        push 1
        lea eax, [esp + 0x50]
        push eax
        push {PTYPE}
        push -1
        mov eax, 0x443e80
        call eax
        test eax, eax
        je np
        mov ecx, dword ptr [eax + 0x40]
        add ecx, {LIFE}
        mov dword ptr [eax + 0x44], ecx
        mov ecx, dword ptr [esp + 0x4c]
        mov dword ptr [eax + 0x22], ecx
        mov ecx, dword ptr [esp + 0x50]
        mov dword ptr [eax + 0x26], ecx
        mov ecx, dword ptr [esp + 0x54]
        mov dword ptr [eax + 0x2a], ecx
    np:
        neg edi
        jl lp
        add esp, 0x60
        xor ecx, ecx
        movsx eax, word ptr [0x51cdac]
        cmp eax, {EYE_UP}
        jl bias
        mov ecx, {BIAS}
    bias:
        mov eax, dword ptr [0x518308]
        cmp eax, dword ptr [ebx + {data_va - nx_va}]
        jle mv0
        mov dword ptr [ebx + {data_va - nx_va}], eax
    mv0:
        mov edx, dword ptr [ebx + {data_va - nx_va}]
        shr edx, 1
        cmp eax, edx
        jl out
        mov word ptr [ebx + {code_va + 2 - nx_va}], cx
    out:
        popad
        popfd
        push 0x7fffff01
        push 0x7fffff02
        ret
    """


def x86(ks, at_va, c4_va, tk, code_va):
    nx, data = at_va + 8, at_va + 11
    for _ in range(6):
        enc = bytes(ks.asm(src(c4_va, nx, data, code_va), at_va + 2)[0])
        k = enc.find(b'\xe8\x00\x00\x00\x00') + 5
        nx2 = at_va + 2 + k
        assert enc[k:k + 7] == b'\x5b\xeb\x04\x90\x90\x90\x90'
        data2 = nx2 + 3
        if (nx2, data2) == (nx, data): break
        nx, data = nx2, data2
    else:
        raise AssertionError('x86 layout did not settle')
    assert enc.count(b'\x68\x01\xff\xff\x7f') == 1 and enc.count(b'\x68\x02\xff\xff\x7f') == 1
    enc = enc.replace(b'\x68\x01\xff\xff\x7f', b'\x68' + struct.pack('<I', c4_va)).replace(b'\x68\x02\xff\xff\x7f', b'\x68' + struct.pack('<I', tk))
    k = data - (at_va + 2)
    enc = enc[:k] + bytes(4) + enc[k + 4:]       # DATA dword (jumped over): the largest projection scale seen, starts 0
    return b'\xf0\x00' + enc
