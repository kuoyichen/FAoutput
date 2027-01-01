#!/usr/bin/env python3
"""F16TB = F-16C in the USAF Thunderbirds livery (Kuoyi 2026-12-29 "做F-16雷鳥塗裝, 拿我們最早改的 F16.SH 來換塗裝，名稱為
F16TB.SH", reference 3-view ref/F16TB_3view.png: top / bottom / left side on one sheet).

Same-length edit of F16.SH (F16_35) + its own picture _F16TB.PIC (F16 / F16D / F16XL keep _F16.PIC):
  * every SKIN textured face (colour != 0, not landing gear, not a picture face such as the intake / nozzle) gets its own
    copy of its old picture "chart" (faces joined by shared edges with equal UVs move together): the chart is translated
    to free texels (or stays where it was for its first user), so faces that shared texels before (left / right mirror,
    top / bottom, LODs) no longer do.  New UV = old UV + offset (same texel density and orientation, so the stock panel
    lines carry over 1:1 as seam lines).
  * each chart texel is painted from its WORLD position (affine uv -> xyz of its face): face up -> top view, down ->
    bottom view, else side view of the reference, classified into white / red / navy; the stock grey panel-line texels
    become a darker shade of that colour.
  * untextured skin faces get the colour most of their surface falls in; big see-through insignia decals (wing stars,
    fin squadron badge) are skipped with 38 (the livery has its own roundel / USAF / fin art).
usage: f16tb.py F16.SH _F16.PIC F16TB.SH _F16TB.PIC [preview.png]"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_static_faces import load, scan
from sh_subdivide import main_lod
from f16_twoseat import read_pic, write_pic

REF = os.path.join(HERE, 'ref', 'F16TB_3view.png')
# reference -> model (fitted by silhouette IoU: top .89, bottom .89, side .86); x right, up, fwd (SH units)
TOP = (284.0, 4.40, 444.1, 5.01)       # col = c0 + x * kx, row = r0 - fwd * kf
BOT = (836.0, -4.40, 443.7, 4.975)     # seen from below (mirrored)
SIDE = (1554.5, 4.99, 444.0, 4.975)    # left side view: col = c0 - fwd * kf, row = r0 - up * ku
# palette (FA PALETTE.PAL): FA lights texels up / down their ramp, so these were picked from fa_render views at noon
# Faces carrying red / navy are drawn UNLIT (F15J / F14W rule: lit navy climbs to light steel blue, lit red to orange);
# their white texels use WHITE_U (an unlit stand-in for lit white at noon). Pure white faces stay lit.
WHITE = int(os.environ.get('TB_WHITE', '146'))
WHITE_U = int(os.environ.get('TB_WHITE_U', '145'))
RED = int(os.environ.get('TB_RED', '161'))
NAVY = int(os.environ.get('TB_NAVY', '143'))     # F16TB_3: F15CJ dark navy (Kuoyi); _1/_2 had 170 royal blue
SEAM = {WHITE: int(os.environ.get('TB_SEAM_W', '151')), WHITE_U: int(os.environ.get('TB_SEAM_WU', '150')),
        RED: int(os.environ.get('TB_SEAM_R', '178')), NAVY: int(os.environ.get('TB_SEAM_B', '141'))}
UNLIT_FRAC = float(os.environ.get('TB_UNLIT_FRAC', '0.04'))
TEXCLR = 0x20
LINE_OLD = set(range(145, 160)) | {160}   # stock panel-line texels
NOSE_KEEP_F = -50                        # nozzle / tail cone faces aft of this stay stock (bare metal)
SEAM_MIN = int(os.environ.get('TB_SEAM_MIN', '14'))   # F16TB_3: seam blobs smaller than this (texels) are not carried
PICFRAC = 0.45                           # a textured face whose old texels are > this non-0xFF = a picture face (keep)


def classmap():
    img = Image.open(REF).convert('RGB')
    a = np.array(img.filter(ImageFilter.MedianFilter(5))).astype(int); raw = np.array(img).astype(int)
    for x0, x1, y0, y1 in ((1640, 1880, 262, 418), (1690, 1750, 405, 440), (370, 445, 462, 512), (232, 256, 305, 335),
                           (312, 336, 305, 335)):      # fin art / roundels: no median (keeps stars)
        a[y0:y1, x0:x1] = raw[y0:y1, x0:x1]
    # background: the near-black sheet colour connected to the border (the navy (24,34,52) is almost as dark)
    bgc = raw[5, 5]; near = np.abs(raw - bgc).sum(2) < 14
    lab, _ = ndimage.label(near); bg = np.isin(lab, np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    ref = dict(W=(235, 235, 232), G=(165, 165, 165), R=(200, 35, 40), B=(28, 38, 60), B2=(40, 55, 90), D=(80, 80, 80))
    names = list(ref); D = np.stack([np.linalg.norm(a - np.array(ref[k]), axis=2) for k in names])
    cls = np.array(names)[D.argmin(0)]
    cls[cls == 'B2'] = 'B'; cls[(cls == 'G') | (cls == 'D')] = 'W'; cls[bg] = 'K'
    for x0, x1, y0, y1 in ((226, 252, 365, 525), (316, 342, 365, 525), (1500, 1680, 410, 434), (1436, 1484, 398, 434)):
        sub = cls[y0:y1, x0:x1]; sub[sub != 'W'] = 'W'     # small "UNITED STATES AIR FORCE" text / flag box: too small for FA
    m = cls == 'B'; cls[ndimage.binary_closing(m, iterations=2) & ~m & (cls != 'R') & ~bg] = 'B'   # panel lines inside navy
    for x0, x1, y0, y1 in ((252, 316, 190, 335), (1285, 1465, 365, 408), (1795, 1880, 405, 470)):
        sub = cls[y0:y1, x0:x1]; sub[sub == 'B'] = 'W'   # canopy glass / nozzle (those faces keep their stock picture)
    edge = ndimage.binary_dilation(bg, iterations=4) & ~bg & (cls == 'B')   # dark anti-aliased outline of the drawing
    cls[edge] = 'W'
    k = cls == 'K'                                                          # outside: nearest colour (fit slack)
    _, (iy, ix) = ndimage.distance_transform_edt(k, return_indices=True); cls = cls[iy, ix]
    out = np.full(cls.shape, WHITE, np.uint8); out[cls == 'R'] = RED; out[cls == 'B'] = NAVY
    return out


CM = None
VIEW_Y = float(os.environ.get('TB_VIEW_Y', '0.6'))   # |normal up| above this -> top / bottom view, else side (_1/_2: 0.35)
NOSE_RED_F = 70                                     # flat nose-cone faces with centroid ahead of this: red all round


def paint(P, n):
    """palette index for world points P (N x 3: x, up, fwd) on a face with normal n"""
    P = np.atleast_2d(P); h, w = CM.shape
    if n[1] > VIEW_Y: c0, kx, r0, kf = TOP; col = c0 + P[:, 0] * kx; row = r0 - P[:, 2] * kf
    elif n[1] < -VIEW_Y: c0, kx, r0, kf = BOT; col = c0 + P[:, 0] * kx; row = r0 - P[:, 2] * kf
    else: c0, kf, r0, ku = SIDE; col = c0 - P[:, 2] * kf; row = r0 - P[:, 1] * ku
    return CM[np.clip(np.round(row).astype(int), 0, h - 1), np.clip(np.round(col).astype(int), 0, w - 1)]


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
    struct.pack_into('<H', d, a + 1, fl & ~TEXCLR if fl & 4 else (fl & ~0x22) | 0x01)


def is_decal(f, uv):
    return (f['col'] & 0xFF) == 0 and min(np.ptp([t[j] for t in uv]) for j in (0, 1)) >= 100


def uv2world(uv, P):
    """least-squares affine (u, v, 1) -> xyz; None if the UVs are degenerate"""
    U = np.c_[np.array(uv, float), np.ones(len(uv))]
    if np.linalg.matrix_rank(U, tol=1e-6) < 3: return None
    return np.linalg.lstsq(U, np.array(P, float), rcond=None)[0]


def main(src, pic, dst, dpic, preview=None):
    global CM
    CM = classmap()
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
                cl = paint(np.array(S), n); new = np.bincount(cl).argmax()
                if M[2] > NOSE_RED_F: new = RED
                if 4 <= abs(M[0]) <= 8 and M[1] < -7 and -36 < M[2] < -20 and not door: new = NAVY   # ventral fins
                if new != WHITE: unlit(d, ro + f['off'], f['fl'])
                d[ro + f['off'] + 3] = new; nflat += 1
            continue
        uv = get_uv(c, f)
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
    # afterburner frames (f16_flame.SLOTS): the static scan follows only the first frame of the `40 00 03` switch,
    # so frames 2-3 look unused (F16TB_3 had frame 3 at u72 v145 painted over -> broken flame, Kuoyi on F16TI)
    from f16_flame import SLOTS
    for u0, v0, rot in SLOTS:
        w_, h_ = (61, 41) if rot else (41, 61)
        occ[max(0, v0 - 1):v0 + h_ + 1, max(0, u0 - 1):u0 + w_ + 1] = True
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
            n = normal(f['P']); A = uv2world(uv, f['P'])
            if A is None: cl = np.full(len(sel), np.bincount(paint(np.array(f['P'], float), n)).argmax(), np.uint8)
            else:
                X = np.c_[sel[:, 1] + .5, sel[:, 0] + .5, np.ones(len(sel))] @ A
                cl = paint(X, n)
            if np.mean(cl != WHITE) > UNLIT_FRAC:
                unlit(d, ro + f['off'], f['fl']); cl = np.where(cl == WHITE, WHITE_U, cl); nunlit += 1
            o = old[sel[:, 0], sel[:, 1]]
            line = seam_ok[sel[:, 0], sel[:, 1]] & m[sel[:, 0], sel[:, 1]]
            cl = np.where(line, np.vectorize(SEAM.get)(cl), cl); nseam += int(line.sum())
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
            d[a + 2:a + 16] = b'_f16tb.PIC\0\0\0\0'; nt += 1
    open(dst, 'wb').write(d); open(dpic, 'wb').write(write_pic(open(pic, 'rb').read(), new))
    moved = sum(1 for g, dv, du in placed if dv or du)
    print('skin faces %d in %d charts (%d moved) | kept-UV faces %d | flat recoloured %d | decals skipped %d | seams %d | '
          'texture names %d | PIC rows %d -> %d | unlit textured %d | mirrored %d' % (len(skin), len(placed), moved, len(keep_uv), nflat, ndec, nseam, nt, H, Hn, nunlit, nmir))
    if preview:
        sys.path.insert(0, os.path.join(HERE, '..', '..', 'fa_render')); import fa_render as R
        Image.fromarray(R.load_palette()[new[::-1]]).resize((W * 3, Hn * 3), 0).save(preview)


if __name__ == '__main__':
    main(*sys.argv[1:])
