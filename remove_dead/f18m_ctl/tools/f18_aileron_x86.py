#!/usr/bin/env python3
"""F-22 aileron x86 (tools/shgen/f22/f22_aileron.py, F22_33 logic) for F18M, with a 32-entry AI state table.
Player: roll stick dword 0x5451E8, pitch = sign x stick x MAX / 256; AI: bank-rate of obj+0x21 (45 deg/s = full)."""
MAX = 4551                    # 25 deg
AI_RATE = True                # other aircraft move their ailerons too (F22_29..)
RATE_ALL = False              # check build (B): the player's aircraft uses the AI rule too (sign / feel test)
# F22_29..31 used obj+0x1AB (PLANE +0x50 x roll command %): right for the player (F22_30B) but AI aircraft hardly
# showed it even at x3 gain (Kuoyi 2026-12-01).  F22_32: the AI rule is the bank angle's own rate of change, word
# obj+0x21 (65536 = 360 deg) between frames of the 1/256 s clock dword 0x552928, kept per object in a zero table
# (TABLE entries x 8 B: +0 last bank, +2 deflection, +4 last clock); a second draw in the same tick reuses it.
TABLE = 32                    # index & 0x1F (F18M: 32 entries x 8 B, room)
FULL_DPS = 45                 # deg/s of bank change for full deflection
KD = round(256 * MAX * 360 / (FULL_DPS * 65536))   # d = dbank x KD / dt


def x86(ks, at_va, c4_va, tk, sign, table_va):
    """Player: roll stick dword 0x5451E8 (+ = right).  Others: bank rate (see above); bank angle increasing = LEFT roll
    (Kuoyi, F22_32B reversed), so the side sign is negated;
    smoothed (old + new) / 2; reset when the object was not drawn for 1/4 s."""
    player = '' if RATE_ALL else """
        cmp cx, word ptr [0x520a1c]
        jne ai
        mov eax, dword ptr [0x5451e8]
        imul eax, eax, {SM}
        sar eax, 8
        jmp a0
    ai:"""
    rate = """
        cmp cx, word ptr [0x553838]
        ja wr
        mov edx, dword ptr [ecx*4 + 0x553848]
        test edx, edx
        je wr
        cmp byte ptr [edx], 4
        jne wr
        and ecx, 0x1f
        lea esi, [ebx + ecx*8 + {TB}]
        mov eax, dword ptr [0x552928]
        mov edi, eax
        sub edi, dword ptr [esi + 4]
        je reuse
        mov dword ptr [esi + 4], eax
        movsx eax, word ptr [edx + 0x21]
        movsx ecx, word ptr [esi]
        mov word ptr [esi], ax
        sub eax, ecx
        cwde
        cmp edi, 64
        ja reset
        imul eax, eax, {KD}
        cdq
        idiv edi
        cmp eax, {-MAX}
        jge b1
        mov eax, {-MAX}
    b1:
        cmp eax, {MAX}
        jle b2
        mov eax, {MAX}
    b2:
        movsx ecx, word ptr [esi + 2]
        add eax, ecx
        sar eax, 1
        mov word ptr [esi + 2], ax
        jmp side
    reset:
        xor eax, eax
        mov word ptr [esi + 2], ax
        jmp side
    reuse:
        movsx eax, word ptr [esi + 2]
    side:
        imul eax, eax, {SG}""" if AI_RATE or RATE_ALL else """
        jmp wr"""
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
        je wr""" + player + rate + f"""
    a0:
        cmp eax, {-MAX}
        jge a1
        mov eax, {-MAX}
    a1:
        cmp eax, {MAX}
        jle wr
        mov eax, {MAX}
    wr:
        mov word ptr [ebx + {c4_va + 10} - NXVA], ax
        popad
        popfd
    """
    src = (src.replace('{SM}', str(sign * MAX)).replace('{SG}', str(-sign)).replace('{KD}', str(KD))
           .replace('{TB}', f'{table_va} - NXVA').replace('{-MAX}', str(-MAX)).replace('{MAX}', str(MAX)))
    nx = 0
    for _ in range(4):
        enc = bytes(ks.asm(src.replace('NXVA', str(at_va + 2 + nx)), at_va + 2)[0])
        k = enc.find(b'\xe8\x00\x00\x00\x00') + 5
        if k == nx: break
        nx = k
    assert enc.find(b'\xe8\x00\x00\x00\x00') + 5 == nx
    # the closing pushes are written by hand: keystone turns push 0xffe8 into 66 6a e8 (push imm16)
    enc += b'\x68' + c4_va.to_bytes(4, 'little') + b'\x68' + tk.to_bytes(4, 'little') + b'\xc3'
    return b'\xf0\x00' + enc


