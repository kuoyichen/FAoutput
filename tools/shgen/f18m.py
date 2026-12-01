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
from sh_subdivide import pe_sections, parse_face

BLACK, BLUE, LBLUE, RED, WHITE = 160, 170, 168, 161, 47
CANVAS = (187, 0, 3, 80)          # u0, v0, width, height: free texels (no face uses them, all 255) in rows < 256
EDGE_ROW = 40                     # canvas row of the black edge: rows above it (smaller v) transparent = face grey,
D = 5.0                           # then STRIPE rows light blue, then black.  D canvas texels per ft across the band
STRIPE = 3                        # pinstripe rows (0.6 ft)
FULL_ROW = 70                     # an all-black canvas row
TANK_CANVAS = (207, 0, 3, 40)     # tank: v = centre + TD * (up - axis); light-blue rows at |up - axis| in TANK_STRIPES
TD = 6.0
TANK_STRIPES = (0.45, 0.95)
# black band lower edge in side view (fwd, up).  v2 (Kuoyi 2026-12-01): on the nose it runs almost level from the
# windscreen base to the radome joint (grey below), aft of the cockpit it follows the fuselage chine
CHINE = [(98, 5), (67, 6), (33, 6), (8, 5), (-40, 6)]   # v4: one straight line from the body stripe to the radome
# dead CODE spans (remove_dead/tools/shcompact.py plan on F18E: unreachable, not touched by any x86 run) that hold
# the called blocks of faces made textured
HOLES = [(0x3B5B, 0x3C08), (0x3C94, 0x3D41), (0x427C, 0x436A), (0xC00A, 0xCA7A)]
FUS_X = 6.5                       # fuselage half width (keeps the LEX tops grey)
NUM = dict(face=0x23A5, fwd=(72.5, 78.5), up=(-0.6, 2.4))     # "00" on the nose side
FIN_STRIPES = [(6.5, 8.0), (9.5, 11.0)]                       # ft behind the fin leading edge
ROUNDEL = dict(t=0.46, r=3.0)        # fin height fraction, radius; centred on the chord there (v3, Kuoyi: middle of the fin)
# nose (v3, Kuoyi top-view ref): seen from above the black ends in a round arc just behind the radome joint (fwd 98),
# outlined by the pinstripe.  Black if fwd <= ARC_C + ARC_R * sqrt(1 - (|x|/ARC_W)^2).
ARC_C, ARC_R, ARC_W = 92.0, 5.5, 3.3
NOSE_CANVAS = {'mid': (58, 0, 64, 16), 'side': (93, 115, 50, 24)}   # free texel rects (u0, v0, w, h)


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


def fus_face(f):
    """fuselage face that the black band rule looks at"""
    P = f['P']
    if f['col'] & 0xff == 0 or f['col'] & 0xff == 159: return False          # canopy glass / anti-glare
    if (np.abs(P[:, 0]) > FUS_X).any(): return False
    if speed_brake(f): return False
    return not (P[:, 2].max() > 98.5 or P[:, 2].min() < -46.5)


def speed_brake(f):
    P = f['P']
    return (np.abs(P[:, 0]) <= FUS_X).all() and abs(f['nv'][1]) > .5 and f['m'][2] < -25 and P[:, 1].max() > 12


def is_black(f):
    if speed_brake(f): return True
    if not fus_face(f): return False
    P = f['P']
    return bool((P[:, 1] >= chine(P[:, 2]) - 0.3).all() and not (P[:, 1] <= chine(P[:, 2]) + 0.3).all())


def above_untextured(db, f, ed):
    """no textured black face stands on edge ed of grey face f (then nobody else draws the stripe there)"""
    a, b = f['P'][ed[0]], f['P'][ed[1]]
    for g in db.values():
        if g is f or not g['uv'] or not is_black(g): continue
        if any(np.linalg.norm(q - a) < .01 for q in g['P']) and any(np.linalg.norm(q - b) < .01 for q in g['P']):
            return False
    return True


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
    for (cu, cv, cww, chh2) in (CANVAS, TANK_CANVAS):
        assert not used[cv:cv+chh2, cu:cu+cww].any() and (tex[cv:cv+chh2, cu:cu+cww] == 255).all(), 'canvas not free'
    G = v0 + EDGE_ROW
    tex[G:G+STRIPE, u0:u0+cw] = LBLUE; tex[G+STRIPE:v0+chh, u0:u0+cw] = BLACK
    um = u0 + cw//2

    def hgrad(f):
        """h = up - edge(fwd) on the face: values at the vertices and the size of its in-plane gradient"""
        P = f['P']; fw = P[:, 2]
        xs = [q[0] for q in CHINE]
        seg = [i for i in range(len(xs)-1) if xs[i+1] - .01 <= fw.min() and fw.max() <= xs[i] + .01]
        assert seg, ('face spans an edge corner', f['o'])
        (fa, ua), (fb, ub) = CHINE[seg[0]], CHINE[seg[0]+1]
        b = (ua - ub) / (fa - fb)
        h = P[:, 1] - (ub + b*(fw - fb))
        gv = np.array([0, 1, -b]); n = f['nv']; gp = gv - (gv @ n) * n
        return h, np.linalg.norm(gp)

    def canvas_uv(f, mode, edge=None):
        if mode == 'full': return [(um, v0+FULL_ROW)] * f['n']
        if mode == 'edge':                            # black face standing on the edge: stripe along that edge
            dd = dist_to_line(f['P'], f['P'][edge[0]], f['P'][edge[1]])
            v = [G + D*x for x in dd]
            if max(v) >= v0+chh: return canvas_uv(f, 'full')     # a long face (nose tip front): no stripe
        else:                                         # 'cross': the edge runs through the face; 'top': grey face
            h, g = hgrad(f)                           # under the edge, stripe on its top STRIPE rows
            v = [G + D*x/g + (STRIPE if mode == 'top' else 0) for x in h]
        assert all(v0 <= round(x) < v0+chh for x in v), (hex(f['o']), v)
        return [(um, int(round(x))) for x in v]

    def put_uv(p, f, uv):
        q = f['end'] - f['n']*(2 if f['fl'] & 0x100 else 4)
        for i, (u, v) in enumerate(uv):
            if f['fl'] & 0x100: c[q+2*i], c[q+2*i+1] = u, v
            else: struct.pack_into('<HH', c, q+4*i, u, v)

    holes = [list(hh) for hh in HOLES]
    def to_textured(p, f, uv, col, lit):
        """untextured face -> textured copy in a dead hole, called with 12 00 rel + 38 over the old face"""
        nfl = (f['fl'] | 0x18C) & ~0x01
        if not lit: nfl &= ~0x20
        if max(f['idx']) < 256: nfl &= ~0x400
        face = bytearray(b'\xFC') + struct.pack('<HH', nfl, (f['col'] & 0xff00) | col) + f['head'][4:]
        face += bytes([f['n']]) + (bytes(f['idx']) if not nfl & 0x400 else b''.join(struct.pack('<H', i) for i in f['idx']))
        face += b''.join(bytes(t) for t in uv) + b'\x00\x00'
        for hh in holes:
            at = hh[0]
            if hh[1] - at >= len(face) and abs(at - (p+4)) < 32000:
                c[at:at+len(face)] = face; hh[0] += len(face)
                c[p:p+7] = b'\x12\x00' + struct.pack('<h', at - (p+4)) + b'\x38' + struct.pack('<h', f['end'] - (p+7))
                return
        raise SystemExit('no dead hole in reach of %#x' % p)

    stats = dict(black_tex=0, black_flat=0, edge=0, cross=0, top=0, stripe_below=0)
    below = []                                  # edges of untextured black faces: stripe goes on the face below
    for p, f in sorted(db.items()):
        if not fus_face(f): continue
        P = f['P']; h = P[:, 1] - chine(P[:, 2])
        if (h <= 0.3).all():                    # grey: under an untextured black edge it carries the stripe
            ed = chine_edge(f)
            if ed is not None and not f['uv'] and P[:, 2].min() >= 60 and above_untextured(db, f, ed):
                to_textured(p, f, canvas_uv(f, 'top'), f['col'] & 0xff, True); stats['top'] += 1
            continue
        if (h >= -0.3).all():
            ed = chine_edge(f)
            if f['uv']:
                put_uv(p, f, canvas_uv(f, 'edge' if ed else 'full', ed)); struct.pack_into('<H', c, p+1, f['fl'] & ~0x20)
                stats['black_tex'] += 1; stats['edge'] += ed is not None
            else:
                struct.pack_into('<HH', c, p+1, (f['fl'] & ~0x22) | 0x01, (f['col'] & 0xff00) | BLACK); stats['black_flat'] += 1
                if ed is not None: below.append((P[ed[0]], P[ed[1]]))
            continue
        if not f['uv']:                         # untextured face across the edge: textured copy in a dead hole
            to_textured(p, f, canvas_uv(f, 'cross'), f['col'] & 0xff, False); stats['cross'] += 1; continue
        put_uv(p, f, canvas_uv(f, 'cross')); struct.pack_into('<H', c, p+1, f['fl'] & ~0x20); stats['cross'] += 1
    for p, f in db.items():                     # dorsal speed brake (both sides)
        if speed_brake(f):
            if f['uv']: put_uv(p, f, canvas_uv(f, 'full')); struct.pack_into('<H', c, p+1, f['fl'] & ~0x20)
            else: struct.pack_into('<HH', c, p+1, (f['fl'] & ~0x22) | 0x01, (f['col'] & 0xff00) | BLACK)
    stats['stripe_below'] = paint_below(tex, db, below)

    # ---- nose tip: 2D canvases (top projection: u ~ fwd, v ~ |x|) so the rounded front and the side line are both exact
    nose = [p for p, f in db.items() if f['uv'] and fus_face(f) and f['P'][:, 2].min() >= 81.9 and f['P'][:, 2].max() <= 98.1
            and (np.abs(f['P'][:, 0]) <= 4.5).all() and (f['P'][:, 1] - chine(f['P'][:, 2]) > 0.3).any()]
    painted = set()
    for p in sorted(nose):
        f = db[p]; P = f['P']; mid = P[:, 0].min() < -.5 and P[:, 0].max() > .5
        key = 'mid' if mid else 'side'
        cu, cv, cw2, ch2 = NOSE_CANVAS[key]
        xa = (lambda x: x + 2.0) if mid else (lambda x: np.abs(x) - 1.0)     # mid -2..2, side |x| 1..4
        xr = 4.0 if mid else 3.0
        su, sv = (cw2 - 1) / 16.0, (ch2 - 1) / xr
        uv = [(int(round(cu + (q[2] - 82) * su)), int(round(cv + xa(q[0]) * sv))) for q in P]
        put_uv(p, f, uv); struct.pack_into('<H', c, p+1, f['fl'] & ~0x20)
        if key in painted: continue
        painted.add(key)
        # plane of this face: up = a*|x| + b*fwd + e  (mirror side faces share it through |x|)
        A = np.c_[np.abs(P[:, 0]) if not mid else P[:, 0], P[:, 2], np.ones(len(P))]
        coef, *_ = np.linalg.lstsq(A, P[:, 1], rcond=None)
        Jm = np.array([[1, 0], [coef[0], coef[1]], [0, 1]]); Minv = np.linalg.inv(Jm.T @ Jm)
        for v in range(cv, cv + ch2):
            for u in range(cu, cu + cw2):
                fwd = 82 + (u + .5 - cu) / su; xx = (v + .5 - cv) / sv
                ax = abs(xx - 2.0) if mid else xx + 1.0
                xs = xx - 2.0 if mid else ax
                up = coef[0]*xs + coef[1]*fwd + coef[2]
                eps = .01; Lp = (chine(fwd + eps) - chine(fwd - eps)) / (2*eps)
                gr = np.array([coef[0], coef[1] - Lp])
                ds = (up - chine(fwd)) / np.sqrt(gr @ Minv @ gr)         # in-plane distance above the side line
                if fwd <= ARC_C: da = 99.0                               # behind the arc: only the side line
                elif ax >= ARC_W: da = -1
                else:
                    fa = ARC_C + ARC_R*np.sqrt(1 - (ax/ARC_W)**2)
                    slope = ARC_R*(ax/ARC_W**2)/max(np.sqrt(1 - (ax/ARC_W)**2), 1e-3)
                    da = (fa - fwd) / np.hypot(1, slope)
                dd = min(ds, da)
                tex[v, u] = 255 if dd < 0 else (LBLUE if dd < STRIPE / D else BLACK)
        stats.setdefault('nose2d', []).append(key)
    stats['nose_faces'] = [hex(p) for p in sorted(nose)]

    # ---- fuel tank (the tank480 part, shared by every tank station): black, two level light-blue stripes on each
    # side.  The faces that reach the stripe heights become textured (v = up above the tank axis), the rest flat black.
    tank = tank_faces(db)
    tu, tv, tw, th = TANK_CANVAS; tc = tv + th//2
    for v in range(tv, tv+th):
        dz = abs(v + .5 - tc) / TD
        tex[v, tu:tu+tw] = LBLUE if TANK_STRIPES[0] <= dz <= TANK_STRIPES[1] else BLACK
    for p in tank:
        f = db[p]; dz = f['P'][:, 1] - TANK_AXIS[1]
        if dz.max() >= -TANK_STRIPES[1] and dz.min() <= TANK_STRIPES[1] and (dz.max() > -TANK_STRIPES[0] or dz.min() < TANK_STRIPES[0]) \
                and (dz.max() - dz.min()) > .2 and len(set(map(tuple, f['P']))) >= 3:
            to_textured(p, f, [(tu+1, int(round(tc + TD*z))) for z in dz], BLACK, False); stats['tank_tex'] = stats.get('tank_tex', 0) + 1
        else:
            struct.pack_into('<HH', c, p+1, (f['fl'] & ~0x22) | 0x01, (f['col'] & 0xff00) | BLACK)
    stats['tank'] = len(tank)

    # ---- fins
    fins = [p for p, f in db.items() if f['uv'] and f['uv'][0] in FIN_UV and len(f['uv']) == 4 and abs(f['nv'][0]) > .8]
    for p in fins: struct.pack_into('<H', c, p+1, db[p]['fl'] & ~0x20)
    paint_fin(tex, db[fins[0]])
    # squadron insignia on the fins (E0 slot 1 right fin, slot 0 left fin, a face drawn with FA's insignia texture):
    # the face is skipped with 38 rel
    stats['decal'] = []
    for p in range(0x80, len(c) - 8):
        if c[p] == 0xE0 and c[p+1] == 0 and c[p+2] in (0, 1) and c[p+3] == 0 and c[p+4] == 0xFC:
            f = parse_face(c, p+4)
            if f and f['uv'] and f['col'] & 0xff == 0:
                c[p+4:p+7] = b'\x38' + struct.pack('<h', f['end'] - (p+7)); stats['decal'].append(hex(p+4))
    assert len(stats['decal']) == 2, stats['decal']
    stats['fins'] = [hex(p) for p in fins]

    # ---- "00"
    paint_number(tex, db)

    # ---- PIC name
    for old, new in ((b'_F18E.PIC', b'_F18M.PIC'), (b'_f18e.PIC', b'_f18m.PIC'), (b'_f18e.pic', b'_f18m.pic'), (b'_F18E.pic', b'_F18M.pic')):
        c[:] = bytes(c).replace(old, new)
    assert b'18e.pic' not in bytes(c).lower()

    out = bytearray(d); out[code['ro']:code['ro']+code['vs']] = c
    stats['size'] = len(out); stats['holes_left'] = [(hex(a), b-a) for a, b in holes]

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
            t0 = ROUNDEL['t']; chord0 = (rLE - rTE) + t0*((tLE - tTE) - (rLE - rTE))
            dy = (t - t0) * span; dx = off - chord0/2
            rr = np.hypot(dx, dy)
            R = ROUNDEL['r']
            if rr <= R + .45: col = BLACK                    # black ring keeps it apart from the stripes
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
