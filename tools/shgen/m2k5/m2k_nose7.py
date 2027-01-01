#!/usr/bin/env python3
"""Kuoyi 2026-12-31 16:56: his pulled-back nose (from his edited M2K5_6 = src/M2K5_kuoyi7.SH) onto the build source, with
the normals redone: tip 97 -> 93, rings 90/82/75 -> 86/80/74 (ring 67 = body, unchanged).
Copies the coordinates of every nose point (main slots 238/266 = tip, nose unit slots 420-449) from his SH into the base,
then recomputes the nose unit's face planes (normal + point) and its F6 vertex normals (area-weighted average of the
faces around each point, outward).
usage: m2k_nose7.py BASE.SH HIS.SH OUT.SH"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
for p in (SG, os.path.join(SG, 'f15'), HERE): sys.path.insert(0, p)
from sh_subdivide import pe_sections, main_lod
from f15_ctl import parse_face
from f14_nose import normal_point
from m2k_paint_k import wrapped_units


def code_of(d):
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    return code['ro'], bytearray(d[code['ro']:code['ro'] + code['vs']])


def verts(c):
    o0, n, t, e = main_lod(bytes(c))[0]
    V = {t // 8 + i: (o0 + 6 + 6 * i) for i in range(n)}
    units = wrapped_units(c, e)
    nose = next(u for u in units if min(struct.unpack_from('<3h', c, u + 6 + 6 * i)[1]
                                        for i in range(struct.unpack_from('<H', c, u + 2)[0])) > 50)
    nv, s = struct.unpack_from('<HH', c, nose + 2)
    U = {s // 8 + i: nose + 6 + 6 * i for i in range(nv)}
    return V, U, nose


def main():
    base, his, out = sys.argv[1:4]
    d = bytearray(open(base, 'rb').read()); ro, c = code_of(d)
    _, h = code_of(open(his, 'rb').read())
    V, U, nose = verts(c); Vh, Uh, _ = verts(h)
    moved = 0
    for slot in (V if os.environ.get('M2K_NOSE_ALLMAIN', '1') == '1' else (238, 266)):   # M2K5_10: he also moved the ring-67 body points
        a, b = V[slot], Vh.get(slot) if isinstance(Vh, dict) else Vh[slot]
        if b is None: continue
        if c[a:a + 6] != h[b:b + 6]: c[a:a + 6] = h[b:b + 6]; moved += 1
    for slot, a in U.items():
        b = Uh[slot]
        if c[a:a + 6] != h[b:b + 6]: c[a:a + 6] = h[b:b + 6]; moved += 1
    pos = lambda s: struct.unpack_from('<3h', c, U[s] if s in U else V[s])
    nv = struct.unpack_from('<H', c, nose + 2)[0]; q = nose + 6 + 6 * nv
    f6 = []
    while c[q] == 0xF6: f6.append(q); q += 7
    acc = {}; nf = 0
    while c[q] == 0xFC:
        f = parse_face(c, q); P = [pos(i) for i in f['idx']]
        n, pt = normal_point(P, f['fl'])
        if f['pl']:
            at, byte = f['pl']; struct.pack_into('<3h', c, at, *n)
            struct.pack_into('<3b' if byte else '<3h', c, at + 6, *pt); nf += 1
        e1 = [P[1][k] - P[0][k] for k in range(3)]; e2 = [P[2][k] - P[0][k] for k in range(3)]
        area = 0.5 * sum(x * x for x in (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])) ** .5
        for i in f['idx']:
            a = acc.setdefault(tuple(pos(i)), [0.0, 0.0, 0.0])          # by position: colour copies share a normal
            for k in range(3): a[k] += n[k] * area
        q = f['end']
    for o in f6:
        s = struct.unpack_from('<H', c, o + 1)[0]
        a = acc.get(tuple(pos(s)))
        if not a: continue
        L = sum(x * x for x in a) ** .5
        struct.pack_into('<3b', c, o + 4, *[int(round(127 * x / L)) for x in a])
    d[ro:ro + len(c)] = c
    open(out, 'wb').write(d)
    print(f'{out}: {moved} nose points from {os.path.basename(his)}, {nf} face planes, {len(f6)} F6 normals redone')


if __name__ == '__main__':
    main()
