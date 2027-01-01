#!/usr/bin/env python3
"""F16IS livery (Kuoyi 2026-12-29 "做F-16沙漠塗裝, 拿有機背有CFT換塗裝"): Israeli F-16I Sufa three-tone desert camo
(sand / brown / green on top and sides, light grey underside, scorpion + "516" on the fin) on the two-seat spine + CFT
F16I.SH (F16I_5).  Reference: his 3-view (top / bottom / left side, src/is_tex/F16IS_ref.png).

Same-length edits of F16I.SH only (the file is full, ~30 B CODE left) + its own _F16IS.PIC:
  * E2 texture names _f16.PIC -> _f16is.PIC;
  * every textured skin face keeps its UV shape; its texels are repainted from the WORLD position of each texel
    (affine uv -> xyz per face, f16xle.raster): side-facing texels from the side view, up-facing from the top view,
    down-facing = grey.  Left / right faces share texels on the stock F-16, so the camo is mirror symmetric (canonical
    point x = |x|).  Stock seam lines are kept: a grey seam texel becomes the camo colour 2-3 ramp steps darker, the
    see-through FF texels become the plain camo colour; other colours (markings, stencils) stay.
  * faces that share texels with faces of another colour class (wing top / bottom) and the right side of the fin
    (so "516" reads correctly there) are MOVED: their UVs (u16 faces only) get an offset into new rows added to the
    picture (same bytes), the old texels copied there first so the seams come along;
  * untextured skin faces (main LOD + far LODs) get one colour each (majority at their points), Gouraud 0x02 cleared
    (else the face colour is ignored, SU57A lesson);
  * the fin unit-badge decal (FA nose-art slot, col 0, big UV) is skipped with a 38 jump, so the scorpion shows.
  National insignia (wing decals, FA's E0 slots) are kept (insignia rule).
usage: f16is.py F16I.SH _F16.PIC REF.png F16IS.SH _F16IS.PIC [preview.png]"""
import os, struct, sys
import numpy as np
import cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_static_faces import load, scan
from sh_subdivide import main_lod
from f16_twoseat import read_pic, write_pic
from f16xle import raster, gear

# ---- reference registration (his 3-view, 1774 x 887): side view nose (fwd 88) x 1009, fin tip TE (fwd -65) x 1740,
# fin tip (up 35) y 295, ventral fin (up -13) y 536; top view nose y 36, nozzle (fwd -61) y 808, centre x 262.5,
# wing tip (x 49) 221.5 px out.  Checked with a wire overlay.
SX, SY = (1740 - 1009) / 153.0, (536 - 295) / 48.0
TY, TX = (808 - 36) / 149.0, 221.5 / 49.0
side_px = lambda f, u: (1009 + (88 - f) * SX, 295 + (35 - u) * SY)
top_px = lambda x, f: (262.5 + x * TX, 36 + (88 - f) * TY)
CANOPY = [(1150, 1335, 400, 448), (236, 292, 185, 380)]
SIDE_BOX, TOP_BOX = (1000, 1774, 280, 560), (20, 510, 20, 830)

# ---- colour classes: reference RGB -> FA palette index (factory desert F16E uses 82 / 92 / 103; ramps 80-95 sand-brown,
# 96-111 green, 144-159 grey; lower index = lighter)
TAN, GRN, BRN, GRY = (int(v) for v in os.environ.get('IS_COLS', '86,103,93,150').split(','))
CLS = [  # name, ref RGB, FA index, seam index
    ('tan', (215, 197, 161), TAN, TAN + 3), ('green', (175, 180, 140), GRN, GRN + 3), ('brown', (137, 108, 74), BRN, BRN + 2),
    ('grey', (183, 184, 186), GRY, GRY + 4), ('radome', (135, 135, 137), 152, 155), ('dark', (70, 70, 68), 157, 157),
    ('cream', (236, 222, 190), 82, 82), ('red', (170, 40, 40), 161, 161), ('black', (30, 30, 34), 92, 94),
    ('white', (240, 240, 240), 145, 145), ('digit', (60, 66, 78), 157, 157)]
IDX = {n: i for i, (n, _, _, _) in enumerate(CLS)}
SEAM = {fa: s for _, _, fa, s in CLS}
GREY = IDX['grey']
FIN_ROOT = (11.5, 9.0)                      # fin root height: ours (spine) / the drawing's
DIGITS = (-45.5, -35.0, 10.0, 16.5)          # fwd0, fwd1, up0, up1 of "516" on the fin (mirrored on the right side)
TEXNAME = os.environ.get('IS_TEX', '_f16is.PIC')  # E2 texture name (F16G / F16BK reuse this tool)
FIN_K = int(os.environ.get('IS_FINK', '2'))     # fin texel density factor
FIN = lambda m: m[1] > 9 and m[2] < -36 and abs(m[0]) < 4


def class_map(img, box, keep_detail):
    """class index per pixel inside box (median-filtered so panel lines vanish), background -> nearest class"""
    x0, x1, y0, y1 = box
    a = img[y0:y1, x0:x1]
    bg = np.array([54, 55, 44])
    mask = np.abs(a.astype(int) - bg).sum(2) > 40
    for cx0, cx1, cy0, cy1 in CANOPY:               # one-seat canopy glass of the drawing: filled from the camo around it
        sub = mask[max(cy0 - y0, 0):max(cy1 - y0, 0), max(cx0 - x0, 0):max(cx1 - x0, 0)]
        dk = a[max(cy0 - y0, 0):max(cy1 - y0, 0), max(cx0 - x0, 0):max(cx1 - x0, 0)].astype(int).sum(2) < 480
        sub[dk] = False
    sm = (a if keep_detail == 2 else cv2.medianBlur(a, 3 if keep_detail else 5)).astype(float)
    ref = np.array([c for _, c, _, _ in CLS], float)
    cl = np.argmin(((sm[:, :, None, :] - ref[None, None]) ** 2).sum(3), axis=2)
    if not keep_detail:   # mode filter: small specks -> neighbours
        k = np.ones((5, 5), np.uint8); votes = np.stack([cv2.filter2D((cl == i).astype(np.uint8), -1, k) for i in range(len(CLS))])
        cl = np.argmax(votes, 0)
    # background: nearest silhouette pixel's class
    mask = cv2.erode(mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0   # drawing outline / anti-aliased edge out
    inv = (~mask).astype(np.uint8)
    _, lab = cv2.distanceTransformWithLabels(inv, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(inv == 0); zl = lab[inv == 0]
    lut = np.zeros((lab.max() + 1, 2), int); lut[zl] = np.stack([ys, xs], 1)
    yy, xx = lut[lab, 0], lut[lab, 1]
    return cl[yy, xx], (x0, y0)


FIN_BOX = (1530, 1745, 288, 432)            # the fin of the side view
FIN_TIP_Y = 326                             # green fin tip above this
DIGIT_BOX = (1601, 1642, 396, 417)          # "516"
BADGE = (1689.5, 329, 7, 9.5)               # red squadron badge: centre, red radius, white ring radius


def clean_fin(img):
    """the drawing's fin redrawn crisply: every pixel snapped to brown / sand (green only on the tip), "516" redrawn with
    a stroke font (the drawing's 2-px digits fall apart when resampled), the badge redrawn as a red disc in a white ring"""
    img = img.copy(); x0, x1, y0, y1 = FIN_BOX
    a = img[y0:y1, x0:x1].astype(float)
    bg = np.abs(a - np.array([54, 55, 44])).sum(2) <= 40
    pal = {'brown': (137, 108, 74), 'tan': (215, 197, 161), 'green': (175, 180, 140)}
    keys = list(pal); ref = np.array([pal[k] for k in keys], float)
    dist = ((a[:, :, None] - ref[None, None]) ** 2).sum(3)
    yy = np.arange(y0, y1)[:, None] + np.zeros((1, x1 - x0))
    dist[:, :, 2][yy > FIN_TIP_Y] = 1e12
    out = ref[np.argmin(dist, 2)]
    red = (a[:, :, 0] > a[:, :, 1] + 50); out[red] = (170, 40, 40)
    out[bg] = (54, 55, 44)
    img[y0:y1, x0:x1] = out.astype(np.uint8)
    dx0, dx1, dy0, dy1 = DIGIT_BOX
    img[dy0 - 1:dy1 + 2, dx0 - 2:dx1 + 3] = pal['tan']
    sc = cv2.getTextSize('516', cv2.FONT_HERSHEY_SIMPLEX, 1.0, 3)[0]
    k = (dy1 - dy0) / sc[1]
    th = max(2, int(round(3 * k)))
    w = cv2.getTextSize('516', cv2.FONT_HERSHEY_SIMPLEX, k, th)[0][0]
    cv2.putText(img, '516', (int((dx0 + dx1 - w) / 2), dy1), cv2.FONT_HERSHEY_SIMPLEX, k, (60, 66, 78), th, cv2.LINE_8)
    cx, cy, r0, r1 = BADGE
    cv2.circle(img, (int(round(cx)), int(round(cy))), int(r1), (240, 240, 240), -1, cv2.LINE_8)
    cv2.circle(img, (int(round(cx)), int(round(cy))), int(r0), (170, 40, 40), -1, cv2.LINE_8)
    return img


class Ref:
    def __init__(s, png):
        img = np.array(Image.open(png).convert('RGB'))
        s.side, s.so = class_map(img, SIDE_BOX, False)
        s.sided, _ = class_map(clean_fin(img), SIDE_BOX, 2)   # fin decals (scorpion / 516 / badge), crisp
        s.top, s.to = class_map(img, TOP_BOX, False)
        x0, x1, y0, y1 = SIDE_BOX                          # silhouette top per column of the side view
        m = np.abs(img[y0:y1, x0:x1].astype(int) - np.array([54, 55, 44])).sum(2) > 40
        s.top_y = np.where(m.any(0), m.argmax(0) + y0, y1)

    def topy(s, x):
        return s.top_y[min(max(int(round(x)) - SIDE_BOX[0], 0), len(s.top_y) - 1)]

    def at(s, m, o, px):
        x, y = int(round(px[0] - o[0])), int(round(px[1] - o[1]))
        return m[min(max(y, 0), m.shape[0] - 1), min(max(x, 0), m.shape[1] - 1)]

    def cls(s, p, n, right_fin=False):
        x, u, f = p; ax = abs(x)
        nx, nu = abs(n[0]), n[1]
        if nu < -0.4: return GREY
        if nx >= abs(nu) * 0.9:                           # side-facing
            fin = u > 9.5 and f < -36 and ax < 4
            if fin: u = 35 - (35 - u) * (35 - FIN_ROOT[1]) / (35 - FIN_ROOT[0])   # our fin root sits higher (spine)
            elif side_px(f, u)[1] < s.topy(side_px(f, u)[0]) + 4:       # above the drawing's (one-seat) back: top view
                return s.cls(p, (0, 1, 0))
            if fin and right_fin and DIGITS[0] <= f <= DIGITS[1] and DIGITS[2] <= u <= DIGITS[3]:
                f = DIGITS[0] + DIGITS[1] - f             # right side: digits mirrored back so "516" reads correctly
            c = s.at(s.sided if fin else s.side, s.so, side_px(f, u))
            if fin and c in (IDX['black'], IDX['dark']): c = IDX['digit']
            if not fin and c in (IDX['white'], IDX['digit']): c = IDX['grey']
            if f < 60 and c == IDX['radome']: c = IDX['grey'] if u < 0 else IDX['tan']
            return c
        c = s.at(s.top, s.to, top_px(ax, f))
        return IDX['brown'] if c in (IDX['black'], IDX['dark'], IDX['digit']) else (IDX['tan'] if c == IDX['white'] else c)


def normal(P):
    P = np.array(P, float); n = np.zeros(3)
    for i in range(1, len(P) - 1): n += np.cross(P[i] - P[0], P[i + 1] - P[0])
    return n / (np.linalg.norm(n) + 1e-9)


def fill_hook_points(c, F):
    """f16_ctl hook faces mix the part's own buffer (drawn elsewhere) with `82` rest copies at slot 600+, so the static
    scan leaves some of their points unknown.  Fill each unknown index from the `82` table covering it whose points lie
    closest to the face's known points (the moving part's own buffer)."""
    tabs = []
    for q in range(len(c) - 6):
        if c[q] == 0x82 and c[q + 1] == 0:
            cnt, t = struct.unpack_from('<HH', c, q + 2)
            if t % 8 == 0 and 0 < cnt < 400 and q + 6 + 6 * cnt <= len(c):
                tabs.append({t // 8 + i: (lambda x, f_, u: (x, u, f_))(*struct.unpack_from('<hhh', c, q + 6 + 6 * i)) for i in range(cnt)})
    n = 0
    for f in F.values():
        if None not in f['P'] or not any(p is not None for p in f['P']): continue
        known = np.array([p for p in f['P'] if p is not None], float)
        miss = [i for i, p in zip(f['idx'], f['P']) if p is None]
        best = None
        for tb in tabs:
            if all(i in tb for i in miss):
                dd = min(np.linalg.norm(known - np.array(tb[i], float), axis=1).min() for i in miss)
                if best is None or dd < best[0]: best = (dd, tb)
        if best and best[0] < 12:
            f['P'] = [p if p is not None else best[1][i] for i, p in zip(f['idx'], f['P'])]; n += 1
    return n


def uvs(c, f):
    k = len(f['idx']); o = f['uvo']; u8 = f['fl'] & 0x100
    return [struct.unpack_from('<BB', c, o + 2 * i) if u8 else struct.unpack_from('<HH', c, o + 4 * i) for i in range(k)]


SKINTEX = set([255, 47, 175, 191]) | set(range(144, 160))
STRIP_V = (226, 256)                                    # spine / CFT strips (f16_sc_pic): base <= 155, seams >= 156


def main(src, pic, refpng, dst, dpic, prev=None):
    d, code, c = load(src); ro = code['ro']; d = bytearray(d)
    L = main_lod(c)
    F, _ = scan(c, [a for a, _, _, _ in L])
    nhook = fill_hook_points(c, F)
    img = read_pic(open(pic, 'rb').read()); H0, W = img.shape
    R = Ref(refpng)
    skin, flats, skipped = [], [], []
    for f in F.values():
        P = f['P']
        if None in P or len(P) < 3 or gear(f): continue
        col = f['col'] & 0xFF; n = normal(P); m = np.mean(np.array(P, float), 0)
        if not f['fl'] & 4:
            if col in (149, 153, 154, 156): flats.append((f, n))
            continue
        uv = uvs(c, f)
        if col == 0:
            if FIN(m) and min(max(t[j] for t in uv) - min(t[j] for t in uv) for j in (0, 1)) >= 100:
                struct.pack_into('<Bh', d, ro + f['off'], 0x38, f['end'] - (f['off'] + 3)); skipped.append(f['off'])
            continue
        tx = [(v, u, w) for v, u, w, _ in raster(uv, P) if w is not None and 0 <= v < H0 and 0 <= u < W]
        if not tx: continue
        vals = np.array([img[v, u] for v, u, _ in tx])
        if np.mean([x in SKINTEX for x in vals]) < 0.75:      # cockpit / pilot / picture faces
            if os.environ.get('IS_DEBUG'): print('skip pic face', hex(f['off']), hex(f['fl']), col, m.round(0), round(float(np.mean([x in SKINTEX for x in vals])), 2))
            continue
        cl = [R.cls(w, n, n[0] > 0.3) for _, _, w in tx]
        skin.append(dict(f=f, n=n, uv=uv, uv0=list(uv), maj=np.bincount(cl, minlength=len(CLS)).argmax(), tx=tx))
    # ---- which faces move to new rows: both fin sides (own copies, FIN_K x texel density, so the scorpion and "516"
    # show and read correctly on the right side) + grey faces sharing texels with camo faces (u16 UV faces only)
    owner = {}
    for i, s in enumerate(skin):
        for v, u, _ in s['tx']: owner.setdefault((v, u), set()).add(i)
    fins = {i: ('R' if s['n'][0] > 0 else 'L') for i, s in enumerate(skin) if FIN(np.mean(np.array(s['f']['P'], float), 0))
            and abs(s['n'][0]) > 0.3 and not s['f']['fl'] & 0x100}
    move = set()
    for i, s in enumerate(skin):
        if s['maj'] != GREY or i in fins: continue
        if any(skin[j]['maj'] != GREY for v, u, _ in s['tx'] for j in owner[(v, u)]): move.add(i)
    grp = {i: i for i in move}                       # moved faces sharing texels move together
    def root(i):
        while grp[i] != i: i = grp[i]
        return i
    for i in move:
        for v, u, _ in skin[i]['tx']:
            for j in owner[(v, u)]:
                if j in move and root(j) != root(i): grp[root(j)] = root(i)
    groups = {}
    for i in move: groups.setdefault(root(i), []).append(i)
    # groups with u8-UV faces go to free texels below row 256 (see-through in the old picture and used by no face of
    # this SH: every textured face's UV polygon marked); the rest to new rows under the old picture
    used = np.zeros((H0, W), np.uint8)
    for f in F.values():
        if f['fl'] & 4 and f['uvo'] is not None:
            cv2.fillPoly(used, [np.array(uvs(c, f), np.int32)], 1); cv2.polylines(used, [np.array(uvs(c, f), np.int32)], True, 1, 2)
    free = ((used == 0) & (img == 255)).astype(np.int32)
    def spot(w, h):
        ii = np.pad(free[:256], ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        for v in range(0, 256 - h):
            row = ii[v + h, w:] - ii[v, w:] - ii[v + h, :-w] + ii[v, :-w]
            ok = np.nonzero(row == w * h)[0]
            if len(ok): return int(ok[0]), v
        return None
    glist = []
    for g in groups.values():           # a u8 group too big for one free spot is split face by face (grey copies)
        us = [t[0] for i in g for t in skin[i]['uv']]; vs = [t[1] for i in g for t in skin[i]['uv']]
        big8 = any(skin[i]['f']['fl'] & 0x100 for i in g) and spot(max(us) - min(us) + 5, max(vs) - min(vs) + 5) is None
        glist += [(1, [i]) for i in g] if big8 else [(1, g)]
    glist += [(FIN_K, [i for i, t in fins.items() if t == side]) for side in 'LR']
    cur_x = 0; cur_y = H0; shelf = 0; place = []; patches = []
    for K, g in sorted(glist, key=lambda kg: -(max(t[1] for i in kg[1] for t in skin[i]['uv']) - min(t[1] for i in kg[1] for t in skin[i]['uv'])) * kg[0]):
        us = [t[0] for i in g for t in skin[i]['uv']]; vs = [t[1] for i in g for t in skin[i]['uv']]
        u0, u1, v0, v1 = max(0, min(us) - 1), min(W, max(us) + 2), max(0, min(vs) - 1), min(H0, max(vs) + 2)
        w, h = (u1 - u0) * K, (v1 - v0) * K
        if any(skin[i]['f']['fl'] & 0x100 for i in g):
            sp = spot(w + 2, h + 2)
            if sp is None:                  # no room: plain grey patch (2 x 2 texels, all UVs inside it), seams lost
                sp = spot(4, 4); x0, y0 = sp[0] + 1, sp[1] + 1; free[y0 - 1:y0 + 3, x0 - 1:x0 + 3] = 0
                for i in g:
                    skin[i]['xf'] = (lambda x0, y0: lambda uv: [(x0 + (k & 1), y0 + ((k >> 1) & 1)) for k in range(len(uv))])(x0, y0)
                    skin[i]['uv'] = skin[i]['xf'](skin[i]['uv'])
                    for k, (u, v) in enumerate(skin[i]['uv']): struct.pack_into('<BB', d, ro + skin[i]['f']['uvo'] + 2 * k, u, v)
                patches.append((x0, y0)); continue
            x0, y0 = sp[0] + 1, sp[1] + 1; free[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = 0
            place.append((K, g, u0, v0, x0, y0, w, h)); continue
        if cur_x + w > W: cur_x = 0; cur_y += shelf; shelf = 0
        place.append((K, g, u0, v0, cur_x, cur_y, w, h)); cur_x += w; shelf = max(shelf, h)
    H1 = cur_y + shelf
    assert H1 <= 1024, H1
    big = np.full((H1, W), 255, np.uint8); big[:H0] = img
    for K, g, u0, v0, x0, y0, w, h in place:
        if K == 1: big[y0:y0 + h, x0:x0 + w] = img[v0:v0 + h, u0:u0 + w]     # stock seams come along
        for i in g:
            s = skin[i]; f = s['f']
            s['xf'] = (lambda x0, y0, u0, v0, K: lambda uv: [(x0 + (u - u0) * K, y0 + (v - v0) * K) for u, v in uv])(x0, y0, u0, v0, K)
            s['uv'] = s['xf'](s['uv'])
            for k, (u, v) in enumerate(s['uv']):
                if f['fl'] & 0x100: struct.pack_into('<BB', d, ro + f['uvo'] + 2 * k, u, v)
                else: struct.pack_into('<HH', d, ro + f['uvo'] + 4 * k, u, v)
        if K > 1:                                     # fresh fin texture: 1-texel seams = rudder outline only
            for i in g:
                if 'F' in skin[i]['f']['via']:
                    pts = np.array(skin[i]['uv'], np.int32)
                    cv2.polylines(big, [pts], True, 154, 1, lineType=cv2.LINE_8)
    for x0, y0 in patches: big[y0:y0 + 2, x0:x0 + 2] = 255
    # faces whose points are written at run time (f16_ctl hook copies of the left flaperon etc.): follow the skin face
    # with the same UV sequence (same winding = same side), so their texels move with it
    cyc = lambda l: min(tuple(l[k:] + l[:k]) for k in range(len(l)))
    by_uv = {}
    for s_ in skin: by_uv.setdefault(cyc(s_['uv0']), s_)
    nfollow = 0
    for f in F.values():
        if not (f['fl'] & 4) or None not in f['P'] or (f['col'] & 0xFF) == 0 or f['uvo'] is None: continue
        uv = uvs(c, f); t = by_uv.get(cyc(uv))
        if t is None or 'xf' not in t: continue
        new = t['xf'](uv); nfollow += 1
        if os.environ.get('IS_DEBUG'): print('follow', hex(f['off']), '->', hex(t['f']['off']), uv, new)
        for k, (u, v) in enumerate(new):
            if f['fl'] & 0x100: struct.pack_into('<BB', d, ro + f['uvo'] + 2 * k, u, v)
            else: struct.pack_into('<HH', d, ro + f['uvo'] + 4 * k, u, v)
        d[ro + f['off'] + 3] = CLS[t['maj']][2]
    print('run-time faces following a moved face:', nfollow)
    # ---- paint: every texel = majority class over all faces mapping onto it
    votes = {}
    for s in skin:
        for v, u, w, _ in raster(s['uv'], s['f']['P']):
            if w is None or not (0 <= v < H1 and 0 <= u < W): continue
            votes.setdefault((v, u), []).append(R.cls(w, s['n'], s['n'][0] > 0.3))
    out = big.copy(); nseam = 0
    if os.environ.get('IS_DEBUG'):
        for s in skin:
            if s['n'][1] < -0.4:
                cl = [np.bincount(votes[(v, u)]).argmax() for v, u, w, _ in raster(s['uv'], s['f']['P']) if w is not None and (v, u) in votes]
                bad = np.mean([c != GREY for c in cl]) if cl else 0
                if bad > 0.05: print('grey face with camo texels', hex(s['f']['off']), hex(s['f']['fl']), round(bad, 2), np.mean(np.array(s['f']['P'], float), 0).round(0), s['f']['via'][:10])
    for (v, u), cl in votes.items():
        k = CLS[np.bincount(cl).argmax()]; o = big[v, u]
        strip = STRIP_V[0] <= v < STRIP_V[1]
        if o == 255 or o in (47, 175, 191) or (strip and 144 <= o <= 155): out[v, u] = k[2]
        elif 144 <= o <= 159 and k[0] not in ('dark', 'cream', 'red', 'white', 'digit'): out[v, u] = k[3]; nseam += 1
        elif 144 <= o <= 159: out[v, u] = k[2]
    # face colours (see-through leftovers) = majority class; untextured faces: majority + Gouraud off
    for s in skin: d[ro + s['f']['off'] + 3] = CLS[s['maj']][2]
    for f, n in flats:
        P = np.array(f['P'], float); pts = list(P) + [P.mean(0)] + [(P[i] + P[(i + 1) % len(P)]) / 2 for i in range(len(P))]
        cl = np.bincount([R.cls(p, n) for p in pts]).argmax()
        d[ro + f['off'] + 3] = CLS[cl][2]
        fl = struct.unpack_from('<H', d, ro + f['off'] + 1)[0]
        struct.pack_into('<H', d, ro + f['off'] + 1, fl & ~0x02)
    ntex = 0
    for a in range(len(d) - 16):
        if d[a] == 0xE2 and d[a + 1] == 0 and d[a + 2:a + 10].lower() == b'_f16.pic':
            d[a + 2:a + 16] = TEXNAME.encode().ljust(14, b'\0'); ntex += 1
    open(dst, 'wb').write(d); open(dpic, 'wb').write(write_pic(open(pic, 'rb').read(), out))
    print('hook faces with rest points %d' % nhook)
    print('skin faces %d (moved %d in %d groups + fins (placed %d), rows %d -> %d) | flat faces %d | texels %d seams %d | decals skipped %s | E2 %d'
          % (len(skin), len(move), len(groups), len(place), H0, H1, len(flats), len(votes), nseam, [hex(x) for x in skipped], ntex))
    if prev:
        pal = np.frombuffer(open(os.path.join(HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()[:768], np.uint8).reshape(256, 3).astype(int) * 4
        pal[255] = (255, 0, 255)
        Image.fromarray(pal[out].astype(np.uint8)).resize((W * 3, H1 * 3), Image.NEAREST).save(prev)


if __name__ == '__main__':
    main(*sys.argv[1:])
