# No two MDW objects overlap (Pearl Harbor rule, Kuoyi 2026-12-17). Footprint = SH top view rotated by heading
# (../pearl/declutter.py world_cells). Order: runway pieces (fixed, they cross each other on purpose), buildings,
# guns (centre must stay on an island), ships (on open water). Moved objects keep their heading; no room -> dropped.
import json, math
import numpy as np
exec(open('geo.py').read()); atoll_load()
def lc(lon, lat): return cls_at(lon, lat)[0]
exec(open('../pearl/declutter.py').read().split('NUDGE_N=')[0])   # world_cells, _key, _landfrac
exec(open('objects.py').read())
occ = set(); out = {'A': [], 'B': [], 'G': [], 'S': []}; log = []
def put(kind, rec, maxd, fixed=False, need=None):
    t, lo, la, h, n = rec[:5]; X, Z = ll2ft(lo, la)
    base = world_cells(t, X, Z, h); core = world_cells(t, X, Z, h, 0)
    size = max(_FP[t]['w'], _FP[t]['h']); md = max(maxd//R, int(0.6*size)); st = max(1, size//25)
    offs = [(0, 0)] if fixed else [(0, 0)]+sorted(((dx, dz) for dx in range(-md, md+1, st) for dz in range(-md, md+1, st)
                                                   if 0 < dx*dx+dz*dz <= md*md), key=lambda o: o[0]**2+o[1]**2)
    for dx, dz in offs:
        k = _key(base+[dx, dz])
        if not fixed and not occ.isdisjoint(k.tolist()): continue
        if need == 'water' and _landfrac(core+[dx, dz]) > 0.0: continue
        if need == 'land':
            lo2, la2 = ft2ll(X+dx*R, Z+dz*R)
            if not is_land(lc(lo2, la2)): continue
        occ.update(_key(core+[dx, dz]).tolist())
        lo2, la2 = ft2ll(X+dx*R, Z+dz*R); out[kind].append((t, float(lo2), float(la2), h, n)+tuple(rec[5:]))
        if dx or dz: log.append('moved %s %s %d ft' % (t, n or '', math.hypot(dx, dz)*R))
        return
    log.append('DROPPED %s %s' % (t, n or ''))
for r in AIRFIELDS: put('A', r, 0, fixed=True)
for nm, a, b in RUNWAYS:                       # painted 1942 runways (200 ft wide + 40 ft) stay clear of objects
    ax, az = ll2ft(*a); bx, bz = ll2ft(*b); L = math.hypot(bx-ax, bz-az)
    for k in range(int(L/20)+1):
        f = k*20/L; cx, cz = ax+(bx-ax)*f, az+(bz-az)*f
        for o in range(-140, 141, 20):
            px = cx+o*(bz-az)/L; pz = cz-o*(bx-ax)/L
            occ.add(int(math.floor(px/R))*1000003+int(math.floor(pz/R)))
for r in BUILD: put('B', r, 900, need='land')
for r in GUNS: put('G', r, 2000, need='land')
for r in SHIPS: put('S', r, 3000, need='water')
open('declutter_log.txt', 'w').write('\n'.join(log)+'\n')
json.dump(out, open('objects_dc.json', 'w'))
print({k: len(v) for k, v in out.items()}, sum('DROPPED' in l for l in log), 'dropped', sum('moved' in l for l in log), 'moved')
