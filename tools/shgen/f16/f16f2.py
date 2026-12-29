#!/usr/bin/env python3
"""MTF2 = Mitsubishi F-2A (JKP F31V.PT, shape mtf2.SH) rebuilt on the new F-16 (F16_36) with Kuoyi's 2026-12-29 F-2
references: ref/F2_3view.png (top / bottom / left side: digital blue sea camo on top + sides, plain blue belly, white
radome) and ref/F2_texture.png (his painted texture sheet; the fin panels carry the 60th Anniversary dragon art and
"43-8524").  Coordinator brief (from Kuoyi "直接修改蓋掉 ... 機鼻雷達罩要改成白色 ... 用 F16.SH 換塗裝").

Method = f16ti.py (each skin chart copied to free texels, painted from the WORLD position of each texel off the 3-view,
stock thin panel lines kept as darker seams, all livery faces UNLIT with a light baked shade, the 3 f16_flame.py AB
frames reserved).  F-2 specifics:
  * colours: nearest FA palette entry among the steel-blue ramp 128-143, the bright blues 169/170, greys 145-159, reds
    161/178/179 (fin dragon); unsaturated light texels (the radome) -> white 145.
  * hinomaru on wings / fuselage of the 3-view painted out (FA factory insignia E0 slots stay: insignia rule); the
    fin unit-badge decal (E0) is skipped with 38 (the fin carries the dragon art).
  * fins from the sheet's LEFT fin panel on both sides (the right side shows it mirrored, like the real jet); on the
    right fin the "43-8524" box and the "60th Anniversary" banner are reflected in place so they read right;
    the fuselage "524" is reflected in place for the right side too.
usage: f16f2.py F16.SH _F16.PIC MTF2.SH _MTF2.PIC [preview.png]"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_static_faces import load, scan
from sh_subdivide import main_lod
from f16_twoseat import read_pic, write_pic

REF = os.path.join(HERE, 'ref', 'F2_3view.png')
SHEET = os.path.join(HERE, 'ref', 'F2_texture.png')
# 3-view -> model, fitted by silhouette IoU on F16_36 LOD0 (top .87, bottom .89, side .88; flame / C4 parts left out)
TOP = (265.91, 4.43, 467.88, 5.11)     # col = c0 + x * kx, row = r0 - fwd * kf
BOT = (764.58, -4.31, 462.37, 5.03)    # seen from below (mirrored)
SIDE = (1477.09, 5.00, 457.50, 4.88)   # left side view: col = c0 - fwd * kf, row = r0 - up * ku
# sheet LEFT fin panel -> model fin (both sides): col = c0 - fwd * kf, row = r0 - up * ku (IoU .88)
FINL = (439.91, 8.12, 1190.77, 8.12)
FIN_BOX = (660, 960, 900, 1112)
NUM_FIN = (710, 791, 1054, 1082)                 # "43-8524" box on the left fin panel (x0, x1, y0, y1)
BANNER = ((857.5, 1045.5), (120.0, -64.0), 70.0, 13.0)   # "60th Anniversary": centre, direction, half length, half width
NUM_SIDE = (1209, 1249, 441, 463)                # fuselage "524" in the side view
SIDE_FIN_ROW = 416                               # side view: rows above this behind SIDE_RED_X1-40 = the fin
SIDE_RED_X1 = 1600                               # side view: red paint-out only ahead of the fin
SHADE = float(os.environ.get('F2_SHADE', '0.10'))    # baked shading strength (greys; ramp colours go by hue)
LIGHT = np.array([0.35, 1.0, 0.45]); LIGHT /= np.linalg.norm(LIGHT)
LIT = os.environ.get('F2_LIT', '0') == '1'           # 1 = leave faces lit (test only)
TEXCLR = 0x20
LINE_OLD = set(range(145, 160)) | {160}
NOSE_KEEP_F = -50
SEAM_MIN = int(os.environ.get('F2_SEAM_MIN', '14'))
PICFRAC = 0.45
CAND = list(range(128, 144)) + [169, 170] + list(range(145, 160)) + [161, 178, 179]
PAL = None


def palette():
    global PAL
    if PAL is None:
        p = np.frombuffer(open(os.path.join(HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()[:768], np.uint8)
        p = p.reshape(256, 3).astype(float)
        if p.max() < 64: p = p * 255 / 63
        PAL = p
    return PAL


def quant(rgb, seam=None):
    """N x 3 RGB -> palette indices (nearest of CAND; light unsaturated -> white 145).  seam: stock panel-line texels
    -> a darker step of the same family"""
    pal = palette(); rgb = np.asarray(rgb, float).reshape(-1, 3)
    C = np.array(CAND); d = ((rgb[:, None, :] - pal[C][None]) ** 2).sum(2)
    out = C[d.argmin(1)]
    mx = rgb.max(1); mn = rgb.min(1); sat = (mx - mn) / np.maximum(mx, 1)
    out = np.where((mx > 165) & (sat < 0.15), 145, out)
    if seam is not None:
        sm = np.asarray(seam, bool).reshape(-1)
        dk = out.copy()
        b = (out >= 128) & (out <= 143); dk[b] = np.minimum(out[b] + 2, 143)
        dk[out == 143] = 158; dk[out == 169] = 170; dk[out == 170] = 143
        g = (out >= 145) & (out <= 157); dk[g] = out[g] + 2
        dk[out == 161] = 178; dk[out == 178] = 177; dk[out == 179] = 178
        out = np.where(sm, dk, out)
    return out.astype(np.uint8)


def clean(img, bg):
    """RGB float image + background mask -> image whose background / dark outline texels take the nearest inside colour"""
    dark = img.max(2) < 70
    edge = ndimage.binary_dilation(bg, iterations=3) & ~bg & dark
    k = bg | edge
    _, (iy, ix) = ndimage.distance_transform_edt(k, return_indices=True)
    return img[iy, ix]


def ref3view():
    im = Image.open(REF).convert('RGB')
    raw = np.array(im).astype(float); a = np.array(im.filter(ImageFilter.MedianFilter(3))).astype(float)
    bgc = raw[5, 5]; near = np.abs(raw - bgc).sum(2) < 30
    lab, _ = ndimage.label(near); bg = np.isin(lab, np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    img = clean(a, bg)
    # hinomaru / red marks painted out (FA E0 insignia stay); white rim taken with them
    red = (raw[:, :, 0] > 150) & (raw[:, :, 1] < 90) & (raw[:, :, 2] < 90)
    red[:, SIDE_RED_X1:] = False
    red = ndimage.binary_dilation(red, iterations=3) & ~bg
    _, (iy, ix) = ndimage.distance_transform_edt(red, return_indices=True)
    img = img[iy, ix]
    # side-view fin (dragon, "43-8524") cleared: fin faces use the sheet panel; the fin-root fairing faces just under
    # it would otherwise pick up the side view's fin lettering (mirrored on the right) -> spine paint extended upwards
    fin = np.zeros(bg.shape, bool); fin[:SIDE_FIN_ROW, SIDE_RED_X1 - 40:] = True
    _, (iy, ix) = ndimage.distance_transform_edt(fin, return_indices=True)
    img = img[iy, ix]
    right = img.copy()                              # right-side variant: "524" reflected in its box
    x0, x1, y0, y1 = NUM_SIDE
    right[y0:y1, x0:x1] = img[y0:y1, x0:x1][:, ::-1]
    return img, right


def reflect_rect(img, src, centre, dirn, hl, hw):
    """reflect the pixels of a rotated rectangle across its own short axis (text in the strip reads the other way)"""
    c = np.array(centre, float); d = np.array(dirn, float); d /= np.linalg.norm(d); nrm = np.array([-d[1], d[0]])
    h, w = img.shape[:2]
    ys, xs = np.mgrid[int(c[1] - hl - hw):int(c[1] + hl + hw) + 1, int(c[0] - hl - hw):int(c[0] + hl + hw) + 1]
    P = np.c_[xs.ravel(), ys.ravel()].astype(float); t = (P - c) @ d; q = (P - c) @ nrm
    k = (np.abs(t) <= hl) & (np.abs(q) <= hw)
    R = P[k] - 2 * t[k][:, None] * d
    img[P[k][:, 1].astype(int), P[k][:, 0].astype(int)] = src[np.clip(np.round(R[:, 1]).astype(int), 0, h - 1),
                                                           np.clip(np.round(R[:, 0]).astype(int), 0, w - 1)]


def refsheet():
    im = Image.open(SHEET).convert('RGB')
    raw = np.array(im).astype(float); a = np.array(im.filter(ImageFilter.MedianFilter(3))).astype(float)
    m = raw.max(2) > 30
    lab, _ = ndimage.label(m)
    x0, x1, y0, y1 = FIN_BOX
    sub = lab[y0:y1, x0:x1]; ids, cnt = np.unique(sub[sub > 0], return_counts=True)
    fm = np.zeros(m.shape, bool); fm[y0:y1, x0:x1] = sub == ids[cnt.argmax()]
    fm = ndimage.binary_fill_holes(fm)
    left = clean(a, ~fm)
    right = left.copy()
    bx0, bx1, by0, by1 = NUM_FIN
    right[by0:by1, bx0:bx1] = left[by0:by1, bx0:bx1][:, ::-1]
    reflect_rect(right, left, *BANNER)
    return dict(L=(left, fm), R=(right, fm))


VIEW_Y = float(os.environ.get('TI_VIEW_Y', '0.6'))   # |normal up| above this -> top / bottom view, else side
R3 = None; FINS = None


def is_fin(P):
    P = np.asarray(P, float); c = P.mean(0)
    return abs(c[0]) < 3 and P[:, 1].min() >= 9 and c[2] < -25


def paint(P, n, fin=False):
    """RGB (N x 3) of the reference at world points P (x, up, fwd) on a face with normal n"""
    P = np.atleast_2d(P)
    if fin:
        img, _ = FINS['L' if n[0] < 0 else 'R']; c0, kf, r0, ku = FINL
        col = c0 - P[:, 2] * kf; row = r0 - P[:, 1] * ku
    else:
        img = R3[0] if n[0] <= 0 else R3[1]
        if n[1] > VIEW_Y: c0, kx, r0, kf = TOP; col = c0 + P[:, 0] * kx; row = r0 - P[:, 2] * kf
        elif n[1] < -VIEW_Y: c0, kx, r0, kf = BOT; col = c0 + P[:, 0] * kx; row = r0 - P[:, 2] * kf
        else: c0, kf, r0, ku = SIDE; col = c0 - P[:, 2] * kf; row = r0 - P[:, 1] * ku
    h, w = img.shape[:2]
    return img[np.clip(np.round(row).astype(int), 0, h - 1), np.clip(np.round(col).astype(int), 0, w - 1)]


def shade(n):
    return 1.0 - SHADE * (1.0 - (float(np.dot(n, LIGHT)) + 1.0) / 2.0)


def normal(P):
    P = np.array(P, float); n = np.zeros(3)
    for i in range(len(P)): n += np.cross(P[i], P[(i + 1) % len(P)])
    return n / (np.linalg.norm(n) + 1e-12)


def get_uv(c, f):
    k = len(f['idx']); o = f['uvo']
    return [struct.unpack_from('<BB', c, o + 2 * i) if f['fl'] & 0x100 else struct.unpack_from('<HH', c, o + 4 * i)
            for i in range(k)]


def poly(uv, shape, outline=True):
    m = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(m).polygon([(u, v) for u, v in uv], fill=1, outline=1 if outline else 0)
    return np.array(m) > 0


def is_gear(f):
    return 'F' in f['via'] and max(p[1] for p in f['P']) < -3


def is_nozzle(P):
    T = np.array(P, float).mean(0)
    return T[2] < NOSE_KEEP_F and np.hypot(T[0], T[1] - 2) < 11


def unlit(d, a, fl):
    if LIT: return
    struct.pack_into('<H', d, a + 1, fl & ~TEXCLR if fl & 4 else (fl & ~0x22) | 0x01)


def is_decal(f, uv):
    return (f['col'] & 0xFF) == 0 and min(np.ptp([t[j] for t in uv]) for j in (0, 1)) >= 100


def uv2world(uv, P):
    """least-squares affine (u, v, 1) -> xyz; None if the UVs are degenerate"""
    U = np.c_[np.array(uv, float), np.ones(len(uv))]
    if np.linalg.matrix_rank(U, tol=1e-6) < 3: return None
    return np.linalg.lstsq(U, np.array(P, float), rcond=None)[0]


def main(src, pic, dst, dpic, preview=None):
    global R3, FINS
    R3 = ref3view(); FINS = refsheet()
    d, code, c = load(src); ro = code['ro']; d = bytearray(d)
    F, _ = scan(c, [a for a, _, _, _ in main_lod(c)])
    for li, (a, _, _, _) in reversed(list(enumerate(main_lod(c)))):     # LOD tag (charts never mix LODs)
        for o in scan(c, [a])[0]: F[o]['lod'] = li
    old = read_pic(open(pic, 'rb').read()); H, W = old.shape
    # faces whose vertices the static scan cannot resolve (left flaperon neutral parts, loaded by their own F0 block):
    # the mirror (x -> -x) of the resolved face with the same UVs
    byuv = {}
    for f in F.values():
        if f['fl'] & 4 and None not in f['P']: byuv.setdefault(frozenset(get_uv(c, f)), f)
    nmir = 0
    for f in F.values():
        if f['fl'] & 4 and None in f['P'] and (f['col'] & 0xFF):
            uv = get_uv(c, f); g = byuv.get(frozenset(uv))
            if g is None: continue
            guv = get_uv(c, g); f['P'] = [(-g['P'][guv.index(t)][0],) + tuple(g['P'][guv.index(t)][1:]) for t in uv]; nmir += 1
    skin, keep_uv, ndec, nflat = [], [], 0, 0
    for f in F.values():
        P = f['P']
        if None in P or len(P) < 3: continue
        if not f['fl'] & 4:
            col = f['col'] & 0xFF
            door = is_gear(f) and col in (147, 156)              # gear doors (closed: in the belly navy)
            if col in (149, 153, 154, 156) and not is_gear(f) and not is_nozzle(P) or door:
                n = normal(P); T = np.array(P, float); M = T.mean(0)
                # sample the face: vertices, centroid, and points between them
                S = [T.mean(0)] + [T[0] + a * (T[i] - T[0]) + b * (T[i + 1] - T[0])
                                   for i in range(1, len(T) - 1) for a in np.linspace(0, 1, 7) for b in np.linspace(0, 1, 7)
                                   if a + b <= 1]
                q = quant(paint(np.array(S), n, is_fin(P)) * shade(n))   # most common colour (a per-channel
                new = int(np.bincount(q).argmax())                        # median of mixed camo lands on grey)
                unlit(d, ro + f['off'], f['fl'])
                d[ro + f['off'] + 3] = new; nflat += 1
            continue
        uv = get_uv(c, f)
        if is_decal(f, uv) and not is_fin(P): continue      # wing national insignia (FA ROUND art, not this PIC): kept
        if is_decal(f, uv):
            struct.pack_into('<Bh', d, ro + f['off'], 0x38, f['end'] - (f['off'] + 3)); ndec += 1; continue
        m = poly(uv, old.shape)
        picf = (old[m] != 0xFF).mean() if m.any() else 0
        sk = (f['col'] & 0xFF) != 0 and not is_gear(f) and picf <= PICFRAC and not is_nozzle(P)
        (skin if sk else keep_uv).append((f, uv, m))
    # reserved texels: every picture still used by a face we do not move, + the LAU tube block of the stores
    occ = np.zeros((1024, W), bool)
    for f, uv, m in keep_uv: occ[:H] |= ndimage.binary_dilation(m, iterations=1)
    occ[188:220, 144:176] = True
    # animated afterburner frames of f16_flame.py (drawn by its own block at the CODE end, not found by the face scan):
    # u210 v307 / v368 (41 x 61) and the third frame turned 90 deg at u72 v145 (61 x 41) - F16TI_1 painted over it
    occ[307:429, 209:252] = True; occ[144:187, 71:134] = True
    occ[H:] = True                           # rows past the old picture only if we have to (opened below)
    # charts: faces sharing an edge (two vertices with equal world point AND equal UV)
    par = list(range(len(skin)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    edge = {}
    inner = [ndimage.binary_erosion(poly(uv, old.shape, False), iterations=1) for f, uv, m in skin]
    for i, (f, uv, m) in enumerate(skin):
        keys = [(tuple(np.round(p, 2)), tuple(t)) for p, t in zip(f['P'], uv)]
        for a in range(len(keys)):
            e = frozenset((keys[a], keys[(a + 1) % len(keys)]))
            if e in edge:
                j = edge[e]; a_, b_ = find(i), find(j)
                if a_ != b_ and skin[i][0].get('lod') == skin[j][0].get('lod') and not (inner[a_] & inner[b_]).any():
                    par[a_] = b_; inner[b_] = inner[b_] | inner[a_]
            else: edge[e] = i
    charts = {}
    for i in range(len(skin)): charts.setdefault(find(i), []).append(i)
    charts = sorted(charts.values(), key=lambda g: (not any(skin[i][0]['fl'] & 0x100 for i in g), -sum(skin[i][2].sum() for i in g)))
    new = np.full((1024, W), 0xFF, np.uint8); new[:H] = old
    freed = np.zeros((H, W), bool)
    for f, uv, m in skin: freed |= m
    freed &= ~occ[:H]
    new[:H][freed] = 0xFF
    placed = []; rows_used = H
    for g in charts:
        mask = np.zeros((H, W), bool)
        for i in g: mask |= skin[i][2]
        u8 = any(skin[i][0]['fl'] & 0x100 for i in g)
        ys, xs = np.nonzero(mask); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = np.pad(mask[y0:y1, x0:x1], 1); sub = ndimage.binary_dilation(sub, iterations=1)
        bh, bw = sub.shape; oy, ox = y0 - 1, x0 - 1
        vmax = 256 if u8 else 1024
        def fits(ty, tx):
            if ty < 0 or tx < 0 or ty + bh > vmax or tx + bw > W: return False
            return not (occ[ty:ty + bh, tx:tx + bw] & sub).any()
        spot = (oy, ox) if fits(oy, ox) and (u8 or oy >= 256) else None
        if spot is None:
            from scipy.signal import fftconvolve
            for grow in (False, True):
                if grow:
                    if u8: break
                    if occ[H:].all(): occ[H:] = False
                lim = vmax if grow else min(H, vmax)
                top = 0 if u8 else 256
                region = occ[top:lim].astype(float)
                if region.shape[0] < bh: continue
                cv = fftconvolve(region, sub[::-1, ::-1].astype(float), mode='valid')
                ok = np.argwhere(cv < 0.5)
                if len(ok): spot = (ok[0][0] + top, ok[0][1]); break
        assert spot is not None, 'no room for chart of %d faces (%dx%d, u8=%d)' % (len(g), bw, bh, u8)
        ty, tx = spot; occ[ty:ty + bh, tx:tx + bw] |= sub; rows_used = max(rows_used, ty + bh)
        placed.append((g, ty - oy, tx - ox))
    Hn = max(H, rows_used); assert Hn <= 1024
    # stock seam texels: long panel-line networks only; small compact blobs (old stencils, rescue arrows, tiny
    # markings drawn in grey) are dropped (Kuoyi F16TB_2: odd marks on the nose)
    lm = np.isin(old, list(LINE_OLD)); lab8, nl = ndimage.label(lm, structure=np.ones((3, 3)))
    sl = ndimage.find_objects(lab8)
    small = np.zeros(nl + 1, bool)
    for k, s_ in enumerate(sl, 1):
        if s_ is not None and max(s_[0].stop - s_[0].start, s_[1].stop - s_[1].start) < SEAM_MIN: small[k] = True
    seam_ok = lm & ~small[lab8]
    seam_ok &= ~ndimage.binary_opening(lm, np.ones((2, 2), bool))   # thin 1-px lines only, not solid stock panels
    # paint
    nseam = nunlit = 0
    for g, dv, du in placed:
        lab = np.full((H, W), -1, int)
        for i in g:
            lab[skin[i][2]] = i
        # gutter: nearest face label for texels within 1 of the chart
        mask = lab >= 0
        if (~mask).any():
            dist, (iy, ix) = ndimage.distance_transform_edt(~mask, return_indices=True)
            ring = (dist > 0) & (dist <= 1.5)
            lab[ring] = lab[iy[ring], ix[ring]]
        for i in g:
            f, uv, m = skin[i]
            sel = np.argwhere(lab == i)
            if not len(sel): continue
            n = normal(f['P']); A = uv2world(uv, f['P']); fin = is_fin(f['P'])
            if A is None: rgb = np.repeat(np.median(paint(np.array(f['P'], float), n, fin), 0)[None], len(sel), 0)
            else:
                X = np.c_[sel[:, 1] + .5, sel[:, 0] + .5, np.ones(len(sel))] @ A
                rgb = paint(X, n, fin)
            rgb = rgb * shade(n)
            unlit(d, ro + f['off'], f['fl']); nunlit += 1
            line = seam_ok[sel[:, 0], sel[:, 1]] & m[sel[:, 0], sel[:, 1]]
            nseam += int(line.sum())
            cl = quant(rgb, line)
            d[ro + f['off'] + 3] = int(np.bincount(cl).argmax())
            new[sel[:, 0] + dv, sel[:, 1] + du] = cl
        for i in g:
            f, uv, m = skin[i]
            for k, (u, v) in enumerate(uv):
                nu, nv = u + du, v + dv
                if f['fl'] & 0x100:
                    assert 0 <= nu <= 255 and 0 <= nv <= 255; struct.pack_into('<BB', d, ro + f['uvo'] + 2 * k, nu, nv)
                else: struct.pack_into('<HH', d, ro + f['uvo'] + 4 * k, nu, nv)
    new = new[:Hn]
    nt = 0
    for a in range(len(d) - 16):                                    # texture names
        if d[a] == 0xE2 and d[a + 1] == 0 and d[a + 2:a + 10].lower() == b'_f16.pic':
            d[a + 2:a + 16] = b'_mtf2.PIC\0\0\0\0\0'; nt += 1
    open(dst, 'wb').write(d); open(dpic, 'wb').write(write_pic(open(pic, 'rb').read(), new))
    moved = sum(1 for g, dv, du in placed if dv or du)
    print('skin faces %d in %d charts (%d moved) | kept-UV faces %d | flat recoloured %d | decals skipped %d | seams %d | '
          'texture names %d | PIC rows %d -> %d | unlit textured %d | mirrored %d' % (len(skin), len(placed), moved, len(keep_uv), nflat, ndec, nseam, nt, H, Hn, nunlit, nmir))
    if preview:
        sys.path.insert(0, os.path.join(HERE, '..', '..', 'fa_render')); import fa_render as R
        Image.fromarray(R.load_palette()[new[::-1]]).resize((W * 3, Hn * 3), 0).save(preview)


if __name__ == '__main__':
    main(*sys.argv[1:])
