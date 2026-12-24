#!/usr/bin/env python3
"""F-4J moving surfaces (Kuoyi 2026-12-24: 可動翼面), the approved F-15 method (f15/f15_ctl.py, from F-8 f8_ctl.py).

No C4 (static-at-rest rule): each moving face becomes `6E 00 rel32` (call) + `38 rel16` (skip the original); the called
block runs the shared CTL x86 (deflection of THIS aircraft, writes every hook's vertex copies, face normals and plane
points before use), loads the moving-vertex copies (slots XSLOT+) and draws the face; at rest it is the stock shape.
F-4J surfaces:
  * stabilators (anhedral plates, one quad per side, top + bottom face): R = the copies in the F4J_4 stab-order block
    0x62cd / 0x62e8 (verts 67, 75, 196, 199), L 0x246e / 0x2489 (85, 87, 177, 178).  The whole plate turns about the
    horizontal x axis through (fwd STAB_PIV, up 7) like the real pivot; TE up 25 / down 15; R = pitch + roll/2, L = pitch - roll/2
    (player stick, AI from G and bank rate: f8_ctl.x86).
  * ailerons: none (the F4J's flap parts fill the whole inner-wing trailing edge; the outer panel has none, like the real
    jet which rolls with spoilers); rudder: the stock 3-pose rudder (_PLrudder) is kept.
  * parked wing fold (Kuoyi 2026-12-24 "要能折翼"): every main-LOD face with a corner at |x| >= 45 (the outer panel,
    outboard of the natural fold line x = +-43 where the dihedral starts) is hooked the same way; the corners at
    |x| >= 45 turn about the hinge line x = +-43, up -8 (parallel to fwd) by FOLD_DEG * f / 256, f = channel 5.
    f (per aircraft, 32-slot table, FA clock 0x552928): target 256 while parked (gear down, |speed| < 1 ft/s,
    AGL < 60 ft, thrust < 20 %, not on the catapult), else 0; moves FOLD_TICKS clock ticks end to end; snaps when the
    aircraft is first seen.  Spread (f 0) and folded (f 256) are fixed poses drawn without C4 (static-at-rest rule).
    The flaps (x 13..43) and every store are inboard of the hinge and do not move.
Usage: python3 f4j_ctl.py IN.SH OUT.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'f8'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
import f8_ctl
from f8_ctl import rodrigues, KEYS, CH
CH = dict(CH, fold=5)
import keystone

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
GEAR_F0 = 0x36c3
STAB_PIV = (float(os.environ.get('STAB_PIV', '-76')), 7.0)
STAB_UP, STAB_DN = float(os.environ.get('STAB_UP', '25')), float(os.environ.get('STAB_DN', '15'))
AIL_DEG = float(os.environ.get('AIL_DEG', '20'))
RUD_DEG = float(os.environ.get('RUD_DEG', '25'))
XSLOT = 440                        # hook vertex copies (main 82 = 0-301, parts 302-417, stores 480+)
FOLD_DEG = float(os.environ.get('FOLD_DEG', '85'))
FOLD_TICKS = int(os.environ.get('FOLD_TICKS', '1536'))
HINGE_X, HINGE_UP, FOLD_X = 43, -8, 45
# from fold value FOLD_ON (0..256) the panels leave the stock BSP (its dihedral planes no longer separate a raised panel:
# Kuoyi 2026-12-24 "主翼前緣有一條會穿透折疊翼") and are drawn around the whole aircraft by eye x vs +-WRAP_X
FOLD_ON = int(os.environ.get('FOLD_ON', '96'))
WRAP_X = 44
# right stab (Kuoyi 2026-12-24 "從駕駛艙往後看水平尾翼根部會穿透機身"): f4j_stab_order moved the pair next to the fin
# for every eye, so from the cockpit (eye x 0) it was painted after the spine. Now: eye x < 0 -> the fin-node copy
# (the F4J_4 fix), eye x >= 0 -> drawn again at its stock place (the skipped pair's bytes hold a 6E list).
STAB_SITE, STAB_END, EYE_X = 9747, 9801, 0x51cdaa
STAB_EYE_X = -6                     # fin-node copy only while eye x < -6 (cockpit / rear view eye x ~ 0 +- 1 in game)
ROOT_CALL, ROOT = 0xc40, 0x6305     # main LOD: `12 call ROOT; 38 +3; 1e 1e 1e` -> `6E call wrapper; 38 +1; 1e`
RUD_PTS = dict(H1=(-55, 4), H2=(-57, 19), T2=(-62, 19))


def fold_x86(DV, FT, TT, NT, TT2, NT2):
    """channel 5 (word dv+10) = parked fold 0..256 of the drawn aircraft; ebx = block start, ebp kept."""
    return f"""
        push ebp
        xor edx, edx
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        jz f_have
        cmp cx, word ptr [0x553838]
        ja f_have
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz f_have
        cmp byte ptr [esi], 4
        jne f_have
        mov al, byte ptr [esi + 0xe3]
        cmp al, 8
        je f_have
        cmp al, 9
        je f_have
        test byte ptr [esi + 0x16f], 0x40
        jz f_have
        mov eax, dword ptr [esi + 0x34]
        add eax, 0xff
        cmp eax, 0x1fe
        ja f_have
        mov eax, dword ptr [esi + 0x15]
        sub eax, dword ptr [esi + 0x2f]
        cmp eax, {60 << 8}
        jg f_have
        cmp dword ptr [esi + 0x1ee], {20 << 8}
        jge f_have
        mov edx, {FOLD_TICKS}
    f_have:
        mov eax, ecx
        and eax, 31
        lea edi, [ebx + eax*8 + {FT}]
        mov eax, dword ptr [0x552928]
        cmp word ptr [edi], cx
        jne f_snap
        mov esi, eax
        sub esi, dword ptr [edi + 4]
        cmp esi, 256
        ja f_snap
        mov dword ptr [edi + 4], eax
        movzx eax, word ptr [edi + 2]
        cmp eax, edx
        jl f_up
        sub eax, esi
        cmp eax, edx
        jge f_store
        mov eax, edx
        jmp f_store
    f_up:
        add eax, esi
        cmp eax, edx
        jle f_store
        mov eax, edx
        jmp f_store
    f_snap:
        mov word ptr [edi], cx
        mov dword ptr [edi + 4], eax
        mov eax, edx
    f_store:
        mov word ptr [edi + 2], ax
        shl eax, 8
        xor edx, edx
        mov ecx, {FOLD_TICKS}
        div ecx
        lea esi, [ebx + {TT}]
        mov ecx, {NT}
    t_lp:
        mov edi, dword ptr [esi]
        mov edx, dword ptr [esi + 4]
        cmp eax, {FOLD_ON}
        jl t_w
        mov edx, dword ptr [esi + 8]
    t_w:
        mov dword ptr [ebx + edi], edx
        add esi, 12
        dec ecx
        jnz t_lp
        push eax
        movsx edx, word ptr [{EYE_X}]
        lea esi, [ebx + {TT2}]
        mov ecx, {NT2}
    e_lp:
        mov edi, dword ptr [esi]
        mov eax, dword ptr [esi + 4]
        cmp edx, {STAB_EYE_X}
        jl e_w
        mov eax, dword ptr [esi + 8]
    e_w:
        mov dword ptr [ebx + edi], eax
        add esi, 12
        dec ecx
        jnz e_lp
        pop eax
        pop ebp
        mov word ptr [ebp + 10], ax
"""


def node(at, n, d, a, b):
    """06 node (+ its 00 00 end): n.(eye + d) >= 0 -> a then b, else b then a"""
    return struct.pack('<BB6h', 0x06, 0, n[0], d[0], n[1], d[1], n[2], d[2]) + struct.pack('<hh', a - (at + 16), b - (at + 18)) + b'\x00\x00'


def asm(src):
    return bytes(keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32).asm(src, 0)[0])


def parse_face(c, o):
    assert c[o] == 0xFC
    fl = struct.unpack_from('<H', c, o + 1)[0]; q = o + 5; pl = None
    if fl & 0x60:
        pl = (q, bool(fl & 0x200)); q += 6 + (3 if fl & 0x200 else 6)
    k = c[q]; ci = q; q += 1
    w = 2 if fl & 0x400 else 1
    idx = [struct.unpack_from('<H', c, q + 2 * j)[0] if w == 2 else c[q + j] for j in range(k)]; q += w * k
    uv = None
    if fl & 4:
        uw = 1 if fl & 0x100 else 2
        uv = [(c[q + 2 * j], c[q + 2 * j + 1]) if uw == 1 else struct.unpack_from('<HH', c, q + 4 * j) for j in range(k)]
        q += 2 * uw * k
    return dict(o=o, fl=fl, pl=pl, idx=idx, uv=uv, ci=ci, end=q)


def face_bytes(c, f, idx, uv):
    """原面的表頭 + 新的索引 / UV（同樣的寬度）"""
    fl = f['fl']; b = bytearray(c[f['o']:f['ci']])
    if max(idx) > 255 and not fl & 0x400:        # copies sit above slot 255: u8 index face -> u16 (flag 0x400)
        fl |= 0x400; struct.pack_into('<H', b, 1, fl)
    b += bytes([len(idx)])
    for i in idx: b += struct.pack('<H', i) if fl & 0x400 else bytes([i])
    if fl & 4:
        for u, v in uv:
            b += bytes([round(u), round(v)]) if fl & 0x100 else struct.pack('<HH', round(u), round(v))
    return b


def newell(P):
    """P：(x, 前, 上) 的點 → 法向量 (x, 上, 前)"""
    n = [0.0, 0.0, 0.0]
    Q = [(p[0], p[2], p[1]) for p in P]
    for k in range(len(Q)):
        a, b = Q[k], Q[(k + 1) % len(Q)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return n


def plane_of(P, ref_n, small):
    n = newell(P); L = math.sqrt(sum(v * v for v in n))
    s = 1 if sum(n[i] * ref_n[i] for i in range(3)) >= 0 else -1
    n = [s * 32767 * v / L for v in n]
    cen = [sum(p[k] for p in P) / len(P) for k in range(3)]
    pt = (cen[0], cen[2], cen[1])
    return n, pt


def affine_uv(P, uv):
    """(前, 上) → (u, v) 的最小平方仿射"""
    import numpy as np
    A = np.array([[p[1], p[2], 1.0] for p in P]); U = np.array(uv, float)
    M, *_ = np.linalg.lstsq(A, U, rcond=None)
    return lambda f, u: tuple(np.array([f, u, 1.0]) @ M)


class Hook:
    """一個掛勾區塊：取代 faces（原面位置），畫 local 頂點 + new_faces"""
    def __init__(s, at_face):
        s.at = at_face; s.verts = []; s.faces = []      # faces: (原面 dict, 索引（'L'+k = local k）, uv, 會動的通道 or None, 轉動函式)
    def lv(s, p, ch=None, fn=None):
        s.verts.append((tuple(p), ch, fn)); return ('L', len(s.verts) - 1)


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x1800:
        d = bytearray(grow_vas(d, 0x2000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    global ROOT                       # the stores step's root copy (F4J 0x6305; the F-4E's nose chain sits before it)
    assert c[ROOT_CALL:ROOT_CALL + 2] == b'\x12\x00'
    ROOT = ROOT_CALL + 4 + struct.unpack_from('<h', c, ROOT_CALL + 2)[0]
    thunk = struct.unpack_from('<I', c, GEAR_F0 + 0x2b)[0]
    assert c[GEAR_F0 + 0x2a] == 0x68 and c[GEAR_F0 + 0x2f] == 0xC3
    # 主頂點表（LOD0 第一個 82：459 點，格 0）
    m0 = None; p = 0
    while True:
        p = bytes(c).find(b'\x82\x00', p)
        n, t = struct.unpack_from('<HH', c, p + 2)
        if n == 302 and t == 0: m0 = p; break
        p += 1
    V = [struct.unpack_from('<3h', c, m0 + 6 + 6 * i) for i in range(302)]
    F = lambda o: parse_face(c, o)
    hooks = []

    def stab_fn(P, dd):
        a = math.radians(STAB_UP * dd / 256 if dd > 0 else STAB_DN * dd / 256)
        x, fw, up = P; df, du = fw - STAB_PIV[0], up - STAB_PIV[1]; t = -a
        return (x, STAB_PIV[0] + df * math.cos(t) - du * math.sin(t), STAB_PIV[1] + df * math.sin(t) + du * math.cos(t))

    def rigid_hook(face_offs, moving, ch, fn):
        """faces 裡 moving 的頂點換成複本、跟著 fn 轉；其他頂點留在主表"""
        for o in face_offs:
            h = Hook(o); f = F(o); loc = {}
            for i in f['idx']:
                if i in moving and i not in loc: loc[i] = h.lv(V[i], ch, fn)
            h.faces.append((f, [loc.get(i, i) for i in f['idx']], f['uv'], ch, fn))
            hooks.append(h)

    # stabilators
    assert F(0x62cd)['idx'] == [196, 75, 67, 199] and F(0x246e)['idx'] == [85, 87, 177, 178]
    rigid_hook([0x62cd, 0x62e8], {67, 75, 196, 199}, CH['stabR'], stab_fn)
    stab_hooks = [0, 1]
    rigid_hook([0x246e, 0x2489], {85, 87, 177, 178}, CH['stabL'], stab_fn)
    # outer wing panels fold up about x = +-43
    import sh_bsp
    _, tree = sh_bsp.parse(bytes(c))
    outer = {}
    fold_hooks = {}
    def walk(it):
        for x in it:
            if x[0] == 'face' and any(abs(q[0]) >= FOLD_X for q in x[2]): outer[x[1]] = x[2]
            elif x[0] == 'node': walk(x[5]); walk(x[6])
            elif x[0] == 'call': walk(x[2])
    walk(tree)
    for sg in (1, -1):
        A, B = (sg * HINGE_X, -41, HINGE_UP), (sg * HINGE_X, -4, HINGE_UP)
        offs = sorted(o for o, P in outer.items() if all(q[0] * sg > 0 for q in P))
        mv = {i for o in offs for i in F(o)['idx'] if abs(V[i][0]) >= FOLD_X}
        tip = max(mv, key=lambda i: abs(V[i][0]))
        rs = 1 if rodrigues(V[tip], A, B, 0.3)[2] > V[tip][2] else -1
        fn = (lambda A, B, rs: lambda P, dd: rodrigues(P, A, B, rs * math.radians(FOLD_DEG) * dd / 256))(A, B, rs)
        print('fold', 'R' if sg > 0 else 'L', [hex(o) for o in offs], sorted(mv))
        h0 = len(hooks)
        rigid_hook(offs, mv, CH['fold'], fn)
        fold_hooks[sg] = list(range(h0, len(hooks)))

    tail = bytes(c).find(SIG)
    VA = lambda off: code['va'] + off
    # ---- 區塊：資料、CTL 程式、掛勾 ----
    L = 0
    for _ in range(4):
        thunk_new = thunk + L
        blk = bytearray()
        DV = 0; blk += bytes(12)
        POSE = len(blk); blk += bytes(4)
        FT = len(blk); blk += bytes(32 * 8)
        NT = len(fold_hooks[1]) + len(fold_hooks[-1]) + 2
        TT = len(blk); blk += bytes(12 * NT)
        NT2 = len(stab_hooks) + 1
        TT2 = len(blk); blk += bytes(12 * NT2)
        CT = len(blk); blk += bytes(32 * 8)
        TE = len(blk)
        ents = []                     # (block 內位置, ch, isbyte, base, deltas)
        hook_bytes = []
        # 先排掛勾（位置算好才知道表的內容）；表大小固定 = 筆數 × 16，先算筆數
        # 第一趟：表放空位，量出筆數
        def build_hooks(start, ctl_at):
            out = bytearray(); E = []; starts = []
            for h in hooks:
                at = start + len(out); starts.append(at)
                g = bytearray(b'\xf0\x00')
                g += b'\xe8' + struct.pack('<i', ctl_at - (at + 2 + 5))
                ret_to = at + 2 + 5 + 11
                g += b'\x68' + struct.pack('<I', VA(tail + ret_to)) + b'\x68' + struct.pack('<I', thunk_new) + b'\xc3'
                relo = [at + 2 + 5 + 1, at + 2 + 5 + 6]
                vb = at + len(g)
                g += struct.pack('<BBHH', 0x82, 0, len(h.verts), XSLOT * 8)
                for k, (pp, ch, fn) in enumerate(h.verts):
                    g += struct.pack('<3h', *[round(v) for v in pp])
                    if ch is not None:
                        K = [fn(pp, dd) for dd in KEYS]
                        for a in range(3):
                            vals = [round(q[a]) - round(pp[a]) for q in K]
                            if any(vals): E.append((vb + 6 + 6 * k + 2 * a, ch, False, round(pp[a]), vals))
                for fe in h.faces:
                    f, idx, uv, ch, fn = fe[:5]
                    gi = [XSLOT + i[1] if isinstance(i, tuple) else i for i in idx]
                    fo = at + len(g)
                    fb = face_bytes(c, f, gi, uv)
                    # 平面：靜止時用原面的（分割出來的面在同一平面上，也用原面的）
                    g += fb
                    if ch is not None and f['pl']:
                        q, small = f['pl']; qo = fo + (q - f['o'])
                        n0 = struct.unpack_from('<3h', c, q)
                        p0 = struct.unpack_from('<3b' if small else '<3h', c, q + 6)
                        rest = fe[5] if len(fe) > 5 else [V[i] if not isinstance(i, tuple) else h.verts[i[1]][0] for i in idx]
                        movable = [not isinstance(i, tuple) or h.verts[i[1]][1] is None for i in idx]
                        KP = []
                        for dd in KEYS:
                            Pm = [r if st else fn(r, dd) for r, st in zip(rest, movable)]
                            KP.append(plane_of(Pm, n0, small))
                        for a in range(3):
                            vals = [round(KP[s][0][a] - KP[2][0][a]) for s in range(5)]
                            # base 0 + absolute keys (= n0 + delta, clamped): a big fold swings a normal component
                            # by more than an int16 delta
                            if any(vals): E.append((qo + 2 * a, ch, False, 0, [max(-32767, min(32767, n0[a] + v)) for v in vals]))
                            pv = [round(KP[s][1][a] - KP[2][1][a]) for s in range(5)]
                            if any(pv):
                                if small: E.append((qo + 6 + a, ch, True, p0[a], pv))
                                else: E.append((qo + 6 + 2 * a, ch, False, p0[a], pv))
                g += b'\x1e'
                out += g; hook_bytes.append(relo)
            return out, E, starts
        _, E0, _ = build_hooks(0, 0)
        NE = len(E0)
        blk += bytes(16 * NE)
        CTL = len(blk)
        Lpos = CTL + 7
        body = f"""
            pushfd
            pushad
            call next
        next:
            pop ebx
            sub ebx, {Lpos}
            {f8_ctl.x86(dict(dv=DV, ct=CT, te=TE, ne=NE, pose=POSE)).replace(chr(10) + '    c_apply:' + chr(10), chr(10) + '    c_apply:' + chr(10) + fold_x86(DV, FT, TT, NT, TT2, NT2), 1)}
            popad
            popfd
            ret
        """
        ctl = asm(body); assert ctl[2] == 0xE8
        blk += ctl
        HS = len(blk)
        hook_bytes.clear()
        hb, E, starts = build_hooks(HS, CTL)
        assert len(E) == NE
        blk += hb
        # wrapper: F0 (run ctl first: the toggles must be this aircraft's) -> N_R(eye x >= 44: N_L then R panels,
        # else R panels then N_L) ; N_L(eye x <= -44: stub then L panels, else L panels then stub) ; stub = 6E ROOT
        W = len(blk)
        g = bytearray(b'\xf0\x00') + b'\xe8' + struct.pack('<i', CTL - (W + 7))
        g += b'\x68' + struct.pack('<I', VA(tail + W + 18)) + b'\x68' + struct.pack('<I', thunk_new) + b'\xc3'
        wrap_relo = [W + 8, W + 13]
        NR = W + 18; NL = NR + 20; ST = NL + 20; RLIST = ST + 8
        lists = {}
        q = RLIST
        for sg in (1, -1):
            n = len(fold_hooks[sg]); lists[sg] = q; q += 3 + 6 * n + 2
        LLIST = lists[-1]
        g += node(NR, (WRAP_X * 0 + 16384, 0, 0), (-WRAP_X, 0, 0), NL, RLIST)
        g += node(NL, (-16384, 0, 0), (WRAP_X, 0, 0), ST, LLIST)
        g += b'\x6e\x00' + struct.pack('<i', (ROOT - tail) - (ST + 6)) + b'\x00\x00'
        TTv = []
        for sg in (1, -1):
            L0 = lists[sg]; n = len(fold_hooks[sg]); endp = L0 + 3 + 6 * n
            g += b'\x38' + struct.pack('<h', endp - (L0 + 3))
            for k, hi in enumerate(fold_hooks[sg]):
                at6 = L0 + 3 + 6 * k
                g += b'\x6e\x00' + struct.pack('<i', starts[hi] - (at6 + 6))
            g += b'\x00\x00'
            TTv.append((L0, struct.unpack('<i', b'\x38' + struct.pack('<h', endp - (L0 + 3)) + b'\x6e')[0],
                        struct.unpack('<i', b'\x38\x00\x00\x6e')[0]))
            for hi in fold_hooks[sg]:
                o = hooks[hi].at
                sp = b'\x6e\x00' + struct.pack('<i', (tail + starts[hi]) - (o + 6))
                TTv.append((o - tail, struct.unpack('<i', sp[:4])[0], struct.unpack('<i', b'\x38\x03\x00' + sp[3:4])[0]))
        assert len(g) == q - W and len(TTv) == NT
        blk += g
        for k, (a, v0, v1) in enumerate(TTv):
            blk[TT + 12 * k:TT + 12 * k + 12] = struct.pack('<iii', a, v0, v1)
        # stab toggles: (offset, value for eye x < 0, value for eye x >= 0)
        sl = bytearray(b'\x38' + struct.pack('<h', STAB_END - (STAB_SITE + 3)))
        for k, hi in enumerate(stab_hooks):
            at6 = STAB_SITE + 3 + 6 * k
            sl += b'\x6e\x00' + struct.pack('<i', (tail + starts[hi]) - (at6 + 6))
        sl += b'\x38' + struct.pack('<h', STAB_END - (STAB_SITE + len(sl) + 3))
        assert STAB_SITE + len(sl) <= STAB_END
        stab_list = bytes(sl)
        T2 = [(STAB_SITE - tail, struct.unpack('<i', sl[:4])[0], struct.unpack('<i', b'\x38\x00\x00' + sl[3:4])[0])]
        for hi in stab_hooks:
            o = hooks[hi].at
            sp = b'\x6e\x00' + struct.pack('<i', (tail + starts[hi]) - (o + 6))
            T2.append((o - tail, struct.unpack('<i', sp[:4])[0], struct.unpack('<i', b'\x38\x03\x00' + sp[3:4])[0]))
        assert len(T2) == NT2
        for k, (a, v0, v1) in enumerate(T2):
            blk[TT2 + 12 * k:TT2 + 12 * k + 12] = struct.pack('<iii', a, v0, v1)
        tb = bytearray()
        for addr, ch, isb, base, D in E:
            tb += struct.pack('<hBBh5h', addr, ch, 2 if isb else 0, base, *D)
        blk[TE:TE + len(tb)] = tb
        if len(blk) == L: break
        L = len(blk)
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    relocs = [r for rr in hook_bytes for r in rr] + wrap_relo
    assert c[ROOT_CALL:ROOT_CALL + 4] == b'\x12\x00' + struct.pack('<h', ROOT - (ROOT_CALL + 4))
    assert c[ROOT_CALL + 4:ROOT_CALL + 10] == b'\x38\x03\x00\x1e\x1e\x1e'
    assert c[STAB_SITE:STAB_SITE + 4] == b'\x48\x00' + struct.pack('<h', STAB_END - (STAB_SITE + 4))
    c[STAB_SITE:STAB_SITE + len(stab_list)] = stab_list
    c[ROOT_CALL:ROOT_CALL + 10] = b'\x6e\x00' + struct.pack('<i', (tail + W) - (ROOT_CALL + 6)) + b'\x38\x01\x00\x1e'
    # 原面 → 6E 呼叫 + 38 跳過
    for h, at in zip(hooks, starts):
        f = F(h.at); o = h.at
        assert f['end'] - o >= 9
        pat = b'\x6e\x00' + struct.pack('<i', (tail + at) - (o + 6)) + b'\x38' + struct.pack('<h', f['end'] - (o + 6 + 3))
        c[o:o + len(pat)] = pat
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    out = shrink_reloc(out)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: ctl block {len(blk)} B (room {room}), {len(hooks)} hooks, {NE} entries, file {len(out)} B')


if __name__ == '__main__':
    main()
