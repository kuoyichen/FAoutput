#!/usr/bin/env python3
"""F6F_22: fixes on F6F_21's US 1942 insignia (Kuoyi 2026-12-11, in-game screenshots).

    python3 f6f_us42_fix.py SH/F6F.SH PIC/_F6F.PIC OUT.SH OUT.PIC      (input = F6F_21 = output of f6f_us42.py)

1. Upper-left wing star: a darker block over its upper-right part.  Cause: the decal faces float over the wing and the
   small wing-skin faces 0x8ec0/0x8ee1 (inboard, fwd 6..16) are drawn AFTER decal faces 0x8e1e/0x8e4d, so the skin
   paints over the star there (the decal faces also have two different normals = two shades).  Fix: the upper decal
   faces (spread + folded copy) become fully transparent (all UVs on an FF texel) and the star is painted on the wing
   SKIN itself: every upper-left wing skin face around the star gets planar (x, fwd) u16 UVs on a new block, filled
   from the faces' old texture (barycentric sampling), star on top.  The folded-wing copies (re-triangulated) are
   found through their UVs (same UV = same spread vertex) and get the same planar UVs.
   The lower-right decal was fine and stays.
2. Fuselage stars: the light strip above each star (old texture seam, colours 78/79/142/144) -> body blue 143; FF texels
   inside the fuselage block -> nearest body colour."""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import f6f_us42 as U
from f6f_us42 import flow_faces, used_map, place, INS, C42, WING_R, load, face, loadpic

FD = 3.0                     # texels per unit on the new wing block
CTR = (-44.3, 8.8)           # upper star centre (x, fwd).  F6F_22 used the old decal centre (-40.5, 8.0): in game the
                             # skin triangles 0x8ec0/0x8ee1 ((-35,6)(-35,14)(-41,14)) still drew as a plain block over the
                             # disc (FA did not texture them), so F6F_23 keeps the disc 0.7 unit clear of them
UPPER_R = 5.0                # radius (LE at x -44 is fwd ~14.1)
FUS_BLOCK = (10, 0, 78, 34)  # f6f_us42 fuselage block (u, v, w, h)
DEC_BLOCK = (88, 0, 44, 40)  # f6f_us42 wing decal block
BODY = 143


def write_pic(path, px, ref):
    H, W = px.shape; po = 0x40; rt = po + W * H; pal = ref[struct.unpack_from('<I', ref, 0x0E)[0]:][:768]
    hd = bytearray(ref[:0x40]); struct.pack_into('<HIIIIII', hd, 0, 0, W, H, po, W * H, rt + 4 * H, len(pal))
    struct.pack_into('<II', hd, 0x22, rt, 4 * H)
    body = b''.join(px[H - 1 - r].tobytes() for r in range(H))
    table = b''.join(struct.pack('<I', po + r * W) for r in range(H))
    open(path, 'wb').write(bytes(hd) + body + table + pal)


def in_block(f, B):
    u, v, w, h = B; A = np.array(f['uv'])
    return A[:, 0].min() >= u and A[:, 0].max() < u + w and A[:, 1].min() >= v and A[:, 1].max() < v + h


def main(sh, pic, osh, opic):
    d, ro, vs, c, ops = load(sh)
    ref = open(pic, 'rb').read(); px = loadpic(pic).copy(); old = px.copy()
    F = flow_faces(sh)
    fl, pk = F['flight'], F['parked']
    fo = {f['o'] for f in fl}
    # ---- 1a. upper decal faces (x < 0) -> transparent
    dec = {}
    for st in (fl, pk):
        for f in st:
            if f['uv'] and None not in f['pts'] and in_block(f, DEC_BLOCK) and max(p[0] for p in f['pts']) < 0:
                dec[f['o']] = f
    fu, fv = DEC_BLOCK[0] + 22, 2; assert (px[fv - 2:fv + 3, fu - 2:fu + 3] == 255).all()   # middle of an FF area
    for o in dec:
        Fc = face(c, o); assert Fc['uv8']
        for k in range(Fc['k']): c[Fc['uvAt'] + 2 * k] = fu; c[Fc['uvAt'] + 2 * k + 1] = fv
    print('upper decal faces -> transparent:', len(dec))
    # ---- 1b. upper-left wing skin around the star
    r = UPPER_R + 1.0
    def upper_left(f): return f['uv'] and None not in f['pts'] and f['o'] not in dec and f['nrm'][1] > 0
    sel = {}
    for f in fl:
        if not upper_left(f): continue
        P = np.array(f['pts'], float)
        if P[:, 0].max() > -2: continue
        if P[:, 0].max() > CTR[0] - r and P[:, 0].min() < CTR[0] + r and P[:, 1].max() > CTR[1] - r and P[:, 1].min() < CTR[1] + r:
            sel[f['o']] = f
    # uv -> spread (x, fwd) from every flight upper-left face (to place the folded copies)
    uvpos = {}
    for f in fl:
        if upper_left(f) and max(p[0] for p in f['pts']) < -2:
            for uv, p in zip(f['uv'], f['pts']): uvpos.setdefault(tuple(uv), set()).add((p[0], p[1]))
    selUV = {tuple(uv) for f in sel.values() for uv in f['uv']}
    fs = list(sel.values())
    Q = np.array([p[:2] for f in fs for p in f['pts']], float); lo = Q.min(0) - 0.5; hi = Q.max(0) + 0.5
    folded = []
    for f in pk:
        if f['o'] in fo or f['o'] in dec or not f['uv'] or None in f['pts'] or max(p[0] for p in f['pts']) >= 0: continue
        if not any(tuple(uv) in selUV for uv in f['uv']): continue
        pos = [uvpos.get(tuple(uv)) for uv in f['uv']]
        if any(p is None or len(p) != 1 for p in pos): print('  folded face not mapped', hex(f['o']), f['uv']); continue
        S = np.array([next(iter(p)) for p in pos], float)
        folded.append((f, S))
    Q = np.vstack([Q] + [S for _, S in folded]); lo = Q.min(0) - 0.5; hi = Q.max(0) + 0.5
    bw, bh = int(np.ceil((hi[0] - lo[0]) * FD)) + 2, int(np.ceil((hi[1] - lo[1]) * FD)) + 2
    used = used_map(sh, fl + pk, px, set())
    try:
        bu, bv = place(used, bw, bh, px.shape[0])
    except SystemExit:
        bu, bv = 0, px.shape[0]
        px = np.vstack([px, np.full((bh, px.shape[1]), 255, np.uint8)]); old = np.vstack([old, np.full((bh, old.shape[1]), 255, np.uint8)])
        assert px.shape[0] <= 1024
    def to_uv(x, fw): return bu + 1 + (hi[0] - x) * FD, bv + 1 + (hi[1] - fw) * FD     # outboard to the right, fwd up
    filled = np.zeros((bh, bw), bool)
    cover = [f for f in fl if upper_left(f) and max(p[0] for p in f['pts']) < -2]   # every upper-left skin face
    for f in sorted(cover, key=lambda f: f['o'] in sel):                              # selected ones win
        P = np.array(f['pts'], float)[:, :2]; UV = np.array(f['uv'], float)
        for k in range(1, len(P) - 1):
            tri = [0, k, k + 1]; T2 = np.array([to_uv(*P[t]) for t in tri])
            M = np.array([[T2[1, 0] - T2[0, 0], T2[2, 0] - T2[0, 0]], [T2[1, 1] - T2[0, 1], T2[2, 1] - T2[0, 1]]])
            if abs(np.linalg.det(M)) < 1e-9: continue
            Mi = np.linalg.inv(M)
            for j in range(int(T2[:, 1].min()) - 1, int(T2[:, 1].max()) + 2):
                for i in range(int(T2[:, 0].min()) - 1, int(T2[:, 0].max()) + 2):
                    if not (bu <= i < bu + bw and bv <= j < bv + bh): continue
                    a, b = Mi @ (np.array([i + 0.5, j + 0.5]) - T2[0])
                    if a < -0.15 or b < -0.15 or a + b > 1.15: continue
                    uo = UV[tri[0]] + a * (UV[tri[1]] - UV[tri[0]]) + b * (UV[tri[2]] - UV[tri[0]])
                    col = old[int(np.clip(uo[1], 0, old.shape[0] - 1)), int(np.clip(uo[0], 0, old.shape[1] - 1))]
                    if col != 255: px[j, i] = col; filled[j - bv, i - bu] = True
    vals = px[bv:bv + bh, bu:bu + bw][filled]; bg = int(np.bincount(vals).argmax()) if len(vals) else BODY
    for j in range(bh):
        for i in range(bw):
            x = hi[0] - (i + 0.5 - 1) / FD; fw = hi[1] - (j + 0.5 - 1) / FD
            col = INS.us_star(x - CTR[0], fw - CTR[1], UPPER_R, '1942', C=C42)
            if col is not None: px[bv + j, bu + i] = col
            elif not filled[j, i]: px[bv + j, bu + i] = bg
    def set_uv(o, S):
        Fc = face(c, o); assert not Fc['uv8'], hex(o)
        for k, p in enumerate(S):
            uu, vv = (int(round(t)) for t in to_uv(p[0], p[1])); struct.pack_into('<HH', c, Fc['uvAt'] + 4 * k, uu, vv)
    for f in fs: set_uv(f['o'], [p[:2] for p in f['pts']])
    for f, S in folded: set_uv(f['o'], S)
    print(f'upper-left wing skin: {len(fs)} faces + {len(folded)} folded, block ({bu},{bv}) {bw}x{bh}, bg {bg}, PIC rows {px.shape[0]}')
    # ---- 2. fuselage block: white seam -> body blue, FF -> body
    u, v, w, h = FUS_BLOCK
    # disc centre from the faces' planar map (uv = affine(fwd, up)), star at fw -27 up 1.5 r 4.2 (f6f_us42.FUS)
    ff = [f for f in fl if f['uv'] and None not in f['pts'] and in_block(f, FUS_BLOCK) and abs(f['pts'][0][0]) > 1]
    A = U.fit_affine([p[1:3] for f in ff for p in f['pts']], [uv for f in ff for uv in f['uv']])
    cu, cv = np.array([U.FUS['fw'], U.FUS['up'], 1.0]) @ A; rad = U.FUS['r'] * abs(A[0, 0]) + 0.5
    blk = px[v:v + h, u:u + w]
    jj, ii = np.mgrid[0:h, 0:w]
    star = np.hypot(ii + u + 0.5 - cu, jj + v + 0.5 - cv) <= rad
    above = (jj + v + 0.5 < cv) & (np.abs(ii + u + 0.5 - cu) <= rad + 1) & ~star       # the strip above the star
    n_s = int((above & np.isin(blk, (78, 79, 142, 144))).sum()); blk[above & np.isin(blk, (78, 79, 142, 144))] = BODY
    print(f'fuselage disc centre uv ({cu:.1f},{cv:.1f}) r {rad:.1f}; {n_s} light texels above the star -> {BODY}')
    n_w = int(((blk == 144) & ~star).sum()); blk[(blk == 144) & ~star] = BODY
    n_f = int((blk == 255).sum()); blk[blk == 255] = BODY
    print(f'fuselage block: {n_w} white seam texels and {n_f} FF texels -> {BODY}')
    d[ro:ro + vs] = c; open(osh, 'wb').write(d)
    write_pic(opic, px, ref)


if __name__ == '__main__':
    main(*sys.argv[1:5])
