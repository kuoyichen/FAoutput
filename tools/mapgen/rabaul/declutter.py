# No two RAB objects overlap (Pearl Harbor rule, Kuoyi 2026-12-17). Footprint = SH top view rotated by heading
# (../pearl/declutter.py world_cells). Order: runway pieces (fixed), buildings (centre on land), guns (on land),
# troops (on land), ships (on open water). Moved objects keep their heading; no room -> dropped.
import json, math
import numpy as np
exec(open('geo.py').read()); wc_load(4)
exec(open('../pearl/declutter.py').read().split('NUDGE_N=')[0])   # world_cells, _key, _landfrac
exec(open('objects.py').read())
exec(open('drawn.py').read())   # v6: test against what FA draws (tiles + land/sea cells), not WorldCover
occ = set(); out = {'A': [], 'B': [], 'G': [], 'U': [], 'S': []}; log = []
def _pts(c): return (c[:,0]+0.5)*R, (c[:,1]+0.5)*R
def onland(c):                 # share of footprint points on drawn land that is also a land cell
    X,Z=_pts(c); return float(np.mean(is_drawn_land(X,Z)&landcell_at(X,Z)))
def ondrawn(c):                # drawn land on any cell (shore texture over a sea cell counts)
    X,Z=_pts(c); return float(np.mean(is_drawn_land(X,Z)))
def onsea(c):
    X,Z=_pts(c); return float(np.mean(is_drawn_sea(X,Z)))
def put(kind, rec, maxd, fixed=False, need=None):
    t, lo, la, h, n = rec[:5]; X, Z = ll2ft(lo, la)
    base = world_cells(t, X, Z, h); core = world_cells(t, X, Z, h, 0)
    size = max(_FP[t]['w'], _FP[t]['h']); md = max(maxd//R, int(0.6*size)); st = max(1, size//25)
    offs = [(0, 0)] if fixed else [(0, 0)]+sorted(((dx, dz) for dx in range(-md, md+1, st) for dz in range(-md, md+1, st)
                                                   if 0 < dx*dx+dz*dz <= md*md), key=lambda o: o[0]**2+o[1]**2)
    for dx, dz in offs:
        k = _key(base+[dx, dz])
        if not fixed and not occ.isdisjoint(k.tolist()): continue
        if need == 'water' and onsea(base+[dx, dz]) < 1.0: continue          # whole ship + margin on FA sea
        if need == 'shore':
            f = ondrawn(core+[dx, dz]); w = onsea(core+[dx, dz])
            if not (0.3 <= f <= 0.7 and f+w >= 0.98): continue
        if need == 'land' and onland(base+[dx, dz]) < 1.0: continue          # whole footprint + margin on land
        if need == 'land2' and ondrawn(base+[dx, dz]) < 1.0: continue        # on drawn shore land (sea cell)
        if need == 'olnd' and ondrawn(base+[dx, dz]) < 1.0: continue         # buildings: any drawn land, nearest
        occ.update(_key(core+[dx, dz]).tolist())
        lo2, la2 = ft2ll(X+dx*R, Z+dz*R); out[kind].append((t, float(lo2), float(la2), h, n)+tuple(rec[5:]))
        if dx or dz: log.append('moved %s %s %d ft' % (t, n or '', math.hypot(dx, dz)*R))
        return
    if need == 'land': return put(kind, rec, maxd, fixed, 'land2')
    log.append('DROPPED %s %s' % (t, n or ''))
def put_field(rec, maxd=10000):
    # v6: slide the airfield (same heading or reversed) to the nearest spot fully on land cells + drawn land
    t, lo, la, h, n = rec[:5]; X, Z = ll2ft(lo, la); best=None; md=maxd//R
    offs=sorted(((dx,dz) for dx in range(-md,md+1,5) for dz in range(-md,md+1,5) if dx*dx+dz*dz<=md*md),key=lambda o:o[0]**2+o[1]**2)
    for dx,dz in offs:
        for hh in (h,h+180):
            full=world_cells(t,X,Z,hh)+[dx,dz]
            if not occ.isdisjoint(_key(full).tolist()): continue
            f=onland(full[::2])
            if best is None or f>best[0]+1e-9: best=(f,dx,dz,hh)
            if f>=1.0: break
        if best and best[0]>=1.0: break
    f,dx,dz,hh=best
    occ.update(_key(world_cells(t,X,Z,hh,0)+[dx,dz]).tolist())
    lo2,la2=ft2ll(X+dx*R,Z+dz*R); out['A'].append((t,float(lo2),float(la2),hh%360,n)+tuple(rec[5:]))
    log.append('airfield %s: %d ft, heading %d, on land %.0f%%' % (n, math.hypot(dx,dz)*R, hh%360, f*100))
for r in AIRFIELDS: put_field(r)
for r in BUILD: put('B', r, 6000 if r[0] in ('DOCK1.OT','TWNBKE.OT','FUEL.OT') else 2500, need='shore' if r[0] == 'DOCK1.OT' else 'olnd')
for r in GUNS: put('G', r, 2000, need='land')
for r in UNITS: put('U', r, 2000, need='land')
for r in SHIPS: put('S', r, 6000, need='water')
open('declutter_log.txt', 'w').write('\n'.join(log)+'\n')
json.dump(out, open('objects_dc.json', 'w'))
print({k: len(v) for k, v in out.items()}, sum('DROPPED' in l for l in log), 'dropped', sum('moved' in l for l in log), 'moved')
