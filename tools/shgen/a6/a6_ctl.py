#!/usr/bin/env python3
"""A-6E Intruder moving surfaces (Kuoyi 2026-12-26 "可動翼面"), A-7 / A-4 method (tools/shgen/a7/a7_ctl.py): no C4,
every moving face -> `6E 00 rel32` + `38 rel16`; the called block runs the shared CTL x86 (f8_ctl.x86: player stick, AI
from G and bank rate), loads copies of the moving vertices (slots XSLOT+) and draws the face with its plane rewritten for
the current deflection, so at neutral everything is the stock geometry (static-at-rest rule).
  * stabs: all-moving, pitch only (real A-6), two-sided plates R 0x3c0a/0x3c67 (verts 307..310), L 0x371c/0x39b1
    (273..276), pivot = x axis at (fwd STAB_PIV, up -2).
  * roll: wing-top spoilers (the A-6 has spoiler "flaperons", no ailerons): see the hook comment below.
  * rudder / flaps / wingtip speed brakes: the stock alternative shapes are kept as they are.
Usage: python3 a6_ctl.py IN.SH OUT.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'f8')]
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
from f18_stores import find_thunk
import f8_ctl
from f8_ctl import rodrigues, KEYS, CH
import keystone

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
STAB_PIV = (float(os.environ.get('STAB_PIV', '-79')), -2.0)
STAB_UP, STAB_DN = float(os.environ.get('STAB_UP', '25')), float(os.environ.get('STAB_DN', '15'))
RUD_DEG = float(os.environ.get('RUD_DEG', '25'))
XSLOT = 720                        # hook vertex copies (main 82 = 0-320, gear 580+/640+, stores 580..~670)
SP_X = (22, 36)                    # spoiler span |x| (A6_6: inboard of the wing-fold hinge |x| 38; was 30..58)
SP_CHORD = 6                       # spoiler chord ahead of the trailing edge
SP_DEG = float(os.environ.get('SP_DEG', '45'))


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
    tail = bytes(c).find(SIG)
    thunk = code['va'] + find_thunk(c, tail)
    m0 = 0x7f
    assert c[m0] == 0x82 and struct.unpack_from('<HH', c, m0 + 2) == (321, 0)
    V = {i: struct.unpack_from('<3h', c, m0 + 6 + 6 * i) for i in range(321)}
    # a6_fold.py: hinge vertices (82 loading slot 430+ in its block) are used by the clipped wing faces
    hs = next((i for i in range(len(c) - 6) if c[i] == 0x82 and c[i+1] == 0 and struct.unpack_from('<HH', c, i+2)[1] == 430 * 8 and 0 < struct.unpack_from('<H', c, i+2)[0] < 50), None)
    if hs is not None:
        n = struct.unpack_from('<H', c, hs + 2)[0]
        V.update({430 + k: struct.unpack_from('<3h', c, hs + 6 + 6 * k) for k in range(n)})

    def at_face(o):
        """a6_fold.py moves a clipped face that grew into its block (`F0 00 68 VA 68 thunk C3` in the old slot)"""
        if c[o] == 0xF0 and c[o + 2] == 0x68:
            o = struct.unpack_from('<I', c, o + 3)[0] - code['va']
        assert c[o] == 0xFC, hex(o)
        return o
    F = lambda o: parse_face(c, o)
    hooks = []

    def stab_fn(P, dd):
        a = math.radians(STAB_UP * dd / 256 if dd > 0 else STAB_DN * dd / 256)
        x, fw, up = P; df, du = fw - STAB_PIV[0], up - STAB_PIV[1]; t = -a
        return (x, STAB_PIV[0] + df * math.cos(t) - du * math.sin(t), STAB_PIV[1] + df * math.sin(t) + du * math.cos(t))

    def rigid_hook(face_offs, moving, ch, fn, VV):
        for o in face_offs:
            h = Hook(o); f = F(o); loc = {}
            for i in f['idx']:
                if i in moving and i not in loc: loc[i] = h.lv(VV[i], ch, fn)
            pts = [VV[i] for i in f['idx']]
            h.faces.append((f, [loc.get(i, i) for i in f['idx']], f['uv'], ch, fn, pts))
            hooks.append(h)

    # all-moving stabs (two-sided flat plates at up -2): pitch only, like the real A-6
    for o, vs in ((0x3c0a, (307, 308, 309, 310)), (0x3c67, (307, 308, 309, 310))):
        assert sorted(F(o)['idx']) == list(vs), (hex(o), F(o)['idx'])
    for o, vs in ((0x371c, (273, 274, 275, 276)), (0x39b1, (273, 274, 275, 276))):
        assert sorted(F(o)['idx']) == list(vs), (hex(o), F(o)['idx'])
    rigid_hook([0x3c0a, 0x3c67], {307, 308, 309, 310}, CH['stabR'], stab_fn, V)
    rigid_hook([0x371c, 0x39b1], {273, 274, 275, 276}, CH['stabL'], stab_fn, V)

    # roll: wing-top spoilers ("flaperons" of the real A-6, which has no ailerons).  The wing top is ONE textured quad per
    # side (R 0x3087, L 0x3457); its hook draws the quad unchanged and then a spoiler panel lying in it, a strip just
    # ahead of the wing trailing edge (= flap hinge), x SP_X; the panel's rear edge turns up about its front edge on the
    # down-going wing only (stick right: right spoilers up), so at rest it is the stock wing (static-at-rest rule).
    import numpy as np
    for o, sd in ((0x3087, 'R'), (0x3457, 'L')):
        o = at_face(o); f = F(o); P = [V[i] for i in f['idx']]
        sx = 1 if sd == 'R' else -1
        te = [min((p for p in P if abs(p[0]) < 30), key=lambda p: p[1]),           # trailing edge root / tip
              min((p for p in P if abs(p[0]) == max(abs(q[0]) for q in P)), key=lambda p: p[1])]
        A_ = np.array([[p[0], p[1], 1.0] for p in P]); up_fit = np.linalg.lstsq(A_, np.array([p[2] for p in P], float), rcond=None)[0]
        UVM = np.linalg.lstsq(A_, np.array(f['uv'], float), rcond=None)[0]
        def on_te(x):
            t = (abs(x) - abs(te[0][0])) / (abs(te[1][0]) - abs(te[0][0])); return te[0][1] + t * (te[1][1] - te[0][1])
        pts = []
        for x in (SP_X[0] * sx, SP_X[1] * sx):
            fr = on_te(x)
            for fw in (fr + SP_CHORD, fr):                                         # front (hinge) then rear
                pts.append((x, fw, float(np.array([x, fw, 1.0]) @ up_fit)))
        hinge = (pts[0], pts[2])
        sg = 1 if rodrigues(pts[1], hinge[0], hinge[1], 0.2)[2] > pts[1][2] else -1
        def sp_fn(Q, dd, hinge=hinge, sg=sg):
            if dd <= 0: return Q
            return rodrigues(Q, hinge[0], hinge[1], sg * math.radians(SP_DEG) * dd / 256)
        h = Hook(o)
        h.faces.append((f, list(f['idx']), f['uv'], None, None, P))
        loc = [h.lv(pts[0]), h.lv(pts[1], CH['ail' + sd], sp_fn), h.lv(pts[3], CH['ail' + sd], sp_fn), h.lv(pts[2])]
        rest = [pts[0], pts[1], pts[3], pts[2]]
        n0 = newell(rest); nf = newell(P)
        if sum(a * b for a, b in zip(n0, nf)) < 0: loc = loc[::-1]; rest = rest[::-1]
        uv = [tuple(np.array([p[0], p[1], 1.0]) @ UVM) for p in rest]
        h.faces.append((f, loc, uv, CH['ail' + sd], sp_fn, rest))
        hooks.append(h)
        print('spoiler', sd, [tuple(round(v, 1) for v in p) for p in rest])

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
    print("file", len(out)); assert len(out) < 99999
    open(dst, 'wb').write(out)
    print(f'{dst}: ctl block {len(blk)} B (room {room}), {len(hooks)} hooks, {NE} entries, file {len(out)} B')


if __name__ == '__main__':
    main()
