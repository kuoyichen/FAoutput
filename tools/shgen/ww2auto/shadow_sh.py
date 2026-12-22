"""shadow_sh.py MAIN.SH OUT_S.SH [--png preview.png] [--shift N]: build an FA shadow shape (NAME_S.SH) from an aircraft SH.

Kuoyi 2026-12-11: every ww2auto plane gets its own shadow instead of a borrowed stock one (f26_s / atl_s / kin_s).
Stock shadow SH layout (KIN_S.SH, decoded 2026-12-11; no relocations, scale shift 8 like the aircraft):
  CODE+0  ff ff 00 00 | u16 radius (~1.58 x the planform radius) | u16 shift | u32 2*X | u16 2*Y | F2 00 rel16 -> trailer
  CODE+12 42 00 "name_s.asm\0" | 7a 00 cx cy cz (bbox centre, x fwd up) 00 00 78 00 00 00 X 00 00 00 Y 00 00 00 b8 00 01 00
          (X, Y = 1.6 x the half span / half length)
  82 00 n 0000 + n x (x, fwd, up) i16   one vertex buffer, flat at up = 0
  FC 41 02 06 01 + normal (0, 32765, 0) (x, up, fwd) + point 3 x i8 + u8 count + u8 indices   (colour 6, clockwise from above)
  b8 00 00 00 1e 1e 00 | trailer: 00 u16 r 00 xmin xmax zmin zmax ymin ymax 00 00 | 01 02 03 02 01 02 03 02 01
The planform = union of the aircraft's faces seen from straight above and below in flight (gear up, sh_flow), simplified,
split into convex pieces (constrained Delaunay + Hertel-Mehlhorn merge)."""
import sys, os, json, struct, math, subprocess, tempfile
import numpy as np
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely import constrained_delaunay_triangles
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
sys.path[:0] = [os.path.join(HERE, '..', 'shuttle'), os.path.join(HERE, '..')]
from sh_subdivide import pe_sections

TEMPLATE = os.path.join(REPO, 'SH', 'KIN_S.SH')
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])


def planform(sh, tol=0.8):
    polys = []
    for el in (89.9, -89.9):
        tf = tempfile.mktemp(suffix='.json')
        subprocess.run(['node', os.path.join(HERE, 'flowdump.cjs'), sh, tf, 'flight', '0', str(el)], check=True)
        D = json.load(open(tf)); os.unlink(tf)
        for f in D['faces']:
            p = Polygon([(q[0], q[1]) for q in f['P']]).buffer(0)
            if p.area > 0.05: polys.append(p)
    U = unary_union([p.buffer(1.0, join_style=2) for p in polys]).buffer(-1.0, join_style=2)
    return U.simplify(tol, preserve_topology=True)


def convex(pts):
    n = len(pts); s = 0
    for i in range(n):
        a, b, c = np.array(pts[i]), np.array(pts[(i + 1) % n]), np.array(pts[(i + 2) % n])
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) < 1e-9: continue
        if s == 0: s = np.sign(cr)
        elif np.sign(cr) != s: return False
    return True


def pieces(U):
    tris = []
    for g in (U.geoms if hasattr(U, 'geoms') else [U]):
        for t in constrained_delaunay_triangles(g).geoms:
            if t.area > 1e-6 and g.buffer(1e-6).contains(t.representative_point()):
                tris.append([tuple(c) for c in list(t.exterior.coords)[:-1]])
    # Hertel-Mehlhorn: merge two polygons over a shared edge while the result stays convex (<= 12 corners)
    P = [list(t) for t in tris]
    changed = True
    while changed:
        changed = False
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                a, b = P[i], P[j]
                m = merge(a, b)
                if m and len(m) <= 12 and convex(m):
                    P[i] = m; del P[j]; changed = True; break
            if changed: break
    return P


def key(p): return (round(p[0], 6), round(p[1], 6))


def merge(a, b):
    ka = [key(p) for p in a]; kb = [key(p) for p in b]
    for i in range(len(a)):
        e0, e1 = ka[i], ka[(i + 1) % len(a)]
        for j in range(len(b)):
            if kb[j] == e1 and kb[(j + 1) % len(b)] == e0:
                # a: ..., e0, e1, ... ; b: ..., e1, e0, ...  -> a up to e0, then b from e0 around to e1, then rest of a
                out = a[:i + 1]
                k = (j + 2) % len(b)
                while kb[k] != e1: out.append(b[k]); k = (k + 1) % len(b)
                out += a[i + 1:]
                # drop collinear corners
                q = []
                for t in range(len(out)):
                    p0, p1, p2 = out[t - 1], out[t], out[(t + 1) % len(out)]
                    if abs((p1[0] - p0[0]) * (p2[1] - p1[1]) - (p1[1] - p0[1]) * (p2[0] - p1[0])) > 1e-6: q.append(p1)
                return q
    return None


def build(sh, out, tol=0.8, shift=8):
    U = planform(sh, tol)
    P = pieces(U)
    V, idx, faces = [], {}, []
    for poly in P:
        r = [(int(round(x)), int(round(y))) for x, y in poly]
        r = [p for k, p in enumerate(r) if p != r[k - 1]]
        if len(r) < 3 or Polygon(r).area < 0.5: continue
        if Polygon(r).exterior.is_ccw: r = r[::-1]          # clockwise seen from above (x right, fwd up), like KIN_S
        if not convex(r):                                   # rounding broke convexity: fan triangles
            fs = [[r[0], r[k], r[k + 1]] for k in range(1, len(r) - 1)]
        else: fs = [r]
        for f in fs:
            ids = []
            for p in f:
                if p not in idx: idx[p] = len(V); V.append(p)
                ids.append(idx[p])
            faces.append(ids)
    assert len(V) < 256, 'too many shadow vertices %d' % len(V)
    xs = [v[0] for v in V]; ys = [v[1] for v in V]
    xh, yh = (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
    cx, cy = (max(xs) + min(xs)) // 2, (max(ys) + min(ys)) // 2
    rmax = max(math.hypot(x, y) for x, y in V)
    X, Y = int(round(1.6 * xh)), int(round(1.6 * yh))
    name = os.path.splitext(os.path.basename(out))[0].lower() + '.asm'
    # main-shape vertical extent for the trailer
    d0 = open(sh, 'rb').read(); _, _, s0 = pe_sections(d0); c0 = next(s for s in s0 if s['name'] == 'CODE')
    cb = d0[c0['ro']:c0['ro'] + c0['vs']]
    t0 = 0x12 + struct.unpack_from('<h', cb, 0x10)[0]
    head = bytearray(b'\xff\xff\x00\x00')
    head += struct.pack('<HHIH', int(math.ceil(1.58 * rmax)), shift, 2 * X, 2 * Y)
    head += b'\xf2\x00\x00\x00'                              # rel16 patched below
    head += b'\x42\x00' + name.encode() + b'\x00'
    head += b'\x7a\x00' + struct.pack('<hhh', cx, cy, 0) + b'\x00\x00\x78\x00\x00\x00' + struct.pack('<H', X) + \
        b'\x00\x00' + struct.pack('<H', Y) + b'\x00\x00\xb8\x00\x01\x00'
    body = b'\x82\x00' + struct.pack('<HH', len(V), 0) + b''.join(struct.pack('<hhh', x, y, 0) for x, y in V)
    for ids in faces:
        body += b'\xfc\x41\x02\x06\x01' + struct.pack('<hhh', 0, 32765, 0) + bytes([0, 0, 0, len(ids)]) + bytes(ids)
    body += b'\xb8\x00\x00\x00\x1e\x1e\x00'
    code = bytearray(head + body)
    tr = len(code)
    zmin, zmax = -6, 6
    code += b'\x00' + struct.pack('<H', int(math.ceil(rmax))) + b'\x00' + \
        struct.pack('<hhhhhh', min(xs), max(xs), zmin, zmax, min(ys), max(ys)) + b'\x00\x00'
    code += SIG
    struct.pack_into('<h', code, 0x10, tr - 0x12)            # KIN_S: F2 target = 0x12 + rel = the 00 before r
    # PE: template KIN_S, CODE replaced (raw size rounded to 0x200, later sections moved)
    d = bytearray(open(TEMPLATE, 'rb').read()); pe, opt, secs = pe_sections(bytes(d))
    c = next(s for s in secs if s['name'] == 'CODE')
    rs = (len(code) + 0x1FF) & ~0x1FF; delta = rs - c['rs']
    assert len(code) <= 0xFFF, 'shadow CODE too big'
    newd = d[:c['ro']] + code + bytes(rs - len(code)) + d[c['ro'] + c['rs']:]
    # section table
    nsec = struct.unpack_from('<H', d, pe + 6)[0]; osz = struct.unpack_from('<H', d, pe + 20)[0]; st = pe + 24 + osz
    for k in range(nsec):
        o = st + 40 * k; nm = bytes(newd[o:o + 8]).rstrip(b'\0')
        vs, va, rsz, ro = struct.unpack_from('<IIII', newd, o + 8)
        if nm == b'CODE': struct.pack_into('<II', newd, o + 8, len(code), va); struct.pack_into('<I', newd, o + 16, rs)
        elif ro > c['ro']: struct.pack_into('<I', newd, o + 20, ro + delta)
    open(out, 'wb').write(newd)
    return V, faces, U


def check_trailer_layout():
    """our trailer rel must match the stock files' convention"""
    d = open(TEMPLATE, 'rb').read(); _, _, secs = pe_sections(d); c = next(s for s in secs if s['name'] == 'CODE')
    b = d[c['ro']:c['ro'] + c['vs']]; t = 0x12 + struct.unpack_from('<h', b, 0x10)[0]
    sig = b.find(SIG)
    assert sig - t == 18 and b[t] == 0, (hex(t), hex(sig))


if __name__ == '__main__':
    check_trailer_layout()
    sh, out = sys.argv[1], sys.argv[2]
    # --shift N: the main SH's scale shift (aircraft 8; WASP-container ships/Tiger's Claw 10), so the shadow matches it
    shift = int(sys.argv[sys.argv.index('--shift') + 1]) if '--shift' in sys.argv else 8
    V, F, U = build(sh, out, shift=shift)
    print('%s: %d verts, %d faces, %d bytes, planform area %.0f' % (out, len(V), len(F), os.path.getsize(out), U.area))
    if '--png' in sys.argv:
        from PIL import Image, ImageDraw
        png = sys.argv[sys.argv.index('--png') + 1]
        xs = [v[0] for v in V]; ys = [v[1] for v in V]; S = 3; m = 10
        W, H = (max(xs) - min(xs)) * S + 2 * m, (max(ys) - min(ys)) * S + 2 * m
        im = Image.new('RGB', (W, H), (230, 235, 240)); dr = ImageDraw.Draw(im)
        tp = lambda v: ((v[0] - min(xs)) * S + m, (max(ys) - v[1]) * S + m)
        for f in F: dr.polygon([tp(V[i]) for i in f], fill=(60, 60, 70), outline=(200, 60, 60))
        im.save(png)
