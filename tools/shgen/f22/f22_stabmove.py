#!/usr/bin/env python3
"""F-22 all-moving stabilators that follow the pitch input (test, Kuoyi 2026-12-01).

FA has no SH variable for the elevator, so the deflection comes from the drawn aircraft's load factor
(dword obj+0x19B = G x 256, obj = [0x553848 + word[0x580BEC]*4], the same field f22_vapor reads): pulling the stick
raises G, pushing lowers it, so it follows the pilot's (or the AI's) pitch input with FA's G onset lag.

    pitch = clamp(-(G - 1 G) x K, -MAX_UP, +MAX_DOWN)        (C4 pitch units, 65536 = 360 deg)

F22_26 (Kuoyi: at low speed a full pull hardly raises the G): the player's own aircraft (word[0x580BEC] ==
word[0x520A1C]) uses the pitch stick instead, dword 0x5451EC (-256 push .. +256 pull; the keyboard handler
0x417921 sets it to +-0x100, the joystick code 0x410E8D..0x410F3E writes it too):
    pitch = clamp(-stick x MAX_UP / 256, -MAX_UP, +MAX_DOWN)     (full pull = 25 deg TE up)
Other aircraft (AI) keep the G rule, since the stick global only holds the player's input.

F22_28 (Kuoyi): differential tail on the player's aircraft: + roll stick dword 0x5451E8 (+ = right) x ROLL / 256,
the side you roll to goes trailing edge up (right roll: right stab TE up, left TE down), added to the pitch value
before the clamp.

Positive C4 pitch lifts the part's forward edge (as the gallery's rotateDeg, and the stock nose gear F0 writes +0xA),
so a pull (G > 1) gives a negative pitch = trailing edge up.

Each stabilator (top + bottom faces, after f22_stab: right = triangle 158 159 160/161 + pentagon 191 158 160 192 193,
left = 5-gon 264 263 262 234 265) becomes a C4 part about a spanwise axis through (x 0, up PIVOT_UP, fwd PIVOT_FWD):
  * right: the pentagon pair (in place in the main code) becomes an F0 trampoline to block R; the triangle pair is
    skipped with a 38 jump.
  * left: the stab F0 jump that drew the first 5-gon now goes to block L; the second one becomes a 38 jump.
  * block = F0 (x86 above writes the C4's pitch) -> C4 -> F0 jump back to where the old faces ended; part = range
    header + 82 (slots SLOT..) + the old faces with part-relative points and u16 indices + 1E.
Run last (after f22_stab, vapour and badge); LODs 2 and 3 keep fixed stabilators.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, parse_face, insert_blocks, FACE_OPS
import f22_camo

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
PIVOT_UP, PIVOT_FWD = 1, -50
K = 3                         # C4 units per G/256: 768 per G = 4.2 deg per G
MAX_UP, MAX_DOWN = 4551, 2730  # 25 deg trailing edge up, 15 deg down
ROLL = MAX_UP // 2           # F22_28 differential tail: full roll stick = 12.5 deg, half the pitch travel
SLOT = 700                    # vertex slots 700.. (gear 594..684, vapour 820..)
HEADER = bytes.fromhex('99004800f200')   # range header before a C4 target, as the stock gear parts
R_TRI, R_PENT = ({158, 159, 160}, {158, 159, 161}), ({191, 158, 160, 192, 193}, {191, 158, 161, 192, 193})
L_PENT = {264, 263, 262, 234, 265}


def faces(c):
    out = []
    for o in range(0x86 + 6 * 290, len(c) - 8):
        if c[o] != 0xFC: continue
        f = parse_face(c, o)
        if not f or f['end'] > len(c) or f['fl'] & 0xF000 or (f['fl'] & 0xFF) not in FACE_OPS: continue
        if max(f['idx']) >= 290 or len(set(f['idx'])) != f['n']: continue
        out.append(f)
    return out


def is_jump(c, o):
    return c[o] == 0xF0 and c[o + 1] == 0 and c[o + 2] == 0x68 and c[o + 7] == 0x68 and c[o + 12] == 0xC3


def skip(c, o, end):
    """`38 rel16` from o to end, rest filled with 1E."""
    c[o:end] = b'\x38' + struct.pack('<h', end - (o + 3)) + b'\x1e' * (end - o - 3)


def part_bytes(V, fl_list, at):
    """Range header + 82 + faces (+1E) for the vertices used by fl_list, positions relative to the pivot."""
    used = sorted({i for f in fl_list for i in f['idx']})
    slot = {i: SLOT + k for k, i in enumerate(used)}
    rel = {i: (V[i][0], V[i][1] - PIVOT_FWD, V[i][2] - PIVOT_UP) for i in used}     # (x, fwd, up)
    b = bytearray(HEADER)
    b += struct.pack('<BBHH', 0x82, 0, len(used), SLOT * 8) + b''.join(struct.pack('<hhh', *rel[i]) for i in used)
    for f in fl_list:
        fl = f['fl'] | 0x400                               # slots > 255: u16 indices
        assert fl & 0x60 and fl & 0x200 and not fl & 4, hex(fl)
        nrm = f['head'][4:10]
        x, fw, up = rel[f['idx'][0]]
        b += b'\xFC' + struct.pack('<HH', fl, f['col']) + nrm + struct.pack('<bbb', x, up, fw)
        b += bytes([f['n']]) + b''.join(struct.pack('<H', slot[i]) for i in f['idx'])
    b += b'\x1e'
    return bytes(b), SLOT + len(used)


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
        push {c4_va:#x}
        push {tk:#x}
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
    return b'\xf0\x00' + enc


def stabmove(d, log=print):
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    d = bytearray(d)
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']]); va = code['va']
    assert c[0x80] == 0x82 and struct.unpack_from('<H', c, 0x82)[0] == 290
    V = [struct.unpack_from('<hhh', c, 0x86 + 6 * i) for i in range(290)]
    F = faces(c)
    tri = sorted((f for f in F if set(f['idx']) in R_TRI), key=lambda f: f['o'])
    pent = sorted((f for f in F if set(f['idx']) in R_PENT), key=lambda f: f['o'])
    lp = sorted((f for f in F if set(f['idx']) == L_PENT), key=lambda f: f['o'])
    assert len(tri) == 2 and len(pent) == 2 and len(lp) == 2, (len(tri), len(pent), len(lp))
    assert tri[0]['end'] == tri[1]['o'] and pent[0]['end'] == pent[1]['o']
    # the left faces sit in f22_stab's block; find the main-code F0 jumps that reach them and where they return
    ljump = []
    for f in lp:
        js = [o for o in range(0x86, len(c) - 13) if is_jump(c, o) and struct.unpack_from('<I', c, o + 3)[0] - va == f['o']]
        assert len(js) == 1, js
        e = f['end']; assert is_jump(c, e)
        ljump.append((js[0], struct.unpack_from('<I', c, e + 3)[0] - va))
    tail = c.find(SIG); tk = f22_camo.thunk(c)
    blk = bytearray(); relocs = []; jumps = {}
    for side, fl_list, ret in (('R', pent + tri, pent[1]['end']), ('L', lp, ljump[0][1])):
        at = tail + len(blk)
        f0_len = 0
        for _ in range(4):                                 # the C4 sits right after the F0: its length depends on the disp
            n2 = len(x86(ks, va + at, va + at + f0_len, tk, side))
            if n2 == f0_len: break
            f0_len = n2
        c4 = at + f0_len; back = c4 + 16; part = back + 13 + len(HEADER)
        f0 = x86(ks, va + at, va + c4, tk, side); assert len(f0) == f0_len
        pb, top = part_bytes(V, fl_list, part)
        b = bytearray(f0)
        b += struct.pack('<BB6h', 0xC4, 0, 0, PIVOT_UP, PIVOT_FWD, 0, 0, 0) + struct.pack('<h', part - (c4 + 16))
        b += b'\xf0\x00\x68' + struct.pack('<I', va + ret) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
        assert at + len(b) + len(HEADER) == part
        b += pb
        relocs += [at - tail + len(f0) - 10, at - tail + len(f0) - 5, back - tail + 3, back - tail + 8]
        blk += b; jumps[side] = at
        log(f'stabmove {side}: block {len(b)} bytes, slots {SLOT}..{top - 1}')
    # hooks in the main code
    o = pent[0]['o']; c[o:pent[1]['end']] = b'\xf0\x00\x68' + struct.pack('<I', va + jumps['R']) + b'\x68' + struct.pack('<I', tk) + b'\xc3' + b'\x1e' * (pent[1]['end'] - o - 13)
    hook_abs = [o + 3, o + 8]
    skip(c, tri[0]['o'], tri[1]['end'])
    # the second left jump: only its first 3 bytes become `38 rel16` straight to where that face's block returned.
    # Its two imm32 keep their .reloc entries, so they must stay real addresses (F22_23/24 wrote 1E there: FA's SH
    # loader crashed on the reloc that no longer pointed into the image)
    o, ret = ljump[1]
    c[o] = 0x38; struct.pack_into('<h', c, o + 1, ret - (o + 3))
    L = len(blk)
    # thunk is after the signature: it moves by L with the insert
    for r in relocs:
        if struct.unpack_from('<I', blk, r)[0] == tk: struct.pack_into('<I', blk, r, tk + L)
    struct.pack_into('<I', c, hook_abs[1], tk + L)
    out = bytearray(insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs, extra_abs=hook_abs))
    # the first left jump keeps its .reloc entry; written after the insert so it is not moved with the tail
    pe, opt, secs = pe_sections(out); code = next(s for s in secs if s['name'] == 'CODE')
    struct.pack_into('<I', out, code['ro'] + ljump[0][0] + 3, va + jumps['L'])
    return bytes(out)


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    out = stabmove(open(src, 'rb').read())
    assert len(out) < 65536
    open(dst, 'wb').write(out); print('wrote', dst, len(out))
