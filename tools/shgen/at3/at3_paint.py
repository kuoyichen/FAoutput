#!/usr/bin/env python3
"""AT-3 (AT3A) skin re-texture from Kuoyi's 6-view paint drawing ("AT-3 雷虎小組", Y.J-SU 2008).

Kuoyi built AT3A.SH by hand from the Hawk 100 (HAWK.SH); stretching the faces scrambled the Hawk texture.
This redoes the skin the planar way (skill/FA_skin_retexture.MD) but IN PLACE (same SH size, same records):
  * every LOD0 textured skin face gets new UVs on planar charts (top / bottom / right side / left side,
    split into fuselage / wing / stab / fin charts) in a new _AT3A.PIC;
  * the charts are painted texel by texel by sampling the reference drawing at the matching point:
    fuselage by fwd landmarks (nose tip, windscreen, canopy rear, nozzle, tail), wing / stab / fin by
    normalised planform (span fraction + chord fraction) so the stripes follow the model's own wing;
  * cockpit, canopy glass, pilots, gear, intake fronts, nozzle, pylons and the E0 insignia faces keep
    their UVs and their texels (Kuoyi: "座艙與座艙罩保持原狀");
  * untextured faces (nose cone tip, LOD1 / LOD2) get the flat colour of the drawing at their place
    (Gouraud flag 0x02 cleared so the colour shows).
usage: at3_paint.py IN.SH faces.json IN.PIC REF.png OUT.SH OUT.PIC [chart_debug.png]
"""
import sys, json, struct, os
import numpy as np
from PIL import Image

D8 = float(os.environ.get('AT3_D8', '0'))     # 0 = largest that fits
D16 = float(os.environ.get('AT3_D16', '3.0'))

# ---------------- reference drawing geometry (pixels of the 1549x1015 drawing) ----------------
CY = 418.0                                    # centre line row, top / bottom views
def interp(x, xs, ys): return np.interp(x, xs, ys)
FUS_F = [-56, -47, -17, 10, 55, 80]           # model fwd landmarks: tail, nozzle, nacelle rear, canopy rear,
TOP_C = [1513, 1485, 1395, 1258, 1000, 900]   # windscreen, nose tip -> top-view column
SIDE_F = [-56, -47, 10, 55, 80]
SIDE_C = [45, 95, 330, 556, 650]              # right-side view column
SIDE_ROW0, SIDE_K = 919.0, 4.64               # row of up -4 (nose tip), px per unit
FINBASE = (-47.0, -22.0, 8.5, 13.0)        # fwd, up band painted navy (fin root)
FUS_SY = 4.0                                  # top view px per unit across the fuselage
# model planforms (x, fwd)
W_ROOT, W_TIP = 12.0, 58.0; W_LE = (16.0, 6.8); W_TE = (-13.2, -9.0)      # measured from the LOD0 mesh
S_ROOT, S_TIP = 4.0, 26.0;  S_LE = (-34.25, -42.0); S_TE = (-49.75, -49.0)
# drawing planforms (top view): rows offset from CY at root / tip, LE / TE columns at root / tip
WR_ROW = (56.0, 250.0); WR_LE = (1188.0, 1225.0); WR_TE = (1327.0, 1305.0)
SR_ROW = (18.0, 112.0); SR_LE = (1413.0, 1448.0); SR_TE = (1491.0, 1486.0)


def top_px(fw, ax, part):
    if part == 'wing':
        s = (ax - W_ROOT) / (W_TIP - W_ROOT)
        le = W_LE[0] + s * (W_LE[1] - W_LE[0]); te = W_TE[0] + s * (W_TE[1] - W_TE[0]); c = (le - fw) / (le - te)
        row = CY - (WR_ROW[0] + s * (WR_ROW[1] - WR_ROW[0]))
        L = WR_LE[0] + s * (WR_LE[1] - WR_LE[0]); T = WR_TE[0] + s * (WR_TE[1] - WR_TE[0])
        return L + c * (T - L), row
    if part == 'stab':
        s = (ax - S_ROOT) / (S_TIP - S_ROOT)
        le = S_LE[0] + s * (S_LE[1] - S_LE[0]); te = S_TE[0] + s * (S_TE[1] - S_TE[0]); c = (le - fw) / (le - te)
        row = CY - (SR_ROW[0] + s * (SR_ROW[1] - SR_ROW[0]))
        L = SR_LE[0] + s * (SR_LE[1] - SR_LE[0]); T = SR_TE[0] + s * (SR_TE[1] - SR_TE[0])
        return L + c * (T - L), row
    return interp(fw, FUS_F, TOP_C), CY - ax * FUS_SY


def side_px(fw, up, part):
    """right-side view (nose right)"""
    if part == 'fin':
        row = 838.0 - (up - 10.0) * (86.0 / 22.0)
        le = -30.0 + (up - 10.0) * (-13.0 / 22.0); te = -56.0 + (up + 1.0) * (4.0 / 33.0); c = (le - fw) / (le - te)
        L = 165.0 + (838.0 - row) * ((95.0 - 165.0) / 86.0); T = 45.0 + (893.0 - row) * ((52.0 - 45.0) / 141.0)
        return L + c * (T - L), row
    return interp(fw, SIDE_F, SIDE_C), SIDE_ROW0 - (up + 4.0) * SIDE_K


def texel_part(kind, a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if kind in ('top', 'bottom'):
        ax = np.abs(b)
        return np.where((ax > W_ROOT) & (a > -25), 'wing', np.where((a < -28) & (ax > S_ROOT), 'stab', 'fus'))
    return np.where(((b > 10) & (a < -25)) | (a < -47), 'fin', 'fus')


def view_px(kind, a, b, part=None):
    """kind top/bottom: a = fwd, b = |x|; sideR/sideL: a = fwd, b = up.  part None = decided per point"""
    if part is None:
        a = np.atleast_1d(np.asarray(a, float)); b = np.atleast_1d(np.asarray(b, float))
        P = texel_part(kind, a, b); c = np.zeros(a.shape); r = np.zeros(a.shape)
        for pt in np.unique(P):
            m = P == pt; c[m], r[m] = view_px(kind, a[m], b[m], str(pt))
        return c, r
    if kind in ('top', 'bottom'):
        if kind == 'bottom' and part == 'fus': a = a + BELLY_SHIFT
        c, r = top_px(a, abs(b), part)
        if kind == 'bottom': c = 1554.0 - c
        return c, r
    c, r = side_px(a, b, part)
    if kind == 'sideL': c = 1517.0 - (c - 40.0) * (648.0 / 645.0)
    return c, r


# colour classes of the drawing -> palette (FA palette: 47 white, 49/51 greys, 161 red, 170 blue, 188 yellow)
# FA lights textured faces strongly (top surfaces at noon wash out), so reds come from the 176-187 ramp
# (177 like the WWII builds; 178 on the side charts, which take less sun), blue = 170 (Kuoyi's own AT3A fin blue)
RED_TOP, RED_SIDE = 177, 178
BELLY_SHIFT = float(os.environ.get('AT3_BELLY', '6'))   # AT3A_2: belly red/blue chevron moved aft (units)
CLS = [((250, 250, 250), 144), ((206, 206, 206), 144), ((150, 150, 150), 147), ((35, 35, 35), 159),
       ((225, 25, 30), RED_TOP), ((35, 35, 125), 170), ((240, 200, 40), 187), ((120, 190, 235), 144)]
CLS_RGB = np.array([c for c, _ in CLS], float); CLS_IDX = np.array([i for _, i in CLS], np.uint8)
FLAT = {144: 144, 147: 144, 159: 160, RED_TOP: RED_TOP, 170: 170, 187: 144}


# AT3A_2 (Kuoyi): "2103" sat on the engine nozzles -> moved aft onto the flat rear-fuselage sides (centre fwd -33)
DIGITS = dict(R=((205, 876, 250, 897), 153 - 227), L=((1307, 877, 1351, 898), 1403 - 1329))


def move_digits(im):
    im = im.copy()
    for (c0, r0, c1, r1), dc in DIGITS.values():
        blk = im[r0:r1, c0:c1].copy(); dark = blk.sum(2) < 300
        im[r0:r1, c0:c1] = 255
        dst = im[r0:r1, c0 + dc:c1 + dc]; dst[:] = 255; dst[dark] = blk[dark]
    return im


class Ref:
    def __init__(s, path): s.im = move_digits(np.asarray(Image.open(path).convert('RGB'), float))
    def sample(s, cols, rows):
        H, W, _ = s.im.shape
        c = np.clip(cols, 0, W - 1.001); r = np.clip(rows, 0, H - 1.001)
        c0 = np.floor(c).astype(int); r0 = np.floor(r).astype(int); fc = (c - c0)[..., None]; fr = (r - r0)[..., None]
        I = s.im
        return (I[r0, c0] * (1 - fc) * (1 - fr) + I[r0, c0 + 1] * fc * (1 - fr) + I[r0 + 1, c0] * (1 - fc) * fr
                + I[r0 + 1, c0 + 1] * fc * fr)
    def classify(s, rgb):
        d = ((rgb[..., None, :] - CLS_RGB) ** 2).sum(-1); return CLS_IDX[d.argmin(-1)]


# ---------------- faces ----------------
def normal(P):
    n = np.zeros(3)
    for k in range(len(P)): n -= np.cross(P[k], P[(k + 1) % len(P)])
    L = np.linalg.norm(n); return n / L if L > 1e-9 else n


SIDE_NX = float(os.environ.get('AT3_SIDE_NX', '0.45'))


def kind_of(P):
    n = normal(P); a = np.abs(n)
    # fuselage faces that lean sideways take the side view, so the chevron / number / roundel stay whole
    if a[0] >= SIDE_NX and np.abs(P[:, 0]).min() < 11.5 and a[0] >= a[1]: return 'sideR' if n[0] > 0 else 'sideL'
    if a[2] >= a[0] and a[2] >= a[1]: return 'top' if n[2] > 0 else 'bottom'
    if a[0] >= a[1]: return 'sideR' if n[0] > 0 else 'sideL'
    return 'front'


def part_of(P, kind, f):
    ax = np.abs(P[:, 0]); fw = P[:, 1]; up = P[:, 2]
    if kind in ('top', 'bottom'):
        if ax.min() >= 11.5 and fw.min() > -25: return 'wing'
        if fw.max() < -28 and ax.max() > 5: return 'stab'
        return 'fus'
    if kind in ('sideR', 'sideL', 'front'):
        if fw.max() < -25 and up.min() >= 9.5: return 'fin'
        if fw.min() < -46.5 and up.max() > 15: return 'fin'           # rudder (C4 part, 0x7ED faces)
    return 'fus'


def is_e0(f): return f['col'] == 0 and f['fl'] in (0x34C, 0x74C) and f['uv'] and max(max(q) for q in f['uv']) == 127 and min(min(q) for q in f['uv']) <= 10 and abs(np.array(f['P'])[:, 0].mean()) > 25


# AT3A_2 (Kuoyi: "原貼圖有兩塊引擎噴嘴 請貼回來"): the nacelle rear caps 0x1ED8 / 0x203C carry the Hawk PIC's orange
# nozzle ellipse.  core.cjs (fexp) does not list them (19 such FC records), so AT3A_1 moved other art over those texels.
# extra_faces() reads every FC record the walker sees and fexp missed: cockpit / nozzle art keeps its texels,
# stray skin slivers point at a plain white patch.
NOZZLE_CAPS = (0x1ED8, 0x203C)


def extra_faces(b, ro, known):
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, '..', 'a6m')); sys.path.insert(0, os.path.join(here, '..'))
    sys.path.insert(0, os.path.join(here, '..', 'f101'))
    import sh_scale2 as SS
    from sh_subdivide import pe_sections
    import shlib
    pe, opt, secs = pe_sections(bytes(b)); c = next(s for s in secs if s['name'] == 'CODE')
    assert c['ro'] == ro
    cc = bytes(b[ro:ro + c['vs']]); out = []
    for p, o in sorted(SS.walk(cc)[0].items()):
        if o != 'FC' or p in known: continue
        f = shlib.face(cc, p)
        if 'uvAt' not in f: continue
        k = f['k']; q = f['uvAt']
        uv = [[cc[q + 2 * i], cc[q + 2 * i + 1]] for i in range(k)] if f['uv8'] else \
             [list(struct.unpack_from('<HH', cc, q + 4 * i)) for i in range(k)]
        out.append(dict(o=p, fl=f['fl'], col=f['col'], uv=uv, uvAt=q, lod=0, P=None, extra=True))
    return out


def is_kept(f):
    """faces whose UVs + texels stay: cockpit / canopy / pilots / gear / E0 insignia (col 0), intake fronts +
    cockpit black (159), nozzle (157), underwing pylons (col 150 fl 0x6ED)"""
    return f['col'] in (0, 157, 159) or (f['col'] == 150 and f['fl'] == 0x6ED)


def proj(P, kind):
    """2D chart coords (a, b): top/bottom (fwd, signed-mirrored x), sides/front (fwd, up)"""
    if kind in ('top', 'bottom'):
        x = P[:, 0]
        if x.max() <= 0: x = -x
        return np.c_[P[:, 1], x]
    return np.c_[P[:, 1], P[:, 2]]


def poly_mask(uv, shape):
    from PIL import ImageDraw
    im = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([tuple(map(float, x)) for x in uv], fill=1, outline=1)
    return np.array(im).astype(bool)


def write_pic(tmpl, path, tex):
    H, W = tex.shape; t = open(tmpl, 'rb').read()
    po = 0x40; ps = W * H; rt = po + ps
    hdr = bytearray(t[:0x40])
    struct.pack_into('<HIIIIII', hdr, 0, 0, W, H, po, ps, 0, 0)
    struct.pack_into('<II', hdr, 0x22, rt, 4 * H)
    body = b''.join(tex[H - 1 - r].tobytes() for r in range(H))
    table = b''.join(struct.pack('<I', po + r * W) for r in range(H))
    open(path, 'wb').write(bytes(hdr) + body + table)


def pic_load(path):
    pb = open(path, 'rb').read(); w, hh = struct.unpack_from('<II', pb, 2); rt = struct.unpack_from('<I', pb, 0x22)[0]
    tex = np.zeros((hh, w), np.uint8)
    for r in range(hh):
        o = struct.unpack_from('<I', pb, rt + 4 * r)[0]; tex[hh - 1 - r] = np.frombuffer(pb[o:o + w], np.uint8)
    return tex


# ---------------- packing ----------------
class Chart:
    def __init__(s, key): s.key = key; s.faces = []; s.pts = []
    def bbox(s):
        A = np.vstack(s.pts); return A.min(0), A.max(0)


def place(mask, h, w, r0, r1):
    """first free (row, col) for an h x w rect within rows [r0, r1)"""
    H, W = mask.shape
    if w > W: return None
    for r in range(r0, r1 - h + 1):
        row = mask[r:r + h]
        if row.shape[0] < h: break
        colfree = ~row.any(0)
        run = 0
        for c in range(W):
            run = run + 1 if colfree[c] else 0
            if run >= w: return r, c - w + 1
    return None


def layout(charts, krects, d8, d16, max_rows=1024):
    M = np.zeros((max_rows, 256), bool)
    PAD = 2; plan = {}; items = []
    for ch in charts:
        u8 = ch.key[2]; lo, hi = ch.bbox(); D = d8 if u8 else min(d16, 250.0 / (hi[0] - lo[0]))
        w = int(np.ceil((hi[0] - lo[0]) * D)) + 1 + 2 * PAD; h = int(np.ceil((hi[1] - lo[1]) * D)) + 1 + 2 * PAD
        items.append((u8, h, w, ('chart', ch.key), dict(D=D, lo=lo, hi=hi, pad=PAD)))
    for i, kr in enumerate(krects):
        items.append((kr['u8'], kr['h'] + 2, kr['w'] + 2, ('kept', i), {}))
    items.sort(key=lambda t: (not t[0], -t[1] * t[2]))
    for u8, h, w, key, extra in items:
        pos = place(M, h, w, 0, 256 if u8 else max_rows)
        if pos is None:
            print('  no room for', key, h, w, extra.get('D')); return None
        r, c = pos; M[r:r + h, c:c + w] = True
        plan[key] = dict(r=r, c=c, h=h, w=w, **extra)
    return plan


def kept_rects(kept):
    R = []
    for f in kept:
        U = np.array(f['uv']); R.append([U[:, 0].min(), U[:, 1].min(), U[:, 0].max(), U[:, 1].max(), bool(f['fl'] & 0x100), [f]])
    ch = True
    while ch:
        ch = False
        for i in range(len(R)):
            for j in range(i + 1, len(R)):
                a, b = R[i], R[j]
                if a[0] <= b[2] + 1 and b[0] <= a[2] + 1 and a[1] <= b[3] + 1 and b[1] <= a[3] + 1:
                    R[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]), a[4] or b[4], a[5] + b[5]]
                    del R[j]; ch = True; break
            if ch: break
    return [dict(u0=int(r[0]), v0=int(r[1]), w=int(r[2] - r[0] + 1), h=int(r[3] - r[1] + 1), u8=r[4], faces=r[5]) for r in R]


def main(sh, fj, pic, refp, osh, opic, dbg=None):
    F = json.load(open(fj)); ref = Ref(refp)
    b = bytearray(open(sh, 'rb').read()); ro = struct.unpack_from('<I', b, b.find(b'CODE') + 20)[0]
    old = pic_load(pic)
    tex_faces = [f for f in F if f['lod'] == 0 and f['uv']]
    extra = extra_faces(b, ro, set(f['o'] for f in F))
    ex_keep = [f for f in extra if f['col'] in (0, 157, 159) or f['o'] in NOZZLE_CAPS]
    ex_white = [f for f in extra if f not in ex_keep]
    print('faces fexp missed: kept', [hex(f['o']) for f in ex_keep], 'white', [hex(f['o']) for f in ex_white])
    kept = [f for f in tex_faces if is_kept(f) and not is_e0(f)] + ex_keep
    targ = [f for f in tex_faces if not is_kept(f)]
    print('E0 insignia faces left alone:', [hex(f['o']) for f in tex_faces if is_e0(f)])
    krects = kept_rects(kept)
    charts = {}; fronts = []
    for f in targ:
        P = np.array(f['P'], float); k = kind_of(P)
        if k == 'front': fronts.append(f); continue
        u8 = bool(f['fl'] & 0x100)
        g = part_of(P, k, f); g = g if g in ('fin', 'stab') else 'fus'
        ch = charts.setdefault((k, g, u8), Chart((k, g, u8)))
        ch.faces.append(f); ch.pts.append(proj(P, k))
    charts = list(charts.values())
    if D8: plan = layout(charts, krects, D8, D16)
    else:
        plan = None; d = 2.6
        while plan is None and d > 0.8:
            plan = layout(charts, krects, d, D16)
            if plan is None: d -= 0.05
        print('D8 = %.2f' % d)
    assert plan, 'no layout'
    H = max([p['r'] + p['h'] for p in plan.values()] + [old.shape[0]])
    tex = np.full((H, 256), 255, np.uint8)
    for i, kr in enumerate(krects):                     # kept art moved as whole rectangles, UVs shifted
        p = plan[('kept', i)]; r, c = p['r'] + 1, p['c'] + 1
        tex[r:r + kr['h'], c:c + kr['w']] = old[kr['v0']:kr['v0'] + kr['h'], kr['u0']:kr['u0'] + kr['w']]
        du, dv = c - kr['u0'], r - kr['v0']
        for f in kr['faces']:
            at = ro + f['uvAt']; u8 = bool(f['fl'] & 0x100)
            for k, (u, v) in enumerate(f['uv']):
                if u8:
                    assert 0 <= u + du <= 255 and 0 <= v + dv <= 255; b[at + 2 * k] = u + du; b[at + 2 * k + 1] = v + dv
                else: struct.pack_into('<HH', b, at + 4 * k, u + du, v + dv)
    # paint charts (3x3 supersampling per texel)
    SS = np.array([-1 / 3, 0, 1 / 3])
    for key, p in plan.items():
        if key[0] != 'chart': continue
        key = key[1]; kind, part, u8 = key; D = p['D']
        vv, uu = np.mgrid[0:p['h'], 0:p['w']]
        acc = np.zeros(vv.shape + (3,))
        for du in SS:
            for dv in SS:
                a = p['lo'][0] + (uu + 0.5 + du - p['pad']) / D; bb = p['lo'][1] + (vv + 0.5 + dv - p['pad']) / D
                cols, rows = view_px(kind, a, bb)
                acc += ref.sample(cols, rows)
        blk = ref.classify(acc / 9)
        if kind == 'top':                               # fin root seen from above: dark blue as well
            a = p['lo'][0] + (uu + 0.5 - p['pad']) / D; bb = p['lo'][1] + (vv + 0.5 - p['pad']) / D
            m = (a > FINBASE[0]) & (a < FINBASE[1]) & (np.abs(bb) <= 2.5) & np.isin(blk, (144, 147))
            blk[m] = 170
        if kind in ('sideR', 'sideL'):
            blk[blk == RED_TOP] = RED_SIDE
            # AT3A_2 (Kuoyi): the white strip along the fin root / dorsal fillet is dark blue too
            a = p['lo'][0] + (uu + 0.5 - p['pad']) / D; bb = p['lo'][1] + (vv + 0.5 - p['pad']) / D
            m = (a > FINBASE[0]) & (a < FINBASE[1]) & (bb >= FINBASE[2]) & (bb <= FINBASE[3]) & np.isin(blk, (144, 147))
            blk[m] = 170
        tex[p['r']:p['r'] + p['h'], p['c']:p['c'] + p['w']] = blk
        print('%-6s %-4s u8=%d  rows %3d..%3d cols %3d..%3d  D %.2f  faces %d' % (
            kind, part, u8, p['r'], p['r'] + p['h'], p['c'], p['c'] + p['w'], D,
            len([ch for ch in charts if ch.key == key][0].faces)))
    # UVs in place
    for ch in charts:
        p = plan[('chart', ch.key)]
        for f, Q in zip(ch.faces, ch.pts):
            o = ro + f['o']; assert b[o] == 0xFC
            at = ro + f['uvAt']; u8 = bool(f['fl'] & 0x100)
            for k, (a, bb) in enumerate(Q):
                u = int(round(p['c'] + p['pad'] + (a - p['lo'][0]) * p['D']))
                v = int(round(p['r'] + p['pad'] + (bb - p['lo'][1]) * p['D']))
                if u8:
                    assert 0 <= u <= 255 and 0 <= v <= 255; b[at + 2 * k] = u; b[at + 2 * k + 1] = v
                else: struct.pack_into('<HH', b, at + 4 * k, u, v)
    # fore/aft facing skin faces: one solid colour patch each (colour of the side view at the centroid)
    for f in fronts:
        P = np.array(f['P'], float); c = P.mean(0)
        cc, rr = view_px('sideR' if c[0] >= 0 else 'sideL', c[1], c[2])
        col = ref.classify(ref.sample(np.array([cc]), np.array([rr])))[0]
        pos = place(tex != 255, 4, 4, 0, 256)
        r, cpos = pos; tex[r:r + 4, cpos:cpos + 4] = col
        at = ro + f['uvAt']; u8 = bool(f['fl'] & 0x100)
        for k in range(len(f['uv'])):
            if u8: b[at + 2 * k] = cpos + 1 + (k & 1); b[at + 2 * k + 1] = r + 1 + ((k >> 1) & 1)
            else: struct.pack_into('<HH', b, at + 4 * k, cpos + 1 + (k & 1), r + 1 + ((k >> 1) & 1))
    if ex_white:
        r, cpos = place(tex != 255, 4, 4, 0, 256); tex[r:r + 4, cpos:cpos + 4] = 144
        for f in ex_white:
            at = ro + f['uvAt']; u8 = bool(f['fl'] & 0x100)
            for k in range(len(f['uv'])):
                if u8: b[at + 2 * k] = cpos + 1 + (k & 1); b[at + 2 * k + 1] = r + 1 + ((k >> 1) & 1)
                else: struct.pack_into('<HH', b, at + 4 * k, cpos + 1 + (k & 1), r + 1 + ((k >> 1) & 1))
    # untextured skin faces (LOD0 nose tip / cockpit sill strip, LOD1, LOD2): flat colour from the drawing
    nflat = 0
    for f in F:
        if f['uv'] or f['col'] in (0, 147, 156, 157, 158, 159, 160, 143): continue
        P = np.array(f['P'], float); k = kind_of(P); part = part_of(P, k, f)
        if k == 'front': k = 'sideR' if P[:, 0].mean() >= 0 else 'sideL'
        Q = proj(P, k); pts = np.vstack([Q, Q.mean(0, keepdims=True), (Q + Q.mean(0)) / 2])
        cs = []; rs = []
        for a, bb in pts:
            c, r = view_px(k, a, bb); cs.append(c[0]); rs.append(r[0])
        cl = ref.classify(ref.sample(np.array(cs), np.array(rs)))
        vals, cnt = np.unique([FLAT[int(x)] for x in cl], return_counts=True); col = int(vals[cnt.argmax()])
        o = ro + f['o']; assert b[o] == 0xFC
        fl = struct.unpack_from('<H', b, o + 1)[0]
        if col != f['col'] or fl & 0x02:
            struct.pack_into('<H', b, o + 1, (fl & ~0x02) | 0x01); b[o + 3] = col; nflat += 1
    print('flat faces recoloured', nflat, ' fronts', len(fronts), ' PIC rows', H)
    open(osh, 'wb').write(b); write_pic(pic, opic, tex)
    if dbg:
        pal = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()[:768]
        pal = np.array([min(255, x * 4) for x in pal], np.uint8).reshape(256, 3)
        im = pal[tex]; im[tex == 255] = (255, 0, 255); Image.fromarray(im).resize((512, 2 * H), 0).save(dbg)


if __name__ == '__main__': main(*sys.argv[1:])
