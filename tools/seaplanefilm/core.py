"""Seaplane film core: FA.EXE's own renderer (tools/fa_render) for the aircraft, a ray-cast sky/sea
background, and the camera maths that matches FA's projection (f = (W/2) * 32768 / zoom)."""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'tools', 'fa_render'))
import fa_render as FR  # noqa: E402

W, H, FPS = 1280, 720, 25
DEG = math.pi / 180
U16 = 65536 / (2 * math.pi)
SCALE = 3.1      # FA world units per real foot for these shapes (10 SH units per metre): M33 span 9.74 m draws 100 units
KEY = 7          # background palette index (never produced by the two shapes: checked by key_check())
G = 32.2


def focal(zoom):
    return (W / 2) * 32768 / zoom


def basis(h, p, r):
    """camera/object basis for FA angles in radians: heading clockwise from north, pitch up, roll right"""
    F = np.array([math.sin(h) * math.cos(p), math.sin(p), math.cos(h) * math.cos(p)])
    R0 = np.array([math.cos(h), 0.0, -math.sin(h)])
    U0 = np.cross(F, R0)
    R = R0 * math.cos(r) + U0 * math.sin(r)
    U = U0 * math.cos(r) - R0 * math.sin(r)
    return F, R, U


def fa_ang(h, p, r):
    return tuple(int(round(a * U16)) & 0xFFFF for a in (h, p, r))


def look_angles(cam, tgt):
    d = np.asarray(tgt, float) - np.asarray(cam, float)
    return math.atan2(d[0], d[2]), math.atan2(d[1], math.hypot(d[0], d[2]))


def project(pt, cam, ang, zoom):
    """world point -> (sx, sy, depth) pixels, or None behind the camera"""
    F, R, U = basis(*ang)
    d = np.asarray(pt, float) - np.asarray(cam, float)
    z = d @ F
    if z < 1: return None
    f = focal(zoom)
    return W / 2 + f * (d @ R) / z, H / 2 - f * (d @ U) / z, z


# ---------------- aircraft through FA's renderer ----------------
class Plane:
    def __init__(s, name):
        s.name = name
        s.path = os.path.join(REPO, 'SH', name + '.SH')
        s.fr = FR.FARender(width=W, height=H, dirs=[os.path.join(REPO, 'SH'), os.path.join(REPO, 'PIC')])
        s.fr.set_weather('DAY1.LAY')
        s.code = s.fr.load_sh(s.path)
        s.pal = s.fr.pal

    def render(s, pos, att, cam, cam_ang, zoom, speed=290, thrust=100, t=0.0, g=1.0, bank_rate=0.0, vars=None):
        """returns (rgb HxWx3 uint8, mask HxW bool) or None. The object is drawn at the origin, so the camera is
        placed relative to it (FA's object pass works in camera-relative coordinates)."""
        rel = tuple(float(c - p) * SCALE for c, p in zip(cam, pos))   # sim works in real feet
        if max(abs(v) for v in rel) > 60000: return None
        s.code = s.fr.load_sh(s.path)   # fresh SH each frame: its x86 keeps state in the SH bytes (stale attitude otherwise)
        s.fr.set_object(speed=int(speed), thrust=int(thrust), alt=500, agl=500, g=int(256 * g),
                        bank=max(-32768, min(32767, int(((att[2] + math.pi) % (2 * math.pi) - math.pi) * U16))), clock=int(1000 + t * 1000))
        s.fr.clear(KEY)
        try:
            s.fr.draw([dict(code=s.code, ang=fa_ang(*att))], cam_pos=rel, cam_ang=fa_ang(*cam_ang), zoom=int(zoom))
        except Exception as e:
            print('render fail', s.name, e, file=sys.stderr)
            s.code = s.fr.load_sh(s.path)
            return None
        fr = s.fr.frame()
        m = fr != KEY
        if not m.any(): return None
        return s.pal[fr], m


# ---------------- background: sky, clouds, sea ----------------
def _noise(n, seed, octaves=5, base=8):
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        k = base * 2 ** o
        g = rng.random((k, k)).astype(np.float32)
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC) if False else None
        # tileable bilinear upsample
        xs = np.arange(n) * k / n; i0 = np.floor(xs).astype(int); fr_ = xs - i0; i1 = (i0 + 1) % k
        fr_ = fr_ * fr_ * (3 - 2 * fr_)
        row = g[:, i0] * (1 - fr_) + g[:, i1] * fr_
        full = row[i0, :] * (1 - fr_[:, None]) + row[i1, :] * fr_[:, None]
        out += amp * full; tot += amp; amp *= 0.55
    out /= tot
    return (out - out.min()) / (out.max() - out.min())


class Background:
    BW, BH = 640, 360        # drawn at half size, upscaled

    def __init__(s):
        s.sea = [_noise(512, 1, 5, 8)]
        im = Image.fromarray((s.sea[0] * 255).astype(np.uint8))
        for r in (2, 5):
            s.sea.append(np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255)
        c = _noise(512, 7, 6, 4)
        s.cloud = np.clip((c - 0.55) / 0.25, 0, 1) ** 1.3
        s.sun = np.array([0.45, 0.55, 0.70]); s.sun /= np.linalg.norm(s.sun)

    def draw(s, cam, ang, zoom):
        bw, bh = s.BW, s.BH
        f = focal(zoom) * bw / W
        F, R, U = basis(*ang)
        xs = (np.arange(bw, dtype=np.float32) + 0.5 - bw / 2)
        ys = (bh / 2 - np.arange(bh, dtype=np.float32) - 0.5)
        X, Y = np.meshgrid(xs, ys)
        d = X[..., None] * R.astype(np.float32) + Y[..., None] * U.astype(np.float32) + f * F.astype(np.float32)
        d /= np.linalg.norm(d, axis=2, keepdims=True)
        dy = d[..., 1]
        out = np.zeros((bh, bw, 3), np.float32)
        horizon = np.array([206, 222, 234], np.float32); zen = np.array([62, 118, 196], np.float32)
        t = np.clip(dy, 0, 1) ** 0.55
        sky = horizon + (zen - horizon) * t[..., None]
        sd = np.clip(d @ s.sun.astype(np.float32), 0, 1)
        sky += (np.array([255, 244, 215], np.float32) - sky) * (0.55 * sd ** 60)[..., None]
        # clouds on a layer at 2600 ft
        up = dy > 0.01
        if up.any():
            sdist = (2600 - cam[1]) / np.where(up, dy, 1)
            px = cam[0] + d[..., 0] * sdist; pz = cam[2] + d[..., 2] * sdist
            iu = (px / 40).astype(np.int64) % 512; iv = (pz / 40).astype(np.int64) % 512
            cd = s.cloud[iv, iu] * np.clip(1 - sdist / 60000, 0, 1) * up
            shade = 0.86 + 0.14 * s.sea[2][(iv + 9) % 512, (iu + 9) % 512]
            ccol = np.array([250, 250, 252], np.float32) * shade[..., None]
            sky = sky + (ccol - sky) * (cd * 0.9)[..., None]
        out[:] = sky
        dn = dy < -0.0005
        if dn.any():
            gd = cam[1] / np.where(dn, -dy, 1)
            px = cam[0] + d[..., 0] * gd; pz = cam[2] + d[..., 2] * gd
            lvl = np.where(gd < 700, 0, np.where(gd < 3000, 1, 2))
            iu = (px / 3).astype(np.int64) % 512; iv = (pz / 3).astype(np.int64) % 512
            iu2 = (px / 37).astype(np.int64) % 512; iv2 = (pz / 37).astype(np.int64) % 512
            n1 = np.choose(lvl, [s.sea[0][iv, iu], s.sea[1][iv, iu], s.sea[2][iv, iu]])
            n2 = s.sea[1][iv2, iu2]
            wave = 0.55 * n1 + 0.45 * n2
            deep = np.array([18, 74, 112], np.float32); light = np.array([46, 122, 156], np.float32)
            sea = deep + (light - deep) * wave[..., None]
            fres = (1 - np.clip(-dy, 0, 1)) ** 5
            sea = sea + (horizon - sea) * (0.55 * fres)[..., None]
            glint = np.clip(np.where(dn, (d * np.array([1, -1, 1], np.float32)) @ s.sun.astype(np.float32), 0), 0, 1) ** 40 * np.clip((wave - 0.5) * 4, 0, 1)
            sea += 90 * glint[..., None]
            fog = 1 - np.exp(-gd / 26000)
            sea = sea + (horizon - sea) * fog[..., None]
            out[dn] = sea[dn]
        img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        return np.asarray(img).copy()


# ---------------- text ----------------
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONTB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
_fc = {}


def font(sz, bold=False):
    k = (sz, bold)
    if k not in _fc: _fc[k] = ImageFont.truetype(FONTB if bold else FONT, sz)
    return _fc[k]


def caption(img, title, sub='', alpha=1.0, pos='bl'):
    """lower-left caption with a translucent bar"""
    if alpha <= 0: return img
    base = img.convert('RGBA')
    lay = Image.new('RGBA', base.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
    ft, fs = font(34, True), font(22)
    tw = dr.textlength(title, font=ft); sw = dr.textlength(sub, font=fs) if sub else 0
    bw = int(max(tw, sw) + 48); bh = 96 if sub else 62
    x0, y0 = 40, H - 40 - bh
    a = int(255 * alpha)
    dr.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], 10, fill=(10, 14, 20, int(150 * alpha)))
    dr.rectangle([x0, y0 + 10, x0 + 5, y0 + bh - 10], fill=(255, 213, 74, a))
    dr.text((x0 + 22, y0 + 10), title, font=ft, fill=(255, 255, 255, a))
    if sub: dr.text((x0 + 22, y0 + 56), sub, font=fs, fill=(220, 226, 232, a))
    return Image.alpha_composite(base, lay).convert('RGB')


def corner_tag(img, text, alpha=1.0):
    if alpha <= 0: return img
    base = img.convert('RGBA'); lay = Image.new('RGBA', base.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
    ft = font(20, True); tw = dr.textlength(text, font=ft)
    dr.rounded_rectangle([W - tw - 64, 30, W - 30, 66], 8, fill=(10, 14, 20, int(140 * alpha)))
    dr.text((W - tw - 47, 37), text, font=ft, fill=(255, 213, 74, int(255 * alpha)))
    return Image.alpha_composite(base, lay).convert('RGB')
