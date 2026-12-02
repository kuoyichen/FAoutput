#!/usr/bin/env python3
"""F18M moving control surfaces (Kuoyi 2026-12-02): the F-22 all-moving stabilators and ailerons, same logic as F22.SH
(F22_33/F22_37 minus thrust vectoring), no spine smoke, no twisted-face fix.

Input: F18M.SH after ../../tools/shcompact.py (dead bytes removed).

Stabilators (main LOD): each side is two double-sided quads (root + tip), right verts {279 280 281 282 292 293},
left {313..318}.  As in f14_stabmove / f22_stabmove: the first region becomes an F0 hook -> x86 -> C4 part about a
spanwise axis (x 0, up PIVOT_UP, fwd PIVOT_FWD) -> back; the second region is skipped (38).
  player: pitch stick dword 0x5451EC (+256 pull = 25 deg TE up, push 15 deg TE down) + roll stick 0x5451E8
  differential (the side rolled to goes TE up, 12.5 deg); AI: from the G (obj+0x19B).  (f22_stabmove_x86)

Ailerons: on the folding outer wing panels (f18_wing_fold.py parts, C4 at the hinge x +-52, panel-local verts).
Each panel part is rebuilt in the block area: its faces are cut along the hinge line fwd = HF (panel frame);
the fore pieces stay in the panel, the aft pieces become a nested C4 part (hinge along the panel x axis, so the C4
pitch is the deflection), drawn after the panel faces through an F0 hook, then the panel's own F0 tail jump (into
the wingtip AIM-9 stub) as before.  The panel C4's rel16 is pointed at the new part; the old one is left dead.
  player: roll stick (right roll -> right aileron TE up), +-25 deg; AI: bank rate (f18_aileron_x86 = F22_33).
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tools', 'shgen')); sys.path.insert(0, HERE)
import f22_cs
from sh_subdivide import parse_face
f22_cs.HEADER = bytes.fromhex('82003d00e800')       # F18's C4 range header (as the fold panels)
import f22_stabmove_x86 as SX
import f18_aileron_x86 as AX

# ---- stabilators
PIVOT_UP, PIVOT_FWD = 0, -54
STAB_SLOT = 760
R_SET, L_SET = {279, 280, 281, 282, 292, 293}, {313, 314, 315, 316, 317, 318}
# ---- ailerons
HF, HU = -20, 0                                     # hinge line in the panel frame: fwd -20, up 0 (along x)
AUTO_HF = False                                     # other F18s: from the panel's root chord (panel_rebuild)
PANEL_SLOT, AIL_SLOT = 700, 730
SIGN = {'R': -1, 'L': 1}                            # right roll (stick +) -> right TE up (pitch -)


def main_buf(c):
    for o in range(0x60, 0x100):
        if c[o] == 0x82 and c[o + 1] == 0 and struct.unpack_from('<H', c, o + 4)[0] == 0: return o
    raise SystemExit('no main 82')


STAB_ROUTINE = """
        mov ebx, dword ptr [esp]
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
        imul ecx, edi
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
        mov word ptr [ebx + 23], ax
        ret
"""


def stab_block(at_va, c4_va, tk, routine_va, side):
    """`F0 00 pushfd pushad mov edi, roll call routine popad popfd push C4 push thunk ret` (27 bytes): the routine (the F-22
    stabilator x86, f22_stabmove_x86, side's roll sign in edi) writes the pitch of the C4 that follows the block (ret + 23)."""
    roll = (-1 if side == 'R' else 1) * SX.ROLL
    b = b'\xf0\x00\x9c\x60\xbf' + struct.pack('<i', roll) + b'\xe8' + struct.pack('<i', routine_va - (at_va + 14))
    b += b'\x61\x9d\x68' + struct.pack('<I', c4_va) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
    assert len(b) == 27
    return b


def stabs(P, log):
    """F18M_7: every stabilator region keeps its own place in the BSP (F18M_6 drew all four faces at the first region,
    so the right wing's trailing edge was painted over the stabilator).  Each region gets its own small block and C4;
    all blocks call one shared routine, so every region computes the angle itself (any draw order, any aircraft)."""
    c, va = P.c, P.va
    src = STAB_ROUTINE.replace('{-MAX_UP}', str(-SX.MAX_UP)).replace('{MAX_DOWN}', str(SX.MAX_DOWN)).replace('{-K}', str(-SX.K))
    r_at = P.tail + len(P.blk); r_va = va + r_at
    P.blk += bytes(P.ks.asm(src, r_va)[0])
    o = main_buf(c); n = struct.unpack_from('<H', c, o + 2)[0]
    V = {i: struct.unpack_from('<hhh', c, o + 6 + 6 * i) for i in range(n)}
    to_local = lambda p: (p[0], p[1] - PIVOT_FWD, p[2] - PIVOT_UP)
    for side, S in (('R', R_SET), ('L', L_SET)):
        regs = f22_cs.regions(c, va, o + 6 + 6 * n, P.tail, lambda f, S=S: set(f['idx']) <= S)
        nf = sum(k == 'face' for r in regs for k, _ in r[1])
        assert nf >= 2 and 1 <= len(regs) <= 4, (side, nf, [hex(r[0]) for r in regs])
        for r in regs:
            part, top = f22_cs.part_bytes(c, V, r[1], STAB_SLOT, to_local, lambda q: q)
            at, _ = P.block(lambda ks, a, c4, tk, side=side: stab_block(a, c4, tk, r_va, side), (0, PIVOT_UP, PIVOT_FWD), (0, 0, 0),
                            r[2], part=part)
            P.hook(r, at)
        log(f'stab {side}: regions {[hex(r[0]) for r in regs]} each hooked (routine {hex(r_at)}), slots {STAB_SLOT}..')


def panels(c):
    """The two fold-panel parts: (C4 offset, 82 offset) for x > 0 (R) and x < 0 (L)."""
    out = {}
    for q in range(len(c) - 16):
        if c[q] == 0xC4 and c[q + 1] == 0:
            t = q + 16 + struct.unpack_from('<h', c, q + 14)[0]
            x, up, fw = struct.unpack_from('<3h', c, q + 2)
            if 0 <= t < len(c) - 6 and c[t] == 0x82 and abs(x) in (44, 49, 50, 52) and up == 1 and fw == 0:
                n, s = struct.unpack_from('<HH', c, t + 2)
                if s == PANEL_SLOT * 8: out['R' if x > 0 else 'L'] = (q, t)
    assert set(out) == {'R', 'L'}, out
    return out


def clip(poly, keep):
    """Sutherland-Hodgman on the line fwd = HF; poly = [(x, f, u, uv)]; keep(f) for the kept side."""
    out = []
    for k in range(len(poly)):
        a, b = poly[k], poly[(k + 1) % len(poly)]
        ia, ib = keep(a[1]), keep(b[1])
        if ia: out.append(a)
        if ia != ib and a[1] != b[1]:
            t = (HF - a[1]) / (b[1] - a[1])
            if 0 < t < 1:
                uv = None if a[3] is None else tuple(a[3][j] + t * (b[3][j] - a[3][j]) for j in (0, 1))
                out.append((a[0] + t * (b[0] - a[0]), HF, a[2] + t * (b[2] - a[2]), uv))
    return out


def panel_rebuild(c, t):
    global HF
    """Parse the panel part at its 82; cut faces; returns (fore faces, aft faces, tail jump bytes, verts)."""
    n, s = struct.unpack_from('<HH', c, t + 2); s //= 8
    V = {s + i: struct.unpack_from('<hhh', c, t + 6 + 6 * i) for i in range(n)}
    if AUTO_HF:   # hinge at 25 % of the panel's root chord from the trailing edge (F18M: TE -26, LE -2 -> -20)
        ax = min(abs(v[0]) for v in V.values()); root = [v[1] for v in V.values() if abs(v[0]) <= ax + 1]
        HF = int(round(min(root) + 0.25 * (max(root) - min(root))))
    p = t + 6 + 6 * n; F = []
    while c[p] == 0xFC:
        f = parse_face(c, p); F.append(f); p = f['end']
    if f22_cs.is_jump(c, p):
        tailj = bytes(c[p:p + 13])
    else:   # EA-18G: the panel ends with a C4 (wing-tip pod) and 00 00
        assert c[p] == 0xC4 and c[p + 16:p + 18] == b'\x00\x00', (hex(p), c[p:p + 18].hex())
        tailj = bytes(c[p:p + 18])
    fore, aft = [], []
    for f in F:
        assert f['fl'] & 0x60 and f['fl'] & 0x200 and f['fl'] & 4, hex(f['fl'])
        poly = [(V[i][0], V[i][1], V[i][2], f['uv'][k]) for k, i in enumerate(f['idx'])]
        for keep, dst in ((lambda y: y >= HF, fore), (lambda y: y <= HF, aft)):
            q = clip(poly, keep)
            pts = []
            for x, y, u, uv in q:
                key = (int(round(x)), int(round(y)), int(round(u)))
                if pts and pts[-1][0] == key: continue
                pts.append((key, tuple(int(round(w)) for w in uv)))
            if len(pts) > 1 and pts[0][0] == pts[-1][0]: pts.pop()
            if len({k for k, _ in pts}) >= 3:
                # a piece that only touches the line (all its points on it) is not kept
                if all(k[1] == HF for k, _ in pts): continue
                dst.append((f, pts))
    return fore, aft, tailj, p


def enc_faces(faces, slot_of, local):
    b = bytearray()
    for f, pts in faces:
        fl = f['fl'] | 0x400
        nrm = struct.unpack_from('<hhh', f['head'], 4)
        x, y, u = local(pts[0][0])
        b += b'\xFC' + struct.pack('<HH', fl, f['col']) + struct.pack('<hhh', *nrm) + struct.pack('<bbb', x, u, y)
        b += bytes([len(pts)]) + b''.join(struct.pack('<H', slot_of[k]) for k, _ in pts)
        b += b''.join(struct.pack('<BB' if fl & 0x100 else '<HH', *uv) for _, uv in pts)
    return bytes(b)


def ailerons(P, log):
    c, va, tk = P.c, P.va, P.tk
    tbl = va + P.data(AX.TABLE * 8)                    # per-object bank state (zero at load)
    for side, (q4, t) in sorted(panels(c).items()):
        fore, aft, tailj, pend = panel_rebuild(c, t)
        fk = sorted({k for _, pts in fore for k, _ in pts}); ak = sorted({k for _, pts in aft for k, _ in pts})
        assert PANEL_SLOT + len(fk) <= AIL_SLOT and AIL_SLOT + len(ak) < STAB_SLOT, (len(fk), len(ak))
        fslot = {k: PANEL_SLOT + i for i, k in enumerate(fk)}
        aslot = {k: AIL_SLOT + i for i, k in enumerate(ak)}
        # panel part: header + 82 + fore faces + F0 hook (-> aileron block) + the old tail jump
        body = bytearray(f22_cs.HEADER)
        body += struct.pack('<BBHH', 0x82, 0, len(fk), PANEL_SLOT * 8) + b''.join(struct.pack('<hhh', *k) for k in fk)
        body += enc_faces(fore, fslot, lambda k: k)
        base = P.tail + len(P.blk)                     # CODE offset of this part (header first)
        hook_at = base + len(body); cont = hook_at + 13
        ail_at = cont + len(tailj)                     # the aileron block goes right after
        body += b'\xf0\x00\x68' + struct.pack('<I', va + ail_at) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
        if len(tailj) == 13:
            body += tailj
            P.brel += [hook_at - P.tail + 3, hook_at - P.tail + 8, cont - P.tail + 3, cont - P.tail + 8]
        else:      # C4 tail: re-aim its rel16 from the new place
            tgt = pend + 16 + struct.unpack_from('<h', tailj, 14)[0]
            tj = bytearray(tailj); struct.pack_into('<h', tj, 14, tgt - (cont + 16)); body += tj
            P.brel += [hook_at - P.tail + 3, hook_at - P.tail + 8]
        P.blk += body
        # aileron part, frame = panel frame moved to the hinge (pure translation: the hinge runs along x)
        loc = lambda k: (k[0], k[1] - HF, k[2] - HU)
        apart = bytearray(f22_cs.HEADER)
        apart += struct.pack('<BBHH', 0x82, 0, len(ak), AIL_SLOT * 8) + b''.join(struct.pack('<hhh', *loc(k)) for k in ak)
        apart += enc_faces(aft, aslot, loc) + b'\x1e'
        at, _ = P.block(lambda ks, a, c4, tkk: AX.x86(ks, a, c4, tkk, SIGN[side], tbl), (0, HU, HF), (0, 0, 0), cont,
                        part=bytes(apart))
        assert at == ail_at, (hex(at), hex(ail_at))
        # the fold panel C4 now draws the new part
        struct.pack_into('<h', c, q4 + 14, (base + len(f22_cs.HEADER)) - (q4 + 16))
        log(f'aileron {side}: hinge fwd {HF}, panel C4 {hex(q4)} -> new part {hex(base + len(f22_cs.HEADER))} (old {hex(t)}..{hex(pend + 13)}),'
            f' {len(fore)} panel / {len(aft)} aileron faces, verts {len(fk)} / {len(ak)}')


def configure(stab_r, stab_l, d):
    """Other F/A-18s (2026-12-02): stabilator vertex sets from the caller; pivot at 58 % of the root chord (F18M -54),
    hinge line of each panel from its root chord."""
    global R_SET, L_SET, PIVOT_FWD, PIVOT_UP, AUTO_HF, NSTAB
    R_SET, L_SET, AUTO_HF = set(stab_r), set(stab_l), True
    P = f22_cs.Patch(d); c = P.c; o = main_buf(c)
    V = {i: struct.unpack_from('<hhh', c, o + 6 + 6 * i) for i in R_SET | L_SET}
    for S in (R_SET,):
        ax = min(abs(V[i][0]) for i in S); root = [V[i][1] for i in S if abs(V[i][0]) <= ax + 1]
        PIVOT_FWD = int(round(max(root) + 0.58 * (min(root) - max(root))))
    PIVOT_UP = int(round(sum(V[i][2] for i in R_SET | L_SET) / len(R_SET | L_SET)))


NSTAB = 4


def build(d, log=print):
    P = f22_cs.Patch(d)
    ailerons(P, log)
    stabs(P, log)
    return P.build()


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    d = open(src, 'rb').read()
    for a in sys.argv[3:]:
        if a.startswith('--stab='):          # --stab=R1,R2,..:L1,L2,..
            r, l = a[7:].split(':'); configure([int(x) for x in r.split(',')], [int(x) for x in l.split(',')], d)
            print('pivot fwd', PIVOT_FWD, 'up', PIVOT_UP)
    out = build(d)
    assert len(out) < 65536 or '--big' in sys.argv, len(out)
    open(dst, 'wb').write(out); print('wrote', dst, len(out))
