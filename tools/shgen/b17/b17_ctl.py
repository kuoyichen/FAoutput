#!/usr/bin/env python3
"""B-17 moving control surfaces without C4 parts: elevators + ailerons as baked frames (Kuoyi 2026-12-05).

A47-based models crashed with new C4 parts, so (like b17_props.py) each surface is a set of baked frames:
NFR frames from -MAXDEG (TE down) to +MAXDEG (TE up).  An F0 x86 stub computes the deflection and pushes the
frame's VA; every frame = 82 load of the moved trailing-edge vertices + the surface faces + a jump back.

Deflection d (-256..256):
  pitch: player = pitch stick dword 0x5451EC (+ pull -> elevator TE up); AI = (G - 1) x 2, G = dword obj+0x19B.
  roll:  player = roll stick dword 0x5451E8 (+ right); AI = bank-rate (word obj+0x21, increasing = LEFT roll) per
         object between ticks of the 1/256 s clock 0x552928, full at FULL_DPS, smoothed (old + new) / 2
         (same rule as F22_33).  Right roll -> right aileron TE up, left aileron TE down.
Elevators: each of the 4 one-sided stab faces (main LOD) gets `38` to a block: 82 hinge vertices, the fixed front
  part of the face (LE .. hinge at HINGE_FR of the chord) and the F0; the frame draws the elevator face.
Ailerons: the stock outer-wing surface (A47 flap, var _PLleftFlap/_PLrightFlap: 0 = neutral buffer, -1 = stock
  lowered buffer) - only the neutral call (`12` buffer) is replaced, so lowered flaps still show as before.
Usage: python3 b17_ctl.py in.SH out.SH
"""
import math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks, parse_face
from f18g_growler import grow_vas
from f14_nose import face_bytes

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
NFR = 9                       # frames: -20 .. +20 deg in 5 deg steps, frame 4 = neutral
MAXDEG = 20.0
HINGE_FR = 0.62               # elevator hinge at 62% of the stab chord
G_GAIN = 2                    # AI elevator: full at 1.5 G
FULL_DPS = 45                 # AI aileron: full at 45 deg/s bank change
KD = round(360 * 256 * 256 / (FULL_DPS * 65536))
SLOT = 860                    # new vertex slots 860.. (fin 820..853)
STAB = [  # (face address, address after it, side)
    (0x15e6, 0x1601, 'R'), (0x1601, 0x161c, 'R'), (0x2139, 0x2154, 'L'), (0x217d, 0x2198, 'L')]
AIL = [   # (address of the stock `12` call of the neutral buffer, side, sign: + d -> TE up)
    (0x1364, 'R', +1), (0x2442, 'L', -1)]


def ks_asm(src, addr):
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    try:
        return bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm(src, addr)[0])
    except Exception:
        print(src); raise


def rot(p, h, a):
    """rotate p (x, f, u) about the hinge point h in the f-u plane: a > 0 lifts a point behind the hinge"""
    df, du = p[1] - h[1], p[2] - h[2]
    t = -a
    return (p[0], h[1] + df * math.cos(t) - du * math.sin(t), h[2] + df * math.sin(t) + du * math.cos(t))


def ri(p): return tuple(int(round(v)) for v in p)


def nup(fb): return struct.unpack_from('<h', fb, 7)[0]


def oriented(fl, col, idx, P, uv, up_sign):
    fb = face_bytes(fl, col, idx, P, uv)
    if (nup(fb) > 0) != (up_sign > 0):
        fb = face_bytes(fl, col, idx[::-1], P[::-1], uv[::-1])
    return bytes(fb)


def angles(): return [math.radians(MAXDEG * (k - NFR // 2) / (NFR // 2)) for k in range(NFR)]


class Block:
    """block of bytecode + x86 laid out at absolute VA base; labels resolved by repeated layout"""
    def __init__(s): s.parts = []
    def add(s, kind, *a): s.parts.append((kind,) + a)


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    # stock main buffer (82 at 0x80, slot 0)
    assert c[0x80] == 0x82 and struct.unpack_from('<H', c, 0x84)[0] == 0
    nmain = struct.unpack_from('<H', c, 0x82)[0]
    V = {i: struct.unpack_from('<3h', c, 0x86 + 6 * i) for i in range(nmain)}
    # thunk: from the stock F0 of the right flap selector (push imm32 thunk)
    f0 = 0x134d; assert c[f0:f0 + 2] == b'\xf0\x00'
    thunk_va = struct.unpack_from('<I', c, f0 + 0x12)[0]; assert c[f0 + 0x11] == 0x68
    assert c[thunk_va - 0x1000:thunk_va - 0x1000 + 2] == b'\xff\x25' and thunk_va - 0x1000 > tail
    # relocations in CODE (to make sure we never touch a relocated dword)
    rel = next(s for s in secs if s['name'] == '.reloc')
    rva, rsz = struct.unpack_from('<II', d, pe + 24 + 96 + 8 * 5); p = rel['ro'] + rva - rel['va']; RL = set()
    while p < rel['ro'] + rva - rel['va'] + rsz:
        pg, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e >> 12: RL.add(pg + (e & 0xFFF) - 0x1000)
        p += sz
    def untouched(a, n): assert not any(r <= q < r + 4 for r in RL for q in range(a, a + n)), hex(a)

    # ---------------- pieces (bytecode with labels)
    # piece kinds: ('bc', bytes) / ('jmp', target_label_or_codeoff) / ('lab', name) / ('x86', fn(here_va, L) -> bytes)
    P = []
    hooks = []        # (code offset of the hooked op, label of the block)
    slot = SLOT
    order = [('A', AIL[0]), ('S', STAB[0]), ('S', STAB[1]), ('A', AIL[1]), ('S', STAB[2]), ('S', STAB[3])]
    nsite = 0
    for kind, site in order:
        nsite += 1; tag = 'S%d' % nsite
        if kind == 'S':
            at, back, side = site
            f = parse_face(c, at); assert f['end'] == back and len(f['idx']) == 4, hex(at)
            untouched(at, 3)
            Q = {i: V[i] for i in f['idx']}
            up_sign = struct.unpack_from('<h', c, at + 7)[0]
            # LE / TE by fwd: the two most forward are LE; root = smaller |x|
            le = sorted(sorted(f['idx'], key=lambda i: -Q[i][1])[:2], key=lambda i: abs(Q[i][0]))
            te = sorted(sorted(f['idx'], key=lambda i: Q[i][1])[:2], key=lambda i: abs(Q[i][0]))
            uvm = dict(zip(f['idx'], f['uv']))
            H = [tuple(Q[le[k]][j] + HINGE_FR * (Q[te[k]][j] - Q[le[k]][j]) for j in range(3)) for k in (0, 1)]
            Hi = [ri(h) for h in H]
            Huv = [tuple(int(round(uvm[le[k]][j] + HINGE_FR * (uvm[te[k]][j] - uvm[le[k]][j]))) for j in (0, 1)) for k in (0, 1)]
            hs, ts = (slot, slot + 1), (slot + 2, slot + 3)
            fl = f['fl'] & ~0x200
            P.append(('lab', tag))
            P.append(('bc', b'\x82\x00' + struct.pack('<HH', 2, hs[0] * 8) + b''.join(struct.pack('<3h', *h) for h in Hi)))
            P.append(('bc', oriented(fl, f['col'], [le[0], le[1], hs[1], hs[0]], [Q[le[0]], Q[le[1]], Hi[1], Hi[0]],
                                     [uvm[le[0]], uvm[le[1]], Huv[1], Huv[0]], up_sign)))
            P.append(('x86', tag, 'pitch', +1))
            stride = None
            for k, a in enumerate(angles()):
                T = [ri(rot(Q[te[j]], Hi[j], a)) for j in (0, 1)]
                fr = b'\x82\x00' + struct.pack('<HH', 2, ts[0] * 8) + b''.join(struct.pack('<3h', *t) for t in T)
                fr += oriented(fl, f['col'], [hs[0], hs[1], ts[1], ts[0]], [Hi[0], Hi[1], T[1], T[0]],
                               [Huv[0], Huv[1], uvm[te[1]], uvm[te[0]]], up_sign)
                P.append(('lab', '%s_F%d' % (tag, k))); P.append(('bc', fr)); P.append(('jmp', back))
            hooks.append((at, tag)); slot += 4
            print('elevator', side, hex(at), 'hinge', Hi, 'TE', [Q[i] for i in te])
        else:
            at, side, sign = site
            assert c[at] == 0x12 and c[at + 1] == 0, hex(at)
            untouched(at, 3)
            buf = at + 4 + struct.unpack_from('<h', c, at + 2)[0]
            assert c[buf] == 0x82
            n, t = struct.unpack_from('<HH', c, buf + 2); t //= 8
            BV = {t + i: struct.unpack_from('<3h', c, buf + 6 + 6 * i) for i in range(n)}
            q = buf + 6 + 6 * n; F = []
            while c[q] == 0xFC:
                f = parse_face(c, q); F.append(f); q = f['end']
            assert c[q] == 0x1E
            # hinge = the forward edge: the two most forward fwd values at root / tip
            xs = sorted({v[0] for v in BV.values()}, key=abs); xr, xt = xs[0], xs[-1]
            def end(i): return 0 if abs(BV[i][0] - xr) < abs(BV[i][0] - xt) else 1
            hp = []
            for e in (0, 1):
                ids = [i for i in BV if end(i) == e]; fmax = max(BV[i][1] for i in ids)
                hl = [BV[i] for i in ids if BV[i][1] > fmax - 1.5]
                hp.append(tuple(sum(v[j] for v in hl) / len(hl) for j in range(3)))
            moved = [i for i in BV if BV[i][1] < hp[end(i)][1] - 1.5]
            print('aileron', side, 'buffer', hex(buf), 'slots', t, '..', t + n - 1, 'hinge', hp, 'TE', [BV[i] for i in moved])
            P.append(('lab', tag)); P.append(('x86', tag, 'roll', sign))
            for k, a in enumerate(angles()):
                W = {i: (ri(rot(BV[i], hp[end(i)], a)) if i in moved else BV[i]) for i in BV}
                fr = b'\x82\x00' + struct.pack('<HH', n, t * 8) + b''.join(struct.pack('<3h', *W[i]) for i in range(t, t + n))
                for f in F:
                    up_sign = struct.unpack_from('<h', f['head'], 6)[0]
                    fr += oriented(f['fl'], f['col'], f['idx'], [W[i] for i in f['idx']], f['uv'], up_sign)
                P.append(('lab', '%s_F%d' % (tag, k))); P.append(('bc', fr)); P.append(('jmp', at + 4))
            hooks.append((at, tag))
    # data
    P.append(('align',))
    for k in range(nsite): P.append(('lab', 'TGT%d' % (k + 1))); P.append(('bc', bytes(4)))
    P.append(('lab', 'TBL')); P.append(('bc', bytes(128 * 8)))
    P.append(('lab', 'CALC_PITCH')); P.append(('calc', 'pitch'))
    P.append(('lab', 'CALC_ROLL')); P.append(('calc', 'roll'))

    base_va = 0x1000 + tail
    L = {}; blk = b''
    for it in range(8):
        out = bytearray(); relocs = []; newL = {}
        for pc in P:
            va = base_va + len(out)
            if pc[0] == 'lab': newL[pc[1]] = len(out)
            elif pc[0] == 'bc': out += pc[1]
            elif pc[0] == 'align':
                while len(out) % 4: out.append(0)
            elif pc[0] == 'jmp':
                dist = pc[1] - (tail + len(out) + 3)
                if L: assert -32768 <= dist <= 32767, ('back jump out of reach', hex(pc[1]), dist)
                out += b'\x38' + struct.pack('<h', max(-32768, min(32767, dist)))
            elif pc[0] == 'x86':
                tag, ch, sign = pc[1:]
                g = lambda l, dflt=0: base_va + L.get(l, dflt)
                src = f"""
                    pushfd
                    pushad
                    call {g('CALC_' + ch.upper()):#x}
                    {'neg eax' if sign < 0 else ''}
                    add eax, {256 + 32}
                    sar eax, 6
                    cmp eax, {NFR - 1}
                    jle lk1
                    mov eax, {NFR - 1}
                lk1:
                    mov ecx, {g(tag + '_F1') - g(tag + '_F0')}
                    imul eax, ecx
                    add eax, {g(tag + '_F0'):#x}
                    mov dword ptr [{g('TGT' + tag[1:]):#x}], eax
                    popad
                    popfd
                """
                enc = ks_asm(src, va + 2)
                b = bytearray(b'\xf0\x00' + enc)
                # absolute VAs inside the x86 (frame base + TGT) need relocations: find them
                for l in (tag + '_F0', 'TGT' + tag[1:]):
                    v = struct.pack('<I', g(l)); k = b.find(v)
                    if L: assert k > 0, l
                    if k > 0: relocs.append(len(out) + k)
                b += b'\xff\x35'; relocs.append(len(out) + len(b)); b += struct.pack('<I', g('TGT' + tag[1:]))
                b += b'\x68'; relocs.append(len(out) + len(b)); b += b'TTTT' + b'\xc3'
                out += b
            elif pc[0] == 'calc':
                out += ks_asm(calc_src(pc[1], base_va + L.get('TBL', 0)), va)
        if newL == L: break
        L = newL
    else:
        sys.exit('layout did not settle')
    blk = out
    thunk_new = thunk_va + len(blk)
    for r in relocs:
        if blk[r:r + 4] == b'TTTT': struct.pack_into('<I', blk, r, thunk_new)
    # TGT starts at the neutral frame (viewers that read the file see the surfaces in place)
    for k, (kind, site) in enumerate(order):
        r = L['TGT%d' % (k + 1)]; struct.pack_into('<I', blk, r, base_va + L['S%d_F%d' % (k + 1, NFR // 2)]); relocs.append(r)
    # absolute reloc'd VAs inside the block: also the call/calc ones? (calls are relative) - TBL is absolute
    for name in ('TBL',):
        v = struct.pack('<I', base_va + L[name]); k = L['CALC_ROLL']
        while True:
            k = blk.find(v, k)
            if k < 0: break
            relocs.append(k); k += 4
    relocs = sorted(set(relocs))
    for r in relocs:
        val = struct.unpack_from('<I', blk, r)[0]
        assert base_va <= val < base_va + len(blk) or val == thunk_new, (hex(r), hex(val))
    # hooks
    for at, tag in hooks:
        dist = tail + L[tag] - (at + 3); assert -32768 <= dist <= 32767, (hex(at), dist)
        c[at] = 0x38; struct.pack_into('<h', c, at + 1, dist)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    assert len(out) < 65536
    open(dst, 'wb').write(out); print('ctl block', len(blk), 'relocs', len(relocs), 'wrote', dst, len(out))
    check_jumps(out)


def check_jumps(data):
    """every 38 in the new block must land inside CODE before the signature"""
    pe, opt, secs = pe_sections(bytearray(data)); code = next(s for s in secs if s['name'] == 'CODE')
    c = data[code['ro']:code['ro'] + code['vs']]
    assert c.rfind(SIG) > 0


def calc_src(ch, tbl, mask=0x7f):
    guard = """
        xor eax, eax
        cmp dword ptr [0x51ce26], 0
        jle done
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        je done
        cmp cx, word ptr [0x553838]
        ja done
        mov edx, dword ptr [ecx*4 + 0x553848]
        test edx, edx
        je done
        cmp byte ptr [edx], 4
        jne done
        cmp cx, word ptr [0x520a1c]
        jne ai
    """
    tail = """
    clamp:
        cmp eax, -256
        jge c1
        mov eax, -256
    c1:
        cmp eax, 256
        jle done
        mov eax, 256
    done:
        ret
    """
    if ch == 'pitch':
        return guard + f"""
        mov eax, dword ptr [0x5451ec]
        jmp clamp
    ai:
        mov eax, dword ptr [edx + 0x19b]
        sub eax, 256
        imul eax, eax, {G_GAIN}
        jmp clamp
    """ + tail
    return guard + f"""
        mov eax, dword ptr [0x5451e8]
        jmp clamp
    ai:
        and ecx, {mask:#x}
        lea esi, [ecx*8 + {tbl:#x}]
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
        imul eax, eax, {-KD}
        cdq
        idiv edi
        cmp eax, -256
        jge b1
        mov eax, -256
    b1:
        cmp eax, 256
        jle b2
        mov eax, 256
    b2:
        movsx ecx, word ptr [esi + 2]
        add eax, ecx
        sar eax, 1
        mov word ptr [esi + 2], ax
        jmp clamp
    reset:
        xor eax, eax
        mov word ptr [esi + 2], ax
        jmp done
    reuse:
        movsx eax, word ptr [esi + 2]
        jmp clamp
    """ + tail


if __name__ == '__main__':
    main()
