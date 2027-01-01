#!/usr/bin/env python3
"""F16XL_4 (Kuoyi 2026-12-29 08:09): the one-piece elevon on each wing is cut in two, inner = flap (pitch channel,
stabR/L = pitch + roll/2), outer = aileron (roll channel ailR/L), and between them an actuator fairing that runs aft past
the trailing edge, 1 unit wide (x 24..25), standing 1 unit above the upper surface and 1 below the lower one.

Works on Kuoyi's own file (F16XL_3 = src/F16XL_kuoyi1.SH + crank fix), so nothing is rebuilt:
  * the f16_ctl block (data, entry table, CTL x86, 10 hooks) is rewritten in place: the table gets the new entries
    (CTL code re-assembled with the new count), the hooks (2 rudder copies + 2 new elevon hooks) go to the CODE tail;
  * each side's 4 old elevon sites: the first one calls the new hook, the other 3 are skipped (`38`);
  * new hook = F0 (CTL) + one 82 table (all its points, TE points moving) + a plane node at up 1 (06):
       eye above -> fairing lower half, elevons, fairing upper half; eye below -> the reverse.
usage: python3 f16xl_split.py IN.SH OUT.SH"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
for p in (SG, os.path.join(SG, 'f8'), os.path.join(SG, 'f15'), os.path.join(SG, 'f18')): sys.path.insert(0, p)
from sh_subdivide import pe_sections
from f18_gear import shrink_reloc
import f8_ctl
from f8_ctl import rodrigues, KEYS, CH
from f15_ctl import asm, parse_face, plane_of
from sh_crashfix import metric
import numpy as np

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
XS, XO = int(os.environ.get('XS', '24')), int(os.environ.get('XO', '25'))   # inner flap ends / outer aileron starts
AIL_DEG = float(os.environ.get('AIL_DEG', '20'))
HFWD, TE = -34, -41                       # hinge (fixed wing edge) and trailing edge at the cut
XSLOT = 600
FLAT, GREY = 0x261, int(os.environ.get('FCOL', '150'))
# fairing side profile (fwd, up): upper half sits on the upper surface (hinge up 2 -> TE up 1), lower half under the lower
UPPER = [(-33, 2), (-36, 3), (-46, 1), (-41, 1)]          # tapers to an edge 5 behind the trailing edge
LOWER = [(-33, 0), (-41, 1), (-46, 1), (-36, -1)]
SITES = {'R': [0x4f45, 0x4f6c, 0x4f93, 0x4fb4], 'L': [0x50d3, 0x50fa, 0x5121, 0x5142]}
B_NE = 54                                  # F16XL_3's table


def reloc_list(d, pe, secs):
    rel = next(s for s in secs if s['name'] == '.reloc')
    rdir = pe + 24 + 96 + 8 * 5; rva, rsz = struct.unpack_from('<II', d, rdir)
    ents, p = [], rel['ro'] + (rva - rel['va'])
    while p < rel['ro'] + (rva - rel['va']) + rsz:
        page, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e >> 12: ents.append((e >> 12, page + (e & 0xFFF)))
        p += sz
    return ents


def write_file(d, pe, secs, code, c, ents):
    """c = new CODE bytes (longer), ents = full reloc list (type, rva).  Same re-layout as insert_blocks."""
    rel = next(s for s in secs if s['name'] == '.reloc')
    rdir = pe + 24 + 96 + 8 * 5; rva, rsz = struct.unpack_from('<II', d, rdir)
    tbl = bytearray(); pages = {}
    for t, r in sorted(ents, key=lambda x: x[1]): pages.setdefault(r & ~0xFFF, []).append((t << 12) | (r & 0xFFF))
    for pg, es in sorted(pages.items()):
        if len(es) % 2: es.append(0)
        tbl += struct.pack('<II', pg, 8 + 2 * len(es)) + b''.join(struct.pack('<H', e) for e in es)
    falign = struct.unpack_from('<I', d, pe + 24 + 36)[0]
    rel_need = (rva - rel['va']) + len(tbl); rel_rs = rel['rs']
    if rel_need > rel['rs']: rel_rs = (rel_need + falign - 1) // falign * falign
    new_rs = (len(c) + falign - 1) // falign * falign
    out = bytearray(d[:code['ro']]) + c + b'\x00' * (new_rs - len(c))
    newro = {}
    for s in sorted(secs, key=lambda s: s['ro']):
        if s['ro'] > code['ro']:
            newro[s['name']] = len(out)
            out += d[s['ro']:s['ro'] + s['rs']]
            if s is rel and rel_rs > s['rs']: out += b'\x00' * (rel_rs - s['rs'])
    out += d[max(s['ro'] + s['rs'] for s in secs):]
    struct.pack_into('<I', out, code['hdr'] + 8, len(c)); struct.pack_into('<I', out, code['hdr'] + 16, new_rs)
    for s in secs:
        if s['ro'] > code['ro']: struct.pack_into('<I', out, s['hdr'] + 20, newro[s['name']])
    if rel_rs > rel['rs']:
        struct.pack_into('<I', out, rel['hdr'] + 16, rel_rs); struct.pack_into('<I', out, rel['hdr'] + 8, max(rel['vs'], rel_need))
    ro = newro['.reloc'] + (rva - rel['va'])
    out[ro:ro + max(rsz, len(tbl))] = tbl + b'\x00' * max(0, rsz - len(tbl))
    struct.pack_into('<I', out, rdir + 4, len(tbl))
    return out


def hook_info(c, t):
    """old hook at t: (end, 82 offset, points, faces)"""
    p = t + 18; assert c[p] == 0x82
    n = struct.unpack_from('<H', c, p + 2)[0]
    P = [struct.unpack_from('<3h', c, p + 6 + 6 * i) for i in range(n)]
    q = p + 6 + 6 * n; fs = []
    while c[q] != 0x1e:
        f = parse_face(c, q); fs.append(f); q = f['end']
    return q + 1, p, P, fs


def fit_uv(pts, uvs):
    A = np.array([[p[0], p[1], 1.0] for p in pts]); U = np.array(uvs, float)
    M, *_ = np.linalg.lstsq(A, U, rcond=None)
    return lambda p: tuple(int(round(v)) for v in np.array([p[0], p[1], 1.0]) @ M)


def wind_n(P):
    """outward normal (x, up, fwd) that FA's winding gives (f14_nose.normal_point convention)"""
    n = [0, 0, 0]
    for k in range(len(P)):
        p, q = P[k], P[(k + 1) % len(P)]
        n[0] += p[1] * q[2] - p[2] * q[1]; n[1] += p[2] * q[0] - p[0] * q[2]; n[2] += p[0] * q[1] - p[1] * q[0]
    return (-n[0], -n[2], -n[1])


def face(fl, col, idx, pts, ref, uv=None):
    """FC with an explicit outward reference (x, up, fwd); pts in (x, fwd, up).  Winding turned to match ref."""
    if sum(a * b for a, b in zip(wind_n(pts), ref)) < 0:
        idx, pts = idx[::-1], pts[::-1]
        if uv: uv = uv[::-1]
    n, pt = plane_of(pts, ref, bool(fl & 0x200))
    nr = [round(v) for v in n]; pr = [round(v) for v in pt]
    if any(i > 255 for i in idx): fl |= 0x400
    b = bytearray(struct.pack('<BHH', 0xFC, fl, col))
    b += struct.pack('<3h', *nr) + (struct.pack('<3b', *pr) if fl & 0x200 else struct.pack('<3h', *pr))
    b.append(len(idx))
    b += b''.join(struct.pack('<H', i) for i in idx) if fl & 0x400 else bytes(idx)
    if fl & 4:
        b += b''.join(bytes(u) if fl & 0x100 else struct.pack('<HH', *u) for u in uv)
    return b, nr, pr


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); VA = code['va']
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).rfind(SIG); assert tail > 0
    # ---- old ctl block ----
    site0 = SITES['R'][0]; assert c[site0] == 0x6E
    h0 = site0 + 6 + struct.unpack_from('<i', c, site0 + 2)[0]
    CTLa = h0 + 7 + struct.unpack_from('<i', c, h0 + 3)[0]
    NE = B_NE; B = CTLa - 16 * NE - 272
    TEo = 272; CTLo = TEo + 16 * NE
    ref_ctl = asm(ctl_src(CTLo, NE)); assert bytes(c[CTLa:CTLa + len(ref_ctl)]) == ref_ctl, 'CTL layout'
    old_hooks = sorted(k for k in range(CTLa, tail - 7) if c[k] == 0xF0 and c[k + 1] == 0 and c[k + 2] == 0xE8
                       and k + 7 + struct.unpack_from('<i', c, k + 3)[0] == CTLa)
    assert len(old_hooks) == 10, len(old_hooks)
    info = {t: hook_info(c, t) for t in old_hooks}
    oldEnd = max(v[0] for v in info.values())
    assert old_hooks[0] == CTLa + len(ref_ctl)
    thunk = struct.unpack_from('<I', c, h0 + 13)[0]
    # sites calling old hooks
    sites = {}
    for k in range(0x80, B):
        if c[k] == 0x6E and c[k + 1] == 0:
            t = k + 6 + struct.unpack_from('<i', c, k + 2)[0]
            if t in info: sites[k] = t
    assert len(sites) == 10, sites
    entries = [struct.unpack_from('<hBBh5h', c, B + TEo + 16 * i) for i in range(NE)]
    elev_hooks = {sites[o] for sd in SITES for o in SITES[sd]}
    rud_hooks = [t for t in old_hooks if t not in elev_hooks]; assert len(rud_hooks) == 2
    # buffer coordinates (fixed points of the old elevon faces)
    V = {}
    for k in range(0x80, 0x5600):
        if c[k] == 0x82 and c[k + 1] == 0:
            n, t = struct.unpack_from('<HH', c, k + 2)
            if t % 8 == 0 and 0 < n < 500 and t // 8 + n <= 600:
                for i in range(n): V[t // 8 + i] = struct.unpack_from('<3h', c, k + 6 + 6 * i)

    new_hooks = []          # (bytes builder fn(at) -> (bytes, entries(rel to hook), push offsets))
    # ---- rudder hooks: copied ----
    for t in rud_hooks:
        end = info[t][0]; body = bytes(c[t:end])
        E = [(e[0] - (t - B),) + e[1:] for e in entries if t <= B + e[0] < end]
        new_hooks.append(('rud', t, body, E))
    # ---- new elevon hooks ----
    for sd, sx in (('R', 1), ('L', -1)):
        pts, uvs = {'lo': ([], []), 'up': ([], [])}, {}
        capuv = None
        for o in SITES[sd]:
            t = sites[o]; _, p82, P, fs = info[t]
            for f in fs:
                Q = [P[i - XSLOT] if i >= XSLOT else V[i] for i in f['idx']]
                if len(Q) == 3 and all(abs(q[0]) == 11 or abs(q[0]) == 14 for q in Q) and capuv is None and \
                        sum(1 for q in Q if q[2] == 2) == 2:
                    capuv = f['uv']
                nrm = struct.unpack_from('<3h', c, f['pl'][0])
                assert sum(a * b for a, b in zip(wind_n(Q), nrm)) > 0, ('winding convention', Q, nrm)
                key = 'up' if nrm[1] > 0 else 'lo'
                pts[key][0].extend((q[0], q[1]) for q in Q); pts[key][1].extend(f['uv'])
                hdr_face = f
        fl_tex = hdr_face['fl'] & ~0x400; col_tex = struct.unpack_from('<H', c, hdr_face['o'] + 3)[0]
        UV = {k: fit_uv(*v) for k, v in pts.items()}
        A = (sx * 11, HFWD, 1); Bh = (sx * 36, -35, 1)
        t0 = (sx * 11, TE, 1)
        sg = 1 if rodrigues(t0, A, Bh, 0.2)[2] > t0[2] else -1
        fn = lambda P, dd, A=A, Bh=Bh, sg=sg: rodrigues(P, A, Bh, sg * math.radians(AIL_DEG) * dd / 256)
        chI, chO = CH['stab' + sd], CH['ail' + sd]
        X = lambda x: sx * x
        names = {}; verts = []
        def pnt(nm, p, ch=None):
            if (p, ch) in verts: names[nm] = verts.index((p, ch)); return     # shared point
            names[nm] = len(verts); verts.append((p, ch))
        pnt('Hi0', (X(11), HFWD, 0)); pnt('Hi2', (X(11), HFWD, 2)); pnt('Hm0', (X(14), HFWD, 0)); pnt('Hm2', (X(14), HFWD, 2))
        pnt('Hs0', (X(XS), HFWD, 0)); pnt('Hs2', (X(XS), HFWD, 2)); pnt('Ho0', (X(XO), HFWD, 0)); pnt('Ho2', (X(XO), HFWD, 2))
        pnt('Hq0', (X(36), -35, 0)); pnt('Hq2', (X(36), -35, 2))
        pnt('T0', (X(11), TE, 1), chI); pnt('T1', (X(XS), TE, 1), chI); pnt('T2', (X(XO), TE, 1), chO); pnt('T3', (X(48), TE, 1), chO)
        for half, prof in (('U', UPPER), ('W', LOWER)):
            for j, (fw, up) in enumerate(prof):
                pnt(f'{half}s{j}', (X(XS), fw, up)); pnt(f'{half}o{j}', (X(XO), fw, up))
        DN, UPn, OUT, IN = (0, -1, 0), (0, 1, 0), (sx, 0, 0), (-sx, 0, 0)
        # faces: (names, ch, ref, kind) kind = 'lo'/'up' textured from fit, 'cap' textured cap, 'flat'
        EL = [(['Hs0', 'Hs2', 'T1'], chI, OUT, 'cap'), (['Ho0', 'Ho2', 'T2'], chO, IN, 'cap'),
              (['T0', 'T1', 'Hs0', 'Hm0'], chI, DN, 'lo'), (['Hm0', 'Hi0', 'T0'], chI, DN, 'lo'),
              (['Hs2', 'T1', 'T0', 'Hm2'], chI, UPn, 'up'), (['Hm2', 'T0', 'Hi2'], chI, UPn, 'up'),
              (['T2', 'T3', 'Hq0', 'Ho0'], chO, DN, 'lo'), (['Hq2', 'T3', 'T2', 'Ho2'], chO, UPn, 'up')]
        def fairing(half, prof, vert_ref):
            F = [([f'{half}o{j}' for j in range(len(prof))], None, OUT, 'flat'),
                 ([f'{half}s{j}' for j in range(len(prof))], None, IN, 'flat')]
            for j in range(len(prof)):
                k = (j + 1) % len(prof)
                a, b = prof[j], prof[k]
                # skip the edges that lie on the wing (upper half bottom / lower half top: between the hinge and the tail)
                if half == 'U' and a[1] <= 2 and b[1] <= 2: continue      # on the upper surface / inside
                if half == 'W' and a[1] >= 0 and b[1] >= 0: continue
                mid_up = (a[1] + b[1]) / 2; mid_fw = (a[0] + b[0]) / 2
                # outward: away from the profile centre
                cfw = sum(q[0] for q in prof) / len(prof); cup = sum(q[1] for q in prof) / len(prof)
                ref = (0, mid_up - cup, mid_fw - cfw)
                F.append(([f'{half}s{j}', f'{half}o{j}', f'{half}o{k}', f'{half}s{k}'], None, ref, 'flat'))
            return F
        FU, FW = fairing('U', UPPER, UPn), fairing('W', LOWER, DN)
        if os.environ.get('NOCAP'): EL = EL[2:]
        if os.environ.get('NOFAIR'): FU, FW = [], []
        if os.environ.get('ONLY'): EL, FU, FW = [x for x in EL+FU+FW if '/'.join(x[0]) in os.environ['ONLY'].split(';')], [], []
        if os.environ.get('NOLOW'): FW = FW[:0] + [FW[0]]
        new_hooks.append(('elev' + sd, None, (verts, names, EL, FU, FW, fn, UV, capuv, fl_tex, col_tex), None))

    # ---- layout: table + CTL in place, hooks at the tail ----
    def build_elev(spec, at):
        """at = CODE offset of the hook. returns bytes, entries (addr rel to B), push dword offsets (CODE)"""
        verts, names, EL, FU, FW, fn, UV, capuv, fl_tex, col_tex = spec
        g = bytearray(b'\xf0\x00') + b'\xe8' + struct.pack('<i', CTLa - (at + 7))
        g += b'\x68' + struct.pack('<I', VA + at + 18) + b'\x68' + struct.pack('<I', thunk) + b'\xc3'
        pushes = [at + 8, at + 13]
        vb = at + len(g)
        g += struct.pack('<BBHH', 0x82, 0, len(verts), XSLOT * 8)
        E = []
        for k, (pp, ch) in enumerate(verts):
            g += struct.pack('<3h', *pp)
            if ch is not None:
                K = [fn(pp, dd) for dd in KEYS]
                for a in range(3):
                    vals = [round(q[a]) - round(pp[a]) for q in K]
                    if any(vals): E.append((vb + 6 + 6 * k + 2 * a - B, ch, 0, pp[a], vals))
        def faces(lst):
            out = bytearray(); FE = []
            if os.environ.get('DUMP'): print([x[0] for x in lst])
            L2 = []
            for nm, ch, ref, kind in lst:
                P = [np.array(verts[names[n]][0], float) for n in nm]
                if kind == 'flat' and len(nm) > 3 and metric(P) < 2:     # thin flat face: triangles (FA mono filler crash)
                    L2 += [([nm[0], nm[j], nm[j + 1]], ch, ref, kind) for j in range(1, len(nm) - 1)]
                else: L2.append((nm, ch, ref, kind))
            for nm, ch, ref, kind in L2:
                idx = [XSLOT + names[n] for n in nm]; P = [verts[names[n]][0] for n in nm]
                if kind == 'flat': fl, col, uv = FLAT, GREY, None
                else:
                    fl, col = fl_tex, col_tex
                    uv = list(capuv) if kind == 'cap' else [UV[kind]((p[0], p[1])) for p in P]
                fb, n0, p0 = face(fl, col, idx, P, ref, uv)
                if ch is not None:
                    small = bool(fl & 0x200)
                    mv = [verts[names[n]][1] is not None for n in nm]
                    KP = [plane_of([fn(r, dd) if m else r for r, m in zip(P, mv)], ref, small) for dd in KEYS]
                    for a in range(3):
                        vals = [round(KP[s][0][a]) - round(KP[2][0][a]) for s in range(5)]
                        if any(vals): FE.append((len(out) + 5 + 2 * a, ch, 0, n0[a], vals))
                        pv = [round(KP[s][1][a]) - round(KP[2][1][a]) for s in range(5)]
                        if any(pv):
                            if small: FE.append((len(out) + 11 + a, ch, 2, p0[a], pv))
                            else: FE.append((len(out) + 11 + 2 * a, ch, 0, p0[a], pv))
                out += fb
            return out + b'\x1e', FE
        sub = {}
        n1 = at + len(g) + 6 * len(verts) - 6 * len(verts)   # placeholder (computed below)
        g += b''.join(struct.pack('<3h', 0, 0, 0) for _ in [])   # nothing
        n1 = at + len(g)
        n2 = n1 + 19
        lo_at = n2 + 19
        lo_b, lo_E = faces(FW); el_at = lo_at + len(lo_b)
        el_b, el_E = faces(EL); up_at = el_at + len(el_b)
        up_b, up_E = faces(FU)
        # node planes = the elevon surfaces at rest (upper: up 2 at the hinge -> 1 at the TE; lower: 0 -> 1), (x, up, fwd)
        k = 16384 / math.sqrt(50)
        node = lambda here, nd, A_, B_: (struct.pack('<BB6h', 0x06, 0, *nd)
                                        + struct.pack('<hh', A_ - (here + 16), B_ - (here + 18)) + b'\x1e')
        g += node(n1, (0, 0, round(7 * k), -2, round(-k), -HFWD), n2, up_at)     # above the upper surface: rest, then upper half
        g += node(n2, (0, 0, round(-7 * k), 0, round(-k), -HFWD), el_at, lo_at)  # below the lower surface: elevons, then lower half
        assert at + len(g) == lo_at
        for base_at, b_, FE in ((lo_at, lo_b, lo_E), (el_at, el_b, el_E), (up_at, up_b, up_E)):
            E += [(base_at + o - B, ch, fl, bs, vals) for o, ch, fl, bs, vals in FE]
            g += b_
        return bytes(g), E, pushes

    hooks_at = {}; blob = bytearray(); allE = []; pushes = []
    for kind, t, body, E in new_hooks:                      # elevon hooks at the CODE tail
        if kind == 'rud': continue
        at = tail + len(blob)
        b, E2, pu = build_elev(body, at)
        hooks_at[kind] = at; blob += b; allE += E2; pushes += pu
    rud = [(t, body, E) for kind, t, body, E in new_hooks if kind == 'rud']
    NE2 = len(allE) + sum(len(E) for _, _, E in rud)
    CTLo2 = TEo + 16 * NE2
    ctl2 = asm(ctl_src(CTLo2, NE2))
    CTLa2 = B + CTLo2
    # rudder hooks right after the CTL code, in the old block (copied, calls / return pushes fixed)
    at = CTLa2 + len(ctl2); rud_bytes = bytearray(); in_pushes = []
    for t, body, E in rud:
        b = bytearray(body)
        struct.pack_into('<i', b, 3, CTLa2 - (at + 7))
        struct.pack_into('<I', b, 8, VA + at + 18)
        in_pushes += [at + 8, at + 13]
        allE += [(e[0] + (at - B), e[1], e[2], e[3], list(e[4:])) for e in E]
        hooks_at[t] = at; rud_bytes += b; at += len(b)
    assert at <= oldEnd, ('table + CTL + rudder hooks do not fit in place', at - B, oldEnd - B)
    # rewrite region
    region = bytearray(c[B:B + TEo])
    for addr, ch, fl, bs, vals in allE:
        assert -32768 <= addr < 32768
        region += struct.pack('<hBBh5h', addr, ch, fl, bs, *vals)
    region += ctl2 + rud_bytes
    region += b'\x1e' * (oldEnd - B - len(region))
    c[B:oldEnd] = region
    # fix hook calls to the new CTL
    for at in list(hooks_at.values()):
        if at < tail: continue
        o = at - tail
        struct.pack_into('<i', blob, o + 3, CTLa2 - (at + 7))
        assert struct.unpack_from('<I', blob, o + 13)[0] == thunk
        if thunk >= VA + tail: struct.pack_into('<I', blob, o + 13, thunk + len(blob))   # import thunk sits after the tail
    # sites
    for o, t in sites.items():
        if t in hooks_at:
            struct.pack_into('<i', c, o + 2, hooks_at[t] - (o + 6))
    for sd in SITES:
        first = SITES[sd][0]
        struct.pack_into('<i', c, first + 2, hooks_at['elev' + sd] - (first + 6))
        for o in SITES[sd][1:]:
            assert c[o + 6] == 0x38
            tgt = o + 9 + struct.unpack_from('<h', c, o + 7)[0]
            c[o:o + 3] = b'\x38' + struct.pack('<h', tgt - (o + 3))
    # relocs: drop the old ones inside the rewritten region, shift those after the tail, add the new pushes
    ents = reloc_list(d, pe, secs)
    L = len(blob); cut = VA + tail; cend = VA + code['vs']
    c2 = c[:tail] + blob + c[tail:]
    new_ents = []
    for t_, r in ents:
        if VA + B <= r < VA + oldEnd: continue
        if VA <= r < cend:
            if r >= cut: r += L
            off = r - VA; val = struct.unpack_from('<I', c2, off)[0]
            if cut <= val < cend: struct.pack_into('<I', c2, off, val + L)
        new_ents.append((t_, r))
    new_ents += [(3, VA + p) for p in pushes]
    new_ents += [(3, VA + p) for p in in_pushes]
    for p in in_pushes[1::2]:                       # rudder thunk pushes: the thunk moved with the tail
        v = struct.unpack_from('<I', c2, p)[0]
        if v >= VA + tail: struct.pack_into('<I', c2, p, v + L)
    # any relative jumps in CODE that cross the tail?  (only header rel16s matter; tail stays after all code)
    out = write_file(d, pe, secs, code, c2, new_ents)
    out = shrink_reloc(out)
    print("CODE", hex(len(c2)), "blob", len(blob), "NE2", NE2)
    assert len(out) <= int(os.environ.get('SH_MAX', '65024')), len(out)   # F16XL_6: shcompact at the end
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B, entries {NE} -> {NE2}, hooks {len(blob)} B at tail, table+CTL {CTLo2 + len(ctl2)} of {oldEnd - B}')


# F16XL_10 (Kuoyi 2026-12-29 "F16 flap OK 套用到 D 與 XL"): XL_FLAP=1 (same env as f16_ctl) = flaps down lowers both
# outer ailerons (aileron channels) by FLAP_DEG like F16_34's flaperons, but held there (no roll on top: the file is full,
# f8_ctl flap_fixed = 30 B); the inner flaps keep pitch + roll.
XL_FLAP = round(256 * float(os.environ.get('FLAP_DEG', '20')) / float(os.environ.get('AIL_DEG', '20'))) if os.environ.get('XL_FLAP', '0') == '1' else 0


def ctl_src(CTLo, NE):
    return f"""
            pushfd
            pushad
            call next
        next:
            pop ebx
            sub ebx, {CTLo + 7}
            {f8_ctl.x86(dict(dv=0, ct=16, te=272, ne=NE, pose=12, flap=XL_FLAP, flap_fixed=True))}
            popad
            popfd
            ret
        """


if __name__ == '__main__':
    main()
