#!/usr/bin/env python3
"""ROCAF Mirage 2000-5 skin on Kuoyi's hand-tuned MR5 (m2k_paint.py on a model that is NOT fitted to the 3-view).

m2k_paint.py samples the colour 3-view by straight orthographic projection, which only works on the morphed M2K5_1
shape.  Kuoyi's model keeps the Mirage 5 planform (nose fwd 97, tail -55, wing LE (8, 46) -> tip (39, -27), TE -35,
fin LE (up 7, fwd -7) -> tip (up 33, fwd -45), TE -51), so every point is first mapped to the 3-view's own geometry
(nose 88, tail -56, wing LE (8.75, 29) -> tip (40.3, -29), TE -33, fin root (up 10, -11.5) -> tip (up 33.5, -46), TE -55):
  x * 40.3/39;  fwd piecewise per spanwise station: ahead of the local LE (nose part), chord fraction LE..TE (wing and
  fuselage alongside), behind the TE (tail);  side view above up 7: fin chord / height fractions.
Radome (fwd > 67) and nozzle (fwd < -49) are found in model coordinates.  Everything else = m2k_paint.py.
usage: m2k_paint_k.py IN.SH faces.json IN.PIC OUT.SH OUT.PIC [chart_debug.png]"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault('M2K_RADOME', '67')
os.environ.setdefault('M2K_NOZZLE', '-49')
import m2k_paint as P

XS = 40.3 / 39
M_NOSE, M_TAIL, M_TE = 97.0, -55.0, -35.0
R_NOSE, R_TAIL, R_TE = 88.0, -56.0, -33.0
FIN_M = (7.0, 33.0, -7.0, -45.0, -51.0)            # root up, tip up, root LE, tip LE, TE (model)
FIN_R = (10.0, 33.5, -11.5, -46.0, -55.0)          # same on the 3-view


def le_m(x): return 46.0 - (np.maximum(np.abs(x), 8.0) - 8.0) * 73.0 / 31.0
def le_r(xr): return 29.0 - (np.maximum(np.abs(xr), 8.75) - 8.75) * 58.0 / 31.55


def map_fwd(f, x):
    f = np.asarray(f, float); x = np.broadcast_to(np.asarray(x, float), f.shape)
    lm, lr = le_m(x), le_r(x * XS)
    ahead = lr + (f - lm) * (R_NOSE - lr) / (M_NOSE - lm)
    chord = lr - (lm - f) / (lm - M_TE) * (lr - R_TE)
    tail = R_TE + (f - M_TE) * (R_TE - R_TAIL) / (M_TE - M_TAIL)
    return np.where(f >= lm, ahead, np.where(f >= M_TE, chord, tail))


def map_fin(f, u):
    r0, r1, l0, l1, te = FIN_M; R0, R1, L0, L1, TE = FIN_R
    h = np.clip((u - r0) / (r1 - r0), 0, 1.2)
    lm = l0 + h * (l1 - l0); lr = L0 + h * (L1 - L0)
    t = (lm - f) / (lm - te)
    return lr - t * (lr - TE), R0 + h * (R1 - R0)


_view = P.view_px


def view_px(kind, a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if kind in ('top', 'bottom'):
        return _view(kind, map_fwd(a, b), b * XS)
    fb = map_fwd(a, 0 * b)                          # side: body at x 0
    ff, uf = map_fin(a, b)
    fin = b > FIN_M[0]
    return _view(kind, np.where(fin, ff, fb), np.where(fin, uf, b))


P.view_px = view_px


def wrapped_units(c, e):
    """B branches (unit starts) of every rootwrap node in front of the original root (nose, strakes)"""
    import struct
    r = e
    while c[r] == 0xF6: r += 7
    out = []
    if c[r] != 0x6E: return out
    p = r + 6 + struct.unpack_from('<i', c, r + 2)[0]
    for _ in range(64):
        if c[p] != 0x06: break
        tA = p + 16 + struct.unpack_from('<h', c, p + 14)[0]; tB = p + 18 + struct.unpack_from('<h', c, p + 16)[0]
        if c[tA] == 0x6E and c[tB] == 0x6E: break
        out.append(tB)
        p = tA + 6 + struct.unpack_from('<i', c, tA + 2)[0] if c[tA] == 0x6E else tA
    return out


def fix_wrapped(osh, opic):
    """fexp does not follow the rootwrap `6E` calls, so the nose rings and strakes (units hung around the root) still
    point at the old picture: nose faces -> a radome-grey patch (154) + their F6 underlay colours 154; flat faces (strakes)
    -> the 3-view colour class at their centre (side view)"""
    import struct
    sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'f15'), os.path.join(HERE, '..', 'at3')]
    from sh_subdivide import pe_sections, main_lod
    from f15_ctl import parse_face
    import at3_paint as A3
    b = bytearray(open(osh, 'rb').read())
    pe, opt, secs = pe_sections(b); code = next(s for s in secs if s['name'] == 'CODE'); ro = code['ro']
    c = b[ro:ro + code['vs']]
    o0, n, t, e = main_lod(bytes(c))[0]
    tex = A3.pic_load(opic)
    r0, c0 = A3.place(tex != 255, 4, 4, 0, 256); tex[r0:r0 + 4, c0:c0 + 4] = 154
    R = P.prep(); nt = nf = n6 = 0
    for u in wrapped_units(c, e):
        assert c[u] == 0x82
        nv, slot = struct.unpack_from('<HH', c, u + 2); V = {slot // 8 + i: struct.unpack_from('<3h', c, u + 6 + 6 * i) for i in range(nv)}
        q = u + 6 + 6 * nv
        nose = min(v[1] for v in V.values()) > 50
        while c[q] == 0xF6:
            if nose: b[ro + q + 3] = 154; n6 += 1
            q += 7
        while c[q] == 0xFC:
            f = parse_face(c, q)
            if f['uv']:
                at = f['ci'] + 1 + (2 if f['fl'] & 0x400 else 1) * len(f['idx'])
                for k in range(len(f['idx'])):
                    uu, vv = c0 + 1 + (k & 1), r0 + 1 + ((k >> 1) & 1)
                    if f['fl'] & 0x100: b[ro + at + 2 * k] = uu; b[ro + at + 2 * k + 1] = vv
                    else: struct.pack_into('<HH', b, ro + at + 4 * k, uu, vv)
                b[ro + q + 3] = 154; nt += 1
            else:
                Pp = np.array([V.get(i, (0, 0, 0)) for i in f['idx']], float); cen = Pp.mean(0)
                cl = int(P.classify(P.samp(R['L'][0], *view_px('sideL', np.array([cen[1]]), np.array([cen[2]]))))[0])
                b[ro + q + 3] = P.FLAT[cl]; nf += 1
            q = f['end']
    open(osh, 'wb').write(b); A3.write_pic(opic, opic, tex)
    print(f'wrapped units: {nt} textured faces -> radome patch ({c0},{r0}), {n6} F6 colours, {nf} flat faces recoloured')


if __name__ == '__main__':
    P.main(*sys.argv[1:])
    fix_wrapped(sys.argv[4], sys.argv[5])
