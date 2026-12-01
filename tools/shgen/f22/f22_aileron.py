#!/usr/bin/env python3
"""F-22 shorter flaperons + moving ailerons (Kuoyi 2026-12-01, from the Lockheed "F-22 flight control surfaces" chart:
flaperon inboard, aileron outboard, aileron +-25 deg).

Stock F22.SH draws each wing's trailing-edge surface as one part with two states (flaps up / flaps down, buffers of
11 vertices at slots 325 / 314 right and 358 / 347 left, absolute coordinates): an inboard panel from the root to a
streamwise edge at x 44 (right) / -46 (left), and an outboard panel from there to the clipped tip.

  * flaperon = the inboard panel only (both side edges streamwise, so parallel); its flap up/down logic is kept.
  * aileron = the outboard panel (flaps-up geometry), a C4 part rotating about its hinge line
    (44,-22) -> (64,-27) right, (-46,-22) -> (-64,-27) left.  C4 heading = hinge sweep, pitch = deflection: FA applies
    the C4 pitch first and then the heading (0x4ceb70 / 0x4cedb8 build M = P.H, vertices use M^T), so the part's
    vertices are stored in a frame whose x axis is the hinge.
  * in each of the four buffers the outboard face pair becomes an F0 jump to a block: x86 (deflection) -> C4 ->
    F0 back to where the pair ended.  The two blocks of a side share one aileron part.
  * deflection: the player's roll stick, dword 0x5451E8 (-256 left .. +256 right, keyboard 0x41799C/0x4179A5),
    pitch = -+stick x MAX / 256 (right roll: right aileron trailing edge up, left down); AI aircraft (F22_29): their roll
    rate obj+0x1AB, full deflection at full roll command (see x86).
Run before f22_stabmove (it is independent of it).
"""
import math, struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, parse_face, insert_blocks, FACE_OPS
import f22_camo, f22_cs

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
MAX = 4551                    # 25 deg (chart: ailerons +-25 deg)
SLOT = 710                    # vertex slots 710.. (stabilators 700..706, gear 594..684, vapour 820..)
HEADER = bytes.fromhex('99004800f200')
BUFS = {'R': (325, 314), 'L': (358, 347)}       # (flaps up, flaps down)
HINGE = {'R': ((44, -22), (64, -27)), 'L': ((-46, -22), (-64, -27))}
SIGN = {'R': -1, 'L': 1}      # pitch = SIGN x stick x MAX / 256


def find_bufs(c):
    out = {}
    for o in range(0x86 + 6 * 290, len(c) - 6):
        if c[o] == 0x82 and c[o + 1] == 0:
            n, t = struct.unpack_from('<HH', c, o + 2)
            if n == 11 and t % 8 == 0 and t // 8 in (314, 325, 347, 358) and t // 8 not in out: out[t // 8] = o
    assert len(out) == 4, out
    return out


def part_faces(c, o):
    n, t = struct.unpack_from('<HH', c, o + 2); t //= 8
    V = {t + i: struct.unpack_from('<hhh', c, o + 6 + 6 * i) for i in range(n)}
    p = o + 6 + 6 * n; F = []
    while c[p] == 0xFC:
        f = parse_face(c, p); F.append(f); p = f['end']
    assert c[p] == 0x1E, hex(p)
    return V, F


def outboard(V, f):
    return any(abs(V[i][0]) >= 60 for i in f['idx'])


AI_RATE = True                # other aircraft move their ailerons too (F22_29..)
RATE_ALL = False              # check build (B): the player's aircraft uses the AI rule too (sign / feel test)
# F22_29..31 used obj+0x1AB (PLANE +0x50 x roll command %): right for the player (F22_30B) but AI aircraft hardly
# showed it even at x3 gain (Kuoyi 2026-12-01).  F22_32: the AI rule is the bank angle's own rate of change, word
# obj+0x21 (65536 = 360 deg) between frames of the 1/256 s clock dword 0x552928, kept per object in a zero table
# (TABLE entries x 8 B: +0 last bank, +2 deflection, +4 last clock); a second draw in the same tick reuses it.
TABLE = 128                   # index & 0x7F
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
        and ecx, 0x7f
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
        push {c4_va:#x}
        push {tk:#x}
        ret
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
    assert enc[-11:] == b'\x68' + c4_va.to_bytes(4, 'little') + b'\x68' + tk.to_bytes(4, 'little') + b'\xc3'  # keystone push imm8 bug
    return b'\xf0\x00' + enc


def aileron_part(V, F, side):
    """Range header + 82 + the outboard faces in the hinge frame; returns bytes, C4 pos, C4 heading."""
    (x0, f0), (x1, f1) = HINGE[side]
    h = math.atan2(-(f1 - f0), x1 - x0)                  # local x (1,0) -> (cos h, -sin h) along the hinge
    if side == 'L': h = math.atan2(f1 - f0, -(x1 - x0))  # same line, axis pointing inboard: |h| < 90 deg
    ch, sh = math.cos(h), math.sin(h)
    up0 = 1 if side == 'R' else 1
    pos = (x0, up0, f0)
    def loc(p):                                          # world (x, fwd, up) -> local (x, fwd, up)
        dx, df, du = p[0] - x0, p[1] - f0, p[2] - up0
        return (dx * ch - df * sh, dx * sh + df * ch, du)
    used = sorted({i for f in F for i in f['idx']})
    slot = {i: SLOT + k for k, i in enumerate(used)}
    L = {i: tuple(int(round(t)) for t in loc(V[i])) for i in used}
    b = bytearray(HEADER)
    b += struct.pack('<BBHH', 0x82, 0, len(used), SLOT * 8) + b''.join(struct.pack('<hhh', *L[i]) for i in used)
    for f in F:
        fl = f['fl'] | 0x400
        assert fl & 0x60 and fl & 0x200, hex(fl)
        nx, nu, nf = struct.unpack_from('<hhh', f['head'], 4)
        nrm = (int(round(nx * ch - nf * sh)), nu, int(round(nx * sh + nf * ch)))
        x, fw, up = L[f['idx'][0]]
        b += b'\xFC' + struct.pack('<HH', fl, f['col']) + struct.pack('<hhh', *nrm) + struct.pack('<bbb', x, up, fw)
        b += bytes([f['n']]) + b''.join(struct.pack('<H', slot[i]) for i in f['idx'])
        if fl & 4:
            b += b''.join(bytes(t) for t in f['uv']) if fl & 0x100 else b''.join(struct.pack('<HH', *t) for t in f['uv'])
    b += b'\x1e'
    hdg = int(round(math.degrees(h) * 65536 / 360))
    return bytes(b), pos, hdg


def aileron(d, log=print):
    """Works on F22.SH and ATF.SH, whose up buffers draw some faces behind f22_camo jumps (f22_cs walks them)."""
    P = f22_cs.Patch(d); c, va = P.c, P.va
    B = find_bufs(c)
    tbl = va + P.data(TABLE * 8)                         # per-object bank state, zero at load
    for side, (up_t, dn_t) in BUFS.items():
        (x0, f0), (x1, f1) = HINGE[side]
        h = math.atan2(-(f1 - f0), x1 - x0)
        if side == 'L': h = math.atan2(f1 - f0, -(x1 - x0))   # axis pointing inboard: |h| < 90 deg
        ch, sh = math.cos(h), math.sin(h)
        pos = (x0, 1, f0); hdg = int(round(math.degrees(h) * 65536 / 360))
        to_local = lambda p: ((p[0] - x0) * ch - (p[1] - f0) * sh, (p[0] - x0) * sh + (p[1] - f0) * ch, p[2] - pos[1])
        nrm_local = lambda n: (n[0] * ch - n[2] * sh, n[1], n[0] * sh + n[2] * ch)
        part_at = None
        for t in (up_t, dn_t):
            o = B[t]; n, _ = struct.unpack_from('<HH', c, o + 2)
            V = {t + i: struct.unpack_from('<hhh', c, o + 6 + 6 * i) for i in range(n)}
            lo = o + 6 + 6 * n
            _, end, _ = f22_cs.walk(c, va, lo, lambda f: all(i in V for i in f['idx']))
            assert c[end] == 0x1E, hex(end)
            want = lambda f: all(i in V for i in f['idx']) and outboard(V, f)
            regs = f22_cs.regions(c, va, lo, end + 14, want)
            nf = sum(k == 'face' for r in regs for k, _ in r[1])
            assert len(regs) == 1 and nf == 2, (side, t, [hex(r[0]) for r in regs], nf)
            r = regs[0]
            part = None
            if t == up_t: part, _ = f22_cs.part_bytes(c, V, r[1], SLOT, to_local, nrm_local)
            at, part_at = P.block(lambda ks, a, c4, tk: x86(ks, a, c4, tk, SIGN[side], tbl), pos, (hdg, 0, 0), r[2],
                                  part=part, part_at=part_at)
            P.hook(r, at)
            log(f'aileron {side} buffer {t}: region {hex(r[0])} -> {hex(r[2])}')
        log(f'aileron {side}: hinge {HINGE[side]}, C4 pos {pos} hdg {hdg * 360 / 65536:.1f} deg')
    return P.build()


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    out = aileron(open(src, 'rb').read())
    assert len(out) < 65536
    open(dst, 'wb').write(out); print('wrote', dst, len(out))
