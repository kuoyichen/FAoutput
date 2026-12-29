#!/usr/bin/env python3
"""F-8 moving control surfaces (Kuoyi 2026-12-23): all-moving stabilators, ailerons, rudder.

No C4 parts: like the wing raise (f8_wing.py), the surface vertices, face normals and plane points are rewritten
in the SH every draw (shared-bytes rule: before use, from the drawn aircraft), so at neutral every surface is
exactly the stock geometry sharing the body vertices (static-at-rest rule, no gap or step).
f8_wing.py calls prepare() / entries() / x86(); the code runs at the end of f8_wing's per-draw x86, after the
wing pose tables were written, so surfaces on the wing (ailerons) add their deflection on top of the pose.

Deflection d per surface, -256..256, 5 keyframes (d = -256, -128, 0, 128, 256) linearly interpolated:
  pitch p: player = pitch stick dword 0x5451EC (+ pull -> TE up); AI = (G - 1) / 2 (G = dword obj+0x19B, 256 = 1 G: full TE up at 3 G).
  roll  r: player = roll stick dword 0x5451E8 (+ right); AI = bank rate (word obj+0x21, increasing = LEFT roll)
           per object (32 x 8 B table), full at 45 deg/s, smoothed (old + new) / 2 (F22_33 / B-17 rule).
  stab R = p + r/2, stab L = p - r/2 (right roll -> right stab TE up); TE up 25 deg, TE down 15 deg.
  aileron R = r (TE up), L = -r; 20 deg; held at 0 while the wing folds (pose > 1100).
  rudder = player rudder dword 0x545200 (+ = right -> TE right), AI 0; 20 deg.
Stock geometry (hi LOD buffer, model (x, fwd, up)):
  stabs = one quad per side, top + bottom face: R verts 247-250 (faces 0x4ccf / 0x4d6f), L 345-348
          (0x58af / 0x58d6); pivot fwd -63, up 3.
  ailerons = the outer-panel trailing strip (top 0x2bdb, bottom 0x2c9c, R TE verts 6 / 5, hinge 4 -> 3); mirrored L.
  rudder = the trailing wedge of the fin behind the hinge line 100/164 -> 23: TE verts 106 and 107 (107 is also the
          spine top, so the rudder gets its own copy 107r, faces 0x3d53 / 0x4201 moved to u16 copies).
  Rudder crack (Kuoyi 2026-12-23): the left rudder faces 0x3d35 [100, 105, 106] / 0x4237 [105, 23, 106] ran along
          100-105-23 while the fin face 0x3ce1 ends on the straight edge 100-23 (105 sat 1 unit aft of it) -> open
          sliver.  Vertex 105 (used only by those two faces) moves onto that edge, and the fin face 0x3ce1 gets 105
          as an extra corner [97, 24, 23, 105, 100] (u16 copy) so both sides share the exact same edges (no T-junction
          hairline).
"""
import math, os, struct

STAB = {'R': ([247, 248, 249, 250], [0x4ccf, 0x4d6f]), 'L': ([345, 346, 347, 348], [0x58af, 0x58d6])}
STAB_PIV = (-63.0, 3.0)                  # (fwd, up)
STAB_UP, STAB_DN = float(os.environ.get('STAB_UP', '25')), float(os.environ.get('STAB_DN', '15'))
AIL_DEG = float(os.environ.get('AIL_DEG', '20'))
RUD_DEG = float(os.environ.get('RUD_DEG', '20'))
AIL_R = dict(te=[6, 5], hinge=(4, 3))
RUD_TE = [106, 107]
RUD_AXIS = ((0.0, -64.0, 12.0), (0.0, -81.0, 46.0))
RUD_FACES = [0x3d35, 0x4237, 0x3d53, 0x4201, 0x4256]
RUD_RELO = [0x3d53, 0x4201]              # faces that get 107r (u8 indices -> u16 copies)
FIN_FACE = 0x3ce1
CRACK_FACES, CRACK_V, CRACK_POS = [0x3d35, 0x4237], 105, (-1, -74, 32)   # 32 up on line 100 (-1,-64,12) -> 23 (0,-81,46)
FULL_DPS = 45
KD = round(360 * 256 * 256 / (FULL_DPS * 65536))
KEYS = (-256, -128, 0, 128, 256)
CH = {'stabR': 0, 'stabL': 1, 'ailR': 2, 'ailL': 3, 'rud': 4}


def rodrigues(p, a, b, ang):
    k = [b[i] - a[i] for i in range(3)]; L = math.sqrt(sum(v * v for v in k)); k = [v / L for v in k]
    v = [p[i] - a[i] for i in range(3)]
    c, s = math.cos(ang), math.sin(ang)
    kv = sum(k[i] * v[i] for i in range(3))
    cr = (k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0])
    return tuple(a[i] + v[i] * c + cr[i] * s + k[i] * kv * (1 - c) for i in range(3))


def prepare(c, V, face, XS, xslots, RELO):
    """geometry edits: crack fix, rudder copy of 107.  Returns rudder slot of 107r."""
    assert face(c, CRACK_FACES[0])['idx'] == [100, 105, 106] and face(c, CRACK_FACES[1])['idx'] == [105, 23, 106]
    assert tuple(V[CRACK_V]) == (-1, -75, 32)
    V[CRACK_V] = list(CRACK_POS)
    f = face(c, FIN_FACE); assert f['idx'] == [97, 24, 23, 100] and f['fl'] & 0x60 and f['fl'] & 0x200 and not f['fl'] & 0x400
    q = FIN_FACE + 5 + 9 + 1; k = 4
    uv = [bytes(c[q + k + 4 * j:q + k + 4 * j + 4]) for j in range(k)]; assert q + k + 4 * k == f['end']
    g = face(c, CRACK_FACES[1]); g_uv105 = bytes(c[g['o'] + 15 + 3:g['o'] + 15 + 3 + 4])
    RELO[FIN_FACE] = bytes([0xFC]) + struct.pack('<H', f['fl'] | 0x400) + bytes(c[FIN_FACE + 3:q - 1]) + bytes([5]) + \
        b''.join(struct.pack('<H', i) for i in [97, 24, 23, CRACK_V, 100]) + uv[0] + uv[1] + uv[2] + g_uv105 + uv[3]
    r107 = XS + len(xslots); xslots.append(r107)
    while len(V) <= r107: V.append(None)
    V[r107] = list(V[107])
    for o in RUD_RELO:
        f = face(c, o); assert 107 in f['idx'] and not f['fl'] & 0x400
        q = o + 5 + (6 + (3 if f['fl'] & 0x200 else 6) if f['fl'] & 0x60 else 0) + 1
        k = len(f['idx'])
        RELO[o] = bytes([0xFC]) + struct.pack('<H', f['fl'] | 0x400) + bytes(c[o + 3:q]) + \
            b''.join(struct.pack('<H', r107 if i == 107 else i) for i in f['idx']) + bytes(c[q + k:f['end']])
    return r107


def entries(c, V, face, fidx, normal_point, vaddr, wing_faces, r107):
    """-> list of (address, channel, is_byte, base, [5 deltas]); address = CODE offset or ('X', j, axis).
    Also rewrites the stock plane of the crack face (its outline changed)."""
    out = []
    def mirror(i):
        x, f, u = V[i]
        cand = [j for j in range(len(V)) if V[j] is not None and j < 368 and tuple(V[j]) == (-x, f, u)]
        return cand
    def vert_entries(idx, ch, fn):
        for i in idx:
            K = [fn(tuple(V[i]), d) for d in KEYS]
            for a in range(3):
                vals = [round(k[a]) - round(K[2][a]) for k in K]
                if any(vals):
                    va = vaddr(i)
                    addr = (va[0], va[1], a) if isinstance(va, tuple) else va + 2 * a
                    out.append((addr, ch, False, round(V[i][a]), vals))
    def plane_entries(faces, moved, ch, fn):
        for o in faces:
            f = face(c, o); fi = fidx(o)
            if not f['pl']: continue
            q, bp = f['pl']
            stock_n = list(struct.unpack_from('<3h', c, q)); stock_p = list(struct.unpack_from('<3b' if bp else '<3h', c, q + 6))
            PK = [normal_point([fn(tuple(V[i]), d) if i in moved else tuple(V[i]) for i in fi], bp) for d in KEYS]
            for a in range(3):
                vals = [round(PK[s][0][a] - PK[2][0][a]) for s in range(5)]
                if any(vals): out.append((q + 2 * a, ch, False, stock_n[a], vals))
                pv = [round(PK[s][1][a] - PK[2][1][a]) for s in range(5)]
                if any(pv):
                    if bp: out.append((q + 6 + a, ch, True, stock_p[a], pv))
                    else: out.append((q + 6 + 2 * a, ch, False, stock_p[a], pv))
    # crack face: new outline -> new stock plane
    for o in CRACK_FACES:
        q, bp = face(c, o)['pl']; assert bp
        n, p = normal_point([tuple(V[i]) for i in fidx(o)], bp)
        struct.pack_into('<3h', c, q, *[round(v) for v in n]); struct.pack_into('<3b', c, q + 6, *[round(v) for v in p])
    struct.pack_into('<3h', c, vaddr(CRACK_V), *CRACK_POS)
    # stabs
    def stab_fn(P, d):
        a = math.radians(STAB_UP * d / 256 if d > 0 else STAB_DN * d / 256)
        x, fw, up = P; df, du = fw - STAB_PIV[0], up - STAB_PIV[1]; t = -a
        return (x, STAB_PIV[0] + df * math.cos(t) - du * math.sin(t), STAB_PIV[1] + df * math.sin(t) + du * math.cos(t))
    for sd, (vs, fs) in STAB.items():
        vert_entries(vs, CH['stab' + sd], stab_fn); plane_entries(fs, set(vs), CH['stab' + sd], stab_fn)
    # ailerons
    te_r, (h1, h2) = AIL_R['te'], AIL_R['hinge']
    for sd in 'RL':
        if sd == 'R': te, a1, a2 = te_r, h1, h2
        else:
            te = [mirror(i)[0] for i in te_r]; a1, a2 = mirror(h1)[0], mirror(h2)[0]
        A, B = tuple(V[a1]), tuple(V[a2])
        sg = 1 if rodrigues(tuple(V[te[0]]), A, B, 0.2)[2] > V[te[0]][2] else -1
        fn = (lambda A, B, sg: lambda P, d: rodrigues(P, A, B, sg * math.radians(AIL_DEG) * d / 256))(A, B, sg)
        vert_entries(te, CH['ail' + sd], fn)
        faces = [o for o in wing_faces if set(fidx(o)) & set(te)]
        plane_entries(faces, set(te), CH['ail' + sd], fn)
    # rudder (+ = TE right = x +)
    A, B = RUD_AXIS
    sg = 1 if rodrigues(tuple(V[106]), A, B, 0.2)[0] > V[106][0] else -1
    rfn = lambda P, d: rodrigues(P, A, B, sg * math.radians(RUD_DEG) * d / 256)
    vert_entries([106, r107], CH['rud'], rfn)
    plane_entries(RUD_FACES, {106, 107, r107}, CH['rud'], rfn)   # 0x3d53/0x4201 list 107 (drawn as 107r)
    return out


def flap_x86(L):
    """optional L['flap'] (F16_34): while the drawn aircraft's flaps are down (obj byte +0x170 bit 0, as f14_flap.py) both
    aileron channels get -L['flap'] (TE down) added before the roll; edx is reloaded (the AI path clobbers it)"""
    if not L.get('flap'): return ''
    if L.get('flap_fixed'):   # F16XL_10 (file full): both channels = -flap, no roll on top (30 B instead of 59)
        v = (-L['flap']) & 0xffff
        return f"""
        movzx ecx, word ptr [0x580bec]
        mov edx, dword ptr [ecx*4 + 0x553848]
        test byte ptr [edx + 0x170], 1
        jz c_apply
        mov dword ptr [ebp + 4], {v | v << 16}"""
    return f"""
        movzx ecx, word ptr [0x580bec]
        mov edx, dword ptr [ecx*4 + 0x553848]
        test byte ptr [edx + 0x170], 1
        jz c_apply
        movsx eax, word ptr [ebp + 4]
        sub eax, {L['flap']}
        call c_clamp
        mov word ptr [ebp + 4], ax
        movsx eax, word ptr [ebp + 6]
        sub eax, {L['flap']}
        call c_clamp
        mov word ptr [ebp + 6], ax"""


def x86(L):
    """L: dict dv, ct, te, ne, pose (block-relative offsets); optional stab_roll=False: stabs pitch only (A-4). Inline code, ebx = block start."""
    return f"""
        lea ebp, [ebx + {L['dv']}]
        xor eax, eax
        mov dword ptr [ebp], eax
        mov dword ptr [ebp + 4], eax
        mov word ptr [ebp + 8], ax
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        jz c_apply
        cmp cx, word ptr [0x553838]
        ja c_apply
        mov edx, dword ptr [ecx*4 + 0x553848]
        test edx, edx
        jz c_apply
        cmp byte ptr [edx], 4
        jne c_apply
        cmp cx, word ptr [0x520a1c]
        jne c_ai
        mov esi, dword ptr [0x5451ec]
        mov edi, dword ptr [0x5451e8]
        mov eax, dword ptr [0x545200]
        call c_clamp
        mov word ptr [ebp + 8], ax
        jmp c_mix
    c_ai:
        mov esi, dword ptr [edx + 0x19b]
        sub esi, 256
        sar esi, 1
        and ecx, 31
        lea ecx, [ebx + ecx*8 + {L['ct']}]
        mov eax, dword ptr [0x552928]
        mov edi, eax
        sub edi, dword ptr [ecx + 4]
        je c_reuse
        mov dword ptr [ecx + 4], eax
        movsx eax, word ptr [edx + 0x21]
        push esi
        movsx esi, word ptr [ecx]
        mov word ptr [ecx], ax
        sub eax, esi
        pop esi
        cwde
        cmp edi, 64
        ja c_reset
        imul eax, eax, {-KD}
        cdq
        idiv edi
        call c_clamp
        movsx edi, word ptr [ecx + 2]
        add eax, edi
        sar eax, 1
        mov word ptr [ecx + 2], ax
        mov edi, eax
        jmp c_mix
    c_reset:
        xor edi, edi
        mov word ptr [ecx + 2], di
        jmp c_mix
    c_reuse:
        movsx edi, word ptr [ecx + 2]
    c_mix:
        mov eax, esi
        call c_clamp
        mov esi, eax
        mov eax, edi
        call c_clamp
        mov edi, eax
        {'sar eax, 1' if L.get('stab_roll', True) else 'xor eax, eax'}
        add eax, esi
        call c_clamp
        mov word ptr [ebp], ax
        mov eax, edi
        {'sar eax, 1' if L.get('stab_roll', True) else 'xor eax, eax'}
        neg eax
        add eax, esi
        call c_clamp
        mov word ptr [ebp + 2], ax
        cmp word ptr [ebx + {L['pose']}], 1100
        ja c_apply
        mov word ptr [ebp + 4], di
        neg edi
        mov word ptr [ebp + 6], di
        {flap_x86(L)}
    c_apply:
        lea esi, [ebx + {L['te']}]
        mov ecx, {L['ne']}
    c_lp:
        movzx eax, byte ptr [esi + 2]
        movsx eax, word ptr [ebp + eax*2]
        add eax, 256
        mov edx, eax
        shr edx, 7
        cmp edx, 3
        jbe c_s
        mov edx, 3
    c_s:
        mov edi, edx
        shl edi, 7
        sub eax, edi
        movsx edi, word ptr [esi + edx*2 + 6]
        movsx edx, word ptr [esi + edx*2 + 8]
        sub edx, edi
        imul edx, eax
        sar edx, 7
        add edx, edi
        movsx edi, word ptr [esi]
        test byte ptr [esi + 3], 1
        jz c_abs
        test byte ptr [esi + 3], 2
        jnz c_relb
        add dx, word ptr [ebx + edi]
        mov word ptr [ebx + edi], dx
        jmp c_nx
    c_relb:
        add dl, byte ptr [ebx + edi]
        mov byte ptr [ebx + edi], dl
        jmp c_nx
    c_abs:
        add dx, word ptr [esi + 4]
        test byte ptr [esi + 3], 2
        jnz c_absb
        mov word ptr [ebx + edi], dx
        jmp c_nx
    c_absb:
        mov byte ptr [ebx + edi], dl
    c_nx:
        add esi, 16
        dec ecx
        jnz c_lp
        jmp c_end
    c_clamp:
        cmp eax, -256
        jge c_c1
        mov eax, -256
    c_c1:
        cmp eax, 256
        jle c_c2
        mov eax, 256
    c_c2:
        ret
    c_end:
    """


def table(ents, remap, tail, rel_addrs):
    b = bytearray()
    for addr, ch, isb, base, D in ents:
        fl = (1 if addr in rel_addrs else 0) | (2 if isb else 0)
        b += struct.pack('<hBBh5h', remap(addr) - tail, ch, fl, base, *D)
    return bytes(b)
