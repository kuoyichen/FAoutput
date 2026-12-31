#!/usr/bin/env python3
"""Mirage 2000-5 (ROCAF) skin from Kuoyi's colour 3-view (planar re-texture IN PLACE, method of at3/at3_paint.py,
skill/FA_skin_retexture.MD) + clean 1-texel seam lines (skill/FA_texture_seams.MD).

The morph (morph_m2k.py) fitted the model to that 3-view, so every chart texel is painted from a straight orthographic
projection: top view (nose row 23, centre col 268), bottom view (centre col 748), side view (nose col 988,
up -5.5 at row 499), 794/144 px per unit.  The side view shows the LEFT side; the right side samples a copy whose
text blocks (fin "2024 / E124", nose "Mirage 2000-5") are mirrored so they read the right way.  Painted roundels are
removed (Kuoyi rule 2026-12-22: FA's own E0 insignia faces carry the nation's insignia).
Base = the 3-view median-filtered (no seams), quantised to 6 colour classes; seams = dark thin lines of the 3-view,
found per chart by Hough at 4x, snapped level / upright, merged, drawn 1 texel wide 2 grey steps darker.
usage: m2k_paint.py IN.SH faces.json IN.PIC OUT.SH OUT.PIC [chart_debug.png]"""
import sys, json, struct, os
import numpy as np
from PIL import Image
import cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'at3'))
import at3_paint as A3

REF = os.environ.get('M2K_REF', os.path.join(HERE, 'ref', 'M2000-5_TW_3view.png'))
S = 794 / 144.0; NOSE = 88.0
TOPC, BOTC, ROW0 = 268.0, 748.0, 23.0
SIDE_C0, SIDE_R0, SIDE_Z0 = 988.0, 499.0, -5.5
TEXT = [(1668, 360, 1722, 398), (1158, 454, 1232, 471)]            # mirrored for the right side
ROUNDELS = [(122, 628, 15), (415, 628, 15), (607, 623, 15), (890, 623, 15), (1694, 449, 15)]
D16 = float(os.environ.get('M2K_D16', '3.0'))
SEG = float(os.environ.get('M2K_SEG', '20'))
LDARK = float(os.environ.get('M2K_LDARK', '10')); SS = 4

# colour classes (rgb of the 3-view) -> palette index; line colour per class
CLS = [((192, 193, 198), 148), ((156, 163, 172), 78), ((95, 103, 113), 157), ((45, 47, 50), 158),
       ((225, 185, 45), 188), ((200, 45, 45), 178)]
RADOME_FWD = float(os.environ.get('M2K_RADOME', '70.5'))       # nose cone (s 17.5) = darker grey 154
NOZZLE_FWD = float(os.environ.get('M2K_NOZZLE', '-46'))        # exhaust nozzle petals (s 134) = 156
CLS_RGB = np.array([c for c, _ in CLS], float); CLS_IDX = np.array([i for _, i in CLS], np.uint8)
LINE = {148: 152, 78: 76, 154: 156, 156: 157, 157: 158, 158: 159, 188: 186, 178: 177}
FLAT = {148: 148, 78: 78, 154: 154, 156: 156, 157: 157, 158: 158, 188: 148, 178: 148}


def _tan2grey():
    pal = open(os.path.join(HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()[:768]
    P = np.array([min(255, x * 4) for x in pal], float).reshape(256, 3); lum = P @ [0.3, 0.59, 0.11]
    m = np.arange(256, dtype=np.uint8)
    for i in range(80, 96): m[i] = 144 + int(np.abs(lum[144:160] - lum[i] * 0.92).argmin())
    return m
TAN2GREY = _tan2grey()


def prep():
    im = np.asarray(Image.open(REF).convert('RGB')).astype(np.uint8).copy()
    for cx, cy, r in ROUNDELS:                                  # roundels -> surrounding colour
        yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]; d = np.hypot(xx - cx, yy - cy)
        ring = im[(d > r + 2) & (d < r + 6)]
        # two-tone camo around: fill each roundel pixel with the ring pixel at the same angle
        m = d <= r + 2
        ang = np.arctan2(yy[m] - cy, xx[m] - cx)
        rx = np.clip((cx + (r + 4) * np.cos(ang)).round().astype(int), 0, im.shape[1] - 1)
        ry = np.clip((cy + (r + 4) * np.sin(ang)).round().astype(int), 0, im.shape[0] - 1)
        # blend from both sides: take the ring colour on the side nearer in x (keeps camo edges straight-ish)
        im[m] = im[ry, rx]
    base = cv2.medianBlur(cv2.medianBlur(im, 9), 9)
    g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(float); gb = cv2.cvtColor(base, cv2.COLOR_RGB2GRAY).astype(float)
    line = np.clip(gb - g, 0, 255)
    imR = im.copy()
    for c0, r0, c1, r1 in TEXT: imR[r0:r1, c0:c1] = imR[r0:r1, c0:c1][:, ::-1]
    baseR = cv2.medianBlur(cv2.medianBlur(imR, 9), 9)
    gR = cv2.cvtColor(imR, cv2.COLOR_RGB2GRAY).astype(float); lineR = np.clip(cv2.cvtColor(baseR, cv2.COLOR_RGB2GRAY).astype(float) - gR, 0, 255)
    return dict(L=(base.astype(float), line), R=(baseR.astype(float), lineR))


def samp(img, cols, rows):
    H, W = img.shape[:2]
    c = np.clip(cols, 0, W - 1.001); r = np.clip(rows, 0, H - 1.001)
    c0 = np.floor(c).astype(int); r0 = np.floor(r).astype(int); fc = c - c0; fr = r - r0
    if img.ndim == 3: fc = fc[..., None]; fr = fr[..., None]
    return (img[r0, c0] * (1 - fc) * (1 - fr) + img[r0, c0 + 1] * fc * (1 - fr) + img[r0 + 1, c0] * (1 - fc) * fr
            + img[r0 + 1, c0 + 1] * fc * fr)


def view_px(kind, a, b):
    """top / bottom: a fwd, b x (mirrored |x|); sideR / sideL: a fwd, b up"""
    a = np.asarray(a, float); b = np.asarray(b, float); row = ROW0 + (NOSE - a) * S
    if kind == 'top': return TOPC + np.abs(b) * S, row
    if kind == 'bottom': return BOTC + np.abs(b) * S, row
    return SIDE_C0 + (NOSE - a) * S, SIDE_R0 - (b - SIDE_Z0) * S


def classify(rgb):
    d = ((rgb[..., None, :] - CLS_RGB) ** 2).sum(-1); return CLS_IDX[d.argmin(-1)]


def paint_chart(R, kind, lo, D, pad, h, w):
    base, line = R['R' if kind == 'sideR' else 'L']
    vv, uu = np.mgrid[0:h, 0:w]; acc = np.zeros((h, w, 3))
    for du in (-1 / 3, 0, 1 / 3):
        for dv in (-1 / 3, 0, 1 / 3):
            a = lo[0] + (uu + 0.5 + du - pad) / D; b = lo[1] + (vv + 0.5 + dv - pad) / D
            acc += samp(base, *view_px(kind, a, b))
    q = classify(acc / 9)
    # majority filter on the two camo tones (no single-texel speckles); radome / nozzle by position
    cam = np.isin(q, (148, 78))
    n78 = cv2.blur((q == 78).astype(np.float32), (3, 3)); q[cam] = np.where(n78[cam] > 0.5, 78, 148)
    a0 = lo[0] + (uu + 0.5 - pad) / D
    if kind != 'bottom' or True:
        q[(a0 > RADOME_FWD) & (q != 158)] = 154
        b0 = lo[1] + (vv + 0.5 - pad) / D
        noz = (a0 < NOZZLE_FWD) & ((b0 < 5.5) if kind in ('sideR', 'sideL') else (np.abs(b0) < 7))
        q[noz & np.isin(q, (148, 78, 157))] = 156
    # seams: line strength at SS x, Hough, snap, merge, 1-texel lines
    v4, u4 = np.mgrid[0:h * SS, 0:w * SS]
    a = lo[0] + ((u4 + 0.5) / SS - pad) / D; b = lo[1] + ((v4 + 0.5) / SS - pad) / D
    m = (samp(line, *view_px(kind, a, b)) > LDARK).astype(np.uint8) * 255
    segs = cv2.HoughLinesP(m, 1, np.pi / 180, 10, minLineLength=SS * 3, maxLineGap=SS * 1.5)
    out = []
    if segs is not None:
        for x1, y1, x2, y2 in np.asarray(segs).reshape(-1, 4):
            ang = np.degrees(np.arctan2(y2 - y1, x2 - x1)) % 180
            X1, Y1, X2, Y2 = x1 / SS, y1 / SS, x2 / SS, y2 / SS
            if min(ang, 180 - ang) < 12: Y1 = Y2 = (Y1 + Y2) / 2
            elif abs(ang - 90) < 12: X1 = X2 = (X1 + X2) / 2
            out.append((int(round(X1)), int(round(Y1)), int(round(X2)), int(round(Y2))))
    sys.path.insert(0, os.path.join(HERE, '..', 'f16'))
    from f16_sc_pic import merge
    out = merge(out, 4, 3)
    L = np.zeros((h, w), np.uint8)
    for x1, y1, x2, y2 in out: cv2.line(L, (x1, y1), (x2, y2), 1, 1, lineType=cv2.LINE_8)
    keep = q.copy()
    for k, v in LINE.items(): keep[(L > 0) & (q == k)] = v
    return keep, len(out)


def main(sh, fj, pic, osh, opic, dbg=None):
    F = json.load(open(fj)); R = prep()
    b = bytearray(open(sh, 'rb').read()); ro = struct.unpack_from('<I', b, b.find(b'CODE') + 20)[0]
    old = A3.pic_load(pic)
    tex_faces = [f for f in F if f['lod'] == 0 and f['uv']]
    extra = A3.extra_faces(b, ro, set(f['o'] for f in F))
    ex_keep = [f for f in extra if f['col'] in (0, 157, 159)]
    ex_white = [f for f in extra if f not in ex_keep]
    print('faces fexp missed: kept', len(ex_keep), 'skin', len(ex_white))
    kept = [f for f in tex_faces if A3.is_kept(f)] + ex_keep
    targ = [f for f in tex_faces if not A3.is_kept(f)]
    e0 = [f for f in kept if f['fl'] & 0xFF == 0x4C and f['fl'] & 0x300 == 0x300 and max(max(q) for q in f['uv']) == 127]
    kept = [f for f in kept if f not in e0]
    print('E0 insignia faces left alone:', [hex(f['o']) for f in e0])
    # kept art stays where it is: reserve the texels its faces use (polygon + 1 texel), clear the rest of the old PIC
    from PIL import ImageDraw
    km = Image.new('L', (256, 1024), 0); dr = ImageDraw.Draw(km)
    k16 = [f for f in kept if not f['fl'] & 0x100]; krects = A3.kept_rects([f for f in kept if f['fl'] & 0x100])
    for f in k16:                                   # u16 kept art (flame, pylons) stays in place
        U = [tuple(map(float, q)) for q in f['uv']]
        if len(U) >= 3: dr.polygon(U, fill=1, outline=1)
        else: dr.line(U, fill=1, width=1)
    KM = cv2.dilate(np.array(km, np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    charts = {}; fronts = []
    A3.SIDE_NX = 0.45
    for f in targ:
        P = np.array(f['P'], float); k = A3.kind_of(P)
        if k == 'front': fronts.append(f); continue
        u8 = bool(f['fl'] & 0x100)
        seg = ('f' if P[:, 1].mean() > SEG else 'r') if u8 else 'all'     # u8 charts in fore / aft pieces (pack < row 256)
        ch = charts.setdefault((k, seg, u8), A3.Chart((k, seg, u8)))
        ch.faces.append(f); ch.pts.append(A3.proj(P, k))
    charts = list(charts.values())
    def layout(d8):
        M = KM.copy(); M[:16, :] |= False; plan = {}; PAD = 2
        items = []
        for ch in charts:
            u8 = ch.key[2]; lo, hi = ch.bbox(); D = d8 if u8 else min(D16, 250.0 / (hi[0] - lo[0]))
            w = int(np.ceil((hi[0] - lo[0]) * D)) + 1 + 2 * PAD; h = int(np.ceil((hi[1] - lo[1]) * D)) + 1 + 2 * PAD
            items.append((u8, h, w, ch.key, dict(D=D, lo=lo, hi=hi, pad=PAD)))
        items.sort(key=lambda t: (not t[0], -t[1] * t[2]))
        items = [(True, kr['h'] + 2, kr['w'] + 2, ('kept', i), {}) for i, kr in enumerate(krects)] + items
        items.sort(key=lambda t: (not t[0], -t[1] * t[2]))
        for u8, h, w, key, ex in items:
            pos = A3.place(M, h, w, 0, 256 if u8 else 1024)
            if pos is None: return None
            r, c = pos; M[r:r + h, c:c + w] = True
            plan[key if key[0] == 'kept' else ('chart', key)] = dict(r=r, c=c, h=h, w=w, **ex)
        return plan, M
    res = None; d = 3.0
    while res is None and d > 0.8:
        res = layout(d)
        if res is None: d -= 0.05
    assert res; plan, M = res
    print('D8 = %.2f' % d)
    H = max([p['r'] + p['h'] for p in plan.values()] + [old.shape[0]] + [int(np.nonzero(KM.any(1))[0].max()) + 2])
    assert H <= 1024, H
    tex = np.full((H, 256), 255, np.uint8)
    oh = old.shape[0]; keepm = KM[:oh]
    tex[:oh][keepm] = old[keepm]
    for i, kr in enumerate(krects):                 # u8 kept art moved as whole rectangles, UVs shifted
        p = plan[('kept', i)]; r, c = p['r'] + 1, p['c'] + 1
        art = old[kr['v0']:kr['v0'] + kr['h'], kr['u0']:kr['u0'] + kr['w']].copy()
        art = TAN2GREY[art]                         # MR5 tan canopy frames / sills -> greys
        tex[r:r + kr['h'], c:c + kr['w']] = art
        du, dv = c - kr['u0'], r - kr['v0']
        for f in kr['faces']:
            at = ro + f['uvAt']
            for k, (u, v) in enumerate(f['uv']):
                assert 0 <= u + du <= 255 and 0 <= v + dv <= 255; b[at + 2 * k] = u + du; b[at + 2 * k + 1] = v + dv
    KM[:] = False
    for (kk, *_), p in plan.items():
        if kk == 'kept': KM[p['r']:p['r'] + p['h'], p['c']:p['c'] + p['w']] = True
    for f in k16:
        U = np.array(f['uv']); KM[U[:, 1].min():U[:, 1].max() + 1, U[:, 0].min():U[:, 0].max() + 1] = True
    for key, p in plan.items():
        if key[0] != 'chart': continue
        kind = key[1][0]
        blk, ns = paint_chart(R, kind, p['lo'], p['D'], p['pad'], p['h'], p['w'])
        tex[p['r']:p['r'] + p['h'], p['c']:p['c'] + p['w']] = blk
        print('%-6s u8=%d rows %3d..%3d cols %3d..%3d D %.2f seams %d' % (kind, key[1][2], p['r'], p['r'] + p['h'], p['c'], p['c'] + p['w'], p['D'], ns))
    for f in targ + fronts:                         # underlay colour of re-textured skin faces: tan -> grey
        o = ro + f['o']; assert b[o] == 0xFC
        if 80 <= b[o + 3] <= 95 or b[o + 3] in (150, 153, 154, 155): b[o + 3] = 148
    for ch in charts:
        p = plan[('chart', ch.key)]
        for f, Q in zip(ch.faces, ch.pts):
            at = ro + f['uvAt']; u8 = bool(f['fl'] & 0x100)
            for k, (a, bb) in enumerate(Q):
                u = int(round(p['c'] + p['pad'] + (a - p['lo'][0]) * p['D'])); v = int(round(p['r'] + p['pad'] + (bb - p['lo'][1]) * p['D']))
                if u8: assert 0 <= u <= 255 and 0 <= v <= 255; b[at + 2 * k] = u; b[at + 2 * k + 1] = v
                else: struct.pack_into('<HH', b, at + 4 * k, u, v)
    def patch(col):
        r, cpos = A3.place((tex != 255) | KM[:tex.shape[0]], 4, 4, 0, 256); tex[r:r + 4, cpos:cpos + 4] = col; return r, cpos
    def point_at(f, r, cpos):
        at = ro + f['uvAt']; u8 = bool(f['fl'] & 0x100)
        for k in range(len(f['uv'])):
            if u8: b[at + 2 * k] = cpos + 1 + (k & 1); b[at + 2 * k + 1] = r + 1 + ((k >> 1) & 1)
            else: struct.pack_into('<HH', b, at + 4 * k, cpos + 1 + (k & 1), r + 1 + ((k >> 1) & 1))
    pcache = {}
    for f in fronts:
        P = np.array(f['P'], float); c = P.mean(0)
        col = int(classify(samp(R['L'][0], *view_px('sideL', np.array([c[1]]), np.array([c[2]]))))[0])
        if col not in pcache: pcache[col] = patch(col)
        point_at(f, *pcache[col])
    if ex_white:
        if 148 not in pcache: pcache[148] = patch(148)
        for f in ex_white: point_at(f, *pcache[148])
    nflat = 0
    for f in F:
        if f['uv'] or f['col'] in (0, 156, 157, 158, 159, 160): continue
        P = np.array(f['P'], float); k = A3.kind_of(P)
        if k == 'front': k = 'sideR' if P[:, 0].mean() >= 0 else 'sideL'
        Q = A3.proj(P, k); pts = np.vstack([Q, Q.mean(0, keepdims=True), (Q + Q.mean(0)) / 2])
        cl = classify(samp(R['L'][0], *view_px(k, pts[:, 0], pts[:, 1])))
        vals, cnt = np.unique([FLAT[int(x)] for x in cl], return_counts=True); col = int(vals[cnt.argmax()])
        o = ro + f['o']; assert b[o] == 0xFC
        fl = struct.unpack_from('<H', b, o + 1)[0]
        if col != f['col'] or fl & 0x02:
            struct.pack_into('<H', b, o + 1, (fl & ~0x02) | 0x01); b[o + 3] = col; nflat += 1
    print('flat faces recoloured', nflat, ' fronts', len(fronts), ' PIC rows', H)
    # texture name _mr5.PIC -> _m2k5.PIC (same 14-byte field, every E2)
    n = 0; i = b.find(b'\xe2\x00_mr5.PIC')
    while i >= 0:
        b[i + 2:i + 16] = b'_m2k5.PIC'.ljust(14, b'\0'); n += 1; i = b.find(b'\xe2\x00_mr5.PIC', i + 1)
    print('E2 renamed', n)
    open(osh, 'wb').write(b); A3.write_pic(pic, opic, tex)
    if dbg:
        pal = open(os.path.join(HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()[:768]
        pal = np.array([min(255, x * 4) for x in pal], np.uint8).reshape(256, 3)
        im = pal[tex]; im[tex == 255] = (255, 0, 255); Image.fromarray(im).resize((512, 2 * H), 0).save(dbg)


if __name__ == '__main__': main(*sys.argv[1:])
