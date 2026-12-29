#!/usr/bin/env python3
"""F16T = F-16 in the ROCAF "Apollo" (太陽神) tail livery (Kuoyi 2026-12-29: "做F-16台灣太陽神塗裝, 拿我們最早改的 F16.SH
來換塗裝，名稱為 F16T.SH"; reference = his 3-view + painted texture sheet, src/f16t_ref.png = the sheet).

Same-length edit of SH/F16.SH (F16_35, the single-seat F-16C) + own picture _F16T.PIC:
  * E2 texture names _f16.PIC -> _f16t.PIC (F16/F16D/F16XL keep _F16.PIC);
  * both fin sides (fin quad, tip cap, rudder at rest) get their OWN canvas in new rows at the bottom of the PIC
    (K texels per unit, left side and right side separately, so the number 6677 reads right on both sides); the
    canvas texels first copy the stock fin texel under that world point (panel lines, see-through = Gouraud grey
    underlay), then the livery from the reference fin (sun disc, white ring, rays, squadron emblem, 6677) is painted
    over it. Plain grey of the reference stays see-through so the fin keeps the body's grey and lighting;
  * the fin badge faces (FA squadron art, E0 slots 0/1) are skipped with `38`: the emblem is painted;
  * the fin-root fairing sides get the white dotted band of the reference.
Body, wings, national insignia (FA factory E0) unchanged.
usage: f16t.py F16.SH _F16.PIC REF.png F16T.SH _F16T.PIC [preview.png]"""
import os, struct, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from sh_static_faces import load, scan
from sh_subdivide import main_lod
from f16_twoseat import read_pic, write_pic

K = float(os.environ.get('F16T_K', '5'))            # canvas texels per world unit
F0, F1, U0, U1 = -26.0, -67.0, 9.0, 37.0            # canvas window (fwd from F0 back to F1, up U0..U1)
CW, CH = int((F0 - F1) * K), int((U1 - U0) * K)
# fin outline (fwd, up): root LE, root TE, tip TE, tip LE  (F16_35 / Kuoyi's fin)
ROOT_U, TIP_U = 11.0, 35.0
LE = ((-29.0, ROOT_U), (-54.0, TIP_U)); TE = ((-54.0, ROOT_U), (-65.0, TIP_U))
# reference sheet: fin pieces (x at the root / tip rows), y root 1096, tip 929; left piece = left side (nose left)
REF_Y = (1096.0, 929.0)
REF = {'L': dict(le=(51.0, 219.0), te=(223.0, 281.0)),     # x of LE / TE at root, tip
       'R': dict(le=(564.0, 400.0), te=(392.0, 334.0))}
REF_PX = 7.0                                          # reference pixels per world unit (170 px / 24 units)
DOTS = dict(y=(1100, 1126), x0=34, x1=266)            # left piece fin-root fairing band with the white dots


def pal():
    p = np.frombuffer(open(os.path.join(HERE, '../../../PIC/PALETTE.PAL'), 'rb').read()[-768:], np.uint8).reshape(-1, 3)
    p = p.astype(int)
    return p * 4 if p.max() < 64 else p


PAL = pal()
# palette entries the livery may use: reds/oranges/yellows (176-191, 161-164, 171), blues 168-170 (not the teal 128-143), white 175,
# greys 144-159 (dark number / outlines)
LIVERY = list(range(176, 192)) + [161, 162, 163, 164, 171, 168, 169, 170, 175] + list(range(144, 160))


def quant(rgb):
    d = ((PAL[LIVERY][None, :, :] - rgb[:, None, :]) ** 2).sum(-1)
    return np.array(LIVERY)[d.argmin(1)]


def ref_rgb(ref, x, y, r):
    """area mean of the reference around (x, y), radius r px"""
    H, W, _ = ref.shape
    x0, x1 = int(max(0, x - r)), int(min(W, x + r + 1)); y0, y1 = int(max(0, y - r)), int(min(H, y + r + 1))
    return ref[y0:y1, x0:x1].reshape(-1, 3).mean(0)


def fin_st(f, u):
    """world (fwd, up) -> (s along chord LE->TE, t root->tip)"""
    t = (u - ROOT_U) / (TIP_U - ROOT_U)
    le = LE[0][0] + (LE[1][0] - LE[0][0]) * t; te = TE[0][0] + (TE[1][0] - TE[0][0]) * t
    return (f - le) / (te - le), t


def ref_xy(side, s, t):
    R = REF[side]; y = REF_Y[0] + (REF_Y[1] - REF_Y[0]) * t
    le = R['le'][0] + (R['le'][1] - R['le'][0]) * t; te = R['te'][0] + (R['te'][1] - R['te'][0]) * t
    return le + (te - le) * s, y


NUM_BOX = (0.12, 0.70, 0.08, 0.42)                    # s0, s1, t0, t1 of the 6677 number on the reference fin


def livery_texel(rgb, s=0.5, t=0.25):
    """reference colour -> palette index, or None (= keep: plain grey of the fin)"""
    r, g, b = rgb; mx, mn = max(rgb), min(rgb); sat = (mx - mn) / max(mx, 1); v = (r + g + b) / 3
    if mn > 215: return 175                                     # white ring / emblem white
    if sat < 0.3 and v < 120:                                   # dark grey number (outlines elsewhere: keep)
        return 157 if NUM_BOX[0] <= s <= NUM_BOX[1] and NUM_BOX[2] <= t <= NUM_BOX[3] else None
    if sat < 0.25: return None                                  # fin grey / panel lines -> stock texel
    return int(quant(np.array([rgb], float))[0])


def tri_uv_world(fc):
    """list of (world 2D triangle (fwd, up), uv triangle) of a face (fan)"""
    P = [(p[2], p[1]) for p in fc['P']]; uv = fc['uv']
    return [((P[0], P[i], P[i + 1]), (uv[0], uv[i], uv[i + 1])) for i in range(1, len(P) - 1)]


def bary(p, a, b, c):
    m = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]], float)
    if abs(np.linalg.det(m)) < 1e-9: return None
    l1, l2 = np.linalg.solve(m, np.array([p[0] - a[0], p[1] - a[1]], float))
    return 1 - l1 - l2, l1, l2


def main(src, pic, refpng, dst, dpic, prev=None):
    d, code, c = load(src); ro = code['ro']; d = bytearray(d)
    F, _ = scan(c, [a for a, _, _, _ in main_lod(c)])
    img = read_pic(open(pic, 'rb').read()); H0, W = img.shape
    ref = np.array(Image.open(refpng).convert('RGB')).astype(float)
    fin = {'L': [], 'R': []}; nbadge = 0; fair = []
    for f in F.values():
        P = f['P']
        if None in P or len(P) < 3 or not f['fl'] & 4: continue
        k = len(f['idx']); o = f['uvo']; u8 = f['fl'] & 0x100
        f['uv'] = [struct.unpack_from('<BB', c, o + 2 * i) if u8 else struct.unpack_from('<HH', c, o + 4 * i) for i in range(k)]
        xs = [p[0] for p in P]; us = [p[1] for p in P]; fs = [p[2] for p in P]
        if f['col'] & 0xFF == 0 and max(abs(x) for x in xs) <= 1 and min(us) >= 14 and max(fs) < -30:
            struct.pack_into('<Bh', d, ro + f['off'], 0x38, f['end'] - (f['off'] + 3)); nbadge += 1   # fin badge
            continue
        if max(abs(x) for x in xs) == 0 and min(us) >= 11 and max(fs) <= -29 and not u8:
            fl = f['fl']; nx = struct.unpack_from('<h', c, f['off'] + 5)[0] if fl & 0x60 else 0
            fin['R' if nx > 0 else 'L'].append(f)
        elif max(abs(x) for x in xs) == 1 and max(us) <= 11 and min(us) >= 7 and max(fs) <= -27 and min(fs) >= -55:
            fair.append(f)
    assert len(fin['L']) == len(fin['R']) == 3, {k: [hex(f['off']) for f in v] for k, v in fin.items()}
    out = np.vstack([img, np.full((2 * CH, W), 255, np.uint8)])
    for si, side in enumerate('LR'):
        v0 = H0 + si * CH; tris = [t for f in fin[side] for t in tri_uv_world(f)]
        for j in range(CH):
            for i in range(CW):
                fw, up = F0 - (i + .5) / K, U0 + (j + .5) / K
                # stock texel under this world point (nearest triangle, clamped barycentrics)
                best = None
                for (A, B, C), (ua, ub, uc) in tris:
                    l = bary((fw, up), A, B, C)
                    if l is None: continue
                    e = -min(l)
                    if best is None or e < best[0]: best = (e, l, ua, ub, uc)
                e, l, ua, ub, uc = best; l = np.clip(l, 0, None); l = l / l.sum()
                su = l[0] * ua[0] + l[1] * ub[0] + l[2] * uc[0]; sv = l[0] * ua[1] + l[1] * ub[1] + l[2] * uc[1]
                t0 = img[min(H0 - 1, int(sv)), min(W - 1, int(su))]
                s, t = fin_st(fw, up)
                col = None
                if -0.02 <= s <= 1.02 and t <= 1.03:
                    x, y = ref_xy(side, min(max(s, 0.02), 0.98), min(t, 0.985))
                    col = livery_texel(ref_rgb(ref, x, y, REF_PX / K / 2), s, t)
                out[v0 + j, i] = t0 if col is None else col
        for f in fin[side]:                                    # new UVs = canvas position of each vertex
            for n, p in enumerate(f['P']):
                u = int(round((F0 - p[2]) * K)); v = int(round(v0 + (p[1] - U0) * K))
                struct.pack_into('<HH', d, ro + f['uvo'] + 4 * n, min(CW, max(0, u)), v)
    # white dotted band on the fin-root fairing sides (texels the fairing side faces use, shared by both sides)
    ndot = 0
    for f in fair:
        for (A, B, C), (ua, ub, uc) in tri_uv_world(f):
            us = [ua[0], ub[0], uc[0]]; vs = [ua[1], ub[1], uc[1]]
            for v in range(int(min(vs)), int(max(vs)) + 1):
                for u in range(int(min(us)), int(max(us)) + 1):
                    m = np.array([[ub[0] - ua[0], uc[0] - ua[0]], [ub[1] - ua[1], uc[1] - ua[1]]], float)
                    if abs(np.linalg.det(m)) < 1e-9: continue
                    a, b = np.linalg.solve(m, np.array([u + .5 - ua[0], v + .5 - ua[1]]))
                    if a < -.01 or b < -.01 or a + b > 1.01: continue
                    fw = A[0] + a * (B[0] - A[0]) + b * (C[0] - A[0]); up = A[1] + a * (B[1] - A[1]) + b * (C[1] - A[1])
                    # two rows of dots at up 9.5 / 8.5, every other texel, staggered, fwd -30..-52
                    if -52 <= fw <= -30 and (abs(up - 9.6) < .26 or abs(up - 8.6) < .26):
                        row = 0 if up > 9.1 else 1
                        if (u + row) % 2 == 0 and out[v, u] == 255: out[v, u] = 175; ndot += 1
    for a in range(len(d) - 16):                                    # texture names
        if d[a] == 0xE2 and d[a + 1] == 0 and d[a + 2:a + 10].lower() == b'_f16.pic':
            d[a + 2:a + 16] = b'_f16t.PIC\0\0\0\0\0'
    assert len(d) == len(open(src, 'rb').read())
    open(dst, 'wb').write(d); open(dpic, 'wb').write(write_pic(open(pic, 'rb').read(), out))
    if prev:
        rgb = PAL[out[H0:]].astype(np.uint8); rgb[out[H0:] == 255] = (150, 150, 150)
        Image.fromarray(np.ascontiguousarray(rgb[::-1])).resize((CW * 4, 2 * CH * 4), Image.NEAREST).save(prev)
    print('canvas %dx%d x2 at v%d | fin faces L %s R %s | badge skipped %d | fairing faces %d dots %d | PIC rows %d'
          % (CW, CH, H0, [hex(f['off']) for f in fin['L']], [hex(f['off']) for f in fin['R']], nbadge, len(fair), ndot,
             out.shape[0]))


if __name__ == '__main__':
    main(*sys.argv[1:])
