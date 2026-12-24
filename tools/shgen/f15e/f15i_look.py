#!/usr/bin/env python3
"""F-15I Ra'am (Kuoyi 2026-12-24: "F-15I 要也改成新的 F-15E 外型（換回它自己的塗裝）" / "F15I 的貼圖很糟…大部分還是灰色").

Input = the F-15E look stage (f15e_look.py output: body colour 157, _F15.PIC layout with E panel lines).
The stock F15I paint only covers part of the top (fuselage mostly grey, wing undersides camouflaged), so it is NOT copied:
the new paint is drawn here, IAF style: three-tone desert camouflage (sand / brown / green) over every upper and side
surface (fuselage, wings, stabs, both sides of the fins), light grey underneath.
  - camo(p) = 3D smooth value noise of the model point (blobs ~20 units), split by quantiles into sand 45 % / brown 30 % /
    green 25 %; "upper" = normal up > -0.3 and point up > -6 (fins always upper)
  1. every face colour 157 -> camo face colour at its centre (upper) or grey 151 (lower)
  2. every F6 (Gouraud) vertex colour 157 -> camo colour at the vertex / grey 151
  3. every texel inside a textured body face -> camo texel colour at its 3D point (upper) or 0xFF (= the face's grey);
     the panel lines (160) stay
usage: f15i_look.py IN.SH IN.PIC OUT.SH OUT.PIC
"""
import json, os, struct, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

H = os.path.dirname(os.path.abspath(__file__))
CODE = 0x400
BODY = 157                     # f15e_look body colour
LINES = (160,)                 # new panel line texels to keep


def node(script, sh):
    t = tempfile.mktemp(suffix='.json')
    subprocess.run(['node', os.path.join(H, '..', 'f15', script), sh, t], check=True)
    J = json.load(open(t)); os.unlink(t); return J


def read_pic(b):
    w, h = struct.unpack_from('<II', b, 2); rt = struct.unpack_from('<I', b, 0x22)[0]
    return w, h, [struct.unpack_from('<I', b, rt + 4*r)[0] for r in range(h)]


def fnormal(d, f):
    """outward normal (x, fwd, up): the FC record's stored normal (i16 x3 at +5 in x, up, fwd order), else -Newell"""
    n = np.array(struct.unpack_from('<3h', d, CODE + f['o'] + 5), float)[[0, 2, 1]]     # stored (x, up, fwd)
    if d[CODE + f['o']] == 0xFC and np.linalg.norm(n) > 0: return n / np.linalg.norm(n)
    return -newell(f['P'])


def own_pictures(d, img, img0, NF, shared):
    """faces in shared (lower faces whose texels are also used by painted upper faces) get a copy of their ORIGINAL
    picture (img0) in a free spot: u16-UV faces in new rows added under the picture, u8-UV faces in an unused 0xFF
    spot with v < 256, else the empty spot CLEAR.  Faces with the same UV box share one copy."""
    Hh, W = img.shape
    used = Image.new('L', (W, Hh), 0)
    for f in NF:
        if f['uv']: ImageDraw.Draw(used).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
    used = np.array(used) > 0
    for fu, fv in FLAME:
        used[fv:fv + 61, fu:fu + 41] = True
    used[CLEAR[1]:CLEAR[1] + 5, CLEAR[0]:CLEAR[0] + 5] = True
    groups = {}
    for f in shared:
        uv = np.array(f['uv']); key = (bool(f['fl'] & 0x100), *uv.min(0), *uv.max(0))
        groups.setdefault(key, []).append(f)
    extra = []; ey = 0; ex = 0; erow = 0; nmove = nclr = 0
    for key in sorted(groups, key=lambda k: -(k[4] - k[2])):
        u8, u0, v0, u1, v1 = key; bw, bh = u1 - u0 + 2, v1 - v0 + 2
        block = img0[v0:v1 + 1, u0:u1 + 1]
        spot = None
        if u8:
            free = (img == 0xFF) & ~used
            for tv in range(0, 256 - bh):
                for tu in range(0, W - bw):
                    if free[tv:tv + bh, tu:tu + bw].all(): spot = (tu + 1, tv + 1); break
                if spot: break
        else:
            if ex + bw > W: ey += erow; ex = 0; erow = 0
            spot = (ex, Hh + ey); ex += bw; erow = max(erow, bh)
        for f in groups[key]:
            if spot is None:
                new = [(CLEAR[0] + (k % 2) * 2, CLEAR[1] + (k // 2) % 2 * 2) for k in range(len(f['uv']))]; nclr += 1
            else:
                new = [(u - u0 + spot[0], v - v0 + spot[1]) for u, v in f['uv']]; nmove += 1
            for k, (u, v) in enumerate(new):
                if f['fl'] & 0x100: d[CODE + f['uvAt'] + 2*k:CODE + f['uvAt'] + 2*k + 2] = bytes((u, v))
                else: struct.pack_into('<HH', d, CODE + f['uvAt'] + 4*k, u, v)
        if spot is None: continue
        tu, tv = spot
        if u8:
            img[tv:tv + block.shape[0], tu:tu + block.shape[1]] = block; used[tv - 1:tv + bh, tu - 1:tu + bw] = True
        else:
            extra.append((tu, tv, block))
    add = ey + erow
    if add:
        img = np.vstack([img, np.full((add, W), 0xFF, np.uint8)])
        for tu, tv, block in extra: img[tv:tv + block.shape[0], tu:tu + block.shape[1]] = block
    return img, nmove, nclr, add


def write_pic(src, img):
    """PIC with the header of src and the picture img[v][u] (file rows bottom-up: file row r = v h-1-r)"""
    h, w = img.shape
    hdr = bytearray(src[:64])
    pix = img[::-1].tobytes()
    struct.pack_into('<IIII', hdr, 2, w, h, 64, len(pix))
    struct.pack_into('<III', hdr, 18, 0, 0, 0)                       # no embedded palette
    struct.pack_into('<III', hdr, 30, 10 * (h + 1), 64 + len(pix), 4 * h)
    table = b''.join(struct.pack('<I', 64 + r * w) for r in range(h))
    return bytes(hdr) + pix + table


def newell(P):
    P = np.array(P, float); n = np.zeros(3)
    for a, b in zip(P, np.roll(P, -1, 0)):
        n += np.cross(a, b)
    l = np.linalg.norm(n); return n / l if l else n


def f6_records(d, bufs, verts):
    """[(file offset of the colour byte, lod, local position, normal, vertex id)] for every F6 record
    (the F6 vertex number is the global slot: buffer slot + index in the buffer)"""
    by = {}
    for v in verts: by.setdefault(v['buf'], []).append(v)
    out = []
    for b in bufs:
        if d[CODE + b['o']] != 0x82: continue
        q = CODE + b['o'] + 6 + 6 * b['n']
        vs = sorted(by.get(b['id'], []), key=lambda v: v['at'])
        while d[q] == 0xF6:
            k = struct.unpack_from('<H', d, q + 1)[0] - b['slot']
            n = np.array(struct.unpack_from('<3b', d, q + 4), float)[[0, 2, 1]]; n /= (np.linalg.norm(n) or 1)   # (x, up, fwd)
            if 0 <= k < len(vs): out.append((q + 3, b['lod'], np.array(vs[k]['p'], float), n, vs[k]['id']))
            q += 7
    return out


REF = os.path.join(H, 'ref', 'F15I_4view.png')      # Kuoyi's IAF F-15I "bomber scheme" 4-view (2026-12-24)
# reference colours (FS 30219 brown, 33531 tan, 34424 green, 36375 grey) -> palette index (faces and texels)
REFCOL = [((134, 104, 76), 126), ((211, 168, 136), 89), ((136, 150, 133), 108), ((172, 182, 192), 151)]
GREY = 151
FLAME = [(165, 138), (208, 138), (214, 240)]     # sh_ab_flame F15 frame spots (41 x 61), written later
CLEAR = (130, 2)               # 0xFF texels no face uses (f15e_look's clear rear canopy spot)
# silhouette boxes in the reference image (x0, x1, y0, y1): top view nose down, right side view nose right, left nose left
TOPV = (33, 309, 402, 790)
SIDER = (138, 559, 88, 190)
SIDEL = (33, 454, 232, 335)
# fwd landmarks (model fwd -> top-view image row): tail/stab trailing tip, stab tip, wing tip mid chord, nose tip.
# The FA F-15 is longer than the drawing (stretched nose), so fwd is mapped piecewise; the side views use the same
# fraction of the length.
LAND = [(-80, 402), (-64, 418), (-17, 505), (135, 790)]
SIDE_NX = 0.55                 # |normal x| above this -> side projection
TOP_NUP = -0.2                 # else normal up above this -> top projection, below -> grey underside


class Ref:
    def __init__(self, path, ext):
        from scipy import ndimage
        a = np.array(Image.open(path).convert('RGB')).astype(int)
        C = np.array([c for c, k in REFCOL])
        dist = np.linalg.norm(a[:, :, None, :] - C[None, None], axis=3)
        cls = dist.argmin(2); ok = dist.min(2) < 28
        idx = ndimage.distance_transform_edt(~ok, return_indices=True)[1]
        self.cls = cls[idx[0], idx[1]]                    # lines / background -> nearest coloured pixel
        (x0, x1), (f0, f1), (u0, u1) = ext                # model extents (x, fwd, up)
        self.ext = ext
        tx0, tx1, ty0, ty1 = TOPV
        self.kx = (tx1 - tx0) / (x1 - x0); self.cx = (tx0 + tx1) / 2
        self.lf = np.array([a for a, b in LAND], float); self.lt = (np.array([b for a, b in LAND], float) - ty0) / (ty1 - ty0)
        self.ku = self.kx * (SIDER[1] - SIDER[0]) / (ty1 - ty0)      # side views drawn larger than the top view

    def top(self, p):
        x, f = p[..., 0], p[..., 1]
        return self.cx - x * self.kx, TOPV[2] + self.t(f) * (TOPV[3] - TOPV[2])

    def t(self, f):
        return np.interp(f, self.lf, self.lt)

    def side(self, p):
        f, u = p[..., 1], p[..., 2]
        right = p[..., 0] >= 0
        t = self.t(f)
        X = np.where(right, SIDER[0] + t * (SIDER[1] - SIDER[0]), SIDEL[1] - t * (SIDEL[1] - SIDEL[0]))
        Y = np.where(right, SIDER[2], SIDEL[2]) + (self.ext[2][1] - u) * self.ku
        return X, Y

    def __call__(self, p, n):
        """palette index for points p (..., 3) with normals n"""
        p = np.asarray(p, float); n = np.broadcast_to(np.asarray(n, float), p.shape)
        sx, sy = self.side(p); tx, ty = self.top(p)
        side = np.abs(n[..., 0]) > SIDE_NX
        X = np.where(side, sx, tx); Y = np.where(side, sy, ty)
        h, w = self.cls.shape
        c = self.cls[np.clip(np.round(Y).astype(int), 0, h - 1), np.clip(np.round(X).astype(int), 0, w - 1)]
        k = np.array([k for _, k in REFCOL])[c]
        return np.where(side | (n[..., 2] > TOP_NUP), k, GREY)


def main(src, psrc, dst, pdst):
    d = bytearray(open(src, 'rb').read())
    pb = bytearray(open(psrc, 'rb').read()); W, Hh, rows = read_pic(pb)
    NF, NV = node('fexp.cjs', src), node('vexp.cjs', src)
    body = [f for f in NF if f['col'] == BODY]
    P0 = np.array([p for f in NF if f['lod'] == 0 for p in f['P']], float)          # whole aircraft (gear down)
    P0[:, 2] = np.clip(P0[:, 2], -12, None)                                            # gear wheels are not in the drawing
    ref = Ref(REF, list(zip(P0.min(0), P0.max(0))))
    paint = lambda p, n: int(ref(np.asarray(p, float)[None], np.asarray(n, float)[None])[0])

    # 1. faces
    nf = 0
    for f in body:
        P = np.array(f['P'], float); c, n = P.mean(0), fnormal(d, f)
        assert d[CODE + f['o']] == 0xFC and d[CODE + f['o'] + 3] == BODY
        d[CODE + f['o'] + 3] = paint(c, n); nf += 1
    # 2. F6 vertex colours
    n6 = 0
    vcol = {}
    for q, lod, p, n, vid in f6_records(d, NV['bufs'], NV['verts']):
        if d[q] != BODY: continue
        d[q] = vcol[vid] = paint(p, n); n6 += 1
    # 2b. FA's Gouraud base (flag 0x02) blends the vertex colour INDEXES: across two ramps (sand 85 -> grey 151) it runs
    #     through the blues / pinks in between.  Body faces whose vertices got different colours -> flat (0x02 off, 0x01 on).
    ng = 0
    for f in body:
        fl = struct.unpack_from('<H', d, CODE + f['o'] + 1)[0]
        if fl & 2 and len({vcol.get(v, -1) for v in f['vids']}) > 1:
            struct.pack_into('<H', d, CODE + f['o'] + 1, (fl & ~2) | 1)   # 0x01 = solid face colour under the texture (else 0xFF texels draw nothing); ng += 1
    # 3. texels
    other = Image.new('L', (W, Hh), 0)
    for f in NF:
        if f['uv'] and f['col'] != BODY:
            ImageDraw.Draw(other).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
    other = np.array(other) > 0
    done = np.zeros((Hh, W), bool); nt = 0; camo = np.zeros((Hh, W), bool)

    def lower(f):
        n = fnormal(d, f); return abs(n[0]) <= SIDE_NX and n[2] <= TOP_NUP
    # upper faces first.  A lower (grey) face that shares texels with an upper one (wing / stab / nose undersides use
    # the top's picture) gets its own copy of the ORIGINAL picture (its panel lines) in a free spot: u16-UV faces in new
    # rows added under the picture, u8-UV faces (v < 256) in an unused 0xFF spot; the empty spot CLEAR if none fits.
    pb0 = bytes(pb); shared = []
    for f in sorted(body, key=lower):
        if f['lod'] != 0 or not f['uv'] or len(f['P']) < 3: continue
        if lower(f):
            m = Image.new('L', (W, Hh), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
            if (camo & (np.array(m) > 0)).sum() > 3:
                shared.append(f); continue
        P = np.array(f['P'], float); n = newell(P)
        if not n.any(): continue
        nout = fnormal(d, f)
        o = P.mean(0)
        e1 = max((P[i] - P[0] for i in range(1, len(P))), key=np.linalg.norm); e1 = e1 - n * (e1 @ n)
        if np.linalg.norm(e1) < 1e-6: continue
        e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
        Q = np.c_[(P - o) @ e1, (P - o) @ e2]
        T = np.linalg.lstsq(np.c_[Q, np.ones(len(Q))], np.array(f['uv'], float), rcond=None)[0]
        A = T[:2].T
        if abs(np.linalg.det(A)) < 1e-6: continue
        m = Image.new('L', (W, Hh), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
        vv, uu = np.nonzero((np.array(m) > 0) & ~other & ~done)
        if not len(uu): continue
        q2d = (np.c_[uu, vv] - T[2]) @ np.linalg.inv(A).T
        X = o + q2d[:, :1] * e1 + q2d[:, 1:] * e2
        K = ref(X, nout)
        for tu, tv, k in zip(uu, vv, K):
            r = rows[Hh-1-tv] + tu
            if pb[r] in LINES: continue
            pb[r] = 0xFF if k == GREY else int(k); nt += 1
        done[vv, uu] = True; camo[vv[K != GREY], uu[K != GREY]] = True
    # ---- 4. own picture for the shared undersides ----
    img = np.array([np.frombuffer(bytes(pb[rows[Hh-1-v]:rows[Hh-1-v] + W]), np.uint8) for v in range(Hh)])
    img0 = np.array([np.frombuffer(pb0[rows[Hh-1-v]:rows[Hh-1-v] + W], np.uint8) for v in range(Hh)])
    img, nmove, nclr, add = own_pictures(d, img, img0, NF, shared)
    pb = write_pic(pb0, img)
    open(dst, 'wb').write(d); open(pdst, 'wb').write(pb)
    print(f'{pdst}: {nmove} underside faces got their own picture copy (+{add} rows), {nclr} -> plain grey')
    print(f'{dst}: {nf} faces + {n6} F6 colours camo / grey, {ng} faces flat; {pdst}: {nt} texels painted')


if __name__ == '__main__':
    main(*sys.argv[1:5])
