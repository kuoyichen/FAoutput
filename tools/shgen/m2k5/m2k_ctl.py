#!/usr/bin/env python3
"""Mirage 2000 (Kuoyi's MR5 base, M2K5) moving surfaces = f16_ctl.py method in its XL (elevon) mode.
No C4 parts, static at rest: the stock neutral elevon poses (left 0x3fa0, right 0x3e2d) and neutral rudder pose
(0x3c1e) are always drawn (their F0 switch jne -> nop), the stock deflected poses (elevons -1, rudder -1/+1) never
(switch value 127).  Each pose face becomes `6E call` of a hook block (F0 -> shared CTL x86 = this aircraft's pitch /
roll / yaw, AI from G and roll rate; writes the trailing-edge vertex copies + face planes) + `38` skip.
  elevons: TE rotates about the hinge fwd -27 (8..34, up -3): R = pitch + roll/2, L = pitch - roll/2, AIL_DEG.
  rudder: TE about Kuoyi's hinge (0,-38,9)-(0,-47,29), RUD_DEG.
usage: python3 m2k_ctl.py IN.SH OUT.SH   (offsets of Kuoyi's MR5 base: stock MR5 layout)"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path.insert(0, SG); sys.path.insert(0, os.path.join(SG, 'f8')); sys.path.insert(0, os.path.join(SG, 'f15'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
import f8_ctl
from f8_ctl import rodrigues, KEYS, CH
from f15_ctl import asm, parse_face, face_bytes, newell, plane_of, Hook

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
STAB_PIV = (0.0, 0.0); STAB_UP = STAB_DN = 0.0
AIL_DEG = float(os.environ.get('AIL_DEG', '20'))
FLAP_DEG = 0.0
RUD_DEG = float(os.environ.get('RUD_DEG', '25'))
XSLOT = int(os.environ.get('CTL_SLOT', '600'))
STAB = {'R': [], 'L': []}
XL = True
FLAP = {'R': ([0x3e88, 0x3eb1], {327, 328}, (8, -27, -3), (34, -27, -3)),
        'L': ([0x3fe6, 0x400f], {338, 339}, (-8, -27, -3), (-34, -27, -3))}
RUD = ([0x3c71, 0x3c49], {308, 309}, (0, -38, 9), (0, -47, 29))
ALWAYS = (0x23d3, 0x27b1, 0x21e7)          # calls of the neutral elevon L / R and rudder poses
NEVER = (0x2611, 0x29be, 0x21bf, 0x2280)   # elevon -1 poses, rudder -1 / +1 poses
LOD1 = 0x4132


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x1800:
        d = bytearray(grow_vas(d, 0x2000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    s0 = ALWAYS[0] - 23
    assert c[s0:s0 + 5] == b'\xf0\x00\x66\x83\x3d' and c[s0 + 17] == 0x68
    thunk = struct.unpack_from('<I', c, s0 + 18)[0]
    for k in ALWAYS + NEVER:
        s = k - 23; assert c[s:s + 5] == b'\xf0\x00\x66\x83\x3d' and c[s + 10:s + 12] == b'\x75\x11' and c[k] == 0x12, hex(k)
    # vertex tables: every 82 in LOD0 (slot -> point)
    V = {}
    p = 0
    import json
    for k in range(0x80, LOD1):
        if c[k] == 0x82 and c[k + 1] == 0:
            n, t = struct.unpack_from('<HH', c, k + 2)
            if t % 8 == 0 and 0 < n < 500 and t // 8 + n <= 600:
                for i in range(n): V[t // 8 + i] = struct.unpack_from('<3h', c, k + 6 + 6 * i)
    F = lambda o: parse_face(c, o)
    hooks = []

    def stab_fn(P, dd):
        a = math.radians(STAB_UP * dd / 256 if dd > 0 else STAB_DN * dd / 256)
        x, fw, up = P; df, du = fw - STAB_PIV[0], up - STAB_PIV[1]; t = -a
        return (x, STAB_PIV[0] + df * math.cos(t) - du * math.sin(t), STAB_PIV[1] + df * math.sin(t) + du * math.cos(t))

    def rigid_hook(face_offs, moving, ch, fn):
        for o in face_offs:
            h = Hook(o); f = F(o); loc = {}
            for i in f['idx']:
                if (moving is None or i in moving) and i not in loc: loc[i] = h.lv(V[i], ch, fn)
            h.faces.append((f, [loc.get(i, i) for i in f['idx']], f['uv'], ch, fn))
            hooks.append(h)

    if XL:
        for o in STAB['R'] + STAB['L']:
            f = F(o); c[o:o + 3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3))
    else:
        rigid_hook(STAB['R'], None, CH['stabR'], stab_fn)
        rigid_hook(STAB['L'], None, CH['stabL'], stab_fn)
    for sd, (offs, te, A, B) in FLAP.items():
        t0 = V[min(te)]
        sg = 1 if rodrigues(t0, A, B, 0.2)[2] > t0[2] else -1          # + = TE up
        fn = (lambda A, B, sg: lambda P, dd: rodrigues(P, A, B, sg * math.radians(AIL_DEG) * dd / 256))(A, B, sg)
        rigid_hook(offs, te, CH[('stab' if XL else 'ail') + sd], fn)
    offs, te, A, B = RUD
    t0 = V[min(te)]
    sg = 1 if rodrigues(t0, A, B, 0.2)[0] > t0[0] else -1              # + = TE to the right
    fn = lambda P, dd: rodrigues(P, A, B, sg * math.radians(RUD_DEG) * dd / 256)
    rigid_hook(offs, te, CH['rud'], fn)
    for k in ALWAYS: c[k - 23 + 10:k - 23 + 12] = b'\x90\x90'
    for k in NEVER: c[k - 23 + 9] = 0x7F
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
            {f8_ctl.x86(dict(dv=DV, ct=CT, te=TE, ne=NE, pose=POSE, flap=0, flap_fixed=XL))}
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
