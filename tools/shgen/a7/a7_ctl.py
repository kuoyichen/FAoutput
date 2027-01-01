#!/usr/bin/env python3
"""A-7 Corsair II moving surfaces (Kuoyi 2026-12-26 "可動機翼"), A-4 method (tools/shgen/a4/a4_ctl.py, from f15_ctl /
f8_ctl): no C4, every moving face -> `6E 00 rel32` + `38 rel16`; the called block runs the shared CTL x86 (f8_ctl.x86:
player stick, AI from G and bank rate), loads copies of the moving vertices (slots XSLOT+) and draws the face with its
plane rewritten for the current deflection, so at neutral everything is the stock geometry (static-at-rest rule).
  * stabs (all-moving unit horizontal tail, pitch only like the real A-7; roll is the ailerons' job): R faces 0xf3a /
    0x24e7 / 0x2506 / 0x2cfd / 0x2d15 (verts 141 173 174 175 176 233), L 0x1be6 / 0x1c3c / 0x1c59 / 0x1c86 / 0x1ca2
    (115 120..124); pivot = x axis at (fwd STAB_PIV, up -2) through the root vertex 141 / 115.
  * ailerons: on the FOLDING outer panels (a7_fold.py splits the panel faces along the hinge line root (34 / 33, -19)
    -> tip (57, -21); fold_static.py leaves the spread panel part in body coordinates).  The aileron faces of each
    spread panel part are hooked; the folded twin is not (ailerons neutral while folded).  Axis = mid line of the
    top / bottom hinge points, trailing-edge vertices (57, -31, 1) and (34 / 33, -25, 3) turn about it, 20 deg.
  * rudder / flaps / speed brake: the stock alternative shapes (_PLrudder, _PLleftFlap / _PLrightFlap, _PLbrake) are
    kept as they are.  No afterburner (stock A7 flame F0 left alone, A-7 PT has no afterburner thrust).
Usage: python3 a7_ctl.py IN.SH OUT.SH   (after a7_fold.py + fold_static.py)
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
STAB_PIV = (float(os.environ.get('STAB_PIV', '-55')), -2.0)
STAB_UP, STAB_DN = float(os.environ.get('STAB_UP', '25')), float(os.environ.get('STAB_DN', '15'))
AIL_DEG = float(os.environ.get('AIL_DEG', '20'))
RUD_DEG = float(os.environ.get('RUD_DEG', '25'))
XSLOT = 480                        # hook vertex copies (main 82 = slots 0-284, subs to 418, fold hinge 430+, panels 700+)
PSLOT = 700                        # a7_fold.py panel part vertices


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
    assert c[m0] == 0x82 and struct.unpack_from('<HH', c, m0 + 2) == (285, 0)
    V = {i: struct.unpack_from('<3h', c, m0 + 6 + 6 * i) for i in range(285)}
    # spread panel parts (fold_static: body coordinates): 82 at slot PSLOT holding the aileron trailing-edge tip
    panels = {}
    for p in range(tail):
        if c[p] == 0x82 and c[p + 1] == 0 and struct.unpack_from('<H', c, p + 4)[0] == PSLOT * 8:
            n = struct.unpack_from('<H', c, p + 2)[0]
            P = [struct.unpack_from('<3h', c, p + 6 + 6 * k) for k in range(n)]
            for sx in (1, -1):
                if (57 * sx, -31, 1) in P: panels.setdefault(sx, []).append((p, P))
    assert sorted(panels) == [-1, 1] and all(len(v) == 1 for v in panels.values()), {k: [hex(p) for p, _ in v] for k, v in panels.items()}
    F = lambda o: parse_face(c, o)
    hooks = []

    def stab_fn(P, dd):
        a = math.radians(STAB_UP * dd / 256 if dd > 0 else STAB_DN * dd / 256)
        x, fw, up = P; df, du = fw - STAB_PIV[0], up - STAB_PIV[1]; t = -a
        return (x, STAB_PIV[0] + df * math.cos(t) - du * math.sin(t), STAB_PIV[1] + df * math.sin(t) + du * math.cos(t))

    def rigid_hook(face_offs, moving, ch, fn, VV):
        """faces: the moving vertices become copies that turn with fn; the others stay in the loaded table"""
        for o in face_offs:
            h = Hook(o); f = F(o); loc = {}
            for i in f['idx']:
                if i in moving and i not in loc: loc[i] = h.lv(VV[i], ch, fn)
            pts = [VV[i] for i in f['idx']]
            h.faces.append((f, [loc.get(i, i) for i in f['idx']], f['uv'], ch, fn, pts))
            hooks.append(h)

    rigid_hook([0xf3a, 0x24e7, 0x2506, 0x2cfd, 0x2d15], {141, 173, 174, 175, 176, 233}, CH['stabR'], stab_fn, V)
    rigid_hook([0x1be6, 0x1c3c, 0x1c59, 0x1c86, 0x1ca2], {115, 120, 121, 122, 123, 124}, CH['stabL'], stab_fn, V)
    # ailerons (+ = trailing edge up)
    for sx, sd in ((1, 'R'), (-1, 'L')):
        p, P = panels[sx][0]
        VP = {PSLOT + k: q for k, q in enumerate(P)}
        root = 34 if sx > 0 else 33
        te = {PSLOT + k for k, q in enumerate(P) if q in ((57 * sx, -31, 1), (root * sx, -25, 3))}
        assert len(te) == 2, (sd, te)
        A = (sx * root, -19, 3.0); B = (sx * 57, -21, 1.0)
        t0 = (sx * 57, -31, 1)
        sg = 1 if rodrigues(t0, A, B, 0.2)[2] > t0[2] else -1
        fn = (lambda A, B, sg: lambda Q, dd: rodrigues(Q, A, B, sg * math.radians(AIL_DEG) * dd / 256))(A, B, sg)
        q = p + 6 + 6 * len(P); offs = []
        while c[q] == 0xFC:
            f = F(q)
            pts = [VP[i] for i in f['idx']]
            if set(f['idx']) & te and any(abs(v) > 1e-6 for v in newell(pts)) and min(abs(v[0]) for v in pts) >= root:
                offs.append(q)        # (not the 1-unit overlap slivers inboard of the panel root)
            q = f['end']
        print(f'aileron {sd}: panel 82 {p:#x}, {len(offs)} faces', [hex(o) for o in offs])
        assert len(offs) >= 4, offs
        rigid_hook(offs, te, CH['ail' + sd], fn, VP)
    VALL = dict(V)
    for sx in (1, -1): VALL.update({PSLOT + k: q for k, q in enumerate(panels[sx][0][1])})
    V = VALL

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
