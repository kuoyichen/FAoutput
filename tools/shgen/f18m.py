"""F18M: F/A-18E in a Top Gun: Maverick style livery, made from the upgraded F18E (Kuoyi 2026-11-29).

Grey base kept.  Black upper fuselage from just behind the radome along the canopy rails and spine to the fins,
lower edge on the fuselage chine, with a thin light-blue pinstripe along that edge.  Fins black with two light-blue
stripes parallel to the leading edge and a red/white/blue roundel.  "00" on each nose side.  Fuel tank black.
SH/PIC/PT only, FA.EXE untouched.

    python3 f18m.py F18E.SH _F18E.PIC F18E.PT out_dir [suffix]

Method (as the F-14 liveries, see skill notes):
  * black textured faces: UVs re-pointed into a small canvas (rows 0..STRIPE-1 light blue, the rest black) and lighting
    bit 0x20 cleared (lit black shows grey in game).  A face with an edge on the chine gets v = D * distance from that
    edge, so the pinstripe is exactly the first STRIPE/D ft above the chine.
  * black untextured faces: col 160, flags & ~0x22 | 0x01 (flat, unlit).  Untextured stripe faces are copied into a
    called block (12 00 rel / 38 rel over the old face) as textured faces, inserted before the CODE signature.
  * fins: their shared texture rect is repainted; the right fin's decal is re-pointed at a transparent texel.
"""
import sys, os, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections, parse_face, insert_blocks

BLACK, BLUE, LBLUE, RED, WHITE = 160, 170, 168, 161, 47
CANVAS = (170, 0, 6, 34)          # u0, v0, width, height: free texels (no face uses them, all 255) in rows < 256
D = 5.0                           # canvas texels per ft across the band
STRIPE = 3                        # pinstripe rows (0.6 ft)
CLEAR = (180, 0)                  # a transparent texel for the fin decal
# chine line in side view (fwd, up): the black band's lower edge
CHINE = [(98, 1), (82, 3), (67, 6), (33, 6), (8, 5), (-40, 6)]
FUS_X = 6.5                       # fuselage half width (keeps the LEX tops grey)
NUM = dict(face=0x23A5, fwd=(72.5, 78.5), up=(-0.6, 2.4))     # "00" on the nose side
FIN_STRIPES = [(6.5, 8.0), (9.5, 11.0)]                       # ft behind the fin leading edge
ROUNDEL = dict(t=0.46, off=3.2, r=3.0)                         # fin height fraction, ft behind LE, radius


# ------------------------------------------------------------------ SH walk (all faces, with C4 transforms)
def rot(v, a, b, c):
    import math
    x, y, z = v
    for ang, (i, j) in ((c, (0, 1)), (a, (1, 2)), (b, (0, 2))):
        if not ang: continue
        t = ang * math.pi / 32768; cs, sn = math.cos(t), math.sin(t)
        p = [x, y, z]; p[i], p[j] = p[i]*cs - p[j]*sn, p[i]*sn + p[j]*cs; x, y, z = p
    return (x, y, z)


def walk(c, eye):
    from sh_paint import rot as prot
    h = lambda p: struct.unpack_from('<h', c, p)[0]
    vt, out = {}, {}

    def exe(p, tf, eye, depth=0):
        if depth > 80: return
        for _ in range(40000):
            op = c[p]
            if op == 0 and c[p+1] == 0: return
            if op == 0x1E: return
            if op == 0x82 and c[p+1] == 0:
                n, t = struct.unpack_from('<HH', c, p+2)
                for i in range(n):
                    x, f, u = struct.unpack_from('<hhh', c, p+6+6*i); vt[t//8+i] = tf((x, u, f))
                p += 6+6*n
            elif op == 0xFC:
                f = parse_face(c, p)
                P = [vt.get(i) for i in f['idx']]
                if None not in P and p not in out: out[p] = np.array(P, float)
                p = f['end']
            elif op == 0xF6: p += 7
            elif op in (0xD0, 0xE0) and c[p+1] == 0: p += 4
            elif op == 0x40 and c[p+1] == 0: p = p+3+h(p+3)
            elif op == 0x06 and c[p+1] == 0:
                exe(p+16+h(p+14), tf, eye, depth+1); exe(p+18+h(p+16), tf, eye, depth+1); p += 18
            elif op in (0x0C, 0x0E, 0x10) and c[p+1] == 0:
                exe(p+12+h(p+10), tf, eye, depth+1); exe(p+14+h(p+12), tf, eye, depth+1); p += 14
            elif op == 0x6C and c[p+1] == 0:
                exe(p+8+h(p+6), tf, eye, depth+1); exe(p+10+h(p+8), tf, eye, depth+1); p += 10
            elif op == 0x12 and c[p+1] == 0: exe(p+4+h(p+2), tf, eye, depth+1); p += 4
            elif op == 0x38: p = p+3+h(p+1)
            elif op == 0x48 and c[p+1] == 0: p = p+4+h(p+2)
            elif op == 0xC4 and c[p+1] == 0:
                pos = struct.unpack_from('<3h', c, p+2); ang = struct.unpack_from('<3h', c, p+8); tgt = p+16+h(p+14)
                ptf = (lambda pos, ang, tf: lambda v: tf(tuple(pos[j]+r for j, r in enumerate(prot(v, *ang)))))(pos, ang, tf)
                exe(tgt, ptf, eye, depth+1); p += 16
            elif op == 0xF0 and c[p+1] == 0:
                if c[p+2] == 0x68 and c[p+7] == 0xE8:          # store stub -> default kind list
                    imm = struct.unpack_from('<I', c, p+3)[0]; kd = (imm >> 16) & 0xff
                    if imm >> 24: kd = 1
                    tb = p+12; exe(tb+h(tb+2*kd), tf, eye, depth+1); return
                r = None
                for q in range(p+2, p+300):
                    if c[q] == 0x68:
                        v = struct.unpack_from('<I', c, q+1)[0]-0x1000
                        if 0 < v < len(c): r = v; break
                if r is None: return
                p = r
            else: return
    exe(c.find(b'\xe2\x00', 0x40)+16, lambda v: v, eye)
    return out


def static_faces(c, known):
    """faces only reached through x86 blocks (the left fin): 82 blocks followed by FC runs, local coordinates"""
    out, p = {}, 0x80
    while p < len(c)-6:
        if c[p] == 0x82 and c[p+1] == 0:
            n, t = struct.unpack_from('<HH', c, p+2)
            if 0 < n < 300 and t % 8 == 0:
                vt = {t//8+i: np.array(struct.unpack_from('<hhh', c, p+6+6*i), float)[[0, 2, 1]] for i in range(n)}
                q = p+6+6*n
                while q < len(c) and c[q] == 0xFC:
                    f = parse_face(c, q)
                    if not f: break
                    if q not in known and all(i in vt for i in f['idx']): out[q] = np.array([vt[i] for i in f['idx']])
                    q = f['end']
                p = q; continue
        p += 1
    return out


def faces(c):
    allf = walk(c, None)
    allf.update(static_faces(c, allf))
    db = {}
    for p, P in allf.items():
        f = parse_face(c, p); n = np.zeros(3)
        for k in range(1, len(P)-1): n += np.cross(P[k]-P[0], P[k+1]-P[0])
        ln = np.linalg.norm(n)
        f.update(P=P, nv=n/ln if ln else n, m=P.mean(0)); db[p] = f
    return db


# ------------------------------------------------------------------ PIC
def pic_load(path):
    pb = bytearray(open(path, 'rb').read()); w, hh = struct.unpack_from('<II', pb, 2); rt = struct.unpack_from('<I', pb, 0x22)[0]
    offs = [struct.unpack_from('<I', pb, rt+4*r)[0] for r in range(hh)]
    tex = np.zeros((hh, w), np.uint8)
    for r in range(hh): tex[hh-1-r] = np.frombuffer(bytes(pb[offs[r]:offs[r]+w]), np.uint8)
    return pb, offs, tex


def pic_save(pb, offs, tex, path):
    hh, w = tex.shape
    for r in range(hh): pb[offs[r]:offs[r]+w] = tex[hh-1-r].tobytes()
    open(path, 'wb').write(pb)


def owners_mask(f, shape):
    from PIL import Image, ImageDraw
    im = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([tuple(map(float, x)) for x in f['uv']], fill=1, outline=1)
    return np.array(im).astype(bool)


def texel_world(f, u, v):
    """world point of texel centre (u+.5, v+.5) on face f (affine fit uv -> xyz over the face's vertices)"""
    UV = np.array(f['uv'], float); A = np.c_[UV, np.ones(len(UV))]
    M, *_ = np.linalg.lstsq(A, f['P'], rcond=None)
    return np.c_[np.asarray(u)+.5, np.asarray(v)+.5, np.ones(np.size(u))] @ M


# ------------------------------------------------------------------ geometry rules
def chine(fwd):
    xs = [p[0] for p in CHINE][::-1]; ys = [p[1] for p in CHINE][::-1]
    return np.interp(fwd, xs, ys)


def is_black(f):
    P = f['P']
    if f['col'] & 0xff == 0 or f['col'] & 0xff == 159: return False          # canopy glass / anti-glare
    if (np.abs(P[:, 0]) > FUS_X).any(): return False
    if abs(f['nv'][1]) > .5 and f['m'][2] < -25 and P[:, 1].max() > 12: return True   # dorsal speed brake (both sides)
    if P[:, 2].max() > 98.5 or P[:, 2].min() < -46.5: return False
    return bool((P[:, 1] >= chine(P[:, 2]) - 0.3).all())


def chine_edge(f):
    P = f['P']; on = np.abs(P[:, 1] - chine(P[:, 2])) <= 0.3
    k = len(P)
    ed = [(i, (i+1) % k) for i in range(k) if on[i] and on[(i+1) % k]]
    return ed[0] if len(ed) == 1 else None


def dist_to_line(P, a, b):
    d = (b-a)/np.linalg.norm(b-a)
    r = P-a
    return np.linalg.norm(r - np.outer(r @ d, d), axis=1)


# ------------------------------------------------------------------ build
def build(d, pt_text, pic, out_dir, suffix=''):
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro']+code['vs']])
    tail = bytes(c).find(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1]))
    db = faces(bytes(c))
    pb, offs, tex = pic
    u0, v0, cw, chh = CANVAS
    used = np.zeros(tex.shape, bool)
    for f in db.values():
        if f['uv']: used |= owners_mask(f, tex.shape)
    assert not used[v0:v0+chh, u0:u0+cw].any() and (tex[v0:v0+chh, u0:u0+cw] == 255).all(), 'canvas not free'
    assert not used[CLEAR[1], CLEAR[0]] and tex[CLEAR[1], CLEAR[0]] == 255
    tex[v0:v0+STRIPE, u0:u0+cw] = LBLUE; tex[v0+STRIPE:v0+chh, u0:u0+cw] = BLACK
    um = u0 + cw//2

    def canvas_uv(f, edge, tank=False):
        if edge is None: return [(um, v0+chh-4)] * f['n']
        a, b = f['P'][edge[0]], f['P'][edge[1]]
        dd = dist_to_line(f['P'], a, b)
        dens = D * (0.75 if tank else 1)          # tank: integer vertices, keep the stripe a little wider
        return [(um, int(min(v0+chh-1, round(v0+dens*x)))) for x in dd]

    def put_uv(p, f, uv):
        q = f['end'] - f['n']*(2 if f['fl'] & 0x100 else 4)
        for i, (u, v) in enumerate(uv):
            if f['fl'] & 0x100: c[q+2*i], c[q+2*i+1] = u, v
            else: struct.pack_into('<HH', c, q+4*i, u, v)

    blocks = bytearray(); patches = []
    def to_textured(p, f, uv, col=BLACK):
        nonlocal blocks
        nfl = (f['fl'] | 0x18C) & ~0x21 & ~0x400 if max(f['idx']) < 256 else (f['fl'] | 0x18C) & ~0x21
        face = bytearray(b'\xFC') + struct.pack('<HH', nfl, (f['col'] & 0xff00) | col) + f['head'][4:]
        face += bytes([f['n']]) + (bytes(f['idx']) if not nfl & 0x400 else b''.join(struct.pack('<H', i) for i in f['idx']))
        face += b''.join(bytes(t) for t in uv) + b'\x00\x00'
        patches.append((p, f['end'], len(blocks))); blocks += face

    stats = dict(black_tex=0, black_flat=0, stripe=0, stripe_below=0)
    below = []                                  # chine edges of untextured black faces: stripe goes on the face below
    for p, f in sorted(db.items()):
        if not is_black(f): continue
        ed = chine_edge(f)
        if f['uv']:
            put_uv(p, f, canvas_uv(f, ed)); struct.pack_into('<H', c, p+1, f['fl'] & ~0x20)
            stats['black_tex'] += 1; stats['stripe'] += ed is not None
        else:
            struct.pack_into('<HH', c, p+1, (f['fl'] & ~0x22) | 0x01, (f['col'] & 0xff00) | BLACK); stats['black_flat'] += 1
            if ed is not None: below.append((f['P'][ed[0]], f['P'][ed[1]]))
    stats['stripe_below'] = paint_below(tex, db, below)

    # ---- fuel tank (the tank480 part, shared by every tank station): flat black.  It is only ~5 units across with
    # integer vertices, too coarse for a clean pinstripe, so it stays plain black.
    tank = tank_faces(db)
    for p in tank:
        f = db[p]; struct.pack_into('<HH', c, p+1, (f['fl'] & ~0x22) | 0x01, (f['col'] & 0xff00) | BLACK)
    stats['tank'] = len(tank)

    # ---- fins
    fins = [p for p, f in db.items() if f['uv'] and f['uv'][0] in FIN_UV and len(f['uv']) == 4 and abs(f['nv'][0]) > .8]
    for p in fins: struct.pack_into('<H', c, p+1, db[p]['fl'] & ~0x20)
    paint_fin(tex, db[fins[0]])
    for p, f in db.items():                     # the right fin's decal
        if f['uv'] and f['col'] & 0xff == 0 and abs(f['nv'][0]) > .8 and f['m'][1] > 8 and f['m'][2] < -20:
            put_uv(p, f, [CLEAR]*f['n']); stats['decal'] = hex(p)
    stats['fins'] = [hex(p) for p in fins]

    # ---- "00"
    paint_number(tex, db)

    # ---- PIC name
    for old, new in ((b'_F18E.PIC', b'_F18M.PIC'), (b'_f18e.PIC', b'_f18m.PIC'), (b'_f18e.pic', b'_f18m.pic'), (b'_F18E.pic', b'_F18M.pic')):
        c[:] = bytes(c).replace(old, new)
    assert b'18e.pic' not in bytes(c).lower()

    # ---- patches + blocks
    for p, end, off in patches:
        start = tail + off
        patch = b'\x12\x00' + struct.pack('<h', start - (p+4)) + b'\x38' + struct.pack('<h', end - (p+7))
        c[p:p+7] = patch
    d2 = bytearray(d); d2[code['ro']:code['ro']+code['vs']] = c
    out = insert_blocks(d2, pe, secs, code, bytearray(c), tail, bytes(blocks)) if blocks else d2
    assert len(out) < 65536, len(out)
    stats['size'] = len(out); stats['blocks'] = len(blocks)

    name = 'F18M' + suffix
    open(os.path.join(out_dir, name + '.SH'), 'wb').write(out)
    pic_save(pb, offs, tex, os.path.join(out_dir, '_' + name + '.PIC'))
    open(os.path.join(out_dir, name + '.PT'), 'wb').write(make_pt(pt_text))
    return stats


TANK_AXIS = None
FIN_UV = {(110, 361), (162, 361), (167, 438), (147, 438)}


def paint_below(tex, db, edges):
    """pinstripe on the grey textured face under a chine edge whose black face has no texture (world-space paint)"""
    W = STRIPE / D
    E = [(np.abs(a) * [1, 1, 1], np.abs(b) * [1, 1, 1]) for a, b in edges]
    E = [(np.array([abs(a[0]), a[1], a[2]]), np.array([abs(b[0]), b[1], b[2]])) for a, b in edges]

    def inband(w):
        w = np.array([abs(w[0]), w[1], w[2]])
        for a, b in E:
            d = b - a; L = np.linalg.norm(d); d = d / L
            s = (w - a) @ d
            if -0.2 <= s <= L + 0.2 and np.linalg.norm(w - a - s*d) <= W and w[1] <= chine(w[2]) + 0.05: return True
        return False
    tex_faces = {p: f for p, f in db.items() if f['uv'] and not is_black(f)}
    masks = {p: owners_mask(f, tex.shape) for p, f in tex_faces.items()}
    cand = []
    for p, f in tex_faces.items():
        V = np.c_[np.abs(f['P'][:, 0]), f['P'][:, 1:]]
        hits = sum(any(np.linalg.norm(V[i] - x) < .3 for a, b in E for x in (a, b)) for i in range(len(V)))
        if hits >= 2: cand.append(p)
    n = 0
    for p in cand:
        vs, us = np.nonzero(masks[p])
        for u, v, w in zip(us, vs, texel_world(tex_faces[p], us, vs)):
            if not inband(w): continue
            ok = all(inband(texel_world(tex_faces[q], [u], [v])[0]) for q in masks if masks[q][v, u])
            if ok: tex[v, u] = LBLUE; n += 1
    return n


def tank_faces(db):
    global TANK_AXIS
    ps = sorted(p for p, f in db.items() if f['col'] & 0xff == 150 and f['fl'] == 0x661)
    runs, cur = [], [ps[0]]
    for p in ps[1:]:
        if p - cur[-1] < 60: cur.append(p)
        else: runs.append(cur); cur = [p]
    runs.append(cur)
    run = max(runs, key=len)
    assert len(run) > 40
    P = np.vstack([db[p]['P'] for p in run])
    TANK_AXIS = (P.min(0) + P.max(0)) / 2
    return run


def paint_fin(tex, f):
    """black fin, two light-blue stripes parallel to the leading edge, roundel"""
    UV = np.array(f['uv'], float); P = f['P']
    # fin outline from the face: root (up min) LE/TE, tip LE/TE
    up0, up1 = P[:, 1].min(), P[:, 1].max()
    root = P[P[:, 1] == up0]; tip = P[P[:, 1] == up1]
    rLE, rTE = root[:, 2].max(), root[:, 2].min(); tLE, tTE = tip[:, 2].max(), tip[:, 2].min()
    vr = [uv[1] for uv, q in zip(f['uv'], P) if q[1] == up0][0]; vt = [uv[1] for uv, q in zip(f['uv'], P) if q[1] == up1][0]
    uvof = {(q[1], q[2]): uv for uv, q in zip(f['uv'], P)}
    uLEr, uTEr, uLEt, uTEt = uvof[(up0, rLE)][0], uvof[(up0, rTE)][0], uvof[(up1, tLE)][0], uvof[(up1, tTE)][0]
    span = up1 - up0
    for v in range(min(vr, vt), max(vr, vt)+1):
        t = (v + .5 - vr) / (vt - vr)
        uL = uLEr + t*(uLEt - uLEr); uT = uTEr + t*(uTEt - uTEr)
        LE = rLE + t*(tLE - rLE); TE = rTE + t*(tTE - rTE)
        for u in range(int(np.floor(min(uL, uT)))-1, int(np.ceil(max(uL, uT)))+2):
            cf = (u + .5 - uL) / (uT - uL)
            if not -0.06 <= cf <= 1.06: continue
            fwd = LE + cf*(TE - LE); off = LE - fwd            # ft behind the leading edge
            col = BLACK
            for a, b in FIN_STRIPES:
                if a <= off <= b: col = LBLUE
            # roundel (in ft; vertical ft from t)
            dy = (t - ROUNDEL['t']) * span; dx = off - ROUNDEL['off']
            rr = np.hypot(dx, dy)
            R = ROUNDEL['r']
            if rr <= R:
                col = WHITE if rr > R*.82 else (BLUE if rr > R*.52 else (RED if rr > R*.18 else WHITE))
            tex[v, u] = col


# 5x7 digit "0"
ZERO = ["01110", "10001", "10011", "10101", "11001", "10001", "01110"]


def paint_number(tex, db):
    f = db[NUM['face']]
    m = owners_mask(f, tex.shape)
    vs, us = np.nonzero(m)
    W = texel_world(f, us, vs)
    f0, f1 = NUM['fwd']; a0, a1 = NUM['up']
    gap = 0.15
    cw = (f1 - f0 - gap) / 2
    for (u, v), w in zip(zip(us, vs), W):
        fwd, up = w[2], w[1]
        if not (f0 <= fwd <= f1 and a0 <= up <= a1): continue
        # which digit, local coords
        x = fwd - f0
        if x <= cw: lx = x / cw
        elif x >= cw + gap: lx = (x - cw - gap) / cw
        else: continue
        lx = 1 - lx                     # fwd grows to the nose: on the left side text reads nose->tail mirrored, "0" is symmetric
        ly = (a1 - up) / (a1 - a0)
        gx, gy = min(4, int(lx*5)), min(6, int(ly*7))
        if ZERO[gy][gx] == '1': tex[v, u] = BLACK


def make_pt(t):
    for a, b in ((b'string "F/A-18E"', b'string "F/A-18E TG"'), (b'string "F/A-18E Super Hornet"', b'string "F/A-18E Maverick"'),
                 (b'string "F18E.PT"', b'string "F18M.PT"'), (b'string "f18e.SH"', b'string "f18m.SH"')):
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    return t


if __name__ == '__main__':
    sh, picp, ptp, out_dir = sys.argv[1:5]
    suffix = sys.argv[5] if len(sys.argv) > 5 else ''
    st = build(open(sh, 'rb').read(), open(ptp, 'rb').read(), pic_load(picp), out_dir, suffix)
    for k, v in st.items(): print(k, v)
