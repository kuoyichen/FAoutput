#!/usr/bin/env python3
"""F16XLE livery (Kuoyi 2026-12-29 "製作 F16XL 新塗裝，機頭偏白（跟ATF.sh一樣） 機身改成黑色 邊緣黃色細條 稱為 F16XLE",
reference: black F-16XL with an off-white nose and thin yellow lines along the leading edges, tips, trailing edges and the
spine).  Same-length edits of F16XL.SH only (the file is full):
  * E2 texture names _f16.PIC -> _f16xle.PIC (own picture, F16XL / F16 / F16D keep _F16.PIC);
  * flat faces of the airframe: nose (centroid fwd >= NOSE_F) -> ATF.SH's nose grey 147, the rest -> BLACK;
  * textured skin faces keep their UVs; their texels are repainted from the WORLD position of each texel (affine
    uv -> xyz per face): nose white, black, or yellow 164 when the texel is within ~1 texel of an edge polyline
    (LE from the chine through the strake and cranked LE to the tip, tip edge, trailing edge; spine lines).
  Faces left alone: colour-0 / special textured faces (canopy glass, pilot, flame, insignia), the landing gear (group
  reached through the gear F0 block whose faces sit below up -3), stores (not statically reachable).
usage: f16xle.py F16XL.SH _F16.PIC F16XLE.SH _F16XLE.PIC"""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_static_faces import load, scan
from sh_subdivide import main_lod
from f16_twoseat import read_pic, write_pic

NOSE_F = float(os.environ.get('XLE_NOSE', '70'))      # white forward of this fwd
WHITE, BLACK, TBLACK, YELLOW = 147, int(os.environ.get('XLE_BLACK', '160')), int(os.environ.get('XLE_TBLACK', '160')), 164
LE = [(6, 0, 70), (8, 1, 56), (15, 1, 42), (19, 1, 34), (21, 1, 27), (24, 1, 20), (27, 1, 13), (29, 1, 6), (32, 1, -1),
      (36, 1, -8), (41, 1, -13), (45, 1, -18), (48, 1, -22), (48, 1, -26), (48, 1, -29), (48, 1, -41), (11, 1, -41)]
SPINE = [(4, 9, 52), (5, 8, 42), (5, 8, 34), (5, 7, -21), (5, 6, -48)]
LINES = [LE, SPINE]
LINES += [[(-x, u, f) for x, u, f in L] for L in LINES]
YW = float(os.environ.get('XLE_YW', '0.55'))             # yellow half width, in texels


def seg_dist(p, a, b):
    p, a, b = np.asarray(p, float), np.asarray(a, float), np.asarray(b, float)
    ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + np.outer(t, ab) if p.ndim > 1 else a + t * ab), axis=-1)


def line_dist(P):
    return np.min([seg_dist(P, L[i], L[i + 1]) for L in LINES for i in range(len(L) - 1)], axis=0)


def gear(f):
    return 'F' in f['via'] and max(p[1] for p in f['P'] if p) < -3


def raster(uv, P):
    """yield (v, u, world point, world units per texel) for the texel centres inside the face (fan triangles)"""
    for i in range(1, len(uv) - 1):
        tri = [0, i, i + 1]; U = np.array([uv[j] for j in tri], float); X = np.array([P[j] for j in tri], float)
        M = np.array([[U[1, 0] - U[0, 0], U[2, 0] - U[0, 0]], [U[1, 1] - U[0, 1], U[2, 1] - U[0, 1]]])
        if abs(np.linalg.det(M)) < 1e-6:
            for u, v in uv: yield int(v), int(u), None, 1
            continue
        Mi = np.linalg.inv(M)
        s = (np.linalg.norm(np.cross(X[1] - X[0], X[2] - X[0])) / 2 / (abs(np.linalg.det(M)) / 2)) ** .5
        for v in range(int(np.floor(U[:, 1].min())), int(np.ceil(U[:, 1].max())) + 1):
            for u in range(int(np.floor(U[:, 0].min())), int(np.ceil(U[:, 0].max())) + 1):
                a, b = Mi @ (np.array([u + .5, v + .5]) - U[0])
                if a < -.02 or b < -.02 or a + b > 1.02: continue
                yield v, u, X[0] + a * (X[1] - X[0]) + b * (X[2] - X[0]), s


TEXCLR = int(os.environ.get('XLE_TEXCLR', '0x20'), 16)
UNLIT = os.environ.get('XLE_UNLIT', '0') == '1'     # F16XLE_2 (Kuoyi "黑色部分開光影"): lit by default; 1 = F14W unlit black (XLE_1)


FLATCOS = float(os.environ.get('XLE_FLATCOS', '0.9'))  # XLE_2B (Kuoyi "2B 好", default): black faces whose normal is within acos(FLATCOS) of up/down
                                                     # (wing tops / bottoms) stay unlit black, the rest lit; 2 = off


def flatish(P):
    P = np.array([p for p in P if p is not None], float)
    if len(P) < 3: return False
    n = np.cross(P[1] - P[0], P[2] - P[0]); m = np.linalg.norm(n)
    return m > 1e-9 and abs(n[1]) / m >= FLATCOS


def unlit(d, a, black, P=()):
    """black faces: clear lighting 0x20 and Gouraud 0x02, set flat 0x01 (approved F14W / F18M rule)"""
    if black and (UNLIT or flatish(P)):
        fl = struct.unpack_from('<H', d, a + 1)[0]
        # textured: only lighting off (0x7FE -> 0x7DE); flat+texture (0x01) shows grey in game (F14J v12)
        struct.pack_into('<H', d, a + 1, fl & ~TEXCLR if fl & 4 else fl & ~0x22 | 0x01)


STRIP_K = float(os.environ.get('XLE_K', '2'))           # canvas rows per world unit of distance to the nearest edge line


def main(src, pic, dst, dpic):
    d, code, c = load(src); ro = code['ro']; d = bytearray(d)
    F, _ = scan(c, [a for a, _, _, _ in main_lod(c)])
    img = read_pic(open(pic, 'rb').read()); out = img.copy(); H, W = img.shape
    used = np.zeros((H, W), bool); nflat = [0, 0]; faces = []; ndec = 0
    for f in F.values():
        P = f['P']
        if None in P or len(P) < 3: continue
        tex, col = f['fl'] & 4, f['col'] & 0xFF
        skin = col != 0 and not gear(f)
        cf = sum(p[2] for p in P) / len(P); new = WHITE if cf >= NOSE_F else BLACK
        if not tex:
            if skin:
                d[ro + f['off'] + 3] = new; nflat[new == WHITE] += 1; unlit(d, ro + f['off'], new == BLACK, f['P'])
            continue
        k = len(f['idx']); o = f['uvo']; u8 = f['fl'] & 0x100
        uv = [struct.unpack_from('<BB', c, o + 2 * i) if u8 else struct.unpack_from('<HH', c, o + 4 * i) for i in range(k)]
        if col == 0 and min(max(t[j] for t in uv) - min(t[j] for t in uv) for j in (0, 1)) >= 100:
            # big see-through decal faces (wing stars 0x405d / 0x42f2, fin badge 0x39ce / 0x3b1a): skipped with 38
            struct.pack_into('<Bh', d, ro + f['off'], 0x38, f['end'] - (f['off'] + 3)); ndec += 1
            continue
        for v, u, w, s in raster(uv, P):
            if 0 <= v < H and 0 <= u < W: used[v, u] = True
        if skin:                                                    # every skin texture face -> the canvas
            nflat[new == WHITE] += 1; unlit(d, ro + f['off'], new == BLACK, f['P'])
            faces.append((f, line_dist(np.array(P, float)) if new == BLACK else None))
    # canvas in a free (see-through, unused) spot: 2 texels wide, row 0 yellow, rows below black (row = distance to the
    # nearest edge line x STRIP_K, so a thin yellow band runs along each line); a white column beside it for the nose
    need = min(250, int(np.ceil(max(dv.max() for _, dv in faces if dv is not None) * STRIP_K)) + 2)
    lim = 256 if any(f['fl'] & 0x100 for f, _ in faces) else H
    spot = next(((u, v) for u in range(W - 3) for v in range(0, lim - need)
                 if not used[v:v + need, u:u + 3].any() and (img[v:v + need, u:u + 3] == 255).all()), None)
    assert spot, 'no free canvas'
    su, sv = spot
    out[sv:sv + need, su:su + 2] = TBLACK; out[sv, su:su + 2] = YELLOW; out[sv:sv + need, su + 2] = WHITE
    for f, dv in faces:
        o = f['uvo']; u8 = f['fl'] & 0x100
        for i in range(len(f['idx'])):
            uv = (su + 2, sv + (i & 1)) if dv is None else (su + (i & 1), min(sv + need - 1, int(sv + dv[i] * STRIP_K)))
            if u8: struct.pack_into('<BB', d, ro + o + 2 * i, *uv)
            else: struct.pack_into('<HH', d, ro + o + 4 * i, *uv)
        d[ro + f['off'] + 3] = TBLACK if dv is not None else WHITE
    for a in range(len(d) - 16):                                    # texture names
        if d[a] == 0xE2 and d[a + 1] == 0 and d[a + 2:a + 10].lower() == b'_f16.pic':
            d[a + 2:a + 16] = b'_f16xle.PIC\0\0\0'
    open(dst, 'wb').write(d); open(dpic, 'wb').write(write_pic(open(pic, 'rb').read(), out))
    print('canvas u%d v%d x %d rows | faces black %d white %d | decals skipped %d' % (su, sv, need, nflat[0], nflat[1], ndec))


if __name__ == '__main__':
    main(*sys.argv[1:])
