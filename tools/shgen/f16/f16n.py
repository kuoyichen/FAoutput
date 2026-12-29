#!/usr/bin/env python3
"""F16N = F-16N US Navy aggressor livery (Kuoyi 2026-12-29 "做F-16美國海軍F-16N塗裝, 拿我們最早改的 F16.SH 來換塗裝，
名稱為 F16N.SH", reference = his painted texture sheet tools/shgen/f16/ref/F16N_ref.png: left / right side, top, bottom
views of the fuselage, upper / lower wings, stabs, both fin sides with "AK NAVY 56425", three-tone splinter camo of dark
navy, light blue and grey).

Same-length edit of F16.SH (no byte is added or removed):
  * every textured SKIN face (colour != 0, not gear, not an E0 insignia decal) gets NEW UVs: a planar projection of the
    face onto its view (fuselage side L/R, fuselage top/bottom, wing top/bottom, fin L/R) at S texels per unit.  Each
    view is one virtual canvas painted from the matching panel of the reference (bbox fit), quantised to the 3 camo
    tones (+ the fin text colour) with the seams redrawn as clean 1-texel lines (Hough, skill/FA_texture_seams.MD).
    Each face gets its own chart = the canvas crop under its bbox (+1 texel pad), packed into free texels of the PIC
    (u8-UV faces in rows/cols < 256), so texels are no longer shared between left/right or top/bottom;
  * flat skin faces (all LODs; stabs, small fairings, LOD1/LOD2) take the majority camo tone under them (Gouraud 0x02
    cleared so the colour shows);
  * E2 texture names _f16.PIC -> _f16n.PIC (own picture).
  Kept: canopy / glass / pilot / cockpit (colour 0), gear, flame, nozzle, tip rails, factory E0 national insignia
  (Kuoyi rule: non-WWII aircraft keep FA's insignia, the stars of the reference are not painted).

usage: f16n.py F16.SH _F16.PIC REF.png F16N.SH _F16N.PIC [preview_dir]"""
import json, os, struct, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
from sh_static_faces import load, scan
from sh_subdivide import main_lod
from f16xle import gear
from f16_twoseat import read_pic, write_pic

S_BODY = float(os.environ.get('N_S', '1.5'))         # texels per unit: fuselage (u8 UVs -> must fit rows/cols < 256)
S_WING = float(os.environ.get('N_SW', '2'))          # wings (u16 UVs, appended rows)
S_FIN = float(os.environ.get('N_SFIN', '4'))         # fin (keeps the "AK NAVY 56425" text readable)
NAVY, LBLUE, GREY, WHITE = (int(os.environ.get(k, v)) for k, v in
                            (('N_NAVY', '142'), ('N_LBLUE', '139'), ('N_GREY', '154'), ('N_WHITE', '147')))
LINE_OF = {NAVY: int(os.environ.get('N_LNAVY', '143')), LBLUE: int(os.environ.get('N_LLBLUE', '141')),
           GREY: int(os.environ.get('N_LGREY', '156')), WHITE: int(os.environ.get('N_LWHITE', '148'))}
SEAMS = os.environ.get('N_SEAMS', '1') == '1'
# wing panels: (root px, tip px) of the aircraft's right wing, then its left wing (lower view: seen from below)
WING_HALF = dict(WT=((955, 1150), (815, 690)), WB=((826, 690), (946, 1144)))
WROOT, WTIP, WLE, WTE = 14.0, 50.0, (14.0, 20.0, 50.0, -11.0), -21.0
# fin panels: TE / LE x on the sheet at y 1012 and y 1192; sheet tip y 982, root y 1215; model up 11..35
FIN_EDGES = dict(FR=((36, 105), (154, 286)), FL=((1217, 1147), (1099, 969)))
FIN_Y, FIN_UP, FIN_TE, FIN_LE = (982, 1215), (11.0, 35.0), (-54.0, -65.0), (-29.0, -54.0)
BH = float(os.environ.get('N_BH', '16'))             # black-hat threshold for seam pixels
STARS = [(443, 99, 500, 131), (750, 226, 807, 253)]  # side-view insignia boxes in the reference (painted out)
TEXT_LUM = float(os.environ.get('N_TEXTLUM', '95'))
TEXT_Y = (1076, 1178)
SS = 4                                                # seam detection resolution (x canvas)

# reference panels (bbox x0, y0, x1, y1 in the 1254 x 1254 sheet; nose direction / which way +x points)
PANELS = dict(L=(68, 18, 1164, 137), R=(95, 147, 1187, 265), T=(76, 277, 1171, 377), B=(79, 394, 1171, 490),
              WT=(666, 501, 1178, 688), WB=(668, 705, 1178, 840), ST=(285, 857, 556, 923), SB=(286, 942, 557, 1001),
              FR=(31, 978, 304, 1226), FL=(950, 978, 1223, 1226))


def normal(P):
    P = np.asarray(P, float); n = np.zeros(3)
    for i in range(1, len(P) - 1): n += np.cross(P[i] - P[0], P[i + 1] - P[0])
    return n / (np.linalg.norm(n) or 1)


def is_fin(P):
    P = np.asarray(P, float); c = P.mean(0)
    return abs(c[0]) < 3 and P[:, 1].min() >= 10 and c[2] < -25


def view_of(P):
    """P = (x, up, fwd) points -> view name"""
    n = normal(P); c = np.mean(P, 0); ax = np.argsort(-np.abs(n))
    if is_fin(P): return 'FR' if n[0] >= 0 else 'FL'
    a = ax[0] if ax[0] != 2 else ax[1]
    if a == 0: return 'R' if n[0] > 0 else 'L'
    wing = abs(c[0]) >= 11.5
    if n[1] > 0: return 'WT' if wing else 'T'
    return 'WB' if wing else 'B'


def proj(view, p):
    """world (x, up, fwd) -> canvas plane coordinates (a, b): a = -fwd (nose left), b down the picture"""
    x, u, f = p
    if view == 'L': return -f, -u
    if view == 'R': return f, -u
    if view == 'T': return -f, -x
    if view == 'B': return -f, x
    if view == 'WT': return x, -f
    if view == 'WB': return -x, -f
    if view == 'FR': return f, -u
    if view == 'FL': return -f, -u


class Ref:
    def __init__(s, png, ext):
        a = np.array(Image.open(png).convert('RGB')).astype(float)
        if a.shape[:2] != (1254, 1254):
            a = np.array(Image.open(png).convert('RGB').resize((1254, 1254), Image.LANCZOS)).astype(float)
        for x0, y0, x1, y1 in STARS:                    # painted stars out (FA's own E0 insignia stays)
            ring = np.concatenate([a[y0 - 3:y0, x0:x1].reshape(-1, 3), a[y1:y1 + 3, x0:x1].reshape(-1, 3)])
            a[y0:y1, x0:x1] = np.median(ring, 0)
        s.a = a; s.ext = ext
        import cv2
        s.base = cv2.medianBlur(a.astype(np.uint8), 7).astype(float)          # lines removed, camo kept
        s.blur = cv2.blur(a, (9, 9))
        s.lum = a.mean(2); s.blum = cv2.blur(s.lum, (9, 9))
        # thin dark lines only (black-hat), not the edges between camo areas
        s.bh = cv2.morphologyEx(s.lum.astype(np.float32), cv2.MORPH_BLACKHAT, np.ones((5, 5), np.uint8))
        # tones: mean colour of the main clusters, measured on the reference
        px = s.base[a.max(2) > 40].reshape(-1, 3)
        cents = np.array([[25, 55, 80], [100, 165, 205], [115, 115, 100]], float)
        for _ in range(8):
            k = np.argmin(((px[:, None] - cents[None]) ** 2).sum(-1), 1)
            cents = np.array([px[k == i].mean(0) for i in range(3)])
        s.cents = np.vstack([cents, [200, 200, 195]])
        s.tone = [NAVY, LBLUE, GREY, WHITE]
        print('  ref tones', np.round(s.cents).astype(int).tolist())

    def xy(s, view, a, b):
        """canvas plane (a, b) -> reference pixel; bbox fit of the view's model extent to its panel"""
        if view in WING_HALF: return s.xy_wing(view, a, b)
        if view in FIN_EDGES: return s.xy_fin(view, a, b)
        x0, y0, x1, y1 = PANELS[view]; (amin, amax, bmin, bmax) = s.ext[view]
        return x0 + (a - amin) / (amax - amin) * (x1 - x0), y0 + (b - bmin) / (bmax - bmin) * (y1 - y0)

    def xy_wing(s, view, a, b):
        """wing panels: each half separately (the sheet draws the two halves with different sweep), root |x| 14 at the
        flat top of the panel, tip |x| 50 at the rail; chord fitted column by column (LE (14,20)-(50,-11), TE -21)"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        x = a if view == 'WT' else -a; f = -b
        ax_ = np.clip(np.abs(x), WROOT, WTIP)
        (rr, rt), (lr, lt) = WING_HALF[view]
        xr = np.where(x >= 0, rr, lr); xt = np.where(x >= 0, rt, lt)
        px = xr + (ax_ - WROOT) / (WTIP - WROOT) * (xt - xr)
        m = s.a.max(2) > 35; y0, y1 = PANELS[view][1], PANELS[view][3]
        cols = np.clip(np.round(px).astype(int), 0, 1253)
        top = np.full(1254, y0, float); bot = np.full(1254, y1, float)
        for cx in np.unique(cols):
            r = np.nonzero(m[y0:y1 + 1, cx])[0]
            if len(r): top[cx], bot[cx] = y0 + r.min(), y0 + r.max()
        le = WLE[1] + (ax_ - WLE[0]) * (WLE[3] - WLE[1]) / (WLE[2] - WLE[0])
        t = (le - f) / (le - WTE)
        return px, top[cols] + t * (bot[cols] - top[cols])

    def xy_fin(s, view, a, b):
        """fin panels: row by row, model chord (TE (11,-54)-(35,-65), LE (11,-29)-(35,-54)) onto the sheet's TE / LE
        lines (fitted on the sheet, the stab panel overlaps its top right corner)"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        f = a if view == 'FR' else -a; up = -b
        tv = (FIN_UP[1] - up) / (FIN_UP[1] - FIN_UP[0])
        y = FIN_Y[0] + tv * (FIN_Y[1] - FIN_Y[0])
        (te0, te1), (le0, le1) = FIN_EDGES[view]
        r = (y - 1012) / 180.0
        xte = te0 + r * (te1 - te0); xle = le0 + r * (le1 - le0)
        k = (up - FIN_UP[0]) / (FIN_UP[1] - FIN_UP[0])
        fte = FIN_TE[0] + k * (FIN_TE[1] - FIN_TE[0]); fle = FIN_LE[0] + k * (FIN_LE[1] - FIN_LE[0])
        th = (f - fte) / (fle - fte)
        return xte + th * (xle - xte), y

    def classify(s, rgb, fin):
        d = ((rgb[..., None, :] - s.cents[None]) ** 2).sum(-1)
        if not fin: d[..., 3] = 1e12
        return np.array(s.tone)[np.argmin(d, -1)]


def build_canvas(ref, view, s):
    """virtual canvas of a view: tones + clean seam lines.  Returns (img, amin, bmin)"""
    amin, amax, bmin, bmax = ref.ext[view]
    W, H = int(np.ceil((amax - amin) * s)) + 3, int(np.ceil((bmax - bmin) * s)) + 3
    A = amin + (np.arange(W) - 1 + .5) / s; B = bmin + (np.arange(H) - 1 + .5) / s
    AA, BB = np.meshgrid(A, B)
    X, Y = ref.xy(view, AA, BB)
    xi = np.clip(np.round(X).astype(int), 0, 1253); yi = np.clip(np.round(Y).astype(int), 0, 1253)
    fin = view in ('FL', 'FR')
    # base colour sampled from the median-filtered sheet; black (outside the panel) -> nearest painted neighbour
    rgb = ref.base[yi, xi]
    out = ref.classify(rgb, fin)
    bad = ref.a[yi, xi].max(-1) < 35
    if bad.any() and (~bad).any():
        import cv2
        idx = cv2.distanceTransformWithLabels(bad.astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)[1]
        ok = np.argwhere(~bad); lab = np.zeros(idx.max() + 1, int)
        flat = (~bad).ravel(); lbl = idx.ravel()
        src = np.arange(bad.size)
        lab[lbl[flat]] = src[flat]
        out = out.ravel()[lab[idx.ravel()]].reshape(out.shape)
    # 3 x 3 majority filter: no single stray texels along the camo edges
    tones = np.array(sorted(set(out.ravel().tolist())))
    cnt = np.stack([np.pad((out == t).astype(int), 1, mode='edge') for t in tones])
    cnt = sum(cnt[:, 1 + dy:cnt.shape[1] - 1 + dy, 1 + dx:cnt.shape[2] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    out = tones[np.argmax(cnt, 0)]
    if fin:                                          # fin text: thin strokes, from a light median (3) of the sheet
        import cv2
        m3 = cv2.medianBlur(ref.a.astype(np.uint8), 3).astype(float)[yi, xi]
        txt = (m3.mean(-1) > TEXT_LUM) & (yi >= TEXT_Y[0]) & (yi <= TEXT_Y[1])      # 'AK / NAVY / 56425' rows
        out = np.where(txt, WHITE, np.where(out == WHITE, ref.classify(rgb, False), out))
    nseg = 0
    if SEAMS:
        import cv2
        # dark line pixels at SS x resolution: darker than the local blur by > 14 grey levels
        A2 = amin + (np.arange(W * SS) - SS + .5) / (s * SS); B2 = bmin + (np.arange(H * SS) - SS + .5) / (s * SS)
        AA2, BB2 = np.meshgrid(A2, B2); X2, Y2 = ref.xy(view, AA2, BB2)
        x2 = np.clip(np.round(X2).astype(int), 0, 1253); y2 = np.clip(np.round(Y2).astype(int), 0, 1253)
        inside = ref.a[y2, x2].max(-1) >= 35
        dark = (ref.bh[y2, x2] > BH) & inside
        # not the fin text / canopy etc: only where the surrounding camo is a tone
        m = dark.astype(np.uint8) * 255
        segs = cv2.HoughLinesP(m, 1, np.pi / 180, 10, minLineLength=SS * 3, maxLineGap=SS * 1.5)
        lines = np.zeros((H, W), np.uint8); kept = []
        if segs is not None:
            for x1, y1, x2_, y2_ in np.asarray(segs).reshape(-1, 4):
                ang = np.degrees(np.arctan2(y2_ - y1, x2_ - x1)) % 180
                X1, Y1, X2_, Y2_ = x1 / SS, y1 / SS, x2_ / SS, y2_ / SS
                if min(ang, 180 - ang) < 12: Y1 = Y2_ = (Y1 + Y2_) / 2
                elif abs(ang - 90) < 12: X1 = X2_ = (X1 + X2_) / 2
                kept.append((int(round(X1)), int(round(Y1)), int(round(X2_)), int(round(Y2_))))
        from f16_sc_pic import merge
        kept = merge(kept, 4, 3)
        for x1, y1, x2_, y2_ in kept: cv2.line(lines, (x1, y1), (x2_, y2_), 1, 1, lineType=cv2.LINE_8)
        nseg = len(kept)
        ln = np.vectorize(LINE_OF.get)(out)
        # no seams through / next to the fin text
        nt = out == WHITE
        nt = nt | np.roll(nt, 1, 0) | np.roll(nt, -1, 0) | np.roll(nt, 1, 1) | np.roll(nt, -1, 1)
        out = np.where((lines > 0) & ~nt, ln, out)
    return out.astype(np.uint8), amin, bmin, nseg


FLATCOS = float(os.environ.get('N_FLATCOS', '0.9'))
FLATCOS_W = float(os.environ.get('N_FLATCOS_W', '0.7'))


def unlit_level(d, a, P):
    """F16XLE_2B rule (Kuoyi "2B 好"): faces within acos(FLATCOS) of level (wing / stab / spine tops, bottoms) are drawn
    unlit, so FA's noon light doesn't push navy to pale blue and grey to white; the rest stay lit"""
    lim = FLATCOS_W if abs(np.mean(P, 0)[0]) >= 11 else FLATCOS     # wing / flaperons / stabs: 0.7
    if abs(normal(P)[1]) < lim: return
    fl = struct.unpack_from('<H', d, a + 1)[0]
    struct.pack_into('<H', d, a + 1, fl & ~0x20 if fl & 4 else fl & ~0x22 | 0x01)


def fill_mirror(F):
    """left flaperon hook faces read vertex slots loaded on another path (P has None): take the mirror image of the
    right-hand face with the same known corners (any rotation / reversal)"""
    full = [f for f in F.values() if None not in f['P'] and len(f['P']) >= 3]
    for f in F.values():
        P = f['P']
        if None not in P or all(p is None for p in P): continue
        k = len(P); best = None
        for g in full:
            if len(g['P']) != k: continue
            M = [(-x, u, w) for x, u, w in g['P']]
            for seq in (M, M[::-1]):
                for r in range(k):
                    Q = seq[r:] + seq[:r]
                    if all(p is None or tuple(p) == tuple(q) for p, q in zip(P, Q)):
                        best = Q; break
                if best: break
            if best: break
        if best:
            f['P'] = [tuple(q) for q in best]; print('  mirrored corners for face %#x' % f['off'])


def free_mask(c, img, F, core, re_offs):
    """texels used by faces we keep (UV polygons, dilated 1); E0 insignia decals point at FA's ROUND art, not here"""
    H, W = img.shape
    km = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(km)
    def uvs(f):
        k = len(f['idx']); o = f['uvo']; u8 = f['fl'] & 0x100
        return [struct.unpack_from('<BB', c, o + 2 * i) if u8 else struct.unpack_from('<HH', c, o + 4 * i) for i in range(k)]
    polys = [uvs(f) for f in F.values() if f['fl'] & 4 and f['off'] not in re_offs and c[f['off'] - 4] != 0xE0]
    polys += [[tuple(x) for x in f['uv']] for f in core if f['uv'] and f['o'] not in re_offs and c[f['o'] - 4] != 0xE0]
    for p in polys:
        if len(p) >= 2: dr.polygon([tuple(map(float, q)) for q in p], fill=255, outline=255)
    k = np.array(km) > 0; k2 = k.copy()
    k2[1:] |= k[:-1]; k2[:-1] |= k[1:]; k2[:, 1:] |= k[:, :-1]; k2[:, :-1] |= k[:, 1:]
    return k2


def place(occ, h, w, vmax, umax, v0=0):
    """first free (v, u) for an h x w chart inside rows v0..vmax-1, cols 0..umax-1 (integral image test)"""
    sub = occ[v0:vmax, :umax].astype(np.int32)
    I = np.zeros((sub.shape[0] + 1, sub.shape[1] + 1), np.int32); I[1:, 1:] = sub.cumsum(0).cumsum(1)
    if sub.shape[0] < h or sub.shape[1] < w: return None
    S = I[h:, w:] - I[:-h, w:] - I[h:, :-w] + I[:-h, :-w]
    z = np.argwhere(S == 0)
    if not len(z): return None
    v, u = z[0]; return v0 + v, u


def main(src, pic, refpng, dst, dpic, prev=None):
    d, code, c = load(src); ro = code['ro']; d = bytearray(d)
    starts = [a for a, _, _, _ in main_lod(c)]
    F, _ = scan(c, starts)
    img = read_pic(open(pic, 'rb').read()); H0, W0 = img.shape
    js = '/tmp/f16n_core.json'
    subprocess.run(['node', os.path.join(HERE, '..', 'f15', 'fexp.cjs'), src, js], check=True)
    core = json.load(open(js))
    fill_mirror(F)
    skin = [f for f in F.values() if None not in f['P'] and len(f['P']) >= 3 and (f['col'] & 0xFF) and not gear(f)]
    tex = [f for f in skin if f['fl'] & 4 and c[f['off'] - 4] != 0xE0]
    re_offs = {f['off'] for f in tex}
    views = {}
    for f in tex: views.setdefault(view_of(f['P']), []).append(f)
    # model extent of each view for the bbox fit: the faces of the view + (fuselage sides) the canopy / nozzle outline
    allp = [p for f in skin for p in f['P']]
    allp += [p for f in F.values() if None not in f['P'] and not gear(f) and not (f['col'] & 0xFF)
             and min(q[2] for q in f['P']) > -62 for p in f['P']]                # canopy, not the flame planes
    body = [p for p in allp if not (abs(p[0]) < 3 and p[1] >= 10 and p[2] < -25)]
    ext = {}
    for v in views:
        pts = [proj(v, p) for f in views[v] for p in f['P']]
        if v in ('L', 'R'):
            pts += [proj(v, p) for p in body if abs(p[0]) < 12 and p[1] > -12]
        if v in ('T', 'B'):
            pts += [proj(v, p) for p in body if abs(p[0]) < 11.5]
        P = np.array(pts); ext[v] = (P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max())
    # stab / wing panels: full span tip to tip
    if 'WT' in ext and 'WB' in ext:
        a0 = min(ext['WT'][0], -ext['WB'][1]); a1 = max(ext['WT'][1], -ext['WB'][0]); s_ = max(-a0, a1)
        wb = [proj('WT', p)[1] for v in ('WT', 'WB') for f in views[v] if abs(np.mean(f['P'], 0)[0]) >= 14 for p in f['P']]
        b0, b1 = min(wb), max(wb)                    # the wing itself (root LE .. TE), not the strake
        ext['WT'] = (-s_, s_, b0, b1); ext['WB'] = (-s_, s_, b0, b1)
    for k in sorted(ext): print('  view %-2s %3d faces  a %.0f..%.0f  b %.0f..%.0f' % ((k, len(views.get(k, ()))) + ext[k]))
    ref = Ref(refpng, ext)
    canv = {}
    for v in views:
        s = S_FIN if v in ('FL', 'FR') else S_WING if v in ('WT', 'WB') else S_BODY
        canv[v] = build_canvas(ref, v, s) + (s,)
        print('  canvas %-2s %dx%d, %d seams' % (v, canv[v][0].shape[1], canv[v][0].shape[0], canv[v][3]))
    # ---- charts
    keep = free_mask(c, img, F, core, re_offs)
    out = np.vstack([img, np.full((1024 - H0, W0), 255, np.uint8)])
    occ = np.vstack([keep, np.zeros((1024 - H0, W0), bool)])
    charts = []
    for v, fs in views.items():
        cimg, amin, bmin, _, s = canv[v]
        for f in fs:
            UV = np.array([((a - amin) * s + 1, (b - bmin) * s + 1) for a, b in (proj(v, p) for p in f['P'])])
            UVi = np.round(UV).astype(int)
            u0, v0 = UVi.min(0) - 1; u1, v1 = UVi.max(0) + 1
            u0, v0 = max(u0, 0), max(v0, 0); u1, v1 = min(u1, cimg.shape[1] - 1), min(v1, cimg.shape[0] - 1)
            charts.append(dict(f=f, v=v, uv=UVi - (u0, v0), crop=cimg[v0:v1 + 1, u0:u1 + 1]))
    charts.sort(key=lambda t: (-(t['f']['fl'] & 0x100), -t['crop'].shape[0] * t['crop'].shape[1]))
    print('  u8 chart area', sum((t['crop'].shape[0]+1)*(t['crop'].shape[1]+1) for t in charts if t['f']['fl']&0x100), 'free<256', (~occ[:256,:256]).sum())
    rows_used = H0
    for ch in charts:
        h, w = ch['crop'].shape; u8 = ch['f']['fl'] & 0x100
        pos = place(occ, h + 1, w + 1, 256, 256) if u8 else (place(occ, h + 1, w + 1, 1024, W0, v0=256) or place(occ, h + 1, w + 1, 1024, W0))
        assert pos, 'no room for chart %dx%d (%s)' % (w, h, 'u8' if u8 else 'u16')
        pv, pu = pos; occ[pv:pv + h + 1, pu:pu + w + 1] = True
        out[pv:pv + h, pu:pu + w] = ch['crop']; rows_used = max(rows_used, pv + h + 1)
        f = ch['f']; o = f['uvo']
        for i, (uu, vv) in enumerate(ch['uv']):
            uu, vv = int(uu + pu), int(vv + pv)
            if u8:
                assert uu < 256 and vv < 256
                struct.pack_into('<BB', d, ro + o + 2 * i, uu, vv)
            else:
                struct.pack_into('<HH', d, ro + o + 4 * i, uu, vv)
        d[ro + f['off'] + 3] = int(np.bincount(ch['crop'].ravel()).argmax())   # face colour = main tone (LOD fallback)
        unlit_level(d, ro + f['off'], f['P'])
    out = out[:rows_used]
    # ---- flat skin faces: majority tone under the face
    nflat = 0
    for f in skin:
        if f['fl'] & 4: continue
        P = np.array(f['P'], float); cen = P.mean(0)
        if abs(cen[0]) >= 49.5: continue                                     # tip rails stay grey
        if cen[2] < -50 and abs(cen[0]) < 8 and abs(cen[1]) < 8 and not is_fin(P): continue   # nozzle
        v = view_of(P)
        stab = v in ('WT', 'WB') and cen[2] < -40
        if stab: v = 'ST' if v == 'WT' else 'SB'
        pts = [cen] + [P[i] * .6 + cen * .4 for i in range(len(P))]
        if stab:
            # stab panel: full span tip to tip, |x| 0..30, fwd -42..-58
            xy = [(PANELS[v][0] + (p[0] + 30) / 60 * (PANELS[v][2] - PANELS[v][0]),
                   PANELS[v][1] + (-42 - p[2]) / 16 * (PANELS[v][3] - PANELS[v][1])) for p in pts]
        else:
            if v not in ext: continue
            xy = [ref.xy(v, *proj(v, p)) for p in pts]
        cols = [ref.base[int(np.clip(y, 0, 1253)), int(np.clip(x, 0, 1253))] for x, y in xy]
        cols = [cl for cl in cols if cl.max() > 35]
        if not cols: continue
        t = ref.classify(np.array(cols), False)
        new = int(np.bincount(t).argmax())
        d[ro + f['off'] + 3] = new
        fl = struct.unpack_from('<H', d, ro + f['off'] + 1)[0]
        if fl & 2: struct.pack_into('<H', d, ro + f['off'] + 1, fl & ~2 | 1)
        unlit_level(d, ro + f['off'], f['P'])
        nflat += 1
    n = 0
    for a in range(len(d) - 16):
        if d[a] == 0xE2 and d[a + 1] == 0 and d[a + 2:a + 10].lower() == b'_f16.pic':
            d[a + 2:a + 16] = b'_f16n.PIC\0\0\0\0\0'; n += 1
    open(dst, 'wb').write(d); open(dpic, 'wb').write(write_pic(open(pic, 'rb').read(), out))
    print('  %d textured faces re-UVed, %d flat faces recoloured, %d texture names, PIC %d rows' % (len(tex), nflat, n, out.shape[0]))
    if prev:
        pal = np.frombuffer(open(os.path.join(HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()[:768], np.uint8).reshape(256, 3)
        if pal.max() < 64: pal = (pal.astype(int) * 255 // 63).astype(np.uint8)
        for v in canv:
            cimg, amin, bmin, _, s = canv[v]
            im = Image.fromarray(pal[cimg]).resize((cimg.shape[1] * 3, cimg.shape[0] * 3), Image.NEAREST)
            dr = ImageDraw.Draw(im)
            for f in views[v]:
                q = [(((a - amin) * s + 1) * 3, ((b - bmin) * s + 1) * 3) for a, b in (proj(v, p) for p in f['P'])]
                dr.polygon(q, outline=(255, 0, 0))
            im.save(os.path.join(prev, 'canvas_%s.png' % v))
        Image.fromarray(pal[out]).resize((W0 * 2, out.shape[0] * 2), Image.NEAREST).save(os.path.join(prev, 'pic.png'))


if __name__ == '__main__':
    main(*sys.argv[1:])
