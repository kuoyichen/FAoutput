#!/usr/bin/env python3
"""F35C parked wing fold (Kuoyi 2026-12-04: "make the folding wing; the moving ailerons may have to shrink to the
folding part").  Same rules as the F/A-18 fold (tools/shgen/f18_wing_fold.py, F18-23) and the F-14 parked
oversweep: the outer wing panels fold up when the aircraft sits on the ground or a deck, stopped, gear down; they
spread again as soon as it moves, and within 3 s when the afterburner is lit (catapult).

Geometry (main LOD only):
  * Hinge line along fwd at x = H (right 48, left -47: the left wing is 1 inboard in this model), up UH = -5 (the
    wing's top skin).  x 48 is where the C wing's top skin already has a joint (LE kink), ~72 % of the semi-span
    like the real F-35C, and inboard of the hp8 AIM-9X pylon (x 51), which rides the panel.
  * Every tree face of the outer wing is cut at the hinge: the inboard piece stays in the painter tree, the outboard
    piece goes into the panel part (points on the hinge moved 1 unit inboard: FA places C4 parts to whole units, an
    exact joint shows a seam on one side, F18-21/22).
  * Panel = a boxed block `F0 x86 -> C4 (hinge, roll) -> part -> 00 00`; the x86 writes the C4 roll every frame.
    The part: `06` node on the wing's underside plane (eye above: stores, then wing; below: wing, then stores);
    stores = `12` calls of the hp8 pylon and store stubs (f35_stores.NESTED: their C4s in panel coordinates);
    wing = 82 + faces + a `12` call of the aileron block (f35_ctl.NESTED: aileron C4 in panel coordinates, its
    hinge now only on the panel).
  * Draw order against the rest: the whole tree is wrapped in one plane node per side (f35_order.WRAP), a plane
    through the hinge line tilted 2.5 deg up from the vertical: eye outboard -> body, then panel; else panel first.
    Spread or folded (0..95 deg), the panel and its store stay on the outboard side of it.

x86 (fold progress per aircraft, one table of 16 x 8 B shared by both sides, object index & 15): F18-23's.
"""
import math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..')):
    if p not in sys.path: sys.path.insert(0, p)
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import SIG
import f18_stores as S

H = {'R': 48, 'L': -47}
UH = -5
SGN = {'R': 1, 'L': -1}
OVERLAP = 1
FOLD_DEG = 95
FOLD = round(FOLD_DEG * 65536 / 360)
AGL_MAX = 28 * 256                 # F2 bbox ymin -25 (F35A_43) + 3 ft
FOLD_MS = 4000
UNF_MS = 3000
PSLOT = 480                        # panel vertices: the boxed objects' scratch range (loaded right before the faces)
TILT = 2.5                         # wrap plane: degrees up from the vertical through the hinge
UNDER_LOCAL = -1                   # wing underside (up -6) in panel coordinates
FOLDED = os.environ.get('F35_FOLDED') == '1'      # previews: static roll = full fold


def _clip(poly, fn):
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        fa, fb = fn(a), fn(b)
        if fa >= 0: out.append(a)
        if (fa >= 0) != (fb >= 0):
            t = fa / (fa - fb); out.append(a + (b - a) * t)
    return out


def _piece(F, fn, inward=None):
    """the part of face F where fn(p) >= 0, as a face dict (integer points, fitted UVs); None if empty"""
    P = [np.array(q, float) for q in F['P']]
    poly = _clip(P, fn)
    pts = []
    for p in poly:
        q = tuple(int(round(v)) for v in p)
        if not pts or (q != pts[-1] and q != pts[0]): pts.append(q)
    while len(pts) > 1 and pts[-1] == pts[0]: pts.pop()
    if len(pts) < 3: return None
    Q = [np.array(q, float) for q in pts]; a = np.zeros(3)
    for k in range(len(Q)): a += np.cross(Q[k], Q[(k + 1) % len(Q)])
    if np.linalg.norm(a) < 0.5: return None
    uvfit = None
    if F['uv']:
        A = np.array([[q[0], q[1], q[2], 1.0] for q in F['P']]); U = np.array(F['uv'], float)
        uvfit = np.linalg.lstsq(A, U, rcond=None)[0]
    orig = {tuple(q): i for i, q in enumerate(F['P'])}
    idx, uv = [], []
    hi = 255 if F['fl'] & 0x100 else 65535
    for q in pts:
        if q in orig:
            idx.append(F['idx'][orig[q]]); uv.append(F['uv'][orig[q]] if F['uv'] else None)
        else:
            idx.append(9000)
            uv.append(tuple(int(min(hi, max(0, round(v)))) for v in np.array(list(q) + [1.0]) @ uvfit)
                      if uvfit is not None else None)
    return dict(F, idx=idx, P=pts, uv=uv if F['uv'] else None, ptb=b'', pre=b'')


def _is_wing(F, side):
    s = SGN[side]
    return (all(s * q[0] > 0 for q in F['P']) and max(s * q[0] for q in F['P']) > s * H[side]
            and all(-9 <= q[2] <= -2 for q in F['P']) and all(q[1] > -40 for q in F['P']))


def plan(faces):
    """faces: the tree faces after f35a's and f35_ctl's hooks.  -> ({key: replacement list}, {side: panel faces})"""
    repl, panel = {}, {'R': [], 'L': []}
    for F in faces:
        for side in 'RL':
            if not _is_wing(F, side): continue
            s, h = SGN[side], H[side]
            k = (F['o'], tuple(map(tuple, F['P'])))
            inner = _piece(F, lambda p: s * h - s * p[0])
            outer = _piece(F, lambda p: s * p[0] - s * h)
            repl[k] = [inner] if inner else []
            if outer:
                outer['P0'] = list(outer['P'])       # F35C_10: exact points for the static spread path
                # points on the hinge 1 unit inboard (overlap under the inner skin)
                outer['P'] = [(q[0] - s * OVERLAP, q[1], q[2]) if q[0] == h else q for q in outer['P']]
                panel[side].append(outer)
    return repl, panel


def hook(repl):
    def h(F):
        if F is None: return None
        return repl.get((F['o'], tuple(map(tuple, F['P']))), F)
    return h


def nested():
    """parent-frame origins for f35_ctl.NESTED / f35_stores.NESTED (x, up, fwd)"""
    return {'A' + sd: (H[sd], UH, 0) for sd in 'RL'}, {sd + '8': (H[sd], UH, 0) for sd in 'RL'}


def wrap(at):
    """f35_order.WRAP entries: plane through the hinge line, normal outboard tilted TILT up"""
    t = math.radians(TILT)
    return [((SGN[sd] * math.cos(t), 0, math.sin(t)), (H[sd], 0, UH), ('call', at[sd])) for sd in 'RL']


def face_bytes(F, L):
    fl = F['fl'] | 0x400
    b = bytearray(struct.pack('<BHH', 0xFC, fl, F['col']))
    if fl & 0x60:
        b += struct.pack('<3h', *F['nrm'])
        px, pf, pu = L[tuple(F['P'][0])]
        b += struct.pack('<3b', px, pu, pf) if fl & 0x200 else struct.pack('<3h', px, pu, pf)
    b.append(len(F['P']))
    b += b''.join(struct.pack('<H', PSLOT + L['order'].index(tuple(q))) for q in F['P'])
    if fl & 4:
        b += b''.join(bytes(t) if fl & 0x100 else struct.pack('<HH', *t) for t in F['uv'])
    return bytes(b)


def wing_bytes(side, faces, static=False):
    """static: the model frame and the exact (not overlapped) points"""
    h, uh = (0, 0) if static else (H[side], UH)
    if static: faces = [dict(F, P=F['P0']) for F in faces]
    order = []
    for F in faces:
        for q in F['P']:
            if tuple(q) not in order: order.append(tuple(q))
    L = {q: (q[0] - h, q[1], q[2] - uh) for q in order}; L['order'] = order
    b = bytearray(struct.pack('<BBHH', 0x82, 0, len(order), PSLOT * 8))
    b += b''.join(struct.pack('<hhh', *L[q]) for q in order)
    for F in faces: b += face_bytes(F, L)
    return bytes(b)


def fold_x86(nx_tbl, nx_roll, neg):
    return f"""
        pushfd
        pushad
        call nx
    nx:
        pop ebx
        xor edi, edi
        xor eax, eax
        mov ecx, dword ptr [0x51ce26]
        test ecx, ecx
        jle done
        movzx edx, word ptr [0x580bec]
        cmp cx, dx
        jne done
        mov esi, dword ptr [edx*4 + 0x553848]
        test esi, esi
        je done
        cmp byte ptr [esi], 4
        jne done
        mov ecx, edx
        test byte ptr [esi + 0x16f], 0x40
        jz notp
        mov edx, dword ptr [esi + 0x34]
        add edx, 0xff
        cmp edx, 0x1fe
        ja notp
        mov edx, dword ptr [esi + 0x15]
        sub edx, dword ptr [esi + 0x2f]
        cmp edx, {AGL_MAX}
        jg notp
        mov edi, 1024
    notp:
        test byte ptr [esi + 0x16f], 0x20
        jz noab
        xor edi, edi
    noab:
        mov eax, ecx
        and eax, 15
        lea edx, [ebx + eax*8 + {nx_tbl}]
        push edx
        push ecx
        call dword ptr [0x593758]
        pop ecx
        pop edx
        cmp word ptr [edx], cx
        jne snap
        mov esi, eax
        sub esi, dword ptr [edx + 4]
        cmp esi, 1000
        ja snap
        mov dword ptr [edx + 4], eax
        movzx eax, word ptr [edx + 2]
        cmp eax, edi
        jl up
        imul esi, esi, {round(1024 * 1024 / UNF_MS)}
        shr esi, 10
        sub eax, esi
        cmp eax, edi
        jge store
        mov eax, edi
        jmp store
    up:
        imul esi, esi, {round(1024 * 1024 / FOLD_MS)}
        shr esi, 10
        add eax, esi
        cmp eax, edi
        jle store
        mov eax, edi
        jmp store
    snap:
        mov word ptr [edx], cx
        mov dword ptr [edx + 4], eax
        mov eax, edi
    store:
        mov word ptr [edx + 2], ax
        imul eax, eax, {FOLD}
        sar eax, 10
    done:
        {'neg eax' if neg else 'nop'}
        mov word ptr [ebx + {nx_roll}], ax
        popad
        popfd
    """


def add_fold(d, panel, ail_at, store_at, ail_top=None, log=print):
    """panel: {side: faces}; ail_at: {side: aileron block}; store_at: {side: (pylon stub, store stub)}.
    ail_top (F35C_10, static at rest): {side: model-frame aileron block}: while the panel is spread (roll 0) it is
    drawn by a static path (wing faces in the model frame on the exact points + the model-frame aileron; the stores
    still through a roll-0 C4), so the spread panel sits exactly on the inner wing (no C4 1-unit gap).
    Returns (new file, {side: block address})."""
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    asm = lambda src: bytes(ks.asm(src, 0)[0])
    d = bytearray(d)
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    va = code['va']
    tail = bytes(c).find(SIG)
    thunk_old = S.find_thunk(c, tail)
    hc = next(t for t in (i + 16 + struct.unpack_from('<h', c, i + 14)[0] for i in range(len(c) - 16)
                          if c[i] == 0xC4 and c[i + 1] == 0) if 6 <= t < len(c) - 2 and c[t] == 0x82 and c[t + 1] == 0)
    HDR = bytes(c[hc - 6:hc])
    wings = {sd: wing_bytes(sd, panel[sd]) for sd in 'RL'}
    swings = {sd: wing_bytes(sd, panel[sd], True) for sd in 'RL'} if ail_top else None
    import f35_ctl
    call = lambda at, tgt: struct.pack('<BBh', 0x12, 0, tgt - (at + 4))

    def layout(L_guess, xl):
        """xl: {side: x86 length}.  Returns (block, relocs, at)"""
        blk = bytearray(); rel = []; at = {}
        tbl = tail; blk += bytes(16 * 8)
        for sd in 'RL':
            a = tail + len(blk); at[sd] = a
            x86_at = (a + 2) if ail_top else (a + 7); nx = x86_at + 7
            c4 = x86_at + xl[sd] + (44 if ail_top else 6)
            c4 += c4 % 2
            part = c4 + 18 + len(HDR)
            part += part % 2
            src = fold_x86(tbl - nx, c4 + 12 - nx, sd == 'L')
            x = asm(src)
            if ail_top:
                st = part + 20 + 4 * 2 + 2 + len(wings[sd]) + 4 + 2          # the static path after the part
                st += st % 2
                blk += b'\xf0\x00' + x + f35_ctl._static_g(va + c4, va + st, va + thunk_old + L_guess, field=12)
                g = x86_at + len(x) - tail
                rel += [g + k for k in (3, 14, 23, 28, 34, 39)]
            else:
                blk += b'\xf0\x00\x68' + struct.pack('<I', va + c4) + x + b'\x68' + struct.pack('<I', va + thunk_old + L_guess) + b'\xc3'
                rel += [a + 3 - tail, x86_at + len(x) + 1 - tail]
            blk += b'\x00' * (c4 - tail - len(blk))
            roll = SGN[sd] * FOLD if FOLDED else 0
            blk += struct.pack('<BB6h', 0xC4, 0, H[sd], UH, 0, 0, 0, roll) + struct.pack('<h', part - (c4 + 16)) + b'\x00\x00'
            blk += b'\x00' * (part - len(HDR) - tail - len(blk)) + HDR
            assert tail + len(blk) == part
            # part: node (eye above the underside: A = stores, B = wing), 00 00, A, B
            A = part + 20
            pa = bytearray()
            pa += call(A + len(pa), store_at[sd][0]) + call(A + len(pa) + 4, store_at[sd][1]) + b'\x00\x00'
            B = A + len(pa)
            wb = wings[sd]
            pb_ = bytearray(wb) + call(B + len(wb), ail_at[sd]) + b'\x00\x00'
            node = struct.pack('<BB6h', 0x06, 0, 0, 0, 16384, -UNDER_LOCAL, 0, 0) + \
                struct.pack('<hh', A - (part + 16), B - (part + 18)) + b'\x00\x00'
            blk += node + pa + pb_
            blk += b'\x00' * (len(blk) % 2)
            if ail_top:
                # static spread: node (model underside up UH + UNDER_LOCAL) 00 00 | A: C4 (hinge, roll 0) -> stores
                # part, 00 00 | B: 82 + wing faces (model frame), call model-frame aileron, 00 00
                assert tail + len(blk) == st
                A2 = st + 20; c42 = A2; sp = c42 + 18 + len(HDR)
                B2 = sp + 4 * 2 + 2
                blk += struct.pack('<BB6h', 0x06, 0, 0, 0, 16384, -(UH + UNDER_LOCAL), 0, 0) + \
                    struct.pack('<hh', A2 - (st + 16), B2 - (st + 18)) + b'\x00\x00'
                blk += struct.pack('<BB6h', 0xC4, 0, H[sd], UH, 0, 0, 0, 0) + struct.pack('<h', sp - (c42 + 16)) + b'\x00\x00'
                blk += HDR + call(sp, store_at[sd][0]) + call(sp + 4, store_at[sd][1]) + b'\x00\x00'
                assert tail + len(blk) == B2
                blk += swings[sd] + call(B2 + len(swings[sd]), ail_top[sd]) + b'\x00\x00'
                blk += b'\x00' * (len(blk) % 2)
            xl[sd] = len(x)
        return blk, rel, at
    xl = {'R': 300, 'L': 300}
    for _ in range(6):
        prev = dict(xl)
        blk, rel, at = layout(0, xl)
        if xl == prev: break
    L = len(blk)
    blk, rel, at = layout(L, xl)
    assert len(blk) == L
    for r in rel:
        v = struct.unpack_from('<I', blk, r)[0]; assert va <= v < va + len(c) + L, hex(v)
    for sd in 'RL':                                    # rel16 reach of the 12 calls
        for t in (ail_at[sd],) + tuple(store_at[sd]): assert abs(t - at[sd]) < 32000
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), rel)
    log(f'fold: {L} bytes at {tail:#x}, panel faces R {len(panel["R"])} L {len(panel["L"])}')
    return out, at
