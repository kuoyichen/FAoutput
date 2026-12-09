#!/usr/bin/env python3
"""船尾跡預覽：ARLE.SH + 分段尾跡（8 段，依航速顯示），FA 畫面順序（尾跡先畫，再畫船）。
用法：python3 wake_preview.py out.png"""
import sys, numpy as np
from PIL import Image
sys.path.insert(0, '/mnt/project-files/sh-test/ticon'); sys.path.insert(0, '/home/user/FAoutput/tools/shgen')
import sh_view

R = '/home/user/FAoutput/'
pal = sh_view.load_pal(R + 'PIC/PALETTE.PAL')
c = sh_view.load(R + 'SH/ARLE.SH'); shiptex = sh_view.load_tex(R + 'PIC/_ARLE.PIC')

ZW = -41                     # waterline (hull bottom)
STERN = -208; BOW = 216
NSEG = 8; LMAX = 1056        # 2.5 x ship length at 30 kt (units of 4 ft)
SEG = LMAX / NSEG
KT_MAX = 30
FFH = 0xFF
rng = np.random.default_rng(7)

# ---------- foam atlas (palette indices, 0xFF = hole) ----------
W_T, H_T = 64, 128
FOAM = [175, 47, 48, 128, 129, 130]          # white .. light blue
TURQ = [131, 132, 133, 134]                   # aerated turquoise


def foam_tile(density, frame=0, streak=True, turq=0.25, w=W_T, h=H_T, seed=0, soft=0.42):
    r = np.random.default_rng(seed * 31 + frame)
    t = np.full((h, w), FFH, np.uint8)
    # streaks along the wake (v = along), noise
    base = r.random((h // 4 + 1, w // 2 + 1))
    base = np.kron(base, np.ones((4, 2)))[:h, :w]
    fine = r.random((h, w))
    val = 0.55 * base + 0.45 * fine
    if streak:
        cols = r.random(w)
        val = val * (0.6 + 0.6 * np.convolve(cols, np.ones(3) / 3, 'same'))[None, :]
    on = val < density
    shade = (fine * len(FOAM)).astype(int).clip(0, len(FOAM) - 1)
    t[on] = np.array(FOAM)[shade[on]]
    fine2 = r.random((h, w)); blob = np.kron(r.random((h // 8 + 1, w // 4 + 1)), np.ones((8, 4)))[:h, :w]
    tq = (~on) & ((0.5 * fine2 + 0.5 * blob) < turq)
    t[tq] = np.array(TURQ)[(fine2[tq] * 97).astype(int) % len(TURQ)]
    return feather(t, r, soft)


def feather(t, r, soft=0.42):
    """邊緣模糊：越靠左右邊越稀疏，邊界沿 v 方向不規則起伏。"""
    h, w = t.shape
    u = np.abs(np.linspace(-1, 1, w))[None, :]                      # 0 centre .. 1 edge
    wav = np.interp(np.arange(h), np.linspace(0, h, 9), r.random(9))[:, None]
    wav2 = np.interp(np.arange(h), np.linspace(0, h, 33), r.random(33))[:, None]
    edge = 1 - soft * (0.55 + 0.3 * wav + 0.25 * wav2)           # where thinning starts
    p = np.clip((1 - u) / (1 - edge), 0, 1) ** 1.6                    # keep prob.
    keep = r.random((h, w)) < p
    t = t.copy(); t[~keep] = FFH
    return t


# levels by distance: 0 stern (3 animated frames) .. 3 old wake; tail tile fades to nothing along v
LEVEL_D = [0.62, 0.46, 0.34, 0.22]
LEVEL_T = [0.85, 0.6, 0.4, 0.2]
tiles = {('c', l, fr): foam_tile(LEVEL_D[l], fr if l == 0 else 0, turq=LEVEL_T[l], seed=l) for l in range(4) for fr in range(3)}
arm = {l: foam_tile(LEVEL_D[l] * 1.0, streak=False, turq=LEVEL_T[l] * 0.4, w=16, seed=10 + l, soft=0.85) for l in range(4)}


def tail_tile(t):
    t = t.copy(); h = t.shape[0]
    ramp = np.linspace(1, 0, h)[:, None]       # v=0 near ship, v=h at tail end
    keep = rng.random(t.shape) < ramp ** 1.3
    t[~keep] = FFH
    return t


def level(i):
    return [0, 1, 1, 2, 2, 3, 3, 3][i]


def hw_center(s):            # half width of turbulent strip at distance s behind stern
    return 26 + 0.1 * s


ARM_TAN = np.tan(np.radians(19.5))


def arm_x(s):                # Kelvin arm inner edge
    return 21 + ARM_TAN * s


def arm_w(s):
    return 11 + 0.03 * s


def wake_faces(kt, frame=0):
    """faces = (P[n,3], tex, uv[n,2]) in draw order."""
    out = []
    if kt <= 0.5: return out
    L = LMAX * min(kt, KT_MAX) / KT_MAX
    k = int(np.ceil(L / SEG - 1e-9))
    for i in range(k):
        s0 = i * SEG; s1 = min((i + 1) * SEG, L); last = i == k - 1
        y0, y1 = STERN + 4 - s0, STERN + 4 - s1
        lv = level(i)
        t = tiles[('c', lv, frame if lv == 0 else 0)]
        if last: t = tail_tile(t)
        h0, h1 = hw_center(s0), hw_center(s1)
        vfrac = (s1 - s0) / SEG
        P = np.array([[-h0, y0, ZW], [h0, y0, ZW], [h1, y1, ZW], [-h1, y1, ZW]], float)
        uv = np.array([[0, 0], [W_T - 1, 0], [W_T - 1, (H_T - 1)], [0, (H_T - 1)]], float)
        out.append((P, t, uv))
        # Kelvin arms (both sides)
        ta = arm[lv]
        if last: ta = tail_tile(ta)
        for sg in (-1, 1):
            a0, a1 = arm_x(s0), arm_x(s1)
            P = np.array([[sg * a0, y0, ZW], [sg * (a0 + arm_w(s0)), y0, ZW],
                          [sg * (a1 + arm_w(s1)), y1, ZW], [sg * a1, y1, ZW]], float)
            uv = np.array([[0, 0], [15, 0], [15, H_T - 1], [0, H_T - 1]], float)
            out.append((P, ta, uv))
    # bow wave: thin white wedge each side of the bow, length grows with speed
    bl = 30 + 70 * min(kt, KT_MAX) / KT_MAX
    bw = 2 + 5 * min(kt, KT_MAX) / KT_MAX
    hull = [(176, 2), (160, 7), (144, 13), (128, 19), (96, 24), (64, 25), (48, 27)]
    def hx(y):
        ys = [h[0] for h in hull][::-1]; xs = [h[1] for h in hull][::-1]
        return np.interp(y, ys, xs)
    ya, yb = 178, 178 - bl
    for sg in (-1, 1):
        n = 4; ys = np.linspace(ya, yb, n + 1)
        for j in range(n):
            q0, q1 = ys[j], ys[j + 1]
            w0 = bw * (0.5 + j / n); w1 = bw * (0.5 + (j + 1) / n)
            P = np.array([[sg * hx(q0), q0, ZW], [sg * (hx(q0) + w0), q0, ZW], [sg * (hx(q1) + w1), q1, ZW], [sg * hx(q1), q1, ZW]])
            uv = np.array([[0, 0], [15, 0], [15, 31], [0, 31]], float)
            out.append((P, arm[min(3, j)], uv))
    return out


def raster(img, P, eye, fwd, right, up, F, tex=None, uv=None, col=None):
    H, W = img.shape[:2]
    Q = P - eye; z = Q @ fwd
    if (z < 1).any(): return
    sx = W / 2 + (Q @ right) / z * F; sy = H / 2 - (Q @ up) / z * F
    for k in range(1, len(P) - 1):
        tri = [0, k, k + 1]
        x0, x1 = int(max(0, np.floor(sx[tri].min()))), int(min(W - 1, np.ceil(sx[tri].max())))
        y0, y1 = int(max(0, np.floor(sy[tri].min()))), int(min(H - 1, np.ceil(sy[tri].max())))
        if x1 < x0 or y1 < y0: continue
        ax, ay = sx[0], sy[0]; bx, by = sx[k], sy[k]; cx, cy = sx[k + 1], sy[k + 1]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1] + 0.5
        w0 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / den
        w1 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any(): continue
        reg = img[y0:y1 + 1, x0:x1 + 1]
        if tex is not None:
            iz = 1 / z[tri]; U = uv[tri, 0]; V = uv[tri, 1]
            wz = w0 * iz[0] + w1 * iz[1] + w2 * iz[2]
            u = (w0 * U[0] * iz[0] + w1 * U[1] * iz[1] + w2 * U[2] * iz[2]) / wz
            v = (w0 * V[0] * iz[0] + w1 * V[1] * iz[1] + w2 * V[2] * iz[2]) / wz
            t = tex[np.clip(v.astype(int), 0, tex.shape[0] - 1), np.clip(u.astype(int), 0, tex.shape[1] - 1)]
            mm = m & (t != FFH)
            reg[mm] = pal[t[mm]]
        else:
            reg[m] = pal[col]


def render(kt, eye, target, W=760, H=480, fov=0.85, frame=0, label=''):
    eye = np.array(eye, float); tgt = np.array(target, float)
    fwd = tgt - eye; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    img = np.zeros((H, W, 3), np.uint8)
    # sea: deep blue with slight gradient + ripples
    yy = np.linspace(0, 1, H)[:, None]
    img[:] = (np.array([18, 48, 105]) * (0.8 + 0.3 * yy[..., None])).clip(0, 255).astype(np.uint8)[:, :1, :]
    F = W / 2 / np.tan(fov / 2)
    for P, t, uv in wake_faces(kt, frame):
        raster(img, P, eye, fwd, right, up, F, t, uv)
    # ship, FA order, flat-colour via sh_view faces
    for P, col, nrm, pt, fl, uv in sh_view.run(c, tuple(eye), 0x5a):
        if fl & 0x40 and nrm is not None:
            n = np.array([nrm[0], nrm[2], nrm[1]], float); q = np.array([pt[0], pt[2], pt[1]], float)
            if np.dot(n, eye - q) <= 0: continue
        if uv is not None:
            t = shiptex.copy()
            if col: t = np.where(t == FFH, col, t)
            raster(img, P, eye, fwd, right, up, F, t, np.array(uv, float))
        else:
            raster(img, P, eye, fwd, right, up, F, col=col)
    im = Image.fromarray(img)
    from PIL import ImageDraw
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 210, 26), fill=(0, 0, 0)); d.text((8, 7), label, fill=(255, 255, 255))
    return im


if __name__ == '__main__':
    out = sys.argv[1]
    eye, tgt = (-420, -1150, 520), (0, -330, ZW)
    ims = [render(kt, eye, tgt, label=f'{kt} kt  wake {LMAX*min(kt,30)/30*4:.0f} ft') for kt in (0, 10, 20, 30)]
    W, H = ims[0].size
    g = Image.new('RGB', (W * 2, H * 3))
    for k, im in enumerate(ims): g.paste(im, ((k % 2) * W, (k // 2) * H))
    # top view at 30 kt + close stern view (frame 1) to show foam
    g.paste(render(30, (0, -560, 2400), (0, -561, ZW), fov=0.9, label='30 kt top view'), (0, 2 * H))
    g.paste(render(30, (-220, -620, 160), (0, -260, ZW), frame=1, label='30 kt stern foam close'), (W, 2 * H))
    g.save(out)
