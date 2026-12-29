#!/usr/bin/env python3
"""F-16 CCV canards (Kuoyi 2026-12-29 "在進氣口下方加兩片小翼，要能隨動飛機操作"): two all-moving canards under the
intake (as on the YF-16 CCV), canted 30 deg outward from vertical, on the intake's lower outer chamfer where the
intake-side pods used to hang (build with NOPOD=1: pods and pod pylons removed, ~1 KB freed).

Method of f16_ctl.py (no C4 parts): each canard is one hook block = F0 -> its own CTL x86 (f8_ctl: player pedals /
AI roll rate -> rudder channel) writes the hook's 82 vertex copies and face planes, then the faces, 1E.  At rest the
vertices ARE the model coordinates (static-at-rest rule, nothing rounded by C4).  The canards turn about a spanwise
axis at 40 % root chord with the rudder channel, trailing edge opposite to the rudder (nose-right yaw = canard
leading edges right) up to CAN_DEG.

Draw order: each canard is a new unit in the model's BSP tree, found as f18_stores.place_units does (follow the nodes
on the side of the canard's centre down to a leaf).  The parent node P of that branch is
rewritten in place as `6E call` of a copy of P in the new block + `38` back; in the copy the branch goes to a new 06
node (the canard on its + side = drawn last when the eye is on that side) whose plane is the best of the 3 axis planes
at the canard box and the canard's own plane; all old targets are reached by `6E` trampolines (rel32).
usage: python3 f16_canard.py IN.SH OUT.SH"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path.insert(0, SG); sys.path.insert(0, os.path.join(SG, 'f8')); sys.path.insert(0, os.path.join(SG, 'f15'))
from sh_subdivide import pe_sections, main_lod, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
import f8_ctl, sh_bsp
from f8_ctl import rodrigues, KEYS, CH
from f15_ctl import asm, plane_of
from f14_nose import face_bytes

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
CAN_DEG = float(os.environ.get('CAN_DEG', '25'))
COL = int(os.environ.get('CAN_COL', '146'))        # untextured white (the livery tool may repaint it)
FL = 0x261                                         # flat colour, lit by the normal, back-face culled
XSLOT = int(os.environ.get('CAN_SLOT', '620'))      # hook vertex copies (f16_ctl uses 600+ for its own hooks)
# right canard (x, fwd, up): root on the intake lower outer chamfer (x 7: up -7 at fwd 42, -8 at fwd 28), 1 unit in
ROOT_LE, ROOT_TE = (7, 38, -7), (7, 29, -7)
TIP_LE, TIP_TE = (11, 31, -14), (11, 27, -14)       # span 8 at 30 deg out from vertical: +4 x, -7 up
AX_A, AX_B = (7, 34.4, -7), (11, 29.4, -14)     # spanwise axis through 40 % chord (root 34.4, tip 29.4)


def canard(side):
    s = side
    P = [ROOT_LE, ROOT_TE, TIP_TE, TIP_LE]
    P = [(s * x, f, u) for x, f, u in P]
    A = (s * AX_A[0], AX_A[1], AX_A[2]); B = (s * AX_B[0], AX_B[1], AX_B[2])
    return P, A, B


def wind(P, out):
    """order P so that face_bytes' normal (x, up, fwd) points along `out` (x, up, fwd)"""
    from f14_nose import normal_point
    n, _ = normal_point(P, FL)
    return list(P) if sum(n[i] * out[i] for i in range(3)) > 0 else list(reversed(P))


def find_root(c):
    o0, n, _, e = main_lod(c)[0]
    r = e
    while c[r] == 0xF6: r += 7
    if c[r] == 0x12 and c[r + 1] == 0: r = r + 4 + struct.unpack_from('<h', c, r + 2)[0]
    return r


def pts(items):
    out = []
    def walk(it):
        for x in it:
            if x[0] == 'face': out.extend(x[2])
            elif x[0] == 'node': walk(x[5]); walk(x[6])
            elif x[0] == 'call': walk(x[2])
    walk(items); return out


def place(c, P):
    """descend the BSP for the canard points P (x, fwd, up); return (parent node addr, op, side 'A'/'B', branch items)"""
    _, tree = sh_bsp.parse(bytes(c), find_root(c))
    Q = [(x, u, f) for x, f, u in P]                     # sh_bsp coordinates (x, up, fwd)
    cen = [sum(q[j] for q in Q) / len(Q) for j in range(3)]
    items, parent = tree, None
    while True:
        nds = [x for x in items if x[0] == 'node']
        if len(nds) != 1: break
        nd = nds[0]
        if nd[7]: break                                 # inside a C4 part / after an F0: stop
        p, op, nn, dd = nd[1], nd[2], nd[3], nd[4]
        if op == 0x6C:
            def dist(its):
                bb = sh_bsp.bbox(its)
                if not bb: return 1e9
                return sum(max(bb[0][j] - cen[j], 0, cen[j] - bb[1][j]) ** 2 for j in range(3))
            side = 'A' if dist(nd[5]) <= dist(nd[6]) else 'B'
        else:
            v = sum(nn[j] * (cen[j] + dd[j]) for j in range(3))   # the side holding the centre (place_units: a
            side = 'B' if v >= 0 else 'A'                         # straddling unit is slightly misordered there)
        parent = (p, op, side)
        items = nd[5] if side == 'A' else nd[6]
    assert parent is not None
    return parent, items


def best_plane(P, G):
    """06 plane (n, d) with the canard on its + side and as few of the branch points G (x, up, fwd) there as possible"""
    Q = [(x, u, f) for x, f, u in P]
    lo = [min(q[j] for q in Q) for j in range(3)]; hi = [max(q[j] for q in Q) for j in range(3)]
    cands = []
    for j in range(3):
        for sg in (1, -1):
            cc = lo[j] if sg > 0 else hi[j]
            nn = [0, 0, 0]; dd = [0, 0, 0]; nn[j] = 16384 * sg; dd[j] = -cc
            cands.append(('axis %s%s' % ('+' if sg > 0 else '-', 'x up fwd'.split()[j]), nn, dd))
    # the canard's own plane, both orientations (the plate is on the plane: + side by a hair)
    a, b, cq = Q[0], Q[1], Q[3]
    u = [b[i] - a[i] for i in range(3)]; v = [cq[i] - a[i] for i in range(3)]
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    L = math.sqrt(sum(x * x for x in n))
    for sg in (1, -1):
        nn = [round(sg * 16384 * x / L) for x in n]
        # plane through the root edge, shifted 0.5 so the plate itself is on the + side
        k = [x / 16384 for x in nn]
        dd = [round(-a[i] + k[i] * 0.5) for i in range(3)]
        cands.append(('own %+d' % sg, nn, dd))
    best = None
    for name, nn, dd in cands:
        if min(sum(nn[j] * (q[j] + dd[j]) for j in range(3)) for q in Q) < 0: continue
        bad = sum(1 for g in G if sum(nn[j] * (g[j] + dd[j]) for j in range(3)) > 0)
        if best is None or bad < best[0]: best = (bad, name, nn, dd)
    return best


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x1000:
        d = bytearray(grow_vas(d, 0x2000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG); assert tail > 0
    from f18_stores import find_thunk
    thunk = code['va'] + find_thunk(c, tail)
    VA = lambda off: code['va'] + off

    # ---- hooks (one per canard)
    hooks = []
    for side in (1, -1):
        P, A, B = canard(side)
        rest = P
        sg = 1 if rodrigues(P[1], A, B, 0.2)[0] * side > P[1][0] * side else -1   # + = TE outboard
        # trailing edge opposite to the rudder (rudder channel + = TE right): right canard TE left = inboard
        sgn = -sg if side > 0 else sg
        fn = (lambda A, B, sgn: lambda p, dd: rodrigues(p, A, B, sgn * math.radians(CAN_DEG) * dd / 256))(A, B, sgn)
        # plate: outward face and inward face (normals x, up, fwd)
        a, b, cq = P[0], P[1], P[3]
        Qa = [(x, u, f) for x, f, u in (a, b, cq)]
        u_ = [Qa[1][i] - Qa[0][i] for i in range(3)]; v_ = [Qa[2][i] - Qa[0][i] for i in range(3)]
        n = [u_[1] * v_[2] - u_[2] * v_[1], u_[2] * v_[0] - u_[0] * v_[2], u_[0] * v_[1] - u_[1] * v_[0]]
        if n[0] * side < 0: n = [-x for x in n]
        fo = wind(P, n); fi = wind(P, [-x for x in n])
        faces = [[P.index(q) for q in fo], [P.index(q) for q in fi]]
        hooks.append(dict(P=P, fn=fn, faces=faces, side=side))

    ch = CH['rud']
    L = 0
    for _ in range(6):
        thunk_new = thunk + L
        blk = bytearray()
        DV = 0; blk += bytes(12)
        POSE = len(blk); blk += bytes(4)
        CT = len(blk); blk += bytes(32 * 8)
        TE = len(blk)

        def build_hooks(start, ctl_at):
            out = bytearray(); E = []; starts = []; relo = []
            for h in hooks:
                at = start + len(out); starts.append(at)
                g = bytearray(b'\xf0\x00')
                g += b'\xe8' + struct.pack('<i', ctl_at - (at + 2 + 5))
                ret_to = at + 2 + 5 + 11
                g += b'\x68' + struct.pack('<I', VA(tail + ret_to)) + b'\x68' + struct.pack('<I', thunk_new) + b'\xc3'
                relo += [at + 2 + 5 + 1, at + 2 + 5 + 6]
                vb = at + len(g)
                g += struct.pack('<BBHH', 0x82, 0, len(h['P']), XSLOT * 8)
                for k, pp in enumerate(h['P']):
                    g += struct.pack('<3h', *pp)
                    K = [h['fn'](pp, dd) for dd in KEYS]
                    for a in range(3):
                        vals = [round(q[a]) - pp[a] for q in K]
                        if any(vals): E.append((vb + 6 + 6 * k + 2 * a, ch, False, pp[a], vals))
                for fidx in h['faces']:
                    fo = at + len(g)
                    PP = [h['P'][i] for i in fidx]
                    fb = face_bytes(FL, COL, [XSLOT + i for i in fidx], PP)
                    g += fb
                    qo = fo + 5
                    n0 = struct.unpack_from('<3h', fb, 5); p0 = struct.unpack_from('<3b', fb, 11)
                    KP = [plane_of([h['fn'](q, dd) for q in PP], n0, True) for dd in KEYS]
                    for a in range(3):
                        vals = [round(KP[s][0][a] - KP[2][0][a]) for s in range(5)]
                        if any(vals): E.append((qo + 2 * a, ch, False, n0[a], vals))
                        pv = [round(KP[s][1][a] - KP[2][1][a]) for s in range(5)]
                        if any(pv): E.append((qo + 6 + a, ch, True, p0[a], pv))
                g += b'\x1e\x00'
                out += g
            return out, E, starts, relo
        _, E0, _, _ = build_hooks(0, 0)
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
            {f8_ctl.x86(dict(dv=DV, ct=CT, te=TE, ne=NE, pose=POSE, flap=0, flap_fixed=False))}
            popad
            popfd
            ret
        """
        ctl = asm(body); assert ctl[2] == 0xE8
        blk += ctl
        HS = len(blk)
        hb, E, starts, relocs = build_hooks(HS, CTL)
        assert len(E) == NE
        blk += hb
        tb = bytearray()
        for addr, chn, isb, base, D in E:
            tb += struct.pack('<hBBh5h', addr, chn, 2 if isb else 0, base, *D)
        blk[TE:TE + len(tb)] = tb

        # ---- BSP insertion (one canard at a time; the second sees the first's copy only through `c` edits below,
        # so both are planned on the original tree and must not share a parent node)
        cc = bytearray(c)
        plans = []
        for h, hs in zip(hooks, starts):
            (p, op, side), items = place(c, h['P'])
            G = pts(items)
            bad, name, nn, dd = best_plane(h['P'], G)
            plans.append((p, op, side, nn, dd, hs, name, bad, len(G)))
        assert len({q[0] for q in plans}) == len(plans), 'both canards under the same node: ' + str([hex(q[0]) for q in plans])
        nb = bytearray()
        for p, op, side, nn, dd, hs, name, bad, ng in plans:
            NL, fA, fB = {0x06: (18, 14, 16), 0x6C: (10, 6, 8)}.get(op, (14, 10, 12))
            tA = p + fA + 2 + struct.unpack_from('<h', c, p + fA)[0]
            tB = p + fB + 2 + struct.unpack_from('<h', c, p + fB)[0]
            base = len(blk) + len(nb)                    # block-relative positions
            Pc = base; NN = Pc + NL + 1; TR1 = NN + 18 + 1; TR2 = TR1 + 7
            # copy of P
            cp = bytearray(c[p:p + NL])
            old = tB if side == 'A' else tA               # the side we do not touch -> trampoline TR2
            branch = tA if side == 'A' else tB            # the canard's branch -> NN (A = trampoline TR1 to it, B = hook)
            if side == 'A':
                struct.pack_into('<h', cp, fA, NN - (Pc + fA + 2)); struct.pack_into('<h', cp, fB, TR2 - (Pc + fB + 2))
            else:
                struct.pack_into('<h', cp, fA, TR2 - (Pc + fA + 2)); struct.pack_into('<h', cp, fB, NN - (Pc + fB + 2))
            nb += cp + b'\x1e'
            nb += struct.pack('<BB6h', 0x06, 0, nn[0], dd[0], nn[1], dd[1], nn[2], dd[2])
            nb += struct.pack('<hh', TR1 - (NN + 16), hs - (NN + 18)) + b'\x1e'
            # trampolines (targets are old code: blk position = tail + k, old = absolute CODE offset)
            nb += b'\x6e\x00' + struct.pack('<i', branch - (tail + TR1 + 6)) + b'\x1e'
            nb += b'\x6e\x00' + struct.pack('<i', old - (tail + TR2 + 6)) + b'\x1e'
            # P in place -> 6E call of the copy + 38 to the code after P
            pat = b'\x6e\x00' + struct.pack('<i', (tail + Pc) - (p + 6)) + b'\x38' + struct.pack('<h', (p + NL) - (p + 9))
            cc[p:p + NL] = pat + b'\x00' * (NL - len(pat))
            print(f'  canard {"R" if hs == plans[0][5] else "L"}: parent {hex(p)} op {op:#x} side {side}, plane {name} '
                  f'({bad} of {ng} branch points on its side)')
        blk2 = blk + nb
        if len(blk2) == L: break
        L = len(blk2)
    room = nxt - code['va'] - len(c)
    assert len(blk2) <= room, (len(blk2), room)
    out = insert_blocks(d, pe, secs, code, cc, tail, bytes(blk2), extra_relocs=relocs)
    out = shrink_reloc(out)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: canard block {len(blk2)} B, {NE} entries, file {len(out)} B')


if __name__ == '__main__':
    main()
