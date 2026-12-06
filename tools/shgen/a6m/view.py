"""painter-order render of emu polygons (no z-buffer, like FA)"""
import sys, math, numpy as np
sys.path.insert(0, '/home/user/FAoutput/tools/shgen/a6m')
from render import PAL, loadpic
from PIL import Image

def cam(az, el):
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])   # from target toward eye (x, fwd, up)
    up = np.array([0, 0, 1.0]); r = np.cross(up, d); r /= np.linalg.norm(r); u = np.cross(d, r)
    return d, r, u

def eye_of(az, el, dist=400): return cam(az, el)[0] * dist

def draw(polys, pic, az, el, S=6, W=900, H=600, center=(0, 0, 0), zbuf=False, light=True):
    d, r, u = cam(az, el)
    img = np.zeros((H, W, 3), np.uint8); img[:] = (235, 240, 245); zb = np.full((H, W), -1e9)
    for p in polys:
        q = np.array(p['P'], float) - center
        X = q @ r * S + W / 2; Y = -(q @ u) * S + H / 2; Z = q @ d
        col = PAL[p['col'] & 0xFF].astype(float); uv = p['uv']
        sh = 1.0
        n = np.zeros(3)
        for k in range(len(q)): n += np.cross(q[k], q[(k + 1) % len(q)])
        if np.linalg.norm(n) > 0: n = -n / np.linalg.norm(n); sh = 0.6 + 0.4 * abs(n @ np.array([0.3, 0.4, 0.85]) / 1.0)
        for k in range(1, len(q) - 1):
            tri = [0, k, k + 1]; x_, y_, z_ = X[tri], Y[tri], Z[tri]
            x0 = int(max(0, np.floor(x_.min()))); x1 = int(min(W - 1, np.ceil(x_.max()))); y0 = int(max(0, np.floor(y_.min()))); y1 = int(min(H - 1, np.ceil(y_.max())))
            if x1 < x0 or y1 < y0: continue
            den = (y_[1] - y_[2]) * (x_[0] - x_[2]) + (x_[2] - x_[1]) * (y_[0] - y_[2])
            if abs(den) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            a = ((y_[1] - y_[2]) * (gx - x_[2]) + (x_[2] - x_[1]) * (gy - y_[2])) / den
            b = ((y_[2] - y_[0]) * (gx - x_[2]) + (x_[0] - x_[2]) * (gy - y_[2])) / den
            c = 1 - a - b; m = (a >= -1e-3) & (b >= -1e-3) & (c >= -1e-3)
            z = a * z_[0] + b * z_[1] + c * z_[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            if zbuf: m &= z >= sub - 1e-6
            if not m.any(): continue
            cl = np.empty(gx.shape + (3,)); cl[:] = col
            if uv:
                U_ = np.array([uv[i][0] for i in tri], float); V_ = np.array([uv[i][1] for i in tri], float)
                uu = np.clip((a * U_[0] + b * U_[1] + c * U_[2]).astype(int), 0, pic.shape[1] - 1); vv = np.clip((a * V_[0] + b * V_[1] + c * V_[2]).astype(int), 0, pic.shape[0] - 1)
                t = pic[vv, uu]; tm = t != 255; cl[tm] = PAL[t[tm]]
                if (p['col'] & 0xFF) == 0 or p['fl'] & 0x10: m &= tm
            if light: cl = cl * sh
            sub[m] = z[m]; img[y0:y1 + 1, x0:x1 + 1][m] = np.clip(cl[m], 0, 255)
    return Image.fromarray(img)
