#!/usr/bin/env python3
"""F16CCV = YF-16 CCV livery (Kuoyi 2026-12-29 "做F-16 CCV ... 實機圖與塗裝如附檔"): white airframe, orange wings / fin top /
fuselage-side flash, navy spine + fin band, black anti-glare; reference 3-view ref/F16CCV_3view.png (top / bottom / left).
Method = f16tb.py (each skin chart copied to free texels, painted from the world position of each texel off the 3-view,
stock panel lines kept as darker seams, faces carrying colour drawn unlit). Differences from F16TB:
  * FA factory national insignia stay (standing rule): the wing / fuselage E0 insignia faces are kept, the stars of the
    3-view are painted out; only the fin squadron badge (E0 slots on the fin) is skipped (the fin carries CCV art).
  * small lettering of the 3-view ("U.S.AIR FORCE" on the sides / spine) is left out (too small for FA texels);
    "USAF" on the left wing and "CCV" on the fin are kept (01567 on the fin band is too small: plain navy band).
  * canards (f16_canard.py, untextured colour 146) stay white like the real aircraft.
usage: f16ccv.py IN.SH _F16.PIC F16CCV.SH _F16CCV.PIC [preview.png]"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_static_faces import load, scan
from sh_subdivide import main_lod
from f16_twoseat import read_pic, write_pic

REF = os.path.join(HERE, 'ref', 'F16CCV_3view.png')
# reference -> model (fitted by silhouette IoU on F16CCV_1 without stores: top .82, bottom .83, side .81)
TOP = (259.92, 4.52, 510.89, 4.52)     # col = c0 + x * kx, row = r0 - fwd * kf
BOT = (735.12, -4.53, 514.28, 4.53)    # seen from below (mirrored)
SIDE = (1410.74, 4.78, 465.38, 4.78)   # left side view: col = c0 - fwd * kf, row = r0 - up * ku
# palette (FA PALETTE.PAL): FA lights texels up / down their ramp, so these were picked from fa_render views at noon
# Faces carrying red / navy are drawn UNLIT (F15J / F14W rule: lit navy climbs to light steel blue, lit red to orange);
# their white texels use WHITE_U (an unlit stand-in for lit white at noon). Pure white faces stay lit.
WHITE = int(os.environ.get('TB_WHITE', '146'))
WHITE_U = int(os.environ.get('TB_WHITE_U', '145'))
RED = int(os.environ.get('CCV_ORANGE', '181'))  # orange (226, 68, 12), unlit
NAVY = int(os.environ.get('CCV_NAVY', '143'))    # F15CJ / F16TB_3 dark navy, unlit
BLACK = int(os.environ.get('CCV_BLACK', '159'))  # anti-glare, unlit
SEAM = {WHITE: 151, WHITE_U: 150, RED: int(os.environ.get('CCV_SEAM_O', '179')), NAVY: 141, BLACK: 157}
UNLIT_FRAC = float(os.environ.get('TB_UNLIT_FRAC', '0.04'))
TEXCLR = 0x20
LINE_OLD = set(range(145, 160)) | {160}   # stock panel-line texels
NOSE_KEEP_F = -50                        # nozzle / tail cone faces aft of this stay stock (bare metal)
SEAM_MIN = int(os.environ.get('TB_SEAM_MIN', '14'))   # F16TB_3: seam blobs smaller than this (texels) are not carried
PICFRAC = 0.45                           # a textured face whose old texels are > this non-0xFF = a picture face (keep)


def classmap():
    img = Image.open(REF).convert('RGB')
    raw = np.array(img).astype(int); a = np.array(img.filter(ImageFilter.MedianFilter(3))).astype(int)
    bgc = raw[5, 5]; near = np.abs(raw - bgc).sum(2) < 30
    lab, _ = ndimage.label(near); bg = np.isin(lab, np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    ref = dict(W=(232, 227, 222), G=(165, 160, 150), C=(102, 97, 79), D=(85, 85, 85), O=(209, 82, 43), O2=(178, 60, 29),
               O3=(235, 110, 70), B=(43, 67, 103), B2=(30, 45, 80), K=(22, 21, 18))
    names = list(ref); D = np.stack([np.linalg.norm(a - np.array(ref[k]), axis=2) for k in names])
    cls = np.array(names)[D.argmin(0)]
    cls[np.isin(cls, ('O2', 'O3'))] = 'O'; cls[cls == 'B2'] = 'B'; cls[np.isin(cls, ('G', 'C', 'D'))] = 'W'; cls[bg] = 'X'
    # national insignia of the 3-view painted out (FA's own E0 insignia are drawn): wing star -> orange, side star -> white
    for x0, x1, y0, y1, k in ((340, 440, 520, 565, 'O'), (1545, 1610, 425, 462, 'W'),
                              # small lettering: U.S.AIR FORCE on the spine sides / fuselage side, the flag box
                              (210, 245, 360, 500, 'W'), (275, 310, 360, 500, 'W'), (1285, 1425, 430, 458, 'W'),
                              (1130, 1165, 452, 470, 'W'), (1205, 1255, 430, 445, 'W')):
        sub = cls[y0:y1, x0:x1]; sub[sub != 'X'] = k
    sub = cls[400:432, 1560:1680]; sub[sub == 'W'] = 'B'   # 01567 on the fin band: too small for the fin texels
    for x0, x1, y0, y1 in ((236, 288, 225, 330), (1130, 1300, 395, 435), (700, 770, 735, 810), (215, 300, 740, 810),
                           (1670, 1720, 430, 505)):
        sub = cls[y0:y1, x0:x1]; sub[sub == 'K'] = 'W'   # canopy glass / nozzles (stock pictures there)
    edge = ndimage.binary_dilation(bg, iterations=4) & ~bg & np.isin(cls, ('K', 'B'))   # dark outline of the drawing
    cls[edge] = 'W'
    for kk in ('K', 'B'):                                   # stencils / specks: small dark blobs -> white
        lab2, n2 = ndimage.label(cls == kk); sz = ndimage.sum(np.ones_like(lab2), lab2, range(1, n2 + 1))
        cls[np.isin(lab2, 1 + np.nonzero(sz < 60)[0])] = 'W'
    k = cls == 'X'
    dist, (iy, ix) = ndimage.distance_transform_edt(k, return_indices=True); cls = cls[iy, ix]
    cls[dist > 6] = 'W'                                     # fit slack: nearest colour only just outside the drawing
    out = np.full(cls.shape, WHITE, np.uint8); out[cls == 'O'] = RED; out[cls == 'B'] = NAVY; out[cls == 'K'] = BLACK
    return out


CM = None
VIEW_Y = float(os.environ.get('TB_VIEW_Y', '0.6'))   # |normal up| above this -> top / bottom view, else side (_1/_2: 0.35)
BELLY_Y = float(os.environ.get('CCV_BELLY_Y', '-0.7'))   # faces facing down more than this: white unlit (white belly)
NOSE_RED_F = 70                                     # flat nose-cone faces with centroid ahead of this: red all round


# fin: the model fin (LE (fwd -27, up 11) -> (-54, 35), TE (-60, 11) -> (-65, 35)) is mapped row by row onto the
# 3-view fin (root row 420 .. tip row 291, LE / TE columns from its silhouette) so the fin art fits the fin exactly
FIN_M = dict(up0=11, up1=35, le0=-27, le1=-54, te0=-60, te1=-65)
FIN_R = dict(r0=420, r1=291)
CCV_BOX = [(335, 389, 1604, 1695)]   # "CCV": mirrored for the right side of the fin
CM_R = None


def fin_edges():
    img = np.array(Image.open(REF).convert('RGB')).astype(int); bg = np.abs(img - img[5, 5]).sum(2) < 30
    # LE / TE as straight lines fitted to the silhouette between rows 295 and 400 (below 400 the spine fillet starts)
    rows = np.arange(296, 401); le = []; te = []
    for r in rows:
        xs = np.nonzero(~bg[r, 1450:1774])[0] + 1450; le.append(xs.min()); te.append(xs.max())
    return np.polyfit(rows, le, 1), np.polyfit(rows, te, 1)


FIN_LE = FIN_TE = None


def paint(P, n):
    """palette index for world points P (N x 3: x, up, fwd) on a face with normal n"""
    P = np.atleast_2d(P); h, w = CM.shape
    if abs(n[1]) <= VIEW_Y and abs(n[0]) < 0.8 and np.all(np.abs(P[:, 0]) > 13) and np.all(np.abs(P[:, 1]) < 5):
        n = (0, 1 if n[1] >= 0 else -1, 0)               # wing leading-edge flaps / tips: plan view (orange both sides)
    if n[1] > VIEW_Y: c0, kx, r0, kf = TOP; col = c0 + P[:, 0] * kx; row = r0 - P[:, 2] * kf
    elif n[1] < -VIEW_Y: c0, kx, r0, kf = BOT; col = c0 + P[:, 0] * kx; row = r0 - P[:, 2] * kf
    else:
        c0, kf, r0, ku = SIDE; col = c0 - P[:, 2] * kf; row = r0 - P[:, 1] * ku
        fin = (np.abs(P[:, 0]) < 3) & (P[:, 1] >= FIN_M['up0'] - 0.5)
        if fin.any():
            Q = P[fin]; t = (Q[:, 1] - FIN_M['up0']) / (FIN_M['up1'] - FIN_M['up0'])
            le = FIN_M['le0'] + t * (FIN_M['le1'] - FIN_M['le0']); te = FIN_M['te0'] + t * (FIN_M['te1'] - FIN_M['te0'])
            s = (Q[:, 2] - le) / (te - le)
            rr = FIN_R['r0'] + t * (FIN_R['r1'] - FIN_R['r0'])
            lc = np.polyval(FIN_LE, rr); tc = np.polyval(FIN_TE, rr)
            row = row.astype(float); col = col.astype(float)
            row[fin] = rr; col[fin] = lc + s * (tc - lc)
        if n[0] > 0.3:                                   # right side: lettering mirrored back to read left -> right
            return rules(P, n, CM_R[np.clip(np.round(row).astype(int), 0, h - 1), np.clip(np.round(col).astype(int), 0, w - 1)])
    return rules(P, n, CM[np.clip(np.round(row).astype(int), 0, h - 1), np.clip(np.round(col).astype(int), 0, w - 1)])


# F16CCV_2 (Kuoyi 2026-12-29 23:18): radome all navy; cockpit front -> radome white (no navy / black); no navy under the fin
# (messy) -> navy only on the spine strip behind the canopy; stray black specks elsewhere white
RADOME_F = float(os.environ.get('CCV_RADOME_F', '70'))
WSCREEN_F = 56                                     # windscreen / canopy front (canopy faces keep their stock picture)
SPINE = dict(f0=-20, f1=24, up=8, x=4.5)


def rules(P, n, cl):
    cl = np.array(cl, np.uint8, copy=True); x, up, fw = P[:, 0], P[:, 1], P[:, 2]
    spine = (fw > SPINE['f0']) & (fw < SPINE['f1']) & (up >= SPINE['up']) & (np.abs(x) <= SPINE['x'])
    cl[(cl == NAVY) & ~spine] = WHITE
    plan = abs(n[1]) > VIEW_Y
    cl[(cl == BLACK) & ((fw <= WSCREEN_F) | (fw > RADOME_F)) & ~(plan & (np.abs(x) >= 13))] = WHITE   # wing "USAF" stays
    if n[1] > VIEW_Y: cl[(cl == RED) & (np.abs(x) < 6)] = WHITE      # orange speck line on the rear spine top (messy)
    if n[1] < -VIEW_Y: cl[(cl == RED) & (np.abs(x) < 9)] = WHITE     # belly: orange specks next to the wing roots
    cl[(fw > WSCREEN_F) & (fw <= RADOME_F) & np.isin(cl, (NAVY, BLACK))] = WHITE
    cl[fw > RADOME_F] = NAVY
    return cl


def mirror_letters(cm):
    out = cm.copy()
    for r0, r1, c0, c1 in CCV_BOX:
        sub = cm[r0:r1, c0:c1]; let = sub == WHITE
        band = np.bincount(sub[~let]).argmax()
        out[r0:r1, c0:c1] = np.where(let[:, ::-1], WHITE, band)
    return out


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
    global CM, CM_R, FIN_LE, FIN_TE
    CM = classmap(); CM_R = mirror_letters(CM); FIN_LE, FIN_TE = fin_edges()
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
                if new == WHITE and n[1] < BELLY_Y: new = WHITE_U       # belly white: unlit (lit white goes dark grey)
                if new != WHITE: unlit(d, ro + f['off'], f['fl'])
                d[ro + f['off'] + 3] = new; nflat += 1
            continue
        uv = get_uv(c, f)
        if is_decal(f, uv):          # F16CCV_2 (Kuoyi "去掉主翼國徽與機尾中隊徽"): wing insignia + fin badge off
            struct.pack_into('<Bh', d, ro + f['off'], 0x38, f['end'] - (f['off'] + 3)); ndec += 1; continue
        m = poly(uv, old.shape)
        picf = (old[m] != 0xFF).mean() if m.any() else 0
        sk = (f['col'] & 0xFF) != 0 and not is_gear(f) and picf <= PICFRAC and not is_nozzle(P)
        (skin if sk else keep_uv).append((f, uv, m))
    # reserved texels: every picture still used by a face we do not move, + the LAU tube block of the stores
    occ = np.zeros((1024, W), bool)
    for f, uv, m in keep_uv:
        if not is_decal(f, uv):      # E0 insignia faces draw FA's insignia art, not texels of this picture
            occ[:H] |= ndimage.binary_dilation(m, iterations=1)
    occ[188:220, 144:176] = True
    occ[144:187, 71:134] = True              # F16CCV_2 (Kuoyi: stray colours in the AB flame): the 3rd flame frame (u72 v145,
    occ[306:430, 208:254] = True             # turned) and frames 1/2 (u210 v307 / v368) are drawn by the op-40 switch the
                                             # static face scan does not follow -> never pack charts over them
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
            if np.mean(cl != WHITE) > UNLIT_FRAC or n[1] < BELLY_Y:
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
            d[a + 2:a + 16] = b'_f16ccv.PIC\0\0\0'; nt += 1
    open(dst, 'wb').write(d); open(dpic, 'wb').write(write_pic(open(pic, 'rb').read(), new))
    moved = sum(1 for g, dv, du in placed if dv or du)
    print('skin faces %d in %d charts (%d moved) | kept-UV faces %d | flat recoloured %d | decals skipped %d | seams %d | '
          'texture names %d | PIC rows %d -> %d | unlit textured %d | mirrored %d' % (len(skin), len(placed), moved, len(keep_uv), nflat, ndec, nseam, nt, H, Hn, nunlit, nmir))
    if preview:
        sys.path.insert(0, os.path.join(HERE, '..', '..', 'fa_render')); import fa_render as R
        Image.fromarray(R.load_palette()[new[::-1]]).resize((W * 3, Hn * 3), 0).save(preview)


if __name__ == '__main__':
    main(*sys.argv[1:])
