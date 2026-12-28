#!/usr/bin/env python3
"""S-3 Viking moving surfaces (Kuoyi 2026-12-28 "可動翼面"), the A-7 / A-4 / F-8 hook method (a7/a7_ctl.py):
no C4; every face that has a moving part becomes `6E 00 rel32` + `38 rel16`; the called block runs the shared CTL x86
(f8_ctl.x86: player stick / rudder, AI from G and bank rate, per drawn aircraft), loads local vertex copies (slots
XSLOT+) and draws the face pieces with the moving copies and planes rewritten for the current deflection.  At neutral
every piece lies exactly on the stock face (static-at-rest rule, no gap).
  * elevators: the tailplane plate faces (R slots {41,103,99,100,104,105}, L {41,103,207,210,211,212}, top + bottom +
    the crack filler) are clipped along the hinge line (x 0, fwd -57) -> (x +-39, fwd -66) in plan; the rear pieces
    turn about the hinge (pitch only, both together: TE up 25 / down 15 deg).
  * rudder: the fin faces (slots 370-374, tailfin.py) are clipped along the hinge (fwd -53, up 6) -> (-72, 43);
    the rear pieces turn about it, 20 deg (+ = TE right).
  * ailerons: the outer-panel trailing strips of the SPREAD panel parts (fold_static: body coordinates), top + bottom
    (R 0x862a / 0x8603 TE slots 663 / 658, L 0x8a52 / 0x8a2b TE slots 659 / 655), turn about the mid hinge line, 20 deg;
    the folded twins are not hooked (neutral while folded).  The panel faces beside them keep the stock TE vertices,
    so a deflected aileron opens a small side gap like the real one.
Faces are found by geometry (sh_flow via ff_idx.cjs), not offsets.
Usage: python3 s3_ctl.py IN.SH OUT.SH
"""
import json, math, os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [HERE, SG, os.path.join(SG, 'f8'), os.path.join(SG, 'a7')]
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
from f18_stores import find_thunk
import f8_ctl
from f8_ctl import rodrigues, KEYS, CH
from a7_ctl import parse_face, face_bytes, newell, plane_of, affine_uv, Hook, asm

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
XSLOT = 850
ELEV_UP, ELEV_DN, AIL_DEG, RUD_DEG = 25.0, 15.0, 20.0, 20.0
TP = {1: {41, 103, 99, 100, 104, 105}, -1: {41, 103, 207, 210, 211, 212}}
FIN = {370, 371, 372, 373, 374}
EYES = [[0, -300, 0], [0, 300, 0], [0, 0, 300], [300, 30, 0], [-300, 30, 0], [0, 0, -300], [200, 200, -200], [-200, -200, 200]]


def clip(P, keys, a, b, ax):
    """split polygon P [(x, fwd, up)] (with slot keys) by the line a -> b in coordinates ax (2 indices).
    Returns (front, rear) lists of (point, key or None); front = left of a->b"""
    def side(p):
        return (b[0] - a[0]) * (p[ax[1]] - a[1]) - (b[1] - a[1]) * (p[ax[0]] - a[0])
    S = [side(p) for p in P]
    fr, re = [], []
    n = len(P)
    for k in range(n):
        p, q, sp, sq = P[k], P[(k + 1) % n], S[k], S[(k + 1) % n]
        if sp >= 0: fr.append((p, keys[k]))
        if sp <= 0: re.append((p, keys[k]))
        if (sp > 0 and sq < 0) or (sp < 0 and sq > 0):
            t = sp / (sp - sq)
            m = tuple(round(p[j] + t * (q[j] - p[j])) for j in range(3))
            fr.append((m, None)); re.append((m, None))
    def clean(L):
        out = []
        for e in L:
            if not out or out[-1][0] != e[0]: out.append(e)
        if len(out) > 1 and out[0][0] == out[-1][0]: out.pop()
        return out
    return clean(fr), clean(re)


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    FF = json.loads(subprocess.run(['node', os.path.join(HERE, 'ff_idx.cjs'), src, json.dumps(EYES), '{"_PLgearDown":1}'],
                                   capture_output=True, check=True).stdout)
    U = {}
    for Lf in FF:
        for f in Lf:
            if f['o'] not in U and all(f['p']): U[f['o']] = f
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x1800:
        d = bytearray(grow_vas(d, 0x1000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG)
    thunk = code['va'] + find_thunk(c, tail)
    F = lambda o: parse_face(c, o)
    hooks = []
    V = {}
    for o, f in U.items():
        for i, p in zip(f['idx'], f['p']): V.setdefault((o, i), tuple(p))

    def split_hook(o, a, b, ax, ch, fn, rear_side_moving=True):
        f = F(o); ff = U[o]
        P = [tuple(p) for p in ff['p']]; keys = list(f['idx'])
        fr, re = clip(P, keys, a, b, ax)
        if len(re) < 3: return False
        h = Hook(o)
        uvf = affine_uv(P, f['uv']) if f['uv'] else None
        def uvs(L): return [uvf(p[1], p[2]) for p, k in L] if uvf else None
        if len(fr) >= 3:
            idx = [k if k is not None else h.lv(p) for p, k in fr]
            h.faces.append((f, idx, uvs(fr) if (uvf and any(k is None for p, k in fr)) else ([f['uv'][keys.index(k)] for p, k in fr] if uvf else None), None, None, [p for p, k in fr]))
        idx = []
        for p, k in re:
            on = abs((b[0] - a[0]) * (p[ax[1]] - a[1]) - (b[1] - a[1]) * (p[ax[0]] - a[0])) < 1e-6
            idx.append(h.lv(p) if on else h.lv(p, ch, fn))
        h.faces.append((f, idx, uvs(re), ch, fn, [p for p, k in re]))
        hooks.append(h)
        return True

    # ---- elevators (pitch only; channel stab*, x86 stab_roll=False)
    def elev_fn(A, B, sg):
        return lambda Q, dd: rodrigues(Q, A, B, sg * math.radians(ELEV_UP * dd / 256 if dd > 0 else ELEV_DN * dd / 256))
    ne = 0
    for sx in (1, -1):
        A = (0.0, -57.0, 6.0); B = (sx * 39.0, -66.0, 8.0)
        t0 = (sx * 39, -68, 8)
        sg = 1 if rodrigues(t0, A, B, 0.2)[2] > t0[2] else -1
        fn = elev_fn(A, B, sg)
        a2, b2 = ((0, -57), (39, -66)) if sx > 0 else ((-39, -66), (0, -57))   # front = left of a->b in (x, fwd)
        for o, f in sorted(U.items()):
            if set(f['idx']) <= TP[sx] and len(set(f['idx'])) >= 3:
                if split_hook(o, a2, b2, (0, 1), CH['stabR' if sx > 0 else 'stabL'], fn): ne += 1
    print('elevator faces hooked', ne)
    # ---- rudder
    A = (0.0, -53.0, 6.0); B = (0.0, -72.0, 43.0)
    t0 = (0, -79, 43)
    sg = 1 if rodrigues(t0, A, B, 0.2)[0] > 0 else -1
    rfn = lambda Q, dd, A=A, B=B, sg=sg: rodrigues(Q, A, B, sg * math.radians(RUD_DEG) * dd / 256)
    nr = 0
    for o, f in sorted(U.items()):
        if set(f['idx']) <= FIN and len(set(f['idx'])) >= 3:
            if split_hook(o, (-72, 43), (-53, 6), (1, 2), CH['rud'], rfn): nr += 1   # front (fwd > hinge) = left of a->b in (fwd, up)
    print('rudder faces hooked', nr)
    # ---- ailerons (+ = TE up)
    AIL = {1: ([(58, -4, 7), (99, -9, 7), (99, -14, 5), (58, -14, 5)], [(58, -14, 5), (99, -14, 5), (99, -9, 5), (58, -4, 3)],
               (58, -4, 5.0), (99, -9, 6.0), [(58, -14, 5), (99, -14, 5)]),
           -1: ([(-58, -4, 5), (-58, -14, 5), (-98, -14, 5), (-98, -9, 5)], [(-58, -14, 5), (-58, -4, 3), (-98, -9, 5), (-98, -14, 5)],
                (-58, -4, 4.0), (-98, -9, 5.0), [(-58, -14, 5), (-98, -14, 5)])}
    for sx, (top, bot, A, B, te) in AIL.items():
        t0 = te[1]
        sg = 1 if rodrigues(t0, A, B, 0.2)[2] > t0[2] else -1
        fn = (lambda A, B, sg: lambda Q, dd: rodrigues(Q, A, B, sg * math.radians(AIL_DEG) * dd / 256))(A, B, sg)
        n = 0
        for o, f in sorted(U.items()):
            P = [tuple(p) for p in f['p']]
            if set(P) in (set(top), set(bot)) and len(P) == 4:
                pf = F(o); h = Hook(o)
                idx = [h.lv(p, CH['ailR' if sx > 0 else 'ailL'], fn) if p in te else k for p, k in zip(P, pf['idx'])]
                h.faces.append((pf, idx, pf['uv'], CH['ailR' if sx > 0 else 'ailL'], fn, P))
                hooks.append(h); n += 1
        print('aileron', sx, 'faces', n)
        assert n == 2, n
    VALL = {}
    for (o, i), p in V.items(): VALL.setdefault(i, p)

    VA = lambda off: code['va'] + off
    L = 0
    for _ in range(4):
        thunk_new = thunk + L
        blk = bytearray()
        DV = 0; blk += bytes(12)
        POSE = len(blk); blk += bytes(4)
        CT = len(blk); blk += bytes(32 * 8)
        TE = len(blk)
        hook_bytes = []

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
                    f, idx, uv, ch, fn, rest = fe
                    gi = [XSLOT + i[1] if isinstance(i, tuple) else i for i in idx]
                    fo = at + len(g)
                    g += face_bytes(c, f, gi, uv)
                    if ch is not None and f['pl']:
                        q, small = f['pl']; qo = fo + (q - f['o'])
                        n0 = struct.unpack_from('<3h', c, q)
                        p0 = struct.unpack_from('<3b' if small else '<3h', c, q + 6)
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
    for h, at in zip(hooks, starts):
        f = F(h.at); o = h.at
        assert f['end'] - o >= 9, hex(o)
        pat = b'\x6e\x00' + struct.pack('<i', (tail + at) - (o + 6)) + b'\x38' + struct.pack('<h', f['end'] - (o + 6 + 3))
        c[o:o + len(pat)] = pat
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    out = shrink_reloc(out)
    assert len(out) <= 65024, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: ctl block {len(blk)} B (room {room}), {len(hooks)} hooks, {NE} entries, file {len(out)} B')


if __name__ == '__main__':
    main()
