#!/usr/bin/env python3
"""F-22 animated afterburner flame (like F-14 / F-18 / F-35, sh_ab_flame.py / f35_bay_ab.add_ab).

Stock F22.SH draws its flame as a C4 part (C4 0x245F at (0, 0, -48) -> part 0x381D, F0 0x2432 tests
_PLafterBurner and writes _PLcanardPos into the heading).  That stays; the old flat part becomes an F0
trampoline into a new part:
  * F0: grow x86 (flame length 15 % -> 100 % over GROW ms after light-up, per-aircraft table of 32 x 16 B),
    then push FLAME; push do_start_interp; ret
  * FLAME: two crosses (one per 2D nozzle, x -14..-1 and 0..13, up -3..2): a horizontal sheet the nozzle's width
    and a vertical sheet the nozzle's height, both sides, 3 animated frames each (op 40), drawn far nozzle first
    (06 node on x = 0).
Flame frames (ab_flame_tex.frame) replace the old flame art in the PIC (u 81..206, v 405..511).  The low-LOD flame is unchanged.
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, HERE)
from sh_subdivide import insert_blocks
from ab_flame_tex import frame
from f14_gear import read_pic, put
from f22_gear import Asm, NODE, free_areas, code_of, SIG
from f14_nose import normal_point

OLD_C4, OLD = 0x245F, 0x381D
F0_THUNK = 0x2F8A
NOZ, LEN, GROW = 0, 40, 3000                 # part frame: nozzle exit at fwd 0 (world -48)
SLOT = 480
NOZZLES = [(-14, -1), (0, 13)]               # x range of each nozzle; height up -3..2
HU0, HU1, HUP = -4, 3, 0                     # vertical sheet up range, horizontal sheet height


def face_tex(P, idx, uv, fl=0x64C):
    nrm, pt = normal_point([(p[0], p[2], p[1]) for p in P], fl)
    b = struct.pack('<BHH', 0xFC, fl, 0) + struct.pack('<hhh', *nrm) + struct.pack('<bbb', *pt)
    return b + bytes([len(idx)]) + b''.join(struct.pack('<H', i) for i in idx) + b''.join(struct.pack('<HH', *u) for u in uv)


def facing(P, out):
    Q = [(p[0], p[2], p[1]) for p in P]; n = [0, 0, 0]
    for k in range(len(Q)):
        p, q = Q[k], Q[(k + 1) % len(Q)]
        n[0] += p[1]*q[2]-p[2]*q[1]; n[1] += p[2]*q[0]-p[0]*q[2]; n[2] += p[0]*q[1]-p[1]*q[0]
    o = (out[0], out[2], out[1])
    return sum(n[j] * o[j] for j in range(3)) < 0


def ks_asm(src, addr):
    import keystone
    return bytes(keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32).asm(src, addr)[0])


def add_ab(d, pb):
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    assert c[OLD_C4] == 0xC4 and OLD_C4 + 16 + struct.unpack_from('<h', c, OLD_C4 + 14)[0] == OLD and c[OLD] == 0x82
    assert c[F0_THUNK:F0_THUNK + 3] == b'\xf0\x00\x68'
    tk = struct.unpack_from('<I', c, F0_THUNK + 8)[0]
    # frames go where the old flat flame's art was (u 81..206, v 405..511: only part 0x381D used it)
    P = read_pic(pb)
    for v in range(405, 512):
        for u in range(81, 207): put(pb, P, u, v, 255)
    slots = [(82, 425), (124, 425), (166, 425)]
    for k, (fu, fv) in enumerate(slots):
        F = frame(k)
        for r in range(61):
            for a in range(41): put(pb, P, fu + a, fv + r, F[r][a])
    TAIL = NOZ - LEN
    V = []          # (x, up, fwd)
    sheets = []     # per nozzle: list of 4 sheets, each 3 frame faces
    def uv(slot, v, s):
        fu, fv = slots[slot]; t = 1 if v[2] == NOZ else 0
        return (round(fu + 40 * s), fv + 60 * t)
    for x0, x1 in NOZZLES:
        xm = (x0 + x1) / 2; b = len(V)
        V += [(round(xm), HU0, NOZ), (round(xm), HU1, NOZ), (round(xm), HU1, TAIL), (round(xm), HU0, TAIL),
              (x0, HUP, NOZ), (x1, HUP, NOZ), (x1, HUP, TAIL), (x0, HUP, TAIL)]
        S = []
        for q, ax, outs in (((b, b + 1, b + 2, b + 3), 1, ((1, 0, 0), (-1, 0, 0))), ((b + 4, b + 5, b + 6, b + 7), 0, ((0, 1, 0), (0, -1, 0)))):
            for out in outs:
                idx = list(q)
                if not facing([V[i] for i in idx], out): idx.reverse()
                lo = min(V[i][ax] for i in idx); hi = max(V[i][ax] for i in idx)
                S.append([face_tex([V[i] for i in idx], [SLOT + i for i in idx],
                                   [uv(k, V[i], (V[i][ax] - lo) / (hi - lo)) for i in idx]) for k in range(3)])
        sheets.append(S)
    tail = c.find(SIG)
    A = Asm(tail)
    A.label('FLAMEF0'); A.f(0, lambda L: b'')
    A.label('FLAME')
    A.b(struct.pack('<BBHH', 0x82, 0, len(V), SLOT * 8) + b''.join(struct.pack('<hhh', x, f, u) for x, u, f in V))
    NODE(A, 'N', (16384, 0, 0), (0, 0, 0), 'NZ0', 'NZ1')     # eye x >= 0: left nozzle flame, then right
    for n, S in enumerate(sheets):
        A.label(f'NZ{n}')
        for i, fb in enumerate(S):
            t = f'{n}_{i}'
            A.label(f'S{t}')
            A.f(10, lambda L, t=t: b'\x40\x00\x03\x00' + b''.join(struct.pack('<h', L[f'S{t}F{k}'] - (L[f'S{t}'] + 4 + 2 * k)) for k in range(3)))
            for k in range(3):
                A.label(f'S{t}F{k}'); A.b(fb[k])
                if k < 2: A.label(f'S{t}J{k}'); A.f(4, lambda L, t=t, k=k: b'\x48\x00' + struct.pack('<h', L[f'S{t}E'] - (L[f'S{t}J{k}'] + 4)))
            A.label(f'S{t}E')
        A.b(b'\x1e')
    A.label('TBL'); A.b(bytes(32 * 16))
    A.build()

    def f0(L, nxt):
        Lpos = L['FLAMEF0'] + nxt
        tails = [L['FLAME'] + 6 + 6 * i + 2 for i, v in enumerate(V) if v[2] == TAIL]
        st = "\n".join(f"mov word ptr [ebx + {tp - Lpos}], ax" for tp in tails)
        src = f"""
            pushfd
            pushad
            call next
        next:
            pop ebx
            movzx ecx, word ptr [0x580bec]
            mov edi, ecx
            and edi, 31
            shl edi, 4
            lea edi, [ebx + edi + {L['TBL'] - Lpos}]
            call dword ptr [0x593758]
            cmp word ptr [edi], cx
            jne restart
            mov edx, eax
            sub edx, dword ptr [edi + 8]
            cmp edx, 1000
            jbe keep
        restart:
            mov word ptr [edi], cx
            mov dword ptr [edi + 4], eax
        keep:
            mov dword ptr [edi + 8], eax
            sub eax, dword ptr [edi + 4]
            cmp eax, {GROW}
            jbe ok
            mov eax, {GROW}
        ok:
            imul eax, eax, 850
            add eax, {150 * GROW}
            imul eax, eax, {LEN}
            xor edx, edx
            mov ecx, {1000 * GROW}
            div ecx
            neg eax
            add eax, {NOZ}
            {st}
            popad
            popfd
            push {code['va'] + L['FLAME']:#x}
            push {tk:#x}
            ret
        """
        return b'\xf0\x00' + ks_asm(src, code['va'] + L['FLAMEF0'] + 2)
    j = A.items.index(('L', 'FLAMEF0')) + 1
    k, nxt = 0, 0
    for _ in range(10):
        A.items[j] = ('B', bytes(k)); A.build()
        b = f0(A.lab, nxt); n2 = b.find(b'\xe8\x00\x00\x00\x00') + 5
        if len(b) == k and n2 == nxt: break
        k, nxt = len(b), n2
    A.items[j] = ('B', b)
    blk = A.build()
    assert blk[A.lab['FLAME'] - tail] == 0x82
    f0b = b
    relocs = []
    for v in (tk, code['va'] + A.lab['FLAME']):
        p = f0b.find(struct.pack('<I', v)); assert p > 0; relocs.append(p)
    tr = b'\xf0\x00\x68' + struct.pack('<I', code['va'] + tail) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
    c[OLD:OLD + len(tr)] = tr
    relocs += [OLD + 3 - tail, OLD + 8 - tail]
    out = insert_blocks(d, pe, secs, code, c, tail, blk, extra_relocs=relocs)
    pe2, secs2, code2, c2 = code_of(out)
    for r in relocs:
        p = tail + r; v = struct.unpack_from('<I', c2, p)[0]
        if v == tk: struct.pack_into('<I', c2, p, tk + len(blk))
    out = bytearray(out); out[code2['ro']:code2['ro'] + code2['vs']] = c2
    print(f'afterburner: {len(blk)} bytes, frames at {slots}')
    return out
