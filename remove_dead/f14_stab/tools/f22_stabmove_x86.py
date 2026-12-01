import struct
K = 3                         # C4 units per G/256: 768 per G = 4.2 deg per G
MAX_UP, MAX_DOWN = 4551, 2730  # 25 deg trailing edge up, 15 deg down
ROLL = MAX_UP // 2           # F22_28 differential tail: full roll stick = 12.5 deg, half the pitch travel
STATIC = False                # bisect: F0 is a plain jump to the C4 (no G read, pitch stays 0)


def x86(ks, at_va, c4_va, tk, side='R'):
    if STATIC:
        return b'\xf0\x00\x68' + struct.pack('<I', c4_va) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
    src = f"""
        pushfd
        pushad
        call nx
    nx:
        pop ebx
        xor eax, eax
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
        cmp cx, word ptr [0x520a1c]
        jne byg
        mov eax, dword ptr [0x5451ec]
        imul eax, eax, {-MAX_UP}
        mov ecx, dword ptr [0x5451e8]
        imul ecx, ecx, {(-1 if side == 'R' else 1) * ROLL}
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
        mov word ptr [ebx + {c4_va + 10} - nx_va], ax
        popad
        popfd
        push 0x7fffff01
        push 0x7fffff02
        ret
    """
    # keystone has no "label - const" across symbols: assemble twice to learn nx's address
    nx_off = None
    for _ in range(3):
        s = src.replace('nx_va', str(at_va + 2 + (nx_off or 0)) if nx_off is not None else '0')
        enc = bytes(ks.asm(s, at_va + 2)[0])
        k = enc.find(b'\xe8\x00\x00\x00\x00')
        new = k + 5
        if new == nx_off: break
        nx_off = new
    s = src.replace('nx_va', str(at_va + 2 + nx_off))
    enc = bytes(ks.asm(s, at_va + 2)[0])
    assert enc.find(b'\xe8\x00\x00\x00\x00') + 5 == nx_off
    # keystone assembles `push 0xff80..0xffff` as a 2-byte push imm8: emit the imm32 pushes by hand
    assert enc.count(b'\x68\x01\xff\xff\x7f') == 1 and enc.count(b'\x68\x02\xff\xff\x7f') == 1
    enc = enc.replace(b'\x68\x01\xff\xff\x7f', b'\x68' + struct.pack('<I', c4_va)).replace(b'\x68\x02\xff\xff\x7f', b'\x68' + struct.pack('<I', tk))
    return b'\xf0\x00' + enc


