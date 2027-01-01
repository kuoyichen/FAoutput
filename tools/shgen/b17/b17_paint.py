#!/usr/bin/env python3
"""B-17 paint: olive drab upper / side surfaces, neutral grey under surfaces (A47 camo removed).

  * airframe faces = faces whose base colour is the A47 camo green (108) or its greys (151..154)
  * flat faces: colour 0x69 (olive) or 0x97 (grey) by the face normal / height
  * textured faces: in _A47.PIC the airframe base is transparent (0xFF, the face colour shows through) with
    camo blotches on top; every texel an airframe face uses is classified by the world position and normal
    of that face at the texel (majority vote over all faces using it), camo / transparent texels become
    olive (0x69 with 0x5D sprinkled) or grey (0x97 with 0x4E sprinkled); panel lines, windows, markings stay
  * grey: normal up < -0.3, or a side face below the split height (fuselage -6, nacelles -4.5)
Usage: python3 b17_paint.py in.SH _A47.PIC out.SH out.PIC
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from b17_morph import walk
from sh_subdivide import pe_sections, parse_face
from f18m import pic_load, pic_save

OLIVE, OLIVE2, GREY, GREY2 = 0x69, 0x6A, 0x97, 0x98
AIR = {108, 151, 152, 153, 154}
CAMO = set(range(0x63, 0x70)) | {0x56, 0x5C, 0x5D, 0x5E} | set(range(0x77, 0x7F)) | {0xFF}
DARK = set(range(0x30, 0x43)) | set(range(0x90, 0x9F))      # A47 dark-grey blotches / belly
# olive texels keep black (0x00: windows, panel lines); grey (under) texels are repainted completely


OLIVE_L, GREY_L = 0x6B, 0x99            # panel lines (darker olive / darker grey)
LE_N = lambda X: 14.7 + (X - 11.4) * (-20.5 / 142)
TE_N = lambda X: -42 + (X - 11.4) * (12.4 / 142)


def crosses(g, gu, gv, step, off=0.0):
    k = np.floor((g - off) / step)
    return (k != np.floor((gu - off) / step)) | (k != np.floor((gv - off) / step))


def panel_lines(W, Wu, Wv, P):
    """1-texel skin panel lines where a world grid line passes between a texel and its +u / +v neighbour:
    fuselage frames + 2 stringers, wing ribs + 2 spars, tail ribs"""
    cx = np.abs(P[:, 0]).mean(); cf = P[:, 1].mean()
    A = lambda fn, step, off=0.0: crosses(fn(W), fn(Wu), fn(Wv), step, off)
    fx = lambda w: np.abs(w[:, 0]); ff = lambda w: w[:, 1]; fu = lambda w: w[:, 2]
    if cx < 3: return A(fu, 9, 3) | A(ff, 12)                                    # fin / rudder
    if cf < -95 and np.ptp(P[:, 2]) < 4: return A(fx, 10, 3) | A(ff, 14, 2)        # stabs / elevators
    if cx < 14: return A(ff, 9) | A(fu, 100, 4) | A(fu, 100, -6)                   # fuselage
    def chord(w):
        X = np.abs(w[:, 0]); return (LE_N(X) - w[:, 1]) / np.maximum(LE_N(X) - TE_N(X), 1)
    return A(fx, 14, 5) | A(chord, 10, 0.18) | A(chord, 10, 0.66)                  # wing


# B17_15 (Kuoyi 2026-12-10 "比照零戰作法，把部分蒙皮線放上去貼圖"): SOME seams from his B-17G three-view instead of
# the regular grid (B17_SEAMS=0 = old grid).  Model coords (10 u/m): ref f ~ model f, ref wing f + 3.2 aft, span x1.056
SEAMS = os.environ.get('B17_SEAMS', '1') == '1'
FRAMES = [22, 1, -17, -41, -62, -82, -99, -115]             # fuselage frames (side view)
WING_RIB = [38.5, 64, 95, 152]                              # chordwise joints (top view)
WING_SPAN_F = [(-10.9, 95), (-18.8, 160)]                   # constant-f lines (f, out to |x|)
FLAP_C, AIL_C, AIL_X = 8.4, 5.0, (95, 152)                  # flap / aileron chord behind the hinge line


def seam_lines(W, Wu, Wv, P):
    cx = np.abs(P[:, 0]).mean(); cf = P[:, 1].mean()
    def at(fn, val, m=None):
        a, b, c = fn(W) - val, fn(Wu) - val, fn(Wv) - val
        r = (np.sign(a) != np.sign(b)) | (np.sign(a) != np.sign(c))
        return r if m is None else r & m(W)
    fx = lambda w: np.abs(w[:, 0]); ff = lambda w: w[:, 1]; fu = lambda w: w[:, 2]
    z = np.zeros(len(W), bool)
    if cx < 3:                                                 # fin: one rib + one spar line
        return at(fu, 30, lambda w: w[:, 1] < -112) | at(ff, -124, lambda w: w[:, 2] > 16)
    if cf < -95 and np.ptp(P[:, 2]) < 4:                       # stabs: two ribs
        return at(fx, 20) | at(fx, 40)
    if cx < 14:                                                # fuselage: frames + one longeron along the side
        r = z.copy()
        for f in FRAMES: r |= at(ff, f)
        lon = lambda w: w[:, 2] - (5.5 - (w[:, 1] + 50) * 0.03)
        return r | at(lon, 0, lambda w: (w[:, 1] < 20) & (np.abs(w[:, 0]) > 6))
    X = lambda w: np.abs(w[:, 0]); TE = lambda w: TE_N(X(w))
    r = z.copy()
    for xr in WING_RIB: r |= at(fx, xr)
    for f, xo in WING_SPAN_F: r |= at(ff, f, lambda w, xo=xo: X(w) < xo)
    r |= at(lambda w: w[:, 1] - TE(w), FLAP_C, lambda w: X(w) < AIL_X[0])                         # flap hinge
    r |= at(lambda w: w[:, 1] - TE(w), AIL_C, lambda w: (X(w) > AIL_X[0]) & (X(w) < AIL_X[1]))    # aileron hinge
    r |= at(lambda w: LE_N(X(w)) - w[:, 1], 2.5)                                                  # LE panel
    return r


def is_grey(pos, nup):
    x, f, u = pos
    if nup < -0.3: return True
    if nup > 0.3: return False
    split = -6 if abs(x) < 14 else -4.5
    return u < split


def main():
    src, pic, dst, opic = sys.argv[1:5]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    ro = code['ro']; c = bytearray(d[ro:ro + code['vs']])
    rec = walk(bytes(c), [0x80, 0x2fb3, 0x3bee])
    pb, offs, tex = pic_load(pic)
    Hh, Ww = tex.shape
    vote = np.zeros((Hh, Ww, 2), int); lines = np.zeros((Hh, Ww), bool); nacm = np.zeros((Hh, Ww), bool)
    nflat = [0, 0]
    for p, r in rec.items():
        if r[0] != 'FC' or r[1] is not None or None in r[2]: continue
        f = parse_face(c, p)
        col = f['col'] & 0xFF
        if col not in AIR: continue
        P = np.array([struct.unpack_from('<3h', c, b + 6 + 6 * k) for b, k in r[2]], float)    # x, f, u
        nrm = np.array(struct.unpack_from('<3h', c, p + 5), float) / 32767 if f['fl'] & 0x60 else np.zeros(3)
        nup = nrm[1]
        g = bool(is_grey(P.mean(0), nup))
        c[p + 3] = GREY if g else OLIVE; nflat[g] += 1          # base colour (shows through 0xFF texels)
        if f['fl'] & 4 and f['uv']:
            UV = np.array(f['uv'], float)
            im = Image.new('L', (Ww, Hh), 0); ImageDraw.Draw(im).polygon([tuple(t) for t in UV], fill=1, outline=1)
            m = np.array(im).astype(bool)
            vv, uu = np.nonzero(m)
            if not len(uu): continue
            A = np.c_[UV, np.ones(len(UV))]; Mx, *_ = np.linalg.lstsq(A, P, rcond=None)
            W = np.c_[uu + .5, vv + .5, np.ones(len(uu))] @ Mx
            if col != 108 or abs(nup) > 0.5 or abs(P[:, 0].mean()) < 3: nacm[vv, uu] = True   # black stays only on fuselage sides (windows)
            Wu = np.c_[uu + 1.5, vv + .5, np.ones(len(uu))] @ Mx
            Wv = np.c_[uu + .5, vv + 1.5, np.ones(len(uu))] @ Mx
            lm = (seam_lines if SEAMS else panel_lines)(W, Wu, Wv, P)
            lines[vv[lm], uu[lm]] = True
            for (x_, f_, u_), a, b in zip(W, vv, uu):
                vote[a, b, 1 if is_grey((x_, f_, u_), nup) else 0] += 1
    used = vote.sum(2) > 0
    grey = vote[:, :, 1] > vote[:, :, 0]
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    sprinkle = ((xx + 2 * yy) % 4) == 0
    ch = used & (np.isin(tex, list(CAMO | DARK)) | ((grey | nacm) & (tex == 0)))
    new = tex.copy()
    new[ch & ~grey] = np.where(sprinkle, OLIVE2, OLIVE)[ch & ~grey]
    new[ch & grey] = np.where(sprinkle, GREY2, GREY)[ch & grey]
    ln = ch & lines
    new[ln & ~grey] = OLIVE_L; new[ln & grey] = GREY_L
    print('panel-line texels', int(ln.sum()))
    print('texels olive', int((ch & ~grey).sum()), 'grey', int((ch & grey).sum()), 'flat faces olive/grey', nflat)
    pic_save(pb, offs, new, opic)
    d[ro:ro + len(c)] = c
    open(dst, 'wb').write(d)


if __name__ == '__main__':
    main()
