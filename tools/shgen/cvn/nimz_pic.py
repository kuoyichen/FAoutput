#!/usr/bin/env python3
"""_NIMZ.PIC for the Nimitz overhaul: 256 x 1024, FA global palette.
rows 0..255   : hull / wall / sponson tiles (TILES)
rows 256..1023: the whole flight deck as one map (u across X DX0..DX1, v along f F_FWD..F_AFT), traced from the
                plan view of the reference 3-view (median filtered to drop the watermark), recoloured in the stock
                NIMZ deck colours (navy-grey 0x48..0x4c dither, light grey lines, yellow/red/white marks).
usage: python3 nimz_pic.py template256.PIC _NIMZ.PIC [preview.png]"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [HERE, os.path.join(HERE, '..', 'invincible'), os.path.join(HERE, '..', 'ww2cv')]
import nimz_geom as G
import inv_pic as P

DX0, DX1 = -106.0, 99.0
DV0, DV1 = 256, 1023
TILES = {
    'WALL':  (128, 216, 96, 162),  # overhang side wall z ZD..ZK: stock NIMZ gallery panel (u151..239, v602..668), v down
    'HULLL': (0, 125, 96, 175),    # hull z ZK..ZB: stock NIMZ hull panel (u129..254, v535..601) + boot-top + red
    'WALL0': (0, 63, 0, 31),       # (old procedural tiles, unused)
    'HULL0': (64, 127, 0, 31),
    'HDOOR': (128, 191, 0, 31),    # hull side with the hangar-bay door (closed)
    'SPON':  (192, 255, 0, 31),    # sponson side
    'ELEV':  (0, 63, 32, 95),      # elevator platform top
    'DECKMAP': (0, 255, DV0, DV1),
}
# NIMZ_7: hull sides = the stock NIMZ starboard side projected (stock_proj.py), cut into 4 bands along f
NBAND, BAND_V0, BAND_H = 4, 96, 40
BAND_L = (G.F_FWD - G.F_AFT) / NBAND
for _k in range(NBAND): TILES['SIDE%d' % _k] = (0, 255, BAND_V0 + _k * BAND_H, BAND_V0 + _k * BAND_H + BAND_H - 1)
TILES['HULLL'] = (128, 191, 0, 31)
TILES['BOW'] = (64, 255, 32, 95)
# NIMZ_34: Kuoyi's elevator-well portal painting (ref/well_portal.png 1536x1024, magenta opening): top band -> gallery
# wall above each hangar door (ZC..ZD), the two side pillars -> the well end walls (ZK..ZD, xw..xe)
TILES['GAL'] = (0, 127, 0, 23)
TILES['WENDA'] = (192, 255, 0, 31)
TILES['WENDF'] = (0, 63, 32, 63)
PORTAL = os.path.join(HERE, 'ref', 'well_portal.png')
def portal_tiles():
    import cv_pic
    im = Image.open(PORTAL).convert('RGB')
    def fit(c, tile):
        u0, u1, v0, v1 = TILES[tile]
        rgb = np.array(c.resize((u1 - u0 + 1, v1 - v0 + 1), Image.LANCZOS)).astype(int)
        return cv_pic.nearest(rgb.reshape(-1, 3)).reshape(v1 - v0 + 1, u1 - u0 + 1)
    def two(ya, yb):                                  # left pillar rows ya.., right pillar rows yb.., side by side
        out = Image.new('RGB', (364, 168))
        out.paste(im.crop((18, ya, 200, ya + 168)), (0, 0)); out.paste(im.crop((1338, yb, 1520, yb + 168)), (182, 0))
        return out
    return {'GAL': fit(im.crop((18, 47, 1519, 259)), 'GAL'), 'WENDA': fit(two(400, 290), 'WENDA'),
            'WENDF': fit(two(600, 600), 'WENDF')}                   # NIMZ_9: bow f F_FLARE..F_FWD (u) x z ZD..ZB (v), from the KITT side
def bow_uv(p):
    u0, u1, v0, v1 = TILES['BOW']
    u = u0 + (p[1] - G.F_FLARE) * (u1 - u0) / (G.F_FWD - G.F_FLARE)
    return (min(u1, max(u0, u)), v0 + (G.ZD - p[2]) * (v1 - v0) / (G.ZD - G.ZB))                 # transom: stock lower hull grey (from the side strip)
del TILES['WALL']
def band_of(f): return int(min(NBAND - 1, max(0, (f - G.F_AFT) // BAND_L)))
def side_uv(fc):
    k = band_of(fc); f0 = G.F_AFT + k * BAND_L; v0 = BAND_V0 + k * BAND_H
    return lambda p: (min(255.0, max(0.0, (p[1] - f0) * 255.0 / BAND_L)), v0 + (G.ZD - p[2]) * (BAND_H - 1) / (G.ZD - G.ZB))

# our f -> stock f (smooth, monotone): stern, elevator 3 centre, elevators 1+2 centre, bow
FMAP = [(G.F_AFT, -307.0), (-244.0, -159.0), (7.4, 77.0), (G.F_FWD, 511.5)]
def f_stock(f):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator([a for a, b in FMAP], [b for a, b in FMAP])(f)
def z_stock(z): return np.asarray(z) * 63.0 / G.ZD
ORANGE = (0x79, 0x7b)                           # stock elevator-outline dots
H, HL, HD, HDD, BLK = 0x96, 0x94, 0x98, 0x9a, 0x9f
NAVY = [0x48, 0x49, 0x4a, 0x4b, 0x4c]
LGREY, WHITE, YEL, RED = 0x92, 0x91, 0xbc, 0xb1

def u_of(X): return (X - DX0) * 255.0 / (DX1 - DX0)
def v_of(f): return DV0 + (G.F_FWD - f) * (DV1 - DV0) / (G.F_FWD - G.F_AFT)

REF = os.path.join(HERE, 'ref', 'nimitz_3view.png')
PLAN_Y0 = 1180            # plan view crop offset in the 3-view

def deck_map(rng):
    """NIMZ_7 (Kuoyi 2026-12-20: use the original Nimitz deck texture directly): every deck-map pixel samples the stock
    NIMZ deck (stock_top.png = factory faces + factory PIC) through one affine map; where our deck is wider, stock
    deck-colour texels. Stock elevator outlines are painted over and ours drawn in the stock orange; wires on top."""
    import stock_proj as SP
    top = SP.load_idx(os.path.join(HERE, 'ref', 'stock_top.png'))           # rows fs (-310 + r/2), cols Xs (-140 + c/2)
    m = top != 255
    from scipy import ndimage
    # clean deck patch (60 x 60 px of pure deck colours, found by search) tiled as filler
    PATCH = top[1060:1120, 390:450]                      # only 0x48..0x4b
    def patch_at(rr_, cc_):                              # mirrored tiling: no seams
        a_, b_ = rr_ % 120, cc_ % 120
        return PATCH[np.where(a_ < 60, a_, 119 - a_), np.where(b_ < 60, b_, 119 - b_)]
    # erase the stock elevator areas (outline dots, shadow bars, chamfer marks): stock (f0, f1, X0, X1), +-4 units
    top = top.copy()
    for f0, f1, x0, x1 in ((-192, -126, 54.5, 116), (14, 72, 61.5, 116), (83, 140, 63, 116), (-190, -134, -121, -79)):
        r0, r1 = int((f0 - 4 + 310) / 0.5), int((f1 + 4 + 310) / 0.5)
        c0, c1 = int((x0 - 4 + 140) / 0.5), int((x1 + 4 + 140) / 0.5)
        rr_, cc_ = np.mgrid[r0:r1, c0:c1]
        sel = m[r0:r1, c0:c1]
        top[r0:r1, c0:c1][sel] = patch_at(rr_, cc_)[sel]
    # one affine map for the whole deck (straight stock lines stay straight): f end to end, X by the deck widths
    h, w = DV1 - DV0 + 1, 256
    vv, uu = np.mgrid[0:h, 0:w].astype(float)
    f = G.F_FWD - (vv + 0.5) * (G.F_FWD - G.F_AFT) / h
    X = DX0 + (uu + 0.5) * (DX1 - DX0) / w
    fs = -307.0 + (f - G.F_AFT) * (511.5 + 307.0) / (G.F_FWD - G.F_AFT)
    SX = 263.0 / (DX1 - DX0); XC = (-136.0 + 126.5) / 2
    Xs = XC + (X - (DX0 + DX1) / 2) * SX
    r = np.clip(np.round((fs[:, 0] + 310) / 0.5).astype(int), 0, top.shape[0] - 1)
    # where our deck is wider than the stock one (bow, stern corners): move the stock edge band out to our edge and
    # fill between with the stock deck reflected inward (no noise patches, no stray edge line inside our deck)
    BAND = 7.0
    rows = np.arange(top.shape[0])
    lo = np.array([np.nonzero(m[q])[0].min() if m[q].any() else 270 for q in rows]) * 0.5 - 140
    hi = np.array([np.nonzero(m[q])[0].max() if m[q].any() else 270 for q in rows]) * 0.5 - 140
    fcol = f[:, 0]
    Es = XC + (np.array([G.edge_x(x, 1) for x in fcol]) - (DX0 + DX1) / 2) * SX      # our edges in stock X
    Ep = XC + (np.array([G.edge_x(x, -1) for x in fcol]) - (DX0 + DX1) / 2) * SX
    H_, L_ = hi[r][:, None], lo[r][:, None]
    ES, EP = Es[:, None], Ep[:, None]
    src = Xs.copy()
    sb = (ES > H_ + 1) & (Xs > H_ - BAND)                  # starboard overflow zone
    edge = sb & (Xs >= ES - BAND)
    src[edge] = (H_ - (ES - Xs))[edge]
    fillz = sb & ~edge
    pb = (EP < L_ - 1) & (Xs < L_ + BAND)                  # port overflow zone
    edge = pb & (Xs <= EP + BAND)
    src[edge] = (L_ + (Xs - EP))[edge]
    fillz |= pb & ~edge
    src[fillz] = XC
    c = np.clip(np.round((src + 140) / 0.5).astype(int), 0, top.shape[1] - 1)
    rr = np.repeat(r[:, None], w, 1)
    c = np.clip(c, ((lo[rr] + 140) / 0.5).astype(int), ((hi[rr] + 140) / 0.5).astype(int))
    out = top[rr, c].copy()
    out[fillz] = patch_at(vv.astype(int), uu.astype(int))[fillz]
    marks(out, f, X)
    return out

def bow_number(out, h):
    """'68' at the bow between catapults 1 and 2, glyph top toward the bow (read from astern). Kuoyi 2026-12-20: the
    NIMZ_5 number was too big and covered cat 2 -> stock-like size: digit ~10 x 22 vu, white with a thin dark edge."""
    P.FONT.setdefault('6', ["01110", "10000", "10000", "11110", "10001", "10001", "01110"])
    P.FONT.setdefault('8', ["01110", "10001", "10001", "01110", "10001", "10001", "01110"])
    rows = lambda f: (G.F_FWD - f) * h / (G.F_FWD - G.F_AFT)
    f_top, f_bot = 404, 382                       # 22 vu along the deck
    X0, DW, GAP = -6.0, 9.5, 3.0                  # digits at X -6..3.5 and 6.5..16 (cat 2 rail edge -9.6, cat 1 > 17.9)
    v0, v1 = rows(f_top), rows(f_bot)
    m = np.zeros(out.shape, bool)
    vv, uu = np.mgrid[0:out.shape[0], 0:out.shape[1]]
    for k, ch in enumerate('68'):
        g = np.array([[c == '1' for c in r] for r in P.FONT[ch]])
        ua, ub = u_of(X0 + k * (DW + GAP)), u_of(X0 + k * (DW + GAP) + DW)
        sel = (vv >= v0) & (vv < v1) & (uu >= ua) & (uu < ub)
        gi = ((vv[sel] - v0) * 7 / (v1 - v0)).astype(int).clip(0, 6)
        gj = ((uu[sel] - ua) * 5 / (ub - ua)).astype(int).clip(0, 4)
        m[sel] = g[gi, gj]
    edge = np.zeros_like(m)
    for dv, du in ((1, 0), (-1, 0), (0, 1), (0, -1)): edge |= np.roll(np.roll(m, dv, 0), du, 1)
    out[edge & ~m] = BLK
    out[m] = WHITE

def seg(f, X, a, b, w):
    (fa, xa), (fb, xb) = a, b
    d = np.array([fb - fa, xb - xa]); L = np.hypot(*d); d /= L
    t = (f - fa) * d[0] + (X - xa) * d[1]
    n = np.abs(-(f - fa) * d[1] + (X - xa) * d[0])
    return (t >= 0) & (t <= L) & (n <= w)

def marks(out, f, X):
    (fa, xa), (fb, xb) = G.LAND                                    # arresting wires: across the landing line
    d = np.array([fb - fa, xb - xa], float); d /= np.hypot(*d); n = np.array([-d[1], d[0]])
    # NIMZ_18: no painted wires any more (the real wires are drawn as lines by NIMZ.SH)
    # NIMZ_19 (Kuoyi): the factory deck's white wire-sheave bases (the lane's double edge lines filled white over ~7 vu
    # at the stock wire positions) -> erased with the line pattern just fore/aft of them, and new white bases painted
    # at the ends of our wires
    pal = open(os.path.join(HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()
    lum = np.array([pal[3 * i] + pal[3 * i + 1] + pal[3 * i + 2] for i in range(256)])
    lcf = G.lc(f[:, 0]); dXc = X[0, 1] - X[0, 0]
    off = X - lcf[:, None]
    wz = (f[:, 0] > G.WIRES[0] - 60) & (f[:, 0] < G.WIRES[-1] + 60)
    src = out.copy()
    for glo, ghi, blo, bhi in ((-28.5, -22.8, -33.0, -17.5), (25.8, 30.6, 21.5, 34.0)):   # gap between the 2 lines, band
        gap = (off > glo) & (off < ghi)
        full = wz & (((lum[src] >= 120) & gap).sum(1) >= 0.8 * gap.sum(1))
        full = full | np.roll(full, 1) | np.roll(full, -1)                  # 1 row margin
        for r in np.nonzero(full)[0]:
            rs = r
            up, dn = r, r
            while up > 0 and full[up]: up -= 1
            while dn < len(full) - 1 and full[dn]: dn += 1
            rs = (up - 1) if r - up <= dn - r else (dn + 1)                  # nearest clean row, 1 further
            band = np.nonzero((off[r] > blo) & (off[r] < bhi))[0]
            sc = np.clip(np.round(band + (lcf[rs] - lcf[r]) / dXc).astype(int), 0, out.shape[1] - 1)
            out[r, band] = src[rs, sc]
    for fw in G.WIRES:
        c = np.array([fw, G.lc(fw)])
        for e in (c - n * 38, c + n * 38):
            out[seg(f, X, tuple(e - n * 3.6), tuple(e + n * 3.6), 2.8)] = 0x33
            out[seg(f, X, tuple(e - n * 2.9), tuple(e + n * 2.9), 2.1)] = 0x2f
    # NIMZ_28 (Kuoyi: paint a red/white frame where each JBD lies, so it does not rise out of nowhere)
    for ci, ((f0, x0), (f1, x1)) in enumerate(G.CATS):
        if ci not in G.JBD_FRAME_CATS: continue      # NIMZ_33 (Kuoyi): only the working bow cat keeps its frame
        d = np.array([f1 - f0, x1 - x0], float); d /= np.hypot(*d); nn = np.array([-d[1], d[0]])
        h = np.array([f0, x0]) - d * G.JBD_HINGE; w = G.JBD_W / 2
        cs = [h - nn * w, h + nn * w, h + nn * w - d * G.JBD_LEN, h - nn * w - d * G.JBD_LEN]
        for k in range(4):
            a, b = cs[k], cs[(k + 1) % 4]
            m = seg(f, X, tuple(a), tuple(b), 0.55)
            e = (b - a) / np.hypot(*(b - a)); t = (f - a[0]) * e[0] + (X - a[1]) * e[1]
            red = (np.floor(t / 1.6).astype(int) % 2) == 0
            out[m & red] = 0xa1; out[m & ~red] = WHITE
    for name, poly in G.ELEV:                                      # elevator edge: stock-style orange dots
        for k in range(len(poly)):
            a, b = poly[k], poly[(k + 1) % len(poly)]
            m = seg(f, X, (a[1], a[0]), (b[1], b[0]), 0.9)
            dash = ((f + X) // 2).astype(int) % 2 == 0
            out[m & dash] = 0x7b; out[m & ~dash] = 0x48

STOCK = os.path.join(HERE, 'ref', 'stock_NIMZ.PIC')     # factory _NIMZ.PIC 256x669 (Kuoyi 2026-12-20: use its grey + side tiles)

def stock_fa():
    import struct
    b = open(STOCK, 'rb').read()
    w, h = struct.unpack_from('<II', b, 2); ro, rs = struct.unpack_from('<II', b, 0x22)
    offs = struct.unpack_from('<%dI' % h, b, ro)
    img = np.array([np.frombuffer(b[o:o + w], np.uint8) for o in offs])
    return img[::-1]                                  # row = FA v (same orientation as our img)

def resample(a, rows, cols):
    r = (np.arange(rows) * a.shape[0] / rows).astype(int); c = (np.arange(cols) * a.shape[1] / cols).astype(int)
    return a[r][:, c]

def stock_wall():
    S = stock_fa()
    return S[602:669, 151:240][::-1].copy()          # stock v grows upward, ours downward (v0 = deck edge)

def stock_hull():
    S = stock_fa()
    a = np.full((80, 126), 0x9d, np.uint8)
    zrow = lambda z: int(round((G.ZK - z) * 80 / (G.ZK - G.ZB)))
    a[0:zrow(2)] = resample(S[535:602, 129:255][::-1], zrow(2), 126)
    a[zrow(2):zrow(0.3)] = BLK
    a[zrow(0.3):] = 0xb0
    return a

# NIMZ_8 (Kuoyi 2026-12-20: "use the Kitty Hawk sides, they are finer; bow too"): side strip from the factory KITT.SH
BOW_K0, BOW_K1 = 215.0, 330.0                     # KITT f range laid over our bow (F_FLARE..F_FWD)
SIDE_SRC = dict(png='kitt_stbd.png', f0=-397, f_lo=-394.0, f_hi=425.0, zdeck=58.0)

def side_strip():
    """NBAND bands of BAND_H rows: band k = our f F_AFT+k*BAND_L .. +BAND_L across u 0..255, rows z ZD (top) .. ZB,
    sampled from the factory starboard side view (ref/<SIDE_SRC png>: rows z 66 -> -2, cols f f0.. step 0.5)"""
    import stock_proj as SP
    sd = SP.load_idx(os.path.join(HERE, 'ref', SIDE_SRC['png']))
    for r in range(sd.shape[0]):                       # no face: nearest valid pixel along f in the same row
        row = sd[r]; ok = np.nonzero(row != 255)[0]
        if len(ok): idx = ok[np.clip(np.searchsorted(ok, np.arange(len(row))), 0, len(ok) - 1)]; sd[r] = row[idx]
    a = np.zeros((NBAND * BAND_H, 256), np.uint8)
    for k in range(NBAND):
        f = G.F_AFT + k * BAND_L + (np.arange(256) + 0.5) * BAND_L / 256
        z = G.ZD - (np.arange(BAND_H) + 0.5) * (G.ZD - G.ZB) / BAND_H
        # our stern..F_FLARE -> KITT f_lo..215, so the side meets the BOW tile (KITT 215..330 over F_FLARE..bow) without a seam
        fs = np.where(f <= G.F_FLARE, SIDE_SRC['f_lo'] + (f - G.F_AFT) * (BOW_K0 - SIDE_SRC['f_lo']) / (G.F_FLARE - G.F_AFT),
                      BOW_K0 + (f - G.F_FLARE) * (BOW_K1 - BOW_K0) / (G.F_FWD - G.F_FLARE))
        zs = np.clip(z * SIDE_SRC['zdeck'] / G.ZD, 1.0, SIDE_SRC['zdeck'] - 0.5)
        cc = np.clip(np.round((fs - SIDE_SRC['f0']) / 0.5).astype(int), 0, sd.shape[1] - 1)
        rr = np.clip(np.round((66 - zs) / 0.5).astype(int), 0, sd.shape[0] - 1)
        a[k * BAND_H:(k + 1) * BAND_H] = sd[rr[:, None], cc[None, :]]
    return a

def bow_tile():
    """Kitty Hawk forward hull (KITT f 215..330: light plating, deck-edge band on top) laid over our bow, which flares
    straight up to the deck (the stock KITT bow faces are a dark underside there and look black on our steep flare)"""
    import stock_proj as SP
    sd = SP.load_idx(os.path.join(HERE, 'ref', SIDE_SRC['png']))
    for r in range(sd.shape[0]):
        row = sd[r]; ok = np.nonzero(row != 255)[0]
        if len(ok): idx = ok[np.clip(np.searchsorted(ok, np.arange(len(row))), 0, len(ok) - 1)]; sd[r] = row[idx]
    u0, u1, v0, v1 = TILES['BOW']
    W, H = u1 - u0 + 1, v1 - v0 + 1
    fs = BOW_K0 + (np.arange(W) + 0.5) * (BOW_K1 - BOW_K0) / W
    z = G.ZD - (np.arange(H) + 0.5) * (G.ZD - G.ZB) / H
    zs = np.clip(z * SIDE_SRC['zdeck'] / G.ZD, 1.0, SIDE_SRC['zdeck'] - 0.5)
    cc = np.clip(np.round((fs - SIDE_SRC['f0']) / 0.5).astype(int), 0, sd.shape[1] - 1)
    rr = np.clip(np.round((66 - zs) / 0.5).astype(int), 0, sd.shape[0] - 1)
    return sd[rr[:, None], cc[None, :]]

def kitt_stern():
    """NIMZ_41 (Kuoyi: "the stern under the overhang is ugly, use the Kitty Hawk's"): factory KITT.SH seen from astern
    (ref/kitt_aft.png, stock_proj.py 'aft': rows z 66 -> -2, cols X -140.. step 0.5): KITT X -50..50, z 50..2 over the
    transom tile (u = our x -50..50, v = our z ZK..ZB, as tquad maps it)"""
    import stock_proj as SP
    sd = SP.load_idx(os.path.join(HERE, 'ref', 'kitt_aft.png'))
    u0, u1, v0, v1 = TILES['HULLL']
    W, H = u1 - u0 + 1, v1 - v0 + 1
    X = -50 + (np.arange(W) + 0.5) * 100.0 / W
    Z = 50 - (np.arange(H) + 0.5) * 48.0 / H
    cc = np.clip(np.round((X + 140) / 0.5).astype(int), 0, sd.shape[1] - 1)
    rr = np.clip(np.round((66 - Z) / 0.5).astype(int), 0, sd.shape[0] - 1)
    a = sd[rr[:, None], cc[None, :]].copy()
    for r in range(H):                                 # outside the KITT hull: nearest hull pixel in the same row
        ok = np.nonzero(a[r] != 255)[0]
        if len(ok): a[r] = a[r][ok[np.clip(np.searchsorted(ok, np.arange(W)), 0, len(ok) - 1)]]
    a[a == 255] = HDD
    a[a == 0] = BLK                                    # index 0 / magenta placeholder never on a tile
    a[a >= 0xc0] = HD
    return a

def wall(rng):
    a = np.full((32, 64), H, np.uint8)
    a[0:2, :] = HL; a[2, :] = 0x9b
    for u in range(0, 64, 3): a[3:6, u] = HD          # catwalk rail
    a[7, :] = HD
    for u in range(4, 64, 12): a[12:15, u:u + 5] = BLK  # gallery ports
    a[20, :] = HD; a[31, :] = HDD
    return a

def hull_low(rng):
    a = np.full((32, 64), H, np.uint8)                 # z ZK(34) .. ZB(-3)
    zrow = lambda z: int(round((G.ZK - z) * 32 / (G.ZK - G.ZB)))
    a[0, :] = HDD
    for u in range(0, 64, 16): a[1:zrow(2), u] = np.where(rng.random(zrow(2) - 1) < .5, HD, a[1:zrow(2), u])
    a[zrow(2):zrow(0.3), :] = BLK
    a[zrow(0.3):, :] = 0xb0
    return a

def hull_door(rng):
    a = hull_low(rng)
    zrow = lambda z: int(round((G.ZK - z) * 32 / (G.ZK - G.ZB)))
    a[1:zrow(G.ZH), 6:58] = 0x9c                       # closed hangar door (rolling panels)
    for v in range(2, zrow(G.ZH), 3): a[v, 6:58] = HDD
    a[1:zrow(G.ZH), 6] = HDD; a[1:zrow(G.ZH), 57] = HDD
    return a

def spon(rng):
    a = np.full((32, 64), H, np.uint8); a[0:2, :] = HL; a[31, :] = HDD
    for u in range(0, 64, 8): a[2:31, u] = HD
    return a

def elev(rng):
    a = np.full((64, 64), NAVY[2], np.uint8)
    t = P.blobs(rng, 64, 64, 6, 4, 12)
    a[t > 0.5] = NAVY[1]
    a[0:2, :] = YEL; a[-2:, :] = YEL; a[:, 0:2] = YEL; a[:, -2:] = YEL       # edge marking
    for k in range(4, 60, 8): a[k:k + 4, 0:2] = BLK; a[k:k + 4, -2:] = BLK
    return a

HULLNO = os.path.join(HERE, 'ref', 'hull_68.png')   # NIMZ_36: Kuoyi's hull number tile (first cell of his 68..83 strip)
NUM_BOX = (263, 302, 105, 143)                      # deck map rows/cols of the stock 69 (incl. its outline), bow at the top
def tile_65(s):
    """CVN65 (Enterprise): his '68' tile (transposed, 26 x 21: '6' in columns 0..9, '8' in 11..20) -> '65': the right
    digit becomes a copy of his '6' whose lower bowl is opened on the left (rows 15..20), which is a '5' in his style"""
    t = s.copy()
    t[:, 11:21] = s[:, 0:10]
    t[15:21, 11:15] = s[15:21, 4:5]                                   # fill with the bowl-interior colour (not painted)
    return t

def hull_number(img):
    """cover the stock 69 at the bow (between the two bow cats) with 68: his tile lies on its side; transposed it reads 68
    with the bow up, 6 to port (as on the real ship). Magenta specks dropped (FA palette has no such colour)."""
    import cv_pic
    r0, r1, c0, c1 = NUM_BOX
    s = np.array(Image.open(HULLNO).convert('RGB')).astype(int).transpose(1, 0, 2)
    if G.CVN == '65': s = tile_65(s)
    mag = (s[:, :, 0] > 200) & (s[:, :, 2] > 200) & (s[:, :, 1] < 80)
    lum = s.sum(2)
    box = img[r0:r1, c0:c1]
    pal = cv_pic.palette() if hasattr(cv_pic, 'palette') else None
    patch = img[r1 + 4:r1 + 30, c0 + 22:c1 - 2].ravel()              # clean non-skid beside the cat track, below the number
    vals, cnt = np.unique(patch, return_counts=True)
    keep = vals[np.argsort(-cnt)][:3]                                  # the deck's own dither colours
    rng = np.random.default_rng(6868)
    box[:] = rng.choice(keep, size=box.shape)                          # wipe the old number completely (outline + specks)
    ys, xs = np.nonzero((lum > 400) & ~mag)                            # digits bbox in the tile
    t = s[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; tm = mag[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = r1 - r0 - 4, c1 - c0 - 4                                    # 2 px margin like the stock 69
    ri = (np.arange(h) * t.shape[0] / h).astype(int); ci = (np.arange(w) * t.shape[1] / w).astype(int)
    tt, mm = t[ri][:, ci], tm[ri][:, ci]
    for (y, x) in zip(*np.nonzero((tt.sum(2) > 400) & ~mm)):
        box[2 + y, 2 + x] = cv_pic.nearest(tt[y, x][None])[0]
    for (y, x) in zip(*np.nonzero(mm)):                                # speck: copy a non-speck neighbour
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < h and 0 <= xx < w and not mm[yy, xx]:
                if tt[yy, xx].sum() > 400: box[2 + y, 2 + x] = cv_pic.nearest(tt[yy, xx][None])[0]
                break

def build_img():
    rng = np.random.default_rng(68)
    img = np.full((1024, 256), 0x9d, np.uint8)
    def put(name, arr):
        u0, u1, v0, v1 = TILES[name]
        assert arr.shape == (v1 - v0 + 1, u1 - u0 + 1), (name, arr.shape)
        img[v0:v1 + 1, u0:u1 + 1] = arr
    put('WALL0', wall(rng)); put('HULL0', hull_low(rng)); put('HULLL', kitt_stern())
    put('ELEV', elev(rng)); put('BOW', bow_tile()); put('DECKMAP', deck_map(rng))
    for k, v in portal_tiles().items(): put(k, v)
    hull_number(img)
    img[BAND_V0:BAND_V0 + NBAND * BAND_H] = side_strip()
    # Kuoyi's own PIC Editor touch-ups (2026-12-20, on NIMZ_8: angled-deck edge line to the bow), stored as pixel edits
    ke = np.load(os.path.join(HERE, 'ref', 'kuoyi_edits.npz'))
    img[ke['rows'], ke['cols']] = ke['vals']
    return img

if __name__ == '__main__':
    import cv_pic
    img = build_img()
    cv_pic.write_pic(sys.argv[1], sys.argv[2], img)
    if len(sys.argv) > 3: cv_pic.save_png(img, sys.argv[3], 2)
    print(sys.argv[2], img.shape)
