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
    pitch = -+stick x MAX / 256 (right roll: right aileron trailing edge up, left down); AI aircraft: 0.
Run before f22_stabmove (it is independent of it).
"""
import math, struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, parse_face, insert_blocks, FACE_OPS
import f22_camo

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


def x86(ks, at_va, c4_va, tk, sign):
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
        cmp cx, word ptr [0x520a1c]
        jne wr
        mov eax, dword ptr [0x5451e8]
        imul eax, eax, {sign * MAX}
        sar eax, 8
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
    nx = 0
    for _ in range(4):
        enc = bytes(ks.asm(src.replace('NXVA', str(at_va + 2 + nx)), at_va + 2)[0])
        k = enc.find(b'\xe8\x00\x00\x00\x00') + 5
        if k == nx: break
        nx = k
    assert enc.find(b'\xe8\x00\x00\x00\x00') + 5 == nx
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
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    d = bytearray(d)
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']]); va = code['va']
    B = find_bufs(c)
    tail = c.find(SIG); tk = f22_camo.thunk(c)
    blk = bytearray(); relocs = []; hooks = []
    for side, (up_t, dn_t) in BUFS.items():
        V, F = part_faces(c, B[up_t])
        part, pos, hdg = aileron_part(V, [f for f in F if outboard(V, f)], side)
        part_at = None
        for t in (up_t, dn_t):
            V2, F2 = part_faces(c, B[t])
            ob = [f for f in F2 if outboard(V2, f)]
            assert len(ob) == 2 and ob[0]['end'] == ob[1]['o'], (side, t, len(ob))
            o, end = ob[0]['o'], ob[1]['end']
            at = tail + len(blk)
            n = 0
            for _ in range(4):
                n2 = len(x86(ks, va + at, va + at + n, tk, SIGN[side]))
                if n2 == n: break
                n = n2
            c4 = at + n; back = c4 + 16
            f0 = x86(ks, va + at, va + c4, tk, SIGN[side]); assert len(f0) == n
            b = bytearray(f0)
            if part_at is None: part_at = back + 13 + len(HEADER)
            b += struct.pack('<BB6h', 0xC4, 0, pos[0], pos[1], pos[2], hdg, 0, 0) + struct.pack('<h', part_at - (c4 + 16))
            b += b'\xf0\x00\x68' + struct.pack('<I', va + end) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
            if t == up_t: b += part
            relocs += [at - tail + n - 10, at - tail + n - 5, back - tail + 3, back - tail + 8]
            blk += b
            hooks.append((o, end, at))
        log(f'aileron {side}: hinge {HINGE[side]}, C4 pos {pos} hdg {hdg * 360 / 65536:.1f} deg')
    L = len(blk)
    for r in relocs:
        if struct.unpack_from('<I', blk, r)[0] == tk: struct.pack_into('<I', blk, r, tk + L)
    abs_ = []
    for o, end, at in hooks:
        c[o:end] = b'\xf0\x00\x68' + struct.pack('<I', va + at) + b'\x68' + struct.pack('<I', tk + L) + b'\xc3' + b'\x1e' * (end - o - 13)
        abs_ += [o + 3, o + 8]
    log(f'aileron: {L} bytes, {len(hooks)} hooks')
    return bytes(insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs, extra_abs=abs_))


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    out = aileron(open(src, 'rb').read())
    assert len(out) < 65536
    open(dst, 'wb').write(out); print('wrote', dst, len(out))
