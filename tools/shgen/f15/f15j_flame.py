#!/usr/bin/env python3
"""F-15CJ flame livery (Kuoyi 2026-12-25, F15J.PT "F-15CJ Eagle"): his 3-view ref/F15J_flame.png (top view on the left,
nose up): dark navy aft fuselage / wings / stabilators with flame tongues (red edge, orange, yellow) reaching forward onto
the grey.  "主要是從上面俯視的火焰與黑色，日本國徽不需要呈現。機身底色維持灰色。垂直尾翼是黑色。機身底部都不用改。"
  - top view classified into navy / red / orange / yellow / grey (keep); holes inside the navy (hinomaru discs, white
    specks) filled with navy; the red nose emblem is ignored (only ref rows >= FLAME_ROW)
  - image <- model: col = TOP_CX + x * TOP_KX, row = interp(fwd, TOP_LAND)
  - textured LOD0 body faces (colour 151 / 149) facing up or sideways (not the underside): plain 0xFF texels at a
    coloured spot get that colour (panel lines 156 stay); untextured ones get the colour most of their points fall in
    (flat, 0x02 cleared); both fins (all faces, inside too) = navy; underside faces sharing painted texels get their own
    copy of the original picture (f15i_look.own_pictures)
usage: f15j_flame.py IN.SH IN.PIC OUT.SH OUT.PIC   (IN = f15/build.sh s2 stage, src/_F15_base.PIC)
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, '..', 'f15e'))
from f15i_look import CODE, node, read_pic, newell, fnormal, own_pictures, write_pic, TOP_NUP, SIDE_NX

REF = os.path.join(H, 'ref', 'F15J_flame.png')
BODY = (151, 149)
NAVY = int(os.environ.get('F15J_NAVY', '143'))
FLAME = dict(red=int(os.environ.get('F15J_RED', '161')), org=int(os.environ.get('F15J_ORG', '162')),
             yel=int(os.environ.get('F15J_YEL', '163')))
# reference colours (RGB) -> class
REFC = dict(grey=(222, 220, 215), grey2=(150, 150, 150), white=(255, 255, 255), navy=(27, 36, 60),
            red=(205, 35, 30), org=(240, 125, 35), yel=(247, 190, 70), pale=(250, 232, 130))
HOLE_MAX = 5000                # px: enclosed non-navy spots smaller than this become navy
UNLIT = os.environ.get('F15J_UNLIT', '1') == '1'
GREY = int(os.environ.get('F15J_GREY', '146'))   # unlit stand-in for lit grey 151 (noon: 151 -> ~210)
FLAME_ROW = 380                 # ref rows above this (nose emblem) are never coloured
TOP_COLS = 720                  # top view = ref columns left of this
TOP_CX, TOP_KX = 368, 4.81      # centre column, px per unit across (wing tips x +-68 at cols 41 / 695)
TOP_LAND = [(-120, 880), (-65, 840), (-13, 645), (135, 12)]   # model fwd -> ref row (tail, stab tip, wing tip, nose)
FIN = dict(zmin=7, fwd=-20, xmin=12, xmax=32)                    # fin faces: every point z >= 7, fwd < -20, 12 <= |x| <= 32


def colour_map():
    """ref top view -> palette index per pixel (0 = keep)"""
    from scipy import ndimage
    a = np.array(Image.open(REF).convert('RGB')).astype(int)[:, :TOP_COLS]
    names = list(REFC); D = np.stack([np.linalg.norm(a - REFC[k], axis=2) for k in names])
    cls = np.array(names)[D.argmin(0)]
    out = np.zeros(cls.shape, np.uint8)
    navy = cls == 'navy'
    navy = ndimage.binary_opening(ndimage.binary_closing(navy, iterations=1), iterations=2)   # drawing outlines out
    holes, n = ndimage.label(ndimage.binary_fill_holes(navy) & ~navy)   # hinomaru discs + white specks -> navy
    size = ndimage.sum(np.ones_like(holes), holes, range(1, n + 1))
    navy |= np.isin(holes, 1 + np.nonzero(size < HOLE_MAX)[0])
    for k, c in (('red', FLAME['red']), ('org', FLAME['org']), ('yel', FLAME['yel']), ('pale', FLAME['yel'])):
        out[cls == k] = c
    for k in ('red',):                                   # hinomaru: solid round red discs -> navy (+ ring)
        lab, n = ndimage.label(cls == k)
        for i in range(1, n + 1):
            m = lab == i
            ys, xs = np.nonzero(m); bh, bw = np.ptp(ys) + 1, np.ptp(xs) + 1
            if m.sum() > 300 and 0.8 < bh / bw < 1.25 and m.sum() > 0.6 * bh * bw:   # round and solid = disc
                navy |= ndimage.binary_dilation(m, iterations=7) & np.isin(cls, ('red', 'grey', 'grey2', 'white', 'navy'))
    out[navy] = NAVY
    out[:FLAME_ROW] = 0
    return out


class Paint:
    def __init__(s):
        s.c = colour_map()
        s.lf = np.array([a for a, b in TOP_LAND], float); s.lr = np.array([b for a, b in TOP_LAND], float)

    def __call__(s, x, fwd):
        X = TOP_CX + np.asarray(x, float) * TOP_KX; Y = np.interp(fwd, s.lf, s.lr)
        h, w = s.c.shape
        return s.c[np.clip(np.round(Y).astype(int), 0, h - 1), np.clip(np.round(X).astype(int), 0, w - 1)]


def insignia(f):
    """wing insignia faces (E0 slot, col 0, UV = the 128-wide ROUND art box): they never show _F15.PIC, so their UV box
    must not block painting (Kuoyi F15J_1: grey panels on the intake tops 0x2c83 / 0x2cc4 were blocked by 0x4202 / 0x4544)"""
    uv = np.array(f['uv']) if f['uv'] else None
    return f['col'] == 0 and uv is not None and np.ptp(uv[:, 0]) >= 127


def is_fin(f):
    P = np.array(f['P'], float)
    return bool((P[:, 2] >= FIN['zmin']).all() and (P[:, 1] < FIN['fwd']).all()
                and (np.abs(P[:, 0]) >= FIN['xmin']).all() and (np.abs(P[:, 0]) <= FIN['xmax']).all())


def main(src, psrc, dst, pdst):
    d = bytearray(open(src, 'rb').read())
    pb = bytearray(open(psrc, 'rb').read()); W, Hh, rows = read_pic(pb)
    NF = node('fexp.cjs', src)
    M = Paint()
    img = np.array([np.frombuffer(bytes(pb[rows[Hh-1-v]:rows[Hh-1-v] + W]), np.uint8) for v in range(Hh)])
    img0 = img.copy()
    other = Image.new('L', (W, Hh), 0)
    for f in NF:
        if f['uv'] and f['col'] not in BODY and not is_fin(f) and not insignia(f):
            ImageDraw.Draw(other).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
    other = np.array(other) > 0
    painted = np.zeros((Hh, W), bool); done = np.zeros((Hh, W), bool); shared = []; nt = nf = 0

    def lower(f):
        return not is_fin(f) and fnormal(d, f)[2] <= TOP_NUP

    def flat(f, c):
        o = CODE + f['o']; assert d[o] == 0xFC
        d[o + 3] = c; fl = struct.unpack_from('<H', d, o + 1)[0]
        struct.pack_into('<H', d, o + 1, (fl & ~(0x22 if UNLIT and c == NAVY else 2)) | 1)

    for f in sorted(NF, key=lower):
        if len(f['P']) < 3 or not (f['col'] in BODY or is_fin(f)): continue
        fin = is_fin(f)
        if not f['uv']:                                   # untextured: one colour for the whole face, every LOD
            if lower(f): continue
            if fin: c = NAVY
            else:
                P = np.array(f['P'], float); K = M(P[:, 0], P[:, 1]); vals, cnt = np.unique(K, return_counts=True)
                c = int(vals[cnt.argmax()])
                if c not in (0, NAVY): c = 0                  # flame colours only as texels
            if c: flat(f, c); nf += 1
            continue
        if f['lod'] != 0: continue
        m = Image.new('L', (W, Hh), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
        m = np.array(m) > 0
        if lower(f):
            if (painted & m).sum() > 3: shared.append(f)
            continue
        vv, uu = np.nonzero(m & ~other & ~done)
        if not len(uu): continue
        if fin:
            K = np.full(len(uu), NAVY, np.uint8)
        else:
            P = np.array(f['P'], float); n = newell(P)
            if not n.any(): continue
            o = P.mean(0)
            e1 = max((P[i] - P[0] for i in range(1, len(P))), key=np.linalg.norm); e1 = e1 - n * (e1 @ n) / (n @ n)
            if np.linalg.norm(e1) < 1e-6: continue
            e1 /= np.linalg.norm(e1); e2 = np.cross(n / np.linalg.norm(n), e1)
            Q = np.c_[(P - o) @ e1, (P - o) @ e2]
            T = np.linalg.lstsq(np.c_[Q, np.ones(len(Q))], np.array(f['uv'], float), rcond=None)[0]
            A = T[:2].T
            if abs(np.linalg.det(A)) < 1e-6: continue
            q2d = (np.c_[uu, vv] - T[2]) @ np.linalg.inv(A).T
            X = o + q2d[:, :1] * e1 + q2d[:, 1:] * e2
            K = M(X[:, 0], X[:, 1])
        sel = (K > 0) & (img[vv, uu] == 0xFF)
        img[vv[sel], uu[sel]] = K[sel]; nt += sel.sum()
        done[vv, uu] = True; painted[vv[K > 0], uu[K > 0]] = True
    nu = 0
    if UNLIT:                                            # FA lights texels hard (navy 143 -> light steel blue at noon):
        for f in NF:                                     # every upper face showing livery texels is drawn unlit
            if not f['uv'] or not (f['col'] in BODY or is_fin(f)) or lower(f): continue
            m = Image.new('L', (W, Hh), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
            m = np.array(m) > 0
            if not (painted & m).any(): continue
            o = CODE + f['o']; fl = struct.unpack_from('<H', d, o + 1)[0]
            struct.pack_into('<H', d, o + 1, fl & ~0x22); nu += 1
            img[m & ~other & (img == 0xFF)] = GREY      # its plain grey as bright as the lit grey around it
    print(f'unlit faces: {nu}')
    img, nmove, nclr, add = own_pictures(d, img, img0, NF, shared)
    open(dst, 'wb').write(d); open(pdst, 'wb').write(write_pic(bytes(pb), img))
    print(f'{pdst}: {nt} texels, {nf} untextured faces flat, {nmove} underside faces own picture (+{add} rows), {nclr} -> plain')


if __name__ == '__main__':
    main(*sys.argv[1:5])
