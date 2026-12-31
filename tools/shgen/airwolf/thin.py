"""halve the rotor blade width in the rotor art cells of an AIRWOLF PIC (in place)."""
import sys, struct, numpy as np
sys.path.insert(0, '/tmp/aw')
from tview import load_pic
def thin(src, dst):
    p = bytearray(open(src, 'rb').read()); w, h = struct.unpack_from('<II', p, 2); rt_ = struct.unpack_from('<I', p, 0x22)[0]
    rows = [struct.unpack_from('<I', p, rt_ + 4 * r)[0] for r in range(h)]
    T, pal = load_pic(src); lum = pal.sum(1)
    cells = [(0, 0, 84), (86, 0, 84), (172, 0, 84), (0, 86, 48), (50, 86, 48), (100, 86, 48)]
    for u0, v0, sz in cells:
        C = T[v0:v0 + sz, u0:u0 + sz].copy(); N = C.copy()
        blade = (lum[C] < 150) | ((pal[C][..., 0] > 180) & (pal[C][..., 2] < 90))   # dark blade + orange tips
        blade &= C != 255
        ys, xs = np.nonzero(blade); cx = cy = (sz - 1) / 2
        X = np.c_[xs - cx, ys - cy]; ev = np.linalg.eigh(X.T @ X)[1][:, -1]; nrm = np.array([-ev[1], ev[0]])
        d = X @ nrm; along = np.abs(X @ ev)
        hw = np.percentile(np.abs(d[along > sz * 0.15]), 95)
        hub = sz * 0.045
        if hw < 1: print("cell", u0, v0, "blade already 1 px, kept"); continue
        for (x, y, dd, al) in zip(xs, ys, d, along):
            if abs(dd) <= hw / 2 or np.hypot(x - cx, y - cy) < hub: continue
            # outer half of the blade: copy the disc pattern from just outside the blade
            sgn = 1 if dd > 0 else -1; k = 2 * hw + 2
            sx, sy = int(round(x + sgn * nrm[0] * k)), int(round(y + sgn * nrm[1] * k))
            sx, sy = min(max(sx, 0), sz - 1), min(max(sy, 0), sz - 1)
            N[y, x] = C[sy, sx] if not blade[sy, sx] else 255
        print('cell', u0, v0, 'half width %.1f px' % hw, 'changed', int((N != C).sum()))
        T[v0:v0 + sz, u0:u0 + sz] = N
    for v in range(h):
        p[rows[h - 1 - v]:rows[h - 1 - v] + w] = bytes(T[v])
    open(dst, 'wb').write(p)
if __name__ == '__main__': thin(sys.argv[1], sys.argv[2])
