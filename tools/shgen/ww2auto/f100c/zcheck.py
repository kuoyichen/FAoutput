"""zcheck.py SH az el [az el ...]: painter (FA order) vs z-buffer per view; counts pixels where a store face is drawn over a nearer face or under a farther one (F100C_8 stores check; ZST = stations json, ZSTATE = flowdump state)."""
import sys, json, subprocess, os, numpy as np, collections
FD = '/home/user/FAoutput/tools/shgen/ww2auto/flowdump.cjs'
sh = sys.argv[1]; views = list(map(float, sys.argv[2:]))
def dump(az, el, stations):
    env = dict(os.environ)
    if stations: env['FD_STATIONS'] = stations
    else: env.pop('FD_STATIONS', None)
    subprocess.run(['node', FD, sh, '/tmp/f100/st/z.json', os.environ.get('ZSTATE', 'parked'), str(az), str(el)], check=True, env=env, stdout=subprocess.DEVNULL)
    return json.load(open('/tmp/f100/st/z.json'))
ST = os.environ.get('ZST', '[null,null,null,["GAS",2],["AIM-9B",2],["MK-84",2]]')
tot = 0
for az, el in zip(views[::2], views[1::2]):
    d = dump(az, el, ST); d0 = dump(az, el, None)
    key = lambda f: tuple(sorted(tuple(round(c, 2) for c in p) for p in f['P']))
    base = collections.Counter(key(f) for f in d0['faces'] if f['P'] and all(f['P']))
    eye = np.array(d['eye'], float); dv = eye / np.linalg.norm(eye)
    up = np.array([0, 0, 1.0]); r = np.cross(dv, up); 
    if np.linalg.norm(r) < 1e-6: r = np.array([1.0, 0, 0])
    r /= np.linalg.norm(r); u = np.cross(r, dv)
    W = H = 900; S = 7.0
    zb = np.full((H, W), -1e9); zid = np.full((H, W), -1); pid = np.full((H, W), -1)
    faces = []; store = []
    for f in d['faces']:
        if not (f['P'] and all(f['P'])): continue
        P = np.array(f['P'], float); n = np.array(f['n'], float)[[0, 2, 1]]
        if np.dot(n, eye - P.mean(0)) <= 0: continue
        k = key(f)
        if base[k] > 0: base[k] -= 1; isst = False
        else: isst = True
        if os.environ.get('ZDECAL'):          # F100C_9: check only the FA insignia decal squares
            isst = bool(((np.abs(P[:, 0]) >= 36) & (np.abs(P[:, 0]) <= 42) & (P[:, 1] >= -25) & (P[:, 1] <= -19)
                         & np.isin(P[:, 2], (1, -3))).all())
        faces.append(P); store.append(isst)
    for i, P in enumerate(faces):
        X = P @ r * S + W / 2; Y = H / 2 - P @ u * S; Z = P @ dv
        for t in range(1, len(P) - 1):
            ax, ay, bx, by, cx, cy = X[0], Y[0], X[t], Y[t], X[t+1], Y[t+1]
            x0, x1 = int(max(0, np.floor(min(ax, bx, cx)))), int(min(W - 1, np.ceil(max(ax, bx, cx))))
            y0, y1 = int(max(0, np.floor(min(ay, by, cy)))), int(min(H - 1, np.ceil(max(ay, by, cy))))
            if x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9: continue
            l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
            l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
            l3 = 1 - l1 - l2
            m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            z = l1 * Z[0] + l2 * Z[t] + l3 * Z[t+1]
            sub = zb[y0:y1+1, x0:x1+1]; si = zid[y0:y1+1, x0:x1+1]; sp = pid[y0:y1+1, x0:x1+1]
            sp[m] = i
            w = m & (z > sub)
            sub[w] = z[w]; si[w] = i
    # wrong pixels: painter shows a face that the z-buffer says is behind by > 0.5 unit, either face a store face
    bad = collections.Counter()
    ys, xs = np.nonzero((pid != zid) & (pid >= 0) & (zid >= 0))
    for y, x in zip(ys, xs):
        a, b = pid[y, x], zid[y, x]
        if not (store[a] or store[b]): continue
        # depth of painter face at this pixel ~ need: recompute plane depth quickly
        bad[(a, b)] += 1
    def desc(i):
        P = faces[i]; c = P.mean(0)
        return ('S' if store[i] else 'b') + '(%d,%d,%d)' % tuple(np.round(c))
    rows = sorted(bad.items(), key=lambda kv: -kv[1])
    n = sum(v for k, v in rows)
    tot += n
    print(f'view az {az:g} el {el:g}: {n} px store order errors')
    for (a, b), v in rows[:8]:
        if v < 15: break
        print(f'   {v:5d} px  drawn {desc(a)}  over nearer {desc(b)}')
print('TOTAL', tot)
