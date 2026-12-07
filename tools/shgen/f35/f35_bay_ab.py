#!/usr/bin/env python3
"""F-35A internal weapon bays and afterburner flame (F35A_3).

Bays (FA's own bay variables, same as F-22 / F-117 / B-1):
  * two bays side by side on the keel bottom, x -5..0 and 1..6, fwd 12..46; closed = the belly as before
  * _PLbayOpen == 1: the two keel-bottom quads are drawn in dark cavity colour instead, plus 4 doors (child C4
    parts hinged at x -5, 0, 1, 6) rotated by roll = 16383 - _PLbayDoorPos/2 (0x7FFF closed .. 0 fully open,
    like _PLgearPos); otherwise the keel quads as before
  * hooked on the first keel-bottom quad (12 call), the second one is skipped
Afterburner (like F-14 / F-18, sh_ab_flame.py): _PLafterBurner == 1 draws a cross of two textured sheets
(vertical + horizontal, both sides) behind the nozzle, 3 animated frames (op 40), growing from 15 % to full
length in GROW ms after light-up.  Hooked at the main-LOD BSP root: eye behind the nozzle -> model then
flame, else flame then model.
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from sh_subdivide import pe_sections, parse_face, insert_blocks
from f14_nose import normal_point
from ab_flame_tex import frame
from f35_imports import thunks
import f35_gear as FG
from f14_gear import Part

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
NOZ, TAIL, GROW = -53, -105, 3000
FX0, FX1, FU0, FU1, FX = -4, 5, -8, 2, 0        # flame sheets: horizontal x -4..4 at up -3; vertical up -7..1 at x 0
FUP = -3
FLAME_SLOT = 460
# F35B (Kuoyi on F35B_1: "the flame must follow the nozzle angle"): CHAIN = the swivel nozzle's segment pivots
# (x, fwd, up); the flame then sits in the same C4 chain (3 pitched C4s + one back to the model frame) and
# f35_noz's x86 writes their pitches and the eye-side node's plane.  AT gets their code offsets.
CHAIN = None
HDR = None
AT = {}
DOOR_SLOT = 470
CAV, DOOR, DOORIN = 157, 155, 151
HINGES = [(-5, 3), (0, -2), (1, 2), (6, -3)]  # hinge x, door width (+ = door extends to +x when closed)
BAY_UP, BAY_F0, BAY_F1 = -14, 12, 46
# F35B_2 (Kuoyi: "a door under the lift fan, bay-door style"): BELLY = True keeps the weapon bays on the rear keel
# quad only (fwd 10..31; the B's bays are shorter) and turns the front keel quad (fwd 31..50, under the fan) into
# two doors (hinges x -5 / 6) that open with the nozzle angle (|_PLvtAngle| * 4, fully open from VEC 22.5)
BELLY = False
BELLY_HINGES = [(-5, 4), (6, -4)]   # F35B_3: door height 6 -> 4 (Kuoyi: 2/3)
BELLY_F = (31, 50)


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def ks_asm(src, addr):
    import keystone
    return bytes(keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32).asm(src, addr)[0])


def abs_sites(code_bytes, values):
    """offsets of 4-byte little-endian occurrences of any of values (absolute addresses needing relocs)"""
    out = []
    for v in values:
        k = struct.pack('<I', v); p = code_bytes.find(k)
        while p >= 0: out.append(p); p = code_bytes.find(k, p + 1)
    return sorted(set(out))


def face_tex(P, idx, uv, fl=0x64C):
    """P (x, up, fwd), u16 indices, u16 UVs, i8 plane point."""
    nrm, pt = normal_point([(p[0], p[2], p[1]) for p in P], fl)
    b = struct.pack('<BHH', 0xFC, fl, 0) + struct.pack('<hhh', *nrm) + struct.pack('<bbb', *pt)
    return b + bytes([len(idx)]) + b''.join(struct.pack('<H', i) for i in idx) + b''.join(struct.pack('<HH', *u) for u in uv)


def face_flat(P, idx, col, fl=0x661):
    nrm, pt = normal_point([(p[0], p[2], p[1]) for p in P], fl)
    return struct.pack('<BHH', 0xFC, fl, col) + struct.pack('<hhh', *nrm) + struct.pack('<bbb', *pt) + \
        bytes([len(idx)]) + b''.join(struct.pack('<H', i) for i in idx)


def facing(P, out):
    """reverse P (x, up, fwd) unless sum P x P in (x, fwd, up) points against out (x, up, fwd) (FA: inward)."""
    Q = [(p[0], p[2], p[1]) for p in P]; n = [0, 0, 0]
    for k in range(len(Q)):
        p, q = Q[k], Q[(k + 1) % len(Q)]
        n[0] += p[1]*q[2]-p[2]*q[1]; n[1] += p[2]*q[0]-p[0]*q[2]; n[2] += p[0]*q[1]-p[1]*q[0]
    o = (out[0], out[2], out[1])
    return sum(n[j] * o[j] for j in range(3)) < 0


def fit_f0(A, name, make):
    """The item after label `name` is an F0 placeholder; make(labels, nxt) assembles it, nxt = offset of the
    `call next` return point inside the F0 bytes.  Iterate until size and nxt are stable."""
    j = A.items.index(('L', name)) + 1
    k, nxt = 0, 0
    for _ in range(10):
        A.items[j] = ('B', bytes(k)); A.build()
        b = make(A.lab, nxt)
        n2 = b.find(b'\xe8\x00\x00\x00\x00') + 5
        if len(b) == k and n2 == nxt:
            A.items[j] = ('B', b); return b
        k, nxt = len(b), n2
    raise RuntimeError('F0 size does not settle')


# ---------------------------------------------------------------- afterburner
def add_ab(d, pb, slots):
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    T = thunks(d)
    tab, ab, tk = T['_PLafterBurner'] + code['va'], None, T['do_start_interp'] + code['va']
    # PIC frames
    P = FG.read_pic(pb)
    for k, (fu, fv) in enumerate(slots):
        F = frame(k)
        for r in range(61):
            for a in range(41): FG.put(pb, P, fu + a, fv + r, F[r][a])
    # vertices (x, up, fwd): 0-3 vertical sheet, 4-7 horizontal sheet; nozzle end first, tail end second
    V = [(FX, FU0, NOZ), (FX, FU1, NOZ), (FX, FU1, TAIL), (FX, FU0, TAIL),
         (FX0, FUP, NOZ), (FX1, FUP, NOZ), (FX1, FUP, TAIL), (FX0, FUP, TAIL)]
    def uv(slot, v, s):
        fu, fv = slots[slot]; t = 1 if v[2] == NOZ else 0
        return (round(fu + 40 * s), fv + 60 * t)
    sheets = []
    for q, side_axis, outs in (((0, 1, 2, 3), 1, ((1, 0, 0), (-1, 0, 0))), ((4, 5, 6, 7), 0, ((0, 1, 0), (0, -1, 0)))):
        for out in outs:
            idx = list(q)
            if not facing([V[i] for i in idx], out): idx.reverse()
            lo = min(V[i][side_axis] for i in idx); hi = max(V[i][side_axis] for i in idx)
            sheets.append([face_tex([V[i] for i in idx], [FLAME_SLOT + i for i in idx],
                                    [uv(k, V[i], (V[i][side_axis] - lo) / (hi - lo)) for i in idx]) for k in range(3)])
    tail = c.find(SIG)
    root = 0xCDB
    assert c[root] == 0x6C and c[root + 10] == 0x38, 'main-LOD root is not 6C + 38'
    after = root + 13 + struct.unpack_from('<h', c, root + 11)[0]
    assert c[after] == 0x1E
    rA = root + 8 + struct.unpack_from('<h', c, root + 6)[0]; rB = root + 10 + struct.unpack_from('<h', c, root + 8)[0]
    A = FG.Asm(tail)
    A.label('TOP')
    if CHAIN:
        # F35B_6 (Kuoyi, several F35Bs + the per-aircraft _PLvtAngle FA.EXE fix: "the flame does not turn down and
        # I can steer the next F-35's flame"): the chain pitches and node N's plane live in the SHARED SH bytes and
        # were written only by the nozzle F0 inside MODEL, i.e. after N had chosen the order and, when the flame is
        # drawn first, after the flame too -> the flame used the aircraft drawn before. PRE writes them from this
        # aircraft's _PLvtAngle before N (same maths as f35_noz._x86; its own copy of the per-degree table).
        A.label('PRE'); A.f(0, lambda L: b'')
    # eye behind the nozzle (fwd <= NOZ): model then flame, else flame then model
    FG.NODE(A, 'N', (0, 0, -16384), (0, 0, -NOZ), 'MODEL', 'FLAMEF0')
    A.label('MODEL')
    A.f(10, lambda L: bytes(c[root:root + 6]) + struct.pack('<hh', rA - (L['MODEL'] + 8), rB - (L['MODEL'] + 10)))
    A.b(b'\x00\x00')
    A.label('FLAMEF0'); A.f(0, lambda L: b'')              # F0 with the grow x86 + afterburner test (filled below)
    if CHAIN:
        P0 = [(0, 0, 0)] + list(CHAIN)
        rel = [tuple(P0[k + 1][m] - P0[k][m] for m in range(3)) for k in range(len(CHAIN))] + [tuple(-v for v in CHAIN[-1])]
        A.label('START')
        for k, (x, f, u) in enumerate(rel):
            if k: A.b(HDR); A.label(f'T{k}')
            FG.C4(A, f'K{k}', (x, u, f), f'T{k + 1}' if k + 1 < len(rel) else 'FLAME')
            A.b(b'\x00\x00' if k == 0 else b'\x1e')
        A.b(HDR)
    A.label('FLAME')
    A.b(struct.pack('<BBHH', 0x82, 0, len(V), FLAME_SLOT * 8) + b''.join(struct.pack('<hhh', x, f, u) for x, u, f in V))
    for i, fb in enumerate(sheets):
        A.label(f'S{i}')
        A.f(10, lambda L, i=i: b'\x40\x00\x03\x00' + b''.join(struct.pack('<h', L[f'S{i}F{k}'] - (L[f'S{i}'] + 4 + 2 * k)) for k in range(3)))
        for k in range(3):
            A.label(f'S{i}F{k}'); A.b(fb[k])
            if k < 2: A.label(f'S{i}J{k}'); A.f(4, lambda L, i=i, k=k: b'\x48\x00' + struct.pack('<h', L[f'S{i}E'] - (L[f'S{i}J{k}'] + 4)))
        A.label(f'S{i}E')
    A.b(b'\x1e' if CHAIN else b'\x00\x00')
    A.label('NOFLAME'); A.b(b'\x00\x00')
    A.label('TBL'); A.b(bytes(32 * 16))
    if CHAIN:
        import f35_noz as NZ
        A.label('VTBL'); A.b(NZ.flame_table(FUP, NOZ))
    A.build()

    def f0(L, nxt):
        Lpos = L['FLAMEF0'] + nxt
        tails = [L['FLAME'] + 6 + 6 * i + 2 for i, v in enumerate(V) if v[2] == TAIL]
        LEN = NOZ - TAIL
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
            cmp word ptr [{tab:#x}], 1
            jne off
            push {code['va'] + L['START' if CHAIN else 'FLAME']:#x}
            push {tk:#x}
            ret
        off:
            push {code['va'] + L['NOFLAME']:#x}
            push {tk:#x}
            ret
        """
        return b'\xf0\x00' + ks_asm(src, code['va'] + L['FLAMEF0'] + 2)
    f0b = fit_f0(A, 'FLAMEF0', f0)
    pre_b = b''
    if CHAIN:
        tvt = T['_PLvtAngle'] + code['va']
        mx = int(NZ.MAX_DEG * 65536 / 360)

        def pre(L, nxt):
            Lpos = L['PRE'] + nxt
            k4 = "\n".join(f"mov word ptr [ebx + {L[f'K{k}'] + 10 - Lpos}], ax" for k in range(len(CHAIN)))
            src = f"""
                pushfd
                pushad
                call next
            next:
                pop ebx
                movsx eax, word ptr [{tvt:#x}]
                test eax, eax
                jge p1
                neg eax
            p1:
                cmp eax, {mx}
                jle p2
                mov eax, {mx}
            p2:
                mov edx, eax
                imul edx, edx, 360
                add edx, 32768
                shr edx, 16
                lea esi, [ebx + edx * 8 + {L['VTBL'] - Lpos}]
                mov ecx, dword ptr [esi]
                mov dword ptr [ebx + {L['N'] + 6 - Lpos}], ecx
                mov ecx, dword ptr [esi + 4]
                mov dword ptr [ebx + {L['N'] + 10 - Lpos}], ecx
                cdq
                mov ecx, {NZ.NSEG}
                idiv ecx
                {k4}
                popad
                popfd
                push {code['va'] + L['N']:#x}
                push {tk:#x}
                ret
            """
            return b'\xf0\x00' + ks_asm(src, code['va'] + L['PRE'] + 2)
        pre_b = fit_f0(A, 'PRE', pre)
        f0b = fit_f0(A, 'FLAMEF0', f0)
        pre_b = fit_f0(A, 'PRE', pre)
        assert fit_f0(A, 'FLAMEF0', f0) == f0b
    blk = A.build()
    assert abs(A.lab['MODEL'] - rA) < 32000 and abs(A.lab['MODEL'] - rB) < 32000
    o = A.lab['FLAMEF0'] - tail
    relocs = [o + s for s in abs_sites(f0b, [tab, tk, code['va'] + A.lab['START' if CHAIN else 'FLAME'], code['va'] + A.lab['NOFLAME']])]
    if CHAIN:
        o2 = A.lab['PRE'] - tail
        relocs += [o2 + s for s in abs_sites(pre_b, [tvt, tk, code['va'] + A.lab['N']])]
    AT['node'] = A.lab['N']
    if CHAIN: AT['chain'] = [A.lab[f'K{k}'] for k in range(len(CHAIN))]
    # root hook: 12 call block + 38 jump past the old tree (13 bytes of 6C + 38)
    assert tail - (root + 4) < 32767
    hook = struct.pack('<BBh', 0x12, 0, tail - (root + 4)) + b'\x38' + struct.pack('<h', after - (root + 7))
    c[root:root + 13] = hook + b'\x1e' * (13 - len(hook))
    out = insert_blocks(d, pe, secs, code, c, tail, blk, extra_relocs=relocs)
    fix_thunk_pushes(out, tail, relocs, len(blk), [tk, tab] + ([tvt] if CHAIN else []))
    print(f'afterburner: {len(blk)} bytes')
    return out


def fix_thunk_pushes(out, tail, relocs, L, thunk_vals):
    """insert_blocks shifts values at OLD reloc sites only; our new dwords that point at a thunk (after the
    signature) must be shifted by the block length too."""
    pe, secs, code, c = code_of(out)
    for r in relocs:
        p = tail + r; v = struct.unpack_from('<I', c, p)[0]
        if v in thunk_vals: struct.pack_into('<I', c, p, v + L)
    out[code['ro']:code['ro'] + code['vs']] = c


# ---------------------------------------------------------------- bays
def door(width, half=17):
    p = Part(DOOR_SLOT); F = []
    w = width
    Q = [(0, 0, -half), (w, 0, -half), (w, 0, half), (0, 0, half)]      # (x, up, fwd) closed: flat in the belly plane
    a = [p.v(FG.X(q)) for q in Q]; b = [p.v(FG.X(q)) for q in Q]
    F.append(p.face(a, DOOR, FG.X((w / 2, 3, 0))))             # outer skin faces down
    F.append(p.face(b, DOORIN, FG.X((w / 2, -3, 0))))          # inner side faces up (into the bay)
    return p, F


def add_bay(d, header):
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    T = thunks(d)
    tbo, tbp, tk = T['_PLbayOpen'] + code['va'], T['_PLbayDoorPos'] + code['va'], T['do_start_interp'] + code['va']
    MV = {}
    n, t = struct.unpack_from('<HH', c, 0x83)
    for i in range(n): x, f, u = struct.unpack_from('<hhh', c, 0x81 + 6 + 6 * i); MV[i] = (x, u, f)
    # the two keel-bottom faces
    want = [{(6, -15, 31), (-5, -15, 31), (-5, -14, 10), (6, -14, 10)}, {(6, -15, 31), (6, -13, 50), (-5, -13, 50), (-5, -15, 31)}]
    keel = []
    for w in want:
        p = next(p for p in range(0x7EF, 0x3B8B) if c[p] == 0xFC and (lambda F: F and F['col'] & 0xFF == 153 and
                 all(i in MV for i in F['idx']) and {MV[i] for i in F['idx']} == w)(parse_face(c, p)))
        keel.append(parse_face(c, p))
    tail = c.find(SIG)
    # open: the same two keel quads in dark cavity colour (no new vertices), then the 4 doors hanging down
    cav_faces = b''.join(face_flat([MV[i] for i in k['idx']], k['idx'], CAV) for k in keel)
    half = 17
    if BELLY:
        bf0, bf1 = 10, 31
        half = (bf1 - bf0) // 2
    doors = {}
    for hx, w in HINGES:
        if w not in doors: doors[w] = door(w, half)
    A = FG.Asm(tail)
    A.label('BAYF0'); A.f(0, lambda L: b'')                 # open -> BAY, closed -> KEEL
    A.label('KEEL'); A.b(bytes(c[keel[0]['o']:keel[0]['end']]) + (b'' if BELLY else bytes(c[keel[1]['o']:keel[1]['end']])) + b'\x00\x00')
    if BELLY: cav_faces = face_flat([MV[i] for i in keel[0]['idx']], keel[0]['idx'], CAV)
    A.label('BAY'); A.b(cav_faces)
    FG.NODE(A, 'NB', (16384, 0, 0), (0, 0, 0), 'LB', 'RB')                 # eye x >= 0: left bay, then right bay
    FG.NODE(A, 'LB', (16384, 0, 0), (3, 0, 0), 'D0', 'D1')                 # x = -3
    FG.NODE(A, 'RB', (16384, 0, 0), (-4, 0, 0), 'D2', 'D3')                # x = 4
    for k, (hx, w) in enumerate(HINGES):
        A.label(f'D{k}'); FG.C4(A, f'C{k}', (hx, BAY_UP, (bf0 + bf1 + 1) // 2 if BELLY else (BAY_F0 + BAY_F1) // 2), f'P{w}'); A.b(b'\x1e')
    for w, (p, F) in doors.items():
        A.b(header); A.label(f'P{w}'); A.b(p.bytes() + p.group(F)[0])
    if BELLY:
        k1 = keel[1]; bh = (BELLY_F[1] - BELLY_F[0]) // 2
        A.label('BELLYF0'); A.f(0, lambda L: b'')
        A.label('BKEEL'); A.b(bytes(c[k1['o']:k1['end']]) + b'\x00\x00')
        A.label('BOPEN'); A.b(face_flat([MV[i] for i in k1['idx']], k1['idx'], CAV))
        FG.NODE(A, 'BN', (16384, 0, 0), (0, 0, 0), 'BD0', 'BD1')        # eye x >= 0: the left (far) door first
        for k, (hx, w) in enumerate(BELLY_HINGES):
            A.label(f'BD{k}'); FG.C4(A, f'BC{k}', (hx, BAY_UP, (BELLY_F[0] + BELLY_F[1] + 1) // 2), f'BP{k}'); A.b(b'\x1e')
        for k, (hx, w) in enumerate(BELLY_HINGES):
            p_, F_ = door(w, bh)
            A.b(header); A.label(f'BP{k}'); A.b(p_.bytes() + p_.group(F_)[0])
    A.build()
    # door roll (FA C4 roll: + lifts the x > 0 side): doors reaching to -x open with +roll, to +x with -roll
    def f0(L, nxt):
        Lpos = L['BAYF0'] + nxt
        st = "\n".join(f"mov word ptr [ebx + {L[f'C{k}'] + 0xC - Lpos}], {'ax' if w < 0 else 'dx'}" for k, (hx, w) in enumerate(HINGES))
        src = f"""
            pushfd
            pushad
            call next
        next:
            pop ebx
            movzx eax, word ptr [{tbp:#x}]
            shr eax, 1
            neg eax
            add eax, 16383
            mov edx, eax
            neg edx
            {st}
            popad
            popfd
            cmp word ptr [{tbo:#x}], 1
            jne off
            push {code['va'] + L['BAY']:#x}
            push {tk:#x}
            ret
        off:
            push {code['va'] + L['KEEL']:#x}
            push {tk:#x}
            ret
        """
        return b'\xf0\x00' + ks_asm(src, code['va'] + L['BAYF0'] + 2)
    b = fit_f0(A, 'BAYF0', f0)
    if BELLY:
        tvt = T['_PLvtAngle'] + code['va']
        def f0b(L, nxt):
            Lpos = L['BELLYF0'] + nxt
            st = "\n".join(f"mov word ptr [ebx + {L[f'BC{k}'] + 0xC - Lpos}], {'ax' if w < 0 else 'dx'}" for k, (hx, w) in enumerate(BELLY_HINGES))
            src = f"""
                pushfd
                pushad
                call next
            next:
                pop ebx
                movsx eax, word ptr [{tvt:#x}]
                test eax, eax
                jge p1
                neg eax
            p1:
                shl eax, 2
                cmp eax, 16383
                jle p2
                mov eax, 16383
            p2:
                mov edx, eax
                neg edx
                {st}
                popad
                popfd
                cmp word ptr [{tvt:#x}], 0
                je shut
                push {code['va'] + L['BOPEN']:#x}
                push {tk:#x}
                ret
            shut:
                push {code['va'] + L['BKEEL']:#x}
                push {tk:#x}
                ret
            """
            return b'\xf0\x00' + ks_asm(src, code['va'] + L['BELLYF0'] + 2)
        bb = fit_f0(A, 'BELLYF0', f0b)
    blk = A.build()
    o = A.lab['BAYF0'] - tail
    relocs = [o + s for s in abs_sites(b, [tbo, tbp, tk, code['va'] + A.lab['BAY'], code['va'] + A.lab['KEEL']])]
    if BELLY:
        ob = A.lab['BELLYF0'] - tail
        relocs += [ob + s for s in abs_sites(bb, [tvt, tk, code['va'] + A.lab['BOPEN'], code['va'] + A.lab['BKEEL']])]
        AT['belly'] = A.lab['BELLYF0']; AT['bay'] = A.lab['BAYF0']
    # hook keel face 0 -> call block ; skip keel face 1
    k0, k1 = keel
    o0, e0 = k0['o'], k0['end']
    hook = struct.pack('<BBh', 0x12, 0, tail - (o0 + 4)) + b'\x38' + struct.pack('<h', e0 - (o0 + 7))
    c[o0:e0] = hook + b'\x1e' * (e0 - o0 - len(hook))
    o1, e1 = k1['o'], k1['end']
    if BELLY:                                   # keel face 1 -> call the belly-door block
        bl = A.lab['BELLYF0']
        hk1 = struct.pack('<BBh', 0x12, 0, bl - (o1 + 4)) + b'\x38' + struct.pack('<h', e1 - (o1 + 7))
        c[o1:e1] = hk1 + b'\x1e' * (e1 - o1 - len(hk1))
    else:
        c[o1:e1] = b'\x38' + struct.pack('<h', e1 - (o1 + 3)) + b'\x1e' * (e1 - o1 - 3)
    for C in ('C0', 'C1', 'C2', 'C3'): assert blk[A.lab[C] - tail] == 0xC4
    out = insert_blocks(d, pe, secs, code, c, tail, blk, extra_relocs=relocs)
    fix_thunk_pushes(out, tail, relocs, len(blk), [tk, tbo, tbp] + ([tvt] if BELLY else []))
    print(f'bays: {len(blk)} bytes')
    return out

