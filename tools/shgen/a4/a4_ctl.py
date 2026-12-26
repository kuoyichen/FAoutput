#!/usr/bin/env python3
"""A-4 Skyhawk moving surfaces (Kuoyi 2026-12-26 "可動翼面"), same method as F-15 / F-8 (tools/shgen/f15/f15_ctl.py):
no C4 (static at rest = stock bytes): each moving face -> `6E 00 rel32` + `38 rel16`; the called block runs the shared CTL x86
(f8_ctl.x86: player stick / pedals, AI from G and bank rate), loads copies of the moving vertices (slots XSLOT+) and draws
the face with its plane rewritten for the current deflection.
  * stabs (all-moving, like the F-15): R faces 0x3345/0x3361/0x34b5/0x34d5 (258,257,259 / 258,279,278,257), L 0x3967/
    0x3982/0x39dd/0x39f8; pivot x axis at (fwd STAB_PIV, up 5). Root points 258/259 (x 0) get their own copies.
  * ailerons: outer wing trailing edge x 21..40 behind the hinge line fwd -22 (wing faces split): R upper 0x276a
    (172,173,174,175), lower 0x27f4 (178,175,174,177); L upper 0x2ae9, lower 0x2c8d. Axis = upper/lower hinge mid line.
  * rudder: fin aft quad 0x355c / 0x357d (227,283,284,228) split at the hinge fwd -55 (H1 on the root edge, H2 on the top edge);
    rudder (227,283,H2,H1) turns about H1-H2.
Usage: python3 a4_ctl.py IN.SH OUT.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'f8'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
import f8_ctl
from f8_ctl import rodrigues, KEYS, CH
import keystone

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
GEAR_F0 = 0x3a7b
STAB_PIV = (float(os.environ.get('STAB_PIV', '-50')), 5.0)
STAB_UP, STAB_DN = float(os.environ.get('STAB_UP', '25')), float(os.environ.get('STAB_DN', '15'))
AIL_DEG = float(os.environ.get('AIL_DEG', '20'))
RUD_DEG = float(os.environ.get('RUD_DEG', '25'))
XSLOT = 480                        # hook vertex copies (main 82 = slots 0-339, sub-parts up to 472)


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
    fl = f['fl']
    if max(idx) > 255: fl |= 0x400                  # copies at slot 480+: u16 indices
    b = bytearray(c[f['o']:f['ci']]); struct.pack_into('<H', b, 1, fl); b += bytes([len(idx)])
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
    thunk = struct.unpack_from('<I', c, GEAR_F0 + 0x2b)[0]
    assert c[GEAR_F0 + 0x2a] == 0x68 and c[GEAR_F0 + 0x2f] == 0xC3
    # 主頂點表（LOD0 第一個 82：459 點，格 0）
    m0 = None; p = 0
    while True:
        p = bytes(c).find(b'\x82\x00', p)
        n, t = struct.unpack_from('<HH', c, p + 2)
        if n == 340 and t == 0: m0 = p; break
        p += 1
    V = [struct.unpack_from('<3h', c, m0 + 6 + 6 * i) for i in range(340)]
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

    def split_hook(o, polys, ch, fn):
        """split face o into polys: each a list of points = old vertex index or (x, fwd, up) tuple (+ 'm' flag = moving);
        UVs from the old face's affine map, winding checked against the old face"""
        f = F(o); h = Hook(o)
        uvf = affine_uv([V[i] for i in f['idx']], f['uv']) if f['uv'] else None
        ref = newell([V[i] for i in f['idx']])
        cache = {}
        for poly, mv in polys:
            idx, P = [], []
            for q in poly:
                mov = mv and (isinstance(q, tuple) and q[-1] == 'm' or (not isinstance(q, tuple) and q in MOVE))
                pt = V[q] if not isinstance(q, tuple) else tuple(q[:3])
                if isinstance(q, tuple) or mov:
                    key = (pt, mov)
                    if key not in cache: cache[key] = h.lv(pt, ch if mov else None, fn if mov else None)
                    idx.append(cache[key])
                else:
                    idx.append(q)
                P.append(pt)
            nn = newell(P)
            if sum(nn[k] * ref[k] for k in range(3)) < 0: idx, P = idx[::-1], P[::-1]
            uv = [uvf(p[1], p[2]) for p in P] if uvf else None
            h.faces.append((f, idx, uv, ch if mv else None, fn if mv else None, P))
        hooks.append(h)

    # stabs (whole surface)
    rigid_hook([0x3345, 0x3361, 0x34b5, 0x34d5], {257, 258, 259, 278, 279}, CH['stabR'], stab_fn)
    rigid_hook([0x3967, 0x3982, 0x39dd, 0x39f8], {258, 259, 332, 333, 334}, CH['stabL'], stab_fn)
    # ailerons (+ = trailing edge up); hinge fwd -22
    MOVE = set()
    for sd, sx, up, lo in (('R', 1, 0x276a, 0x27f4), ('L', -1, 0x2ae9, 0x2c8d)):
        fu, fl_ = F(up), F(lo)
        U = {tuple(V[i]): i for i in fu['idx']}; Lw = {tuple(V[i]): i for i in fl_['idx']}
        q = lambda x, f_, u: (sx * x, f_, u)
        r1, r2, te_o, te_i = [U[q(*p)] for p in ((21, -18, -6), (35, -18, -7), (40, -25, -8), (21, -25, -8))]
        l1, l2, lte_o, lte_i = [Lw[q(*p)] for p in ((21, -18, -8), (39, -16, -8), (40, -25, -8), (21, -25, -8))]
        H1u, H2u = q(21, -22, -7), q(38, -22, -8)
        H1l, H2l = q(21, -22, -8), q(40, -22, -8)
        A = (sx * 21, -22, -7.5); B = (sx * 39, -22, -8.0)
        t0 = (sx * 40, -25, -8)
        sg = 1 if rodrigues(t0, A, B, 0.2)[2] > t0[2] else -1
        fn = (lambda A, B, sg: lambda P, dd: rodrigues(P, A, B, sg * math.radians(AIL_DEG) * dd / 256))(A, B, sg)
        MOVE = {te_o, te_i, lte_o, lte_i}
        split_hook(up, [([r1, r2, H2u, H1u], False), ([H1u + ('m',), H2u + ('m',), te_o, te_i], True)], CH['ail' + sd], fn)
        split_hook(lo, [([l1, H1l, H2l, l2], False), ([H1l + ('m',), te_i, te_o, H2l + ('m',)], True)], CH['ail' + sd], fn)
    # rudder (+ = trailing edge right = x+); hinge fwd -55
    H1, H2 = (0, -55, 10), (0, -55, 26)
    t0 = (0, -60, 11)
    sg = 1 if rodrigues(t0, H1, H2, 0.2)[0] > 0 else -1
    fn = (lambda sg: lambda P, dd: rodrigues(P, H1, H2, sg * math.radians(RUD_DEG) * dd / 256))(sg)
    MOVE = {227, 283}
    for o in (0x355c, 0x357d):
        f = F(o); assert set(f['idx']) >= {227, 283, 284}, (hex(o), f['idx'])
        side = [i for i in f['idx'] if i not in (227, 283, 284)][0]
        split_hook(o, [([H1, H2, 284, side], False), ([227, 283, H2 + ('m',), H1 + ('m',)], True)], CH['rud'], fn)

    tail = bytes(c).find(SIG)
    VA = lambda off: code['va'] + off
    # ---- 區塊：資料、CTL 程式、掛勾 ----
    L = 0
    for _ in range(4):
        thunk_new = thunk + L
        blk = bytearray()
        DV = 0; blk += bytes(12)
        POSE = len(blk); blk += bytes(4)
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
                            if any(vals): E.append((qo + 2 * a, ch, False, n0[a], vals))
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
            {f8_ctl.x86(dict(dv=DV, ct=CT, te=TE, ne=NE, pose=POSE, stab_roll=False))}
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
        tb = bytearray()
        for addr, ch, isb, base, D in E:
            tb += struct.pack('<hBBh5h', addr, ch, 2 if isb else 0, base, *D)
        blk[TE:TE + len(tb)] = tb
        if len(blk) == L: break
        L = len(blk)
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    relocs = [r for rr in hook_bytes for r in rr]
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
