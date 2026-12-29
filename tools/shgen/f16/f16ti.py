#!/usr/bin/env python3
"""F16TI = F-16 tiger-stripe livery (Kuoyi 2026-12-29 "製作做F-16虎紋塗裝, 拿我們最早改的 F16.SH 來換塗裝，名稱為
F16TI.SH"; references ref/F16TI_3view.png (top / bottom / left side) and ref/F16TI_texture.png (his painted texture
sheet: both fins = "65" + wings on the left fin, "31 TIGERS" badge on the right fin).

Same method as f16tb.py (Thunderbirds), on F16_36 (MK-83 thin store faces split):
  * every SKIN textured face gets its own copy of its old picture chart (stock texel density, the stock 1-px panel lines
    carry over as seams), moved to free texels; each texel is painted from its WORLD position: face up -> top view,
    down -> bottom view, else side view of the 3-view; fin faces from the sheet's fin panels (left fin "65", right fin
    the tiger badge, mirrored inside its box so it reads right from the right side).
  * colours: the reference RGB (median 3) -> FA palette: fire ramp 179-189 by hue (G/R ratio, red-orange .. yellow),
    near-black 159/158 stripes, greys 147-156 (radome / metal); seams = 2 ramp steps darker.
  * FA lights texels along the palette (lit orange climbs to yellow / white): livery faces are drawn UNLIT (F15J/F16TB
    rule) and a light shade from the face normal is baked into their texels instead (TI_SHADE).
  * untextured skin faces (stabs, small fairings, LOD1/2) take the median colour under them, also unlit.
  * fin unit-badge decal (E0, see-through) skipped with 38; wing national insignia (E0) kept (insignia rule).
usage: f16ti.py F16.SH _F16.PIC F16TI.SH _F16TI.PIC [preview.png]"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_static_faces import load, scan
from sh_subdivide import main_lod
from f16_twoseat import read_pic, write_pic

REF = os.path.join(HERE, 'ref', 'F16TI_3view.png')
SHEET = os.path.join(HERE, 'ref', 'F16TI_texture.png')
# 3-view -> model, fitted by silhouette IoU (top .85, bottom .87, side .80) on F16_36 LOD0
TOP = (262.62, 4.49, 494.74, 4.68)     # col = c0 + x * kx, row = r0 - fwd * kf
BOT = (762.54, -4.52, 495.16, 4.70)    # seen from below (mirrored)
SIDE = (1433.1, 4.75, 471.47, 4.97)    # left side view: col = c0 - fwd * kf, row = r0 - up * ku
# sheet fin panels -> model fin (left / right side, both drawn nose left): col = c0 - fwd * kf, row = r0 - up * ku (IoU .92 / .90)
FINL = (-227.89, 8.62, 1319.21, 9.72); FINR = (92.31, 8.32, 1320.58, 9.77)
FIN_FIT = dict(L=(6, 333, 977, 1219), R=(317, 631, 977, 1219))
SHADE = float(os.environ.get('TI_SHADE', '0.12'))    # baked shading strength (greys; ramp colours go by hue)
LIGHT = np.array([0.35, 1.0, 0.45]); LIGHT /= np.linalg.norm(LIGHT)
LIT = os.environ.get('TI_LIT', '0') == '1'           # 1 = leave faces lit (test only)
TEXCLR = 0x20
LINE_OLD = set(range(145, 160)) | {160}
NOSE_KEEP_F = -50
SEAM_MIN = int(os.environ.get('TI_SEAM_MIN', '14'))
PICFRAC = 0.45
CAND = list(range(179, 190)) + [158, 159] + list(range(147, 157)) + [57, 58]
PAL = None


def palette():
    global PAL
    if PAL is None:
        p = np.frombuffer(open(os.path.join(HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()[:768], np.uint8)
        p = p.reshape(256, 3).astype(float)
        if p.max() < 64: p = p * 255 / 63
        PAL = p
    return PAL


RAMP = list(range(179, 190))      # fire ramp, G/R ratio climbs .15 (red-orange) .. .98 (yellow)
GREYS = list(range(147, 157))


def quant(rgb, seam=None):
    """N x 3 RGB -> palette indices.  Saturated orange / yellow: the ramp entry with the nearest G/R ratio (an RGB
    distance pulls yellows to orange); dark -> near-black 159/158; unsaturated -> nearest grey.  seam: mask of
    stock panel-line texels -> 2 ramp steps darker (redder) / 2 greys darker"""
    pal = palette(); rgb = np.asarray(rgb, float).reshape(-1, 3)
    mx = rgb.max(1); mn = rgb.min(1); sat = (mx - mn) / np.maximum(mx, 1)
    rr = pal[RAMP][:, 1] / pal[RAMP][:, 0]
    ratio = rgb[:, 1] / np.maximum(rgb[:, 0], 1)
    ramp = np.array(RAMP)[np.abs(ratio[:, None] - rr[None]).argmin(1)]
    gl = pal[GREYS].mean(1); grey = np.array(GREYS)[np.abs(rgb.mean(1)[:, None] - gl[None]).argmin(1)]
    out = np.where(mx < 75, np.where(mx < 50, 159, 158), np.where(sat < 0.35, grey, ramp))
    if seam is not None:
        sm = np.asarray(seam, bool).reshape(-1)
        out = np.where(sm & (out >= 179) & (out <= 189), np.maximum(out - 2, 179), out)
        out = np.where(sm & (out >= 147) & (out <= 156), out + 2, out)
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
    return clean(a, bg)


def refsheet():
    im = Image.open(SHEET).convert('RGB')
    raw = np.array(im).astype(float); a = np.array(im.filter(ImageFilter.MedianFilter(3))).astype(float)
    m = raw.max(2) > 30
    lab, _ = ndimage.label(m)
    fins = {}
    for side, (x0, x1, y0, y1) in FIN_FIT.items():
        sub = lab[y0:y1, x0:x1]; ids, cnt = np.unique(sub[sub > 0], return_counts=True)
        fm = np.zeros(m.shape, bool); fm[y0:y1, x0:x1] = sub == ids[cnt.argmax()]
        fm = ndimage.binary_fill_holes(fm)
        fins[side] = fm
    img = a.copy()
    # right fin badge: mirror it inside its box (the fin is mapped LE -> LE, i.e. mirrored on the right side)
    bx0, bx1, by0, by1 = BADGE
    img[by0:by1, bx0:bx1] = img[by0:by1, bx0:bx1][:, ::-1]
    out = {}
    for side, fm in fins.items():
        out[side] = (clean(img, ~fm), fm)
    return out


BADGE = (447, 565, 1047, 1167)          # "31 TIGERS" badge box on the right fin panel of the sheet


VIEW_Y = float(os.environ.get('TI_VIEW_Y', '0.6'))   # |normal up| above this -> top / bottom view, else side
R3 = None; FINS = None


def is_fin(P):
    P = np.asarray(P, float); c = P.mean(0)
    return abs(c[0]) < 3 and P[:, 1].min() >= 9 and c[2] < -25


def paint(P, n, fin=False):
    """RGB (N x 3) of the reference at world points P (x, up, fwd) on a face with normal n"""
    P = np.atleast_2d(P)
    if fin:
        img, _ = FINS['L' if n[0] < 0 else 'R']; c0, kf, r0, ku = FINL if n[0] < 0 else FINR
        col = c0 - P[:, 2] * kf; row = r0 - P[:, 1] * ku
    else:
        img = R3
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
                rgb = np.median(paint(np.array(S), n, is_fin(P)), 0)
                new = int(quant(rgb[None] * shade(n))[0])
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
            d[a + 2:a + 16] = b'_f16ti.PIC\0\0\0\0'; nt += 1
    open(dst, 'wb').write(d); open(dpic, 'wb').write(write_pic(open(pic, 'rb').read(), new))
    moved = sum(1 for g, dv, du in placed if dv or du)
    print('skin faces %d in %d charts (%d moved) | kept-UV faces %d | flat recoloured %d | decals skipped %d | seams %d | '
          'texture names %d | PIC rows %d -> %d | unlit textured %d | mirrored %d' % (len(skin), len(placed), moved, len(keep_uv), nflat, ndec, nseam, nt, H, Hn, nunlit, nmir))
    if preview:
        sys.path.insert(0, os.path.join(HERE, '..', '..', 'fa_render')); import fa_render as R
        Image.fromarray(R.load_palette()[new[::-1]]).resize((W * 3, Hn * 3), 0).save(preview)


if __name__ == '__main__':
    main(*sys.argv[1:])
