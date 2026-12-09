"""Holes with 3D location: z-buffer id render (all faces opaque) of the emu draw list; magenta = background not
connected to the border. For each hole cluster report the 3D point (mesh x,fwd,up) of the surrounding surface and
the faces around it."""
import sys, json, os
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np, emu, view
from scipy import ndimage
def idrender(P, az, el, S=7, W=900, H=600):
    d, r, u = view.cam(az, el)
    zb = np.full((H, W), -1e9); ib = np.full((H, W), -1, int)
    for pi, p in enumerate(P):
        q = np.array(p['P'], float)
        X = q @ r * S + W / 2; Y = -(q @ u) * S + H / 2; Z = q @ d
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
            sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= z >= sub - 1e-6
            sub[m] = z[m]; ib[y0:y1 + 1, x0:x1 + 1][m] = pi
    return zb, ib, (d, r, u)
def run(path, st, views, S=7, W=900, H=600, minpx=6):
    sh = emu.SH(path); found = []; tot = 0
    for az, el in views:
        P = sh.run(view.eye_of(az, el), dict(st), runs=int(os.environ.get('RUNS', '2')))
        zb, ib, (d, r, u) = idrender(P, az, el, S, W, H)
        bg = ib < 0
        lab, n = ndimage.label(bg); border = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
        hole = bg & ~np.isin(lab, list(border)); tot += int(hole.sum())
        hl, hn = ndimage.label(hole, structure=np.ones((3, 3)))
        for k in range(1, hn + 1):
            m = hl == k; npx = int(m.sum())
            if npx < minpx: continue
            ring = ndimage.binary_dilation(m, iterations=2) & ~m & (ib >= 0)
            ys, xs = np.nonzero(ring)
            pts = [((x + 0.5 - W / 2) / S) * r + (-(y + 0.5 - H / 2) / S) * u + zb[y, x] * d for y, x in zip(ys, xs)]
            c3 = np.mean(pts, 0) if pts else np.zeros(3)
            fids = sorted(set(ib[ring].tolist()))
            found.append(dict(view=(az, el), px=npx, at=[round(float(v), 1) for v in c3],
                              faces=[(P[i].get('o'), P[i]['col'], [tuple(int(round(v)) for v in q) for q in P[i]['P']]) for i in fids][:8]))
    return tot, found
if __name__ == '__main__':
    V = [(az, el) for el in (-60, -25, 0, 25, 60) for az in range(0, 360, 45)]
    st = json.loads(sys.argv[2])
    tot, found = run(sys.argv[1], st, V, minpx=int(os.environ.get('MIN', '6')))
    print('TOTAL hole px', tot, 'clusters', len(found))
    # merge by 3D location (2-unit grid)
    from collections import defaultdict
    g = defaultdict(list)
    for f in found: g[tuple(int(round(v / 2)) * 2 for v in f['at'])].append(f)
    for k, L in sorted(g.items(), key=lambda kv: -sum(f['px'] for f in kv[1])):
        print(k, 'px', sum(f['px'] for f in L), 'views', [f['view'] for f in L][:6])
    if len(sys.argv) > 3: json.dump(found, open(sys.argv[3], 'w'))
