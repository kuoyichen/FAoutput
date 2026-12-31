"""AW-13 skin: planar texture from Kuoyi's own FA-style 3-view drawing onto the skin faces of AIRWOLF.SH.
top / bottom / side blocks appended under _AIRWOLF.PIC (rows 429..), every black/white skin face -> textured (0x044|idx/pt bits),
glass (AW-09 grey), guns, rockets caps, gear, rotors untouched."""
import sys, struct, numpy as np
sys.path.insert(0, '/tmp/aw')
from rt import *
from PIL import Image
from scipy import ndimage
IMG = '/mnt/user-data/uploads/933edfbc-image.png'
D = 1.75
S = 830 / 135.0                                  # px per unit in the drawing
XMIN, XMAX, FMIN, FMAX, UMIN, UMAX = -20, 20, -92.5, 43.5, -9.5, 28.5
V0 = 429
BW = int(np.ceil((XMAX - XMIN) * D)); BS = int(np.ceil((UMAX - UMIN) * D)); BH = int(np.ceil((FMAX - FMIN) * D))
U_TOP, U_BOT, U_SIDE = 0, BW, 2 * BW
BLACK, BSEAM, WHITE, WSEAM, GREY = 0x44, 0x42, 0x91, 0x96, 0x99

def img_xy(view, x, f, u):
    if view == 'top': return 232.5 + x * S, 32 + (43 - f) * S
    if view == 'bot': return 645.5 - x * S, 32 + (43 - f) * S
    return 921 + (43 - f) * S, 515 - (u + 6) * S

OUTLINE = 3
EXHAUST = (-27.8, 13.3, 4.9, 1.9)   # side-view exhaust oval: fwd, up, half length, half height
GREY_TO_BLACK = ('top', 'side')
def load_img():
    im = np.array(Image.open(IMG).convert('RGB')).astype(int)
    H, W, _ = im.shape
    bgm = np.abs(im - np.array([51, 52, 42])).sum(2) <= 40
    yy, xx = np.mgrid[0:H, 0:W]
    mask = np.zeros((H, W), bool)
    def seg(a, b, hw):
        a = np.array(a, float); b = np.array(b, float); d = b - a; L = d @ d
        t = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / L, 0, 1)
        return (xx - a[0] - t * d[0]) ** 2 + (yy - a[1] - t * d[1]) ** 2 <= hw * hw
    for a, b, hw in [((43, 60), (402, 595), 17), ((458, 60), (815, 595), 17), ((268, 700), (255, 827), 9), ((681, 700), (668, 827), 9),
                     ((876, 314), (1562, 296), 8), ((1719, 375), (1606, 460), 10)]:
        mask |= seg(a, b, hw)
    for cx, cy, r in [(232, 328, 20), (645, 328, 20), (1662, 416, 11)]: mask |= (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    mask |= (xx >= 1150) & (xx <= 1262) & (yy >= 290) & (yy <= 362)
    good = ~mask & ~bgm
    # top / bottom views: a masked pixel takes its mirror across the centre line when that one is clean
    for cx, xa, xb in ((232.5, 0, 440), (645.5, 440, 850)):
        ys, xs = np.nonzero(mask[:, xa:xb]); xs = xs + xa
        mx = np.round(2 * cx - xs).astype(int); ok = (mx >= xa) & (mx < xb)
        ys, xs, mx = ys[ok], xs[ok], mx[ok]; g = good[ys, mx]
        im[ys[g], xs[g]] = im[ys[g], mx[g]]; bgm[ys[g], xs[g]] = bgm[ys[g], mx[g]]; mask[ys[g], xs[g]] = False
    good = ~mask & ~bgm
    # drop the drawing's dark outline along the silhouette so the fill outside it takes the skin colour inside
    lum = 0.3 * im[..., 0] + 0.59 * im[..., 1] + 0.11 * im[..., 2]
    near_bg = ndimage.distance_transform_edt(~bgm) <= OUTLINE
    good &= ~(near_bg & (lum < 75))
    idx = ndimage.distance_transform_edt(~good, return_distances=False, return_indices=True)
    filled = im[idx[0], idx[1]]
    return filled

def classify(px):
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    blue = (b > r + 40)
    return np.where(blue, 0, np.where(lum < 75, 0, np.where(lum > 175, 2, 1))), lum   # 0 black 1 grey 2 cream

def paint_block(im, view):
    if view == 'side': w = BS
    else: w = BW
    out = np.zeros((BH, w), np.uint8)
    cls_img, lum = classify(im)
    fp = S / D
    for v in range(BH):
        f = FMAX - (v + 0.5) / D
        for u in range(w):
            if view == 'side': up = UMAX - (u + 0.5) / D; x = 0
            else: x = XMIN + (u + 0.5) / D; up = 0
            cx, cy = img_xy(view, x, f, up)
            x0, x1 = int(cx - fp / 2), int(cx + fp / 2) + 1; y0, y1 = int(cy - fp / 2), int(cy + fp / 2) + 1
            x0 = max(x0, 0); y0 = max(y0, 0)
            c = cls_img[y0:y1, x0:x1]
            if c.size == 0: out[v, u] = BLACK; continue
            k = np.bincount(c.ravel(), minlength=3); base = int(np.argmax(k))
            if base == 2: col = WSEAM if (k[0] + k[1]) >= 1 and k[2] < c.size else WHITE
            elif base == 0: col = BSEAM if k[1] + k[2] >= 1 and k[0] < c.size else BLACK
            else: col = BLACK if view in GREY_TO_BLACK else GREY
            out[v, u] = col
    # AW-18 (Kuoyi): stray white highlights on the black upper body -> black; exhaust oval -> grey
    vv, uu = np.mgrid[0:BH, 0:w]
    if view == 'top': kill = vv < 195                                   # keep the white stabs
    elif view == 'side': kill = ((uu < 32) & (vv < 190)) | ((vv < 42) & (uu > 45))
    else: kill = np.zeros_like(vv, bool)
    out[kill & (out == WHITE)] = BLACK; out[kill & (out == WSEAM)] = BSEAM
    if view == 'side':
        f = FMAX - (vv + 0.5) / D; up = UMAX - (uu + 0.5) / D
        ex, ey, ea, eb = EXHAUST
        out[((f - ex) / ea) ** 2 + ((up - ey) / eb) ** 2 <= 1] = GREY
    return out

def build_pic(src, dst, blocks):
    p = bytearray(open(src, 'rb').read())
    w, h = struct.unpack_from('<II', p, 2); rt_ = struct.unpack_from('<I', p, 0x22)[0]
    rows = [struct.unpack_from('<I', p, rt_ + 4 * r)[0] for r in range(h)]
    tex = [bytes(p[rows[h - 1 - v]:rows[h - 1 - v] + w]) for v in range(h)]       # top-down
    pal_o, pal_s = struct.unpack_from('<II', p, 18); pal = bytes(p[pal_o:pal_o + pal_s])
    add = np.full((BH, w), 0xFF, np.uint8)
    add[:, U_TOP:U_TOP + BW] = blocks['top']; add[:, U_BOT:U_BOT + BW] = blocks['bot']; add[:, U_SIDE:U_SIDE + BS] = blocks['side']
    tex += [bytes(r) for r in add]
    H = len(tex); assert H <= 1024
    hdr = bytearray(p[:0x40])
    pix = b''.join(tex[::-1])                                   # bottom-up
    po = 0x40; pal_off = po + len(pix); rt_off = pal_off + len(pal)
    struct.pack_into('<II', hdr, 2, w, H); struct.pack_into('<II', hdr, 10, po, len(pix)); struct.pack_into('<II', hdr, 18, pal_off, len(pal))
    struct.pack_into('<II', hdr, 0x22, rt_off, 4 * H)
    tbl = b''.join(struct.pack('<I', po + r * w) for r in range(H))
    open(dst, 'wb').write(bytes(hdr) + pix + pal + tbl)
    return H

def face_parts(r):
    fl, col = struct.unpack_from('<HH', r, 1); cp = 14 if fl & 0x200 else 17; k = r[cp]
    ids = struct.unpack_from('<%dH' % k, r, cp + 1) if fl & 0x400 else tuple(r[cp + 1:cp + 1 + k])
    return fl, col, cp, k, ids

def uv_of(view, p):
    x, f, up = p
    v = V0 + (FMAX - f) * D
    if view == 'top': u = U_TOP + (x - XMIN) * D
    elif view == 'bot': u = U_BOT + (XMAX - x) * D
    else: u = U_SIDE + (UMAX - up) * D
    w = BS if view == 'side' else BW; u0 = {'top': U_TOP, 'bot': U_BOT, 'side': U_SIDE}[view]
    u = min(max(u, u0), u0 + w - 1); v = min(max(v, V0), V0 + BH - 1)
    return int(round(u)), int(round(v))

def main(src_sh, src_pic, out_sh, out_pic, override=None):
    override = override or {}
    hg, pe, secs, hco, hc = hokut()
    d = open(src_sh, 'rb').read(); _, _, co, c = code_of(d)
    ops, end = disasm(c, hc[R1:R1 + 64])
    buf = ops[0]['raw']; n = struct.unpack_from('<H', buf, 2)[0]
    V = np.array([struct.unpack_from('<3h', buf, 6 + 6 * k) for k in range(n)], float)
    inpart = False; cnt = {'top': 0, 'bot': 0, 'side': 0}
    for o in ops:
        if o['kind'] == 'parthdr': inpart = True
        if o['kind'] != 'face' or inpart: continue
        r = o['raw']; fl, col, cp, k, ids = face_parts(r)
        if fl & 4 or col not in (0x44, 0x91): continue
        if o['at'] in override:
            nr = bytearray(r); struct.pack_into('<H', nr, 3, override[o['at']]); o['raw'] = nr; continue
        P = V[list(ids)]; nv = -sum(np.cross(P[i], P[(i + 1) % k]) for i in range(k))
        ax, af, az = np.abs(nv)
        if ax >= az: view = 'side'
        else: view = 'top' if nv[2] > 0 else 'bot'
        cnt[view] += 1
        nfl = (fl & 0x600) | 0x044
        nr = bytearray(r); struct.pack_into('<HH', nr, 1, nfl, 0)
        nr += b''.join(struct.pack('<HH', *uv_of(view, V[i])) for i in ids)
        o['raw'] = nr
    print('textured faces', cnt)
    im = load_img()
    blocks = {v: paint_block(im, v) for v in ('top', 'bot', 'side')}
    H = build_pic(src_pic, out_pic, blocks)
    print('PIC rows', H)
    return ops, c, end, blocks

if __name__ == '__main__':
    ops, c, end, blocks = main(*sys.argv[1:5])
    import rt
    print(rt.rebuild_with(ops, c, sys.argv[3], end - R1))
