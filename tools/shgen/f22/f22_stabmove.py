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
import f22_camo, f22_cs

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

# F22_34 automatic pitch thrust vectoring (Kuoyi 2026-12-02), player only, right stabilator block:
# FA's own pitch TV (PLANE flag 0x80, F22.PT $91) is keyboard driven: key handler 0x413C94 calls 0x47AF70(mode, -1),
# which sets byte 0x54B6F8 (pitch TV on) and word 0x54B6AC (mode 3 = up arrow, target -A; mode 4 = down arrow,
# target +A).  The flight step 0x47BD15 drives the TV angle obj+0x2AF (working copy 0x50D12F, +-0x4B00) toward the
# target, A = 0..111 from the speed, 0 on the ground; with the flag off it decays to 0.  The draw sets
# _PLcanardPos = -(obj+0x2AF), and the stock nozzle / AB flame F0s write it into their C4 pitch, so mode 4 turns the
# nozzles trailing edge up = nose up.  F22_34 only set the flag/mode, but FA's per-frame keyboard poll (0x417A10 msg 3
# -> 0x417BC0) calls 0x47AF70(-1,-1) whenever Ctrl+arrow is not held, so the mode was -1 (hold) before every flight
# step and nothing moved.  F22_35: while the stick is pulled (0x5451EC >= TV_THR) set flag 1 + mode -1 (FA then holds
# and applies the angle without driving it) and drive obj+0x2AF ourselves toward FA's own target
#     TV_SIGN x 0x4B00 x A/256 x stick/256,  A = clamp((spd*4-140)*25/60, 0, 100) x 111/100, spd = obj+0x1EE >> 8
# (1/4 of the way per draw).  The object is copied into 0x50CE80 for the flight step and back (0x4628F7 / 0x462980),
# so the write reaches the physics.  F22_36 (Kuoyi: F22_35 correct, do the push too): |stick| >= TV_THR, signed.
#  Stick released: if we switched it on, flag 0 + mode 0 -> FA decays the angle.
# F22_37 (Kuoyi: 0 -> full in 0.5 s, full up -> full down in 1 s, growing gently, not suddenly): a position p moves
# toward the stick (0 below TV_THR) at TV_RATE x 256 units/s (2 -> 512/s), clocked by dword 0x552928 (dt capped
# at 1/8 s); angle = A x smoothstep(|p|/256) with p's sign, so it eases in and out.  We keep control until p is
# back at 0, then hand back (flag 0, mode 0).
AUTO_TV = False
TV_THR = 64                   # quarter pull; angle = speed factor x stick, as FA's own max at full pull
TV_RATE = 2                   # p units per 1/256 s: 0 -> 256 in 0.5 s
TV_SIGN = 1                   # +: same sign as FA's mode 4 (down arrow) target


TV_DEAD = 0                   # F22_39 (Kuoyi 2026-12-23: too sensitive): dead zone; target = (|stick| - DEAD) scaled to 0..256


def tv_target():
    """esi = stick target -256..256 (ecx/edx free here)."""
    if not TV_DEAD:
        return f"""
        cmp esi, {TV_THR}
        jge tvt1
        cmp esi, {-TV_THR}
        jle tvt1
        xor esi, esi
    tvt1:
        cmp esi, 256
        jle tvt2
        mov esi, 256
    tvt2:
        cmp esi, -256
        jge tvt3
        mov esi, -256"""
    assert 256 % (256 - TV_DEAD) == 0
    sh = (256 // (256 - TV_DEAD)).bit_length() - 1
    return f"""
        mov edx, esi
        sar edx, 31
        xor esi, edx
        sub esi, edx
        sub esi, {TV_DEAD}
        jg tvt1
        xor esi, esi
    tvt1:
        shl esi, {sh}
        cmp esi, 256
        jle tvt2
        mov esi, 256
    tvt2:
        xor esi, edx
        sub esi, edx"""


def tv_asm(edi_load):
    """auto pitch TV (F22_37) x86, run for the PLAYER's aircraft: expects [esp] = the object (pushed edx) after its
    own `push eax; push edx`; edi_load points edi at the 8-byte state.  Shared with ww2auto TV (YF-23, 2026-12-22)."""
    return f"""
        push eax
        push edx
        {edi_load}
        mov ecx, dword ptr [0x552928]
        mov eax, ecx
        sub eax, dword ptr [edi + 4]
        mov dword ptr [edi + 4], ecx
        test eax, eax
        jge tvd1
        xor eax, eax
    tvd1:
        cmp eax, 32
        jle tvd2
        mov eax, 32
    tvd2:
        imul eax, eax, {TV_RATE}
        mov esi, dword ptr [0x5451ec]
{tv_target()}
    tvt3:
        movsx ecx, word ptr [edi + 2]
        cmp byte ptr [edi], 0
        jne tvmv
        test esi, esi
        je tvx
        xor ecx, ecx
    tvmv:
        cmp ecx, esi
        jge tvdn
        add ecx, eax
        cmp ecx, esi
        jle tvst
        mov ecx, esi
        jmp tvst
    tvdn:
        sub ecx, eax
        cmp ecx, esi
        jge tvst
        mov ecx, esi
    tvst:
        mov word ptr [edi + 2], cx
        mov byte ptr [edi], 1
        mov byte ptr [0x54b6f8], 1
        mov word ptr [0x54b6ac], -1
        mov esi, ecx
        mov eax, ecx
        cdq
        xor eax, edx
        sub eax, edx
        mov ecx, eax
        imul ecx, eax
        lea edx, [ecx + ecx*2]
        shl edx, 8
        imul ecx, eax
        add ecx, ecx
        sub edx, ecx
        sar edx, 16
        mov ecx, edx
        mov edx, dword ptr [esp]
        mov eax, dword ptr [edx + 0x1ee]
        sar eax, 8
        lea eax, [eax*4 - 140]
        imul eax, eax, 25
        cdq
        push ecx
        mov ecx, 60
        idiv ecx
        pop ecx
        test eax, eax
        jge tv1
        xor eax, eax
    tv1:
        cmp eax, 100
        jle tv2
        mov eax, 100
    tv2:
        imul eax, eax, {0x4b00 * 111 // 100}
        imul eax, ecx
        sar eax, 16
        test esi, esi
        jge tv3
        neg eax
    tv3:
        imul eax, eax, {TV_SIGN}
        mov edx, dword ptr [esp]
        mov dword ptr [edx + 0x2af], eax
        test esi, esi
        jne tvx
        mov byte ptr [edi], 0
        mov byte ptr [0x54b6f8], 0
        mov word ptr [0x54b6ac], 0
    tvx:
        pop edx
        pop eax"""


def x86(ks, at_va, c4_va, tk, side='R', tv_va=None):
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
TVCODE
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
    tv = ''
    if tv_va is not None:
        # state: +0 byte active, +2 word p (-256..256, eased position), +4 dword last clock (1/256 s)
        tv = tv_asm(f'lea edi, [ebx + {tv_va} - nx_va]')
    src = src.replace('TVCODE', tv)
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
    """Works on F22.SH and on ATF.SH, whose stabilator faces partly sit behind f22_camo / f22_stab jumps (f22_cs)."""
    P = f22_cs.Patch(d); c, va = P.c, P.va
    assert c[0x80] == 0x82 and struct.unpack_from('<H', c, 0x82)[0] == 290
    V = {i: struct.unpack_from('<hhh', c, 0x86 + 6 * i) for i in range(290)}
    lo = 0x86 + 6 * 290
    hi = next(o for o in range(lo, len(c) - 6) if c[o] == 0x82 and c[o + 1] == 0 and struct.unpack_from('<HH', c, o + 2) == (76, 0))
    to_local = lambda p: (p[0], p[1] - PIVOT_FWD, p[2] - PIVOT_UP)
    for side, want in (('R', lambda f: set(f['idx']) in R_TRI + R_PENT), ('L', lambda f: set(f['idx']) == L_PENT)):
        regs = f22_cs.regions(c, va, lo, hi, want)
        nf = sum(k == 'face' for r in regs for k, _ in r[1])
        assert nf == (4 if side == 'R' else 2), (side, nf, [hex(r[0]) for r in regs])
        if side == 'R':
            main = next(r for r in regs if any(k == 'face' and set(x['idx']) in R_PENT for k, x in r[1]))
        else:
            main = regs[0]
        items = main[1] + [it for r in regs if r is not main for it in r[1]]
        part, top = f22_cs.part_bytes(c, V, items, SLOT, to_local, lambda n: n)
        tv_va = va + P.data(8) if (AUTO_TV and side == 'R') else None
        at, _ = P.block(lambda ks, a, c4, tk: x86(ks, a, c4, tk, side, tv_va), (0, PIVOT_UP, PIVOT_FWD), (0, 0, 0), main[2], part=part)
        P.hook(main, at)
        for r in regs:
            if r is not main: P.skip(r)
        log(f'stabmove {side}: regions {[hex(r[0]) for r in regs]} (hook {hex(main[0])}), slots {SLOT}..{top - 1}')
    return P.build()


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    out = stabmove(open(src, 'rb').read())
    assert len(out) < 65536
    open(dst, 'wb').write(out); print('wrote', dst, len(out))
