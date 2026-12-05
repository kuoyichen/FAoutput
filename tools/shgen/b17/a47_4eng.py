#!/usr/bin/env python3
"""B-17 step 1: give A47.SH (Breguet Atlantic) four engines.

Copies the right inner nacelle (its faces, front cap, spinner and the animated blur-disc propeller) to an
outer position on each wing (right copy shifted by DX/DF/DZ, left copy mirrored).  Nothing of the stock
model changes; only two rel16 entries of the draw-order tree are redirected to new blocks that load the new
vertices and draw the new engine around the stock wing subtree:

  * the nacelle copy is clipped by the wing upper (U) and lower (L) surface planes into
        T (above U), M (between U and L), B (below L)
  * eye above the wing:  B, M, wing, T        eye below:  T, M, wing, B
        node(mid plane): A = B ; B = node(mid plane): A = [M, wing], B = T
  * the propeller group (front cap, spinner, 40-frame blur discs, copied with its own sub-tree) is drawn
    after all of that when the eye is in front of the propeller plane, before it otherwise
No C4 parts, no x86, no FA.EXE change.  New vertices use slots after the main LOD (u16 indices, flag 0x400).

Usage: python3 a47_4eng.py SH/A47.SH out.SH [PIC name inside the SH, default _B17.PIC]
"""
import json, math, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas

DX, DF, DZ = 50, -5, 1              # right outer engine = inner engine + (x, fwd, up)
SLOT0 = 313                         # first free vertex slot after the main LOD parts (253..312)
NAC_FACES = [0x1291, 0x12c8, 0x1300, 0x131d, 0x13e3, 0x13fe, 0x1419, 0x1434, 0x1469, 0x1484, 0x149f,
             0x14ba, 0x14ef, 0x150a, 0x1525, 0x1597, 0x15b4]          # right inner nacelle (stock A47)
PROP_SUB = 0x16c7                   # front cap + spinner + propeller sub-tree
W_R, W_L = 0x112d, 0x219c           # stock wing sub-trees (right / left)
REDIR_R = (0xa6e + 8, 0xa6e + 10)   # 6C node: B rel16 (pos, base) -> W_R
REDIR_L = (0x1b0f + 16, 0x1b0f + 18)  # 06 node: B rel16 (pos, base) -> W_L
# wing surface planes u = a x + b f + c (least squares on the stock wing vertices)
U_PL = (0.02352596, 0.04880192, -3.5879827)
L_PL = (0.05664129, -0.03788915, -10.93959545)
# stock inner nacelle: centre x, mid fwd of the nacelle (mid-plane point), hub (x, up, fwd), medium-LOD prop
# plane, x range of the nacelle faces in the lower LODs.  --geom geom.json (b17_morph.py) replaces them.
NAC_X, NAC_FMID, HUB, MED_PF, NAC_XR = 45, 10, (45, -3, 59), 58, (36, 60)

h = lambda c, p: struct.unpack_from('<h', c, p)[0]


def parse_face(c, o):
    fl, col = struct.unpack_from('<HH', c, o + 1); q = o + 5; nrm = pt = None
    if fl & 0x60:
        nrm = struct.unpack_from('<3h', c, q); q += 6
        if fl & 0x200: pt = struct.unpack_from('<3b', c, q); q += 3
        else: pt = struct.unpack_from('<3h', c, q); q += 6
    k = c[q]; q += 1
    idx = [struct.unpack_from('<H', c, q + 2 * i)[0] for i in range(k)] if fl & 0x400 else list(c[q:q + k])
    q += 2 * k if fl & 0x400 else k
    uv = None
    if fl & 4:
        if fl & 0x100: uv = [tuple(c[q + 2 * i:q + 2 * i + 2]) for i in range(k)]; q += 2 * k
        else: uv = [struct.unpack_from('<HH', c, q + 4 * i) for i in range(k)]; q += 4 * k
    return dict(fl=fl, col=col, nrm=nrm, pt=pt, idx=idx, uv=uv, end=q)


def face_bytes(f):
    """f: fl col nrm pt(x,up,fwd i16) idx (new slots) uv"""
    fl = (f['fl'] & ~0x200) | 0x400
    b = bytearray(b'\xFC') + struct.pack('<HH', fl, f['col'])
    if fl & 0x60: b += struct.pack('<3h', *f['nrm']) + struct.pack('<3h', *[int(round(v)) for v in f['pt']])
    b.append(len(f['idx'])); b += b''.join(struct.pack('<H', i) for i in f['idx'])
    if fl & 4:
        if fl & 0x100: b += b''.join(bytes((int(round(u)) & 0xFF, int(round(v)) & 0xFF)) for u, v in f['uv'])
        else: b += b''.join(struct.pack('<HH', int(round(u)), int(round(v))) for u, v in f['uv'])
    return bytes(b)


class Asm:
    def __init__(s): s.b = bytearray(); s.fix = []; s.afix = []; s.lab = {}; s.n = 0
    def here(s): return len(s.b)
    def new(s): s.n += 1; return 'L%d' % s.n
    def label(s, l): s.lab[l] = len(s.b)
    def emit(s, x): s.b += x
    def rel(s, l, base_delta):   # rel16 at here, target = base + rel with base = here + base_delta
        s.fix.append((len(s.b), base_delta, l)); s.b += b'\0\0'
    def abs32(s, l, add=0):     # absolute VA dword (relocated): resolved by link_abs
        s.afix.append((len(s.b), l, add)); s.b += b'\0\0\0\0'
    def link(s, ext=None):
        ext = ext or {}
        for p, bd, l in s.fix:
            t = s.lab[l] if l in s.lab else ext[l]
            struct.pack_into('<h', s.b, p, t - (p + bd))
        return bytes(s.b)


# ---------------------------------------------------------------- stock sub-tree parse / re-emit
def parse_seq(c, p, stop=None):
    """IR of a stock sub-tree: list of ('face', f) / ('n06', n, d, A, B) / ('n6c', var, val, A, B) /
    ('nax', op, raw, A, B) / ('anim', [seqs]) / ('call', seq).  Returns (items, end_info)."""
    items = []
    while True:
        if stop is not None and p == stop: return items, ('join', p)
        op = c[p]
        if op == 0x1E or (op == 0 and c[p + 1] == 0): return items, ('ret', p)
        if op == 0xFC:
            f = parse_face(c, p); items.append(('face', f)); p = f['end']
        elif op == 0x06:
            A, _ = parse_seq(c, p + 16 + h(c, p + 14)); B, _ = parse_seq(c, p + 18 + h(c, p + 16))
            items.append(('n06', [h(c, p + 2 + 4 * k) for k in range(3)], [h(c, p + 4 + 4 * k) for k in range(3)], A, B))
            p += 18
        elif op in (0x0C, 0x0E, 0x10):
            A, _ = parse_seq(c, p + 12 + h(c, p + 10)); B, _ = parse_seq(c, p + 14 + h(c, p + 12))
            items.append(('nax', op, [h(c, p + 2 + 2 * k) for k in range(4)], A, B)); p += 14
        elif op == 0x6C:
            A, _ = parse_seq(c, p + 8 + h(c, p + 6)); B, _ = parse_seq(c, p + 10 + h(c, p + 8))
            items.append(('n6c', h(c, p + 2), h(c, p + 4), A, B)); p += 10
        elif op == 0x38:
            t = p + 3 + h(c, p + 1)
            if stop is not None and t == stop: return items, ('join', t)
            p = t
        elif op == 0x48:
            t = p + 4 + h(c, p + 2)
            return items, ('jmp', t)
        elif op == 0x40:
            n = struct.unpack_from('<H', c, p + 2)[0]
            ts = [p + 4 + 2 * i + h(c, p + 4 + 2 * i) for i in range(n)]
            b0, e0 = parse_seq(c, ts[0]); assert e0[0] == 'jmp', e0
            join = e0[1]; seqs = [b0]
            for t in ts[1:]:
                bi, ei = parse_seq(c, t, join); assert ei in (('join', join), ('jmp', join)), (ei, join); seqs.append(bi)
            items.append(('anim', seqs)); p = join
        elif op == 0xF0 and c[p + 1] == 0:        # x86 block: only used for face collection (gear), stop here
            items.append(('x86', p)); return items, ('x86', p)
        elif op in (0xD0, 0xE0) and c[p + 1] == 0:
            items.append(('raw', bytes(c[p:p + 4]))); p += 4
        elif op == 0x12:
            s, _ = parse_seq(c, p + 4 + h(c, p + 2)); items.append(('call', s)); p += 4
        else:
            raise ValueError('op %02x at %x' % (op, p))


def emit_seq(a, items, xf_face, xf_plane, ret=True):
    for it in items:
        k = it[0]
        if k == 'face': a.emit(xf_face(it[1]))
        elif k == 'raw': a.emit(it[1])
        elif k == 'callx':                 # call an external (stock) address
            a.emit(b'\x12\x00'); a.rel(it[1], 2)
        elif k in ('n06', 'n6c', 'nax'):
            la, lb, le = a.new(), a.new(), a.new()
            if k == 'n06':
                n, d = xf_plane(it[1], it[2])
                a.emit(b'\x06\x00' + b''.join(struct.pack('<hh', n[j], d[j]) for j in range(3)))
                a.rel(la, 2); a.rel(lb, 2)
            elif k == 'n6c':
                var, val = it[1], it[2]
                if var == 6 and xf_plane.mirror: raise ValueError('mirror of x 6C not handled')
                val += {6: xf_plane.dx, 8: xf_plane.dz, 10: xf_plane.df}.get(var, 0)
                a.emit(b'\x6C\x00' + struct.pack('<hh', var, val)); a.rel(la, 2); a.rel(lb, 2)
            else:
                raise ValueError('axis node copy not needed')
            a.emit(b'\x38'); a.rel(le, 2)
            a.label(la); emit_seq(a, it[3], xf_face, xf_plane)
            a.label(lb); emit_seq(a, it[4], xf_face, xf_plane)
            a.label(le)
        elif k == 'anim':
            seqs = it[1]; ls = [a.new() for _ in seqs]; join = a.new()
            a.emit(b'\x40\x00' + struct.pack('<H', len(seqs)))
            for l in ls: a.rel(l, 0)
            for i, (l, s) in enumerate(zip(ls, seqs)):
                a.label(l); emit_seq(a, s, xf_face, xf_plane, ret=False)
                if i < len(seqs) - 1: a.emit(b'\x48\x00'); a.rel(join, 2)
            a.label(join)
        elif k == 'call':
            l, e = a.new(), a.new()
            a.emit(b'\x12\x00'); a.rel(l, 2); a.emit(b'\x38'); a.rel(e, 2)
            a.label(l); emit_seq(a, it[1], xf_face, xf_plane); a.label(e)
        else: raise ValueError(k)
    if ret: a.emit(b'\x1e')


# ---------------------------------------------------------------- geometry
def read_lod(c, buf):
    n = struct.unpack_from('<H', c, buf + 2)[0]
    V = [struct.unpack_from('<3h', c, buf + 6 + 6 * i) for i in range(n)]       # x, fwd, up
    F6 = {}; p = buf + 6 + 6 * n
    while c[p] == 0xF6:
        F6[struct.unpack_from('<H', c, p + 1)[0]] = (c[p + 3], struct.unpack_from('<3b', c, p + 4)); p += 7
    return V, F6


def faces_in(items):
    out = []
    for it in items:
        if it[0] == 'face': out.append(it[1])
        elif it[0] in ('n06', 'n6c', 'nax'): out += faces_in(it[3]) + faces_in(it[4])
        elif it[0] == 'anim':
            for q in it[1]: out += faces_in(q)
        elif it[0] == 'call': out += faces_in(it[1])
    return out


def side_data(V, F6, nac, prop, mir):
    """outer engine for one side: vertices (local numbering), F6 records, clipped T/M/B faces"""
    sx = -1 if mir else 1
    verts = []; vmap = {}; f6 = []

    def tv(v): return (v[0] + DX, v[1] + DF, v[2] + DZ)          # right-side position, mirrored when stored

    def vid(key, pos, shade):
        if key not in vmap:
            vmap[key] = len(verts); verts.append((int(round(sx * pos[0])), int(round(pos[1])), int(round(pos[2]))))
            if shade: f6.append((len(verts) - 1, shade[0], (sx * shade[1][0], shade[1][1], shade[1][2])))
        return vmap[key]

    def side_of(plane, P): return P[2] - (plane[0] * P[0] + plane[1] * P[1] + plane[2])

    def clip(poly, plane, keep_above):
        out = []
        for k in range(len(poly)):
            a_, b_ = poly[k], poly[(k + 1) % len(poly)]
            sa, sb = side_of(plane, a_[1]), side_of(plane, b_[1])
            if sa == 0 or (sa > 0) == keep_above: out.append(a_)
            if (sa > 0 and sb < 0) or (sa < 0 and sb > 0):
                t = sa / (sa - sb)
                pos = tuple(a_[1][j] + t * (b_[1][j] - a_[1][j]) for j in range(3))
                uv = tuple(a_[2][j] + t * (b_[2][j] - a_[2][j]) for j in range(2)) if a_[2] else None
                out.append((('cut', plane, tuple(sorted((a_[0], b_[0])))), pos, uv, a_[3] or b_[3]))
        res = []
        for q in out:
            if not res or res[-1][0] != q[0]: res.append(q)
        if len(res) > 1 and res[0][0] == res[-1][0]: res.pop()
        return res if len(res) >= 3 else []

    def mkface(f, idx, uv):
        if mir: idx = idx[::-1]; uv = uv[::-1] if uv else uv
        return dict(fl=f['fl'], col=f['col'], nrm=(sx * f['nrm'][0], f['nrm'][1], f['nrm'][2]) if f['nrm'] else None,
                    pt=(sx * (f['pt'][0] + DX), f['pt'][1] + DZ, f['pt'][2] + DF) if f['pt'] else None, idx=idx, uv=uv)

    groups = {'T': [], 'M': [], 'B': []}
    for f in nac:
        poly = [(('v', i), tv(V[i]), f['uv'][k] if f['uv'] else None, F6.get(i)) for k, i in enumerate(f['idx'])]
        mid = clip(poly, U_PL, False)
        parts = {'T': clip(poly, U_PL, True), 'M': clip(mid, L_PL, True) if mid else [], 'B': clip(poly, L_PL, False)}
        for g, pl in parts.items():
            if pl: groups[g].append(mkface(f, [vid(q[0], q[1], q[3]) for q in pl], [q[2] for q in pl] if f['uv'] else None))
    for f in faces_in(prop):
        for i in f['idx']: vid(('v', i), tv(V[i]), F6.get(i))
    return dict(verts=verts, f6=f6, groups=groups, vmap=vmap, mir=mir, sx=sx, mkface=mkface)


def emit_engine(a, sd, slot, prop, wlabel, prop_f=None, blades=False):
    """82 load + F6 + draw order around the wing sub-tree `wlabel` (called with 12 00)."""
    sx, mir = sd['sx'], sd['mir']
    if prop_f is None: prop_f = HUB[2] + DF
    fb = lambda fd: face_bytes(dict(fd, idx=[slot + i for i in fd['idx']]))

    class XP:
        mirror = mir; dx = DX; dz = DZ; df = DF
        def __call__(s, n, dd):
            n2 = (sx * n[0], n[1], n[2])
            pt = (sx * (-dd[0] + DX), -dd[1] + DZ, -dd[2] + DF)
            return n2, tuple(int(round(-v)) for v in pt)
    a.emit(b'\x82\x00' + struct.pack('<HH', len(sd['verts']), slot * 8))
    for x, f, u in sd['verts']: a.emit(struct.pack('<3h', x, f, u))
    for i, col, n in sd['f6']: a.emit(b'\xF6' + struct.pack('<HB3b', slot + i, col, *n))
    am, bm, cm = [(U_PL[k] + L_PL[k]) / 2 for k in range(3)]
    L = math.sqrt(am * am + 1 + bm * bm); s_ = 32767 / L
    nm = (int(round(-am * s_ * sx)), int(round(s_)), int(round(-bm * s_)))
    pt = (sx * (NAC_X + DX), am * (NAC_X + DX) + bm * NAC_FMID + cm, NAC_FMID)
    dm = tuple(int(round(-v)) for v in pt)

    def node06(A, B, E):
        a.emit(b'\x06\x00' + b''.join(struct.pack('<hh', nm[j], dm[j]) for j in range(3))); a.rel(A, 2); a.rel(B, 2)
        a.emit(b'\x38'); a.rel(E, 2)
    lA, lB, lE = a.new(), a.new(), a.new()
    if prop:
        a.emit(b'\x6C\x00' + struct.pack('<hh', 10, prop_f)); a.rel(lA, 2); a.rel(lB, 2); a.emit(b'\x38'); a.rel(lE, 2)
        a.label(lA)
    n1A, n1B, n1E, n2A, n2B, n2E = [a.new() for _ in range(6)]
    node06(n1A, n1B, n1E)
    a.label(n1A)
    for fd in sd['groups']['B']: a.emit(fb(fd))
    a.emit(b'\x1e')
    a.label(n1B); node06(n2A, n2B, n2E)
    a.label(n2A)
    for fd in sd['groups']['M']: a.emit(fb(fd))
    a.emit(b'\x12\x00'); a.rel(wlabel, 2); a.emit(b'\x1e')
    a.label(n2B)
    for fd in sd['groups']['T']: a.emit(fb(fd))
    a.emit(b'\x1e')
    a.label(n2E); a.emit(b'\x1e')
    a.label(n1E)
    if prop:
        a.emit(b'\x1e')
        a.label(lB)
        vm = sd['vmap']

        def pface(f):
            fd = sd['mkface'](f, [vm[('v', i)] for i in f['idx']], f['uv']); return fb(fd)
        if blades and PROPS is not None:
            lD = a.new()
            PROPS.stub(a, sd['tag'], ('lab', lD))
            PROPS.later.append((lD, lambda: emit_seq(a, prop, pface, XP())))
            caps = [f for f in faces_in(prop) if f['col'] == 0xA0]
            spin = [f for f in faces_in(prop) if f['col'] == 0x9D]
            PROPS.spec[sd['tag']] = dict(cap=b''.join(pface(f) for f in caps), spin=b''.join(pface(f) for f in spin),
                                        hub=(sx * (HUB[0] + DX), HUB[1] + DZ, HUB[2] + DF))
        else:
            emit_seq(a, prop, pface, XP())
        a.label(lE)
    a.emit(b'\x1e')
    return len(sd['verts'])


def nacelle_auto(c, V, items, exclude=()):
    """faces of the right inner nacelle in a lower LOD: every vertex at 36 <= x <= 60"""
    ex = {id(f) for f in exclude}
    return [f for f in faces_in(items) if id(f) not in ex and all(NAC_XR[0] <= V[i][0] <= NAC_XR[1] for i in f['idx'])]


def main():
    src, dst = sys.argv[1], sys.argv[2]
    pic = (sys.argv[3] if len(sys.argv) > 3 else '_B17.PIC').encode()
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    a = Asm(); redirects = []; ext = {}; total = {}
    sig = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1]); tail = c.rfind(sig); assert tail > 0
    # --- main LOD: one block per side, each wraps that side's stock wing sub-tree
    V, F6 = read_lod(c, 0x80)
    nac = [parse_face(c, o) for o in NAC_FACES]
    prop, _ = parse_seq(c, PROP_SUB)
    slot = SLOT0
    for mir, wsub, (pos, base), tag in (() if NO_OUTER else ((False, W_R, REDIR_R, 'R'), (True, W_L, REDIR_L, 'L'))):
        sd = side_data(V, F6, nac, prop, mir); sd['tag'] = 'O' + tag
        lab = a.new(); a.label(lab); ext['W' + tag] = wsub - tail
        n = emit_engine(a, sd, slot, prop, 'W' + tag, blades=True)
        redirects.append((pos, base, lab)); print('main', tag, 'slots', slot, slot + n - 1, 'T/M/B',
                                                     *[len(sd['groups'][g]) for g in 'TMB']); slot += n
    total['main'] = slot
    if PROPS is not None:
        # stock inner propellers: 6C fwd nodes whose B branch is the cap + spinner + disc group
        for tag, node, grp, hub in (('IR', 0x1172, 0x16c7, HUB), ('IL', 0x21c9, 0x26db, (-HUB[0],) + tuple(HUB[1:]))):
            assert node + 10 + h(c, node + 8) == grp
            items, _ = parse_seq(c, grp); fs = faces_in(items)
            raw = lambda f: face_bytes(dict(f, pt=f['pt']) if not (f['fl'] & 0x200) else dict(f))
            PROPS.spec[tag] = dict(cap=b''.join(face_bytes(f) for f in fs if f['col'] == 0xA0),
                                   spin=b''.join(face_bytes(f) for f in fs if f['col'] == 0x9D), hub=hub)
            lab = a.new(); a.label(lab)
            PROPS.stub(a, tag, ('stock', grp))
            redirects.append((node + 8, node + 10, lab))
        for lD, fn in PROPS.later: a.label(lD); fn()
        PROPS.emit_tail(a, slot)
        total['main'] = slot + PROPS.nv
    if NO_OUTER: MED_LOW = False
    else: MED_LOW = True
    if MED_LOW:
        # --- medium LOD (0x2fb3): halves at the 6C x node 0x33a9 (A = left half 0x3733, B = right half 0x33b6)
        MED, MNODE = 0x2fb3, 0x33a9
        V, F6 = read_lod(c, MED)
        right, _ = parse_seq(c, 0x33b6)
        caps = [parse_face(c, o) for o in (0x35bd, 0x36e8, 0x36fa, 0x370c, 0x371e)]     # front cap + spinner
        mprop = [('face', f) for f in caps]
        allf = faces_in(right)
        nac = [f for f in allf if all(NAC_XR[0] <= V[i][0] <= NAC_XR[1] for i in f['idx']) and not any(
            f['idx'] == q['idx'] for q in caps)]
        slot = 121                    # 98..120 = medium-LOD gear part buffer (0x3a6e)
        for mir, wsub, (pos, base), tag in ((False, 0x33b6, (MNODE + 8, MNODE + 10), 'MR'), (True, 0x3733, (MNODE + 6, MNODE + 8), 'ML')):
            sd = side_data(V, F6, nac, mprop, mir)
            lab = a.new(); a.label(lab); ext['W' + tag] = wsub - tail
            n = emit_engine(a, sd, slot, mprop, 'W' + tag, prop_f=MED_PF + DF)
            redirects.append((pos, base, lab)); print('med', tag, 'slots', slot, slot + n - 1, 'nac faces', len(nac)); slot += n
        total['med'] = slot
        # --- low LOD (0x3bee): body = A branch of the 6C node 0x3e2c; right block wraps the left block wraps the body
        LOW, LNODE = 0x3bee, 0x3e2c
        V, F6 = read_lod(c, LOW)
        body, _ = parse_seq(c, 0x3eb0)
        nac = [f for f in faces_in(body) if all(NAC_XR[0] <= V[i][0] <= NAC_XR[1] for i in f['idx'])]
        sdr = side_data(V, F6, nac, [], False); sdl = side_data(V, F6, nac, [], True)
        lab = a.new(); labl = a.new(); a.label(lab); ext['WLOW'] = 0x3eb0 - tail
        n = emit_engine(a, sdr, 55, [], labl)
        a.label(labl); n2 = emit_engine(a, sdl, 55 + n, [], 'WLOW')
        redirects.append((LNODE + 6, LNODE + 8, lab)); print('low slots', 55, 55 + n + n2 - 1, 'nac faces', len(nac))
        total['low'] = 55 + n + n2
    assert max(total.values()) <= 900, total
    blk = bytearray(a.link(ext))
    relocs = []
    for p, l, add in a.afix:
        if l == 'THUNK': v = 0x1000 + 0x41be + len(blk)            # do_start_interp thunk, moved by the insert
        elif isinstance(l, tuple): v = 0x1000 + l[1]               # stock bytecode (before the insert point)
        else: v = 0x1000 + tail + a.lab[l]
        struct.pack_into('<I', blk, p, v + add); relocs.append(p)
    assert c[0x41be:0x41c0] == b'\xff\x25'
    if PROPS is not None: PROPS.fix_update(blk, tail)
    blk = bytes(blk)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    print('block', len(blk), 'room', room)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c = bytearray(d[code['ro']:code['ro'] + code['vs']])
        print('grew VA by', hex(grow))
    for pos, base, lab in redirects:
        struct.pack_into('<h', c, pos, tail + a.lab[lab] - base)
    i = 0
    while True:
        i = c.find(b'\xE2\x00_A47.PIC', i)
        if i < 0: break
        c[i + 2:i + 16] = pic.ljust(14, b'\0'); i += 16
    out = insert_blocks(d, pe, secs, code, c, tail, blk, extra_relocs=relocs)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print('wrote', dst, len(out))


PROPS = None
NO_OUTER = False
if __name__ == '__main__':
    if '--geom' in sys.argv:              # morphed base (b17_morph.py): engine geometry from its JSON
        k = sys.argv.index('--geom'); g = json.load(open(sys.argv[k + 1])); del sys.argv[k:k + 2]
        DX, DF, DZ, U_PL, L_PL = g['DX'], g['DF'], g['DZ'], tuple(g['U_PL']), tuple(g['L_PL'])
        NAC_X, NAC_FMID, HUB, MED_PF, NAC_XR = g['NAC_X'], g['NAC_FMID'], tuple(g['HUB']), g['MED_PF'], tuple(g['NAC_XR'])
        PROP_S = g.get('PROP_S', 1)
    if '--no-outer' in sys.argv:          # stock twin (AC-47 / A47): propellers only
        sys.argv.remove('--no-outer'); NO_OUTER = True
    if '--props' in sys.argv:
        sys.argv.remove('--props')
        from b17_props import Props
        PROPS = Props(globals().get('PROP_S', 1))
    main()
