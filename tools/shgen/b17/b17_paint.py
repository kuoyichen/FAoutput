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
    vote = np.zeros((Hh, Ww, 2), int); nacm = np.zeros((Hh, Ww), bool)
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
    print('texels olive', int((ch & ~grey).sum()), 'grey', int((ch & grey).sum()), 'flat faces olive/grey', nflat)
    pic_save(pb, offs, new, opic)
    d[ro:ro + len(c)] = c
    open(dst, 'wb').write(d)


if __name__ == '__main__':
    main()
