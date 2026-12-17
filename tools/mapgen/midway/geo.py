# Midway (June 1942) theater MDW: 256 x 256 cells of 8192 ft, true scale, equirectangular.
# Sand Island (28.21 N, 177.37 W) sits 330 km from the west edge and 230 km from the south edge, so the map holds
# Kure Atoll, Pearl and Hermes Atoll and the whole 4 June 1942 battle area (Kido Butai NW, TF16/TF17 NE of Midway).
# Longitudes west of 180 are kept continuous (e.g. -180.5 = 179.5 E).
import numpy as np, math
LAT_C, LON_C = 28.2100, -177.3700
X_OFF_M, Y_OFF_M = 330000.0, 230000.0
FT = 0.3048
MLAT = 110860.0; MLON = 111320.0*math.cos(math.radians(29.3))   # scale true at mid-map latitude
CELL_FT = 8192.0
def ft2ll(X, Z):
    xm = np.asarray(X)*FT - X_OFF_M; ym = np.asarray(Z)*FT - Y_OFF_M
    return LON_C + xm/MLON, LAT_C + ym/MLAT
def ll2ft(lon, lat):
    return ((lon-LON_C)*MLON + X_OFF_M)/FT, ((lat-LAT_C)*MLAT + Y_OFF_M)/FT
# ---- atoll classes from Sentinel-2 (atoll.py -> /tmp/mw/cls_<name>.npz): 0 ocean, 1 deep lagoon, 2 shallow lagoon,
#      3 reef crest / surf, 4 sand, 5 vegetation; plus G (green) brightness for shading the shallows
_A = None
def atoll_load():
    global _A
    _A = []
    for n in ('midway', 'kure', 'ph'):
        d = np.load('/tmp/mw/cls_%s.npz' % n); _A.append((d['bounds'], d['cls'], d['g']))
def cls_at(lon, lat):
    lon = np.asarray(lon, float); lat = np.asarray(lat, float)
    c = np.zeros(lon.shape, np.uint8); g = np.zeros(lon.shape, np.uint8)
    for (b, a, gg) in _A:
        L, B, R, T = b; m = (lon >= L) & (lon < R) & (lat > B) & (lat <= T)
        if not m.any(): continue
        i = ((T-lat[m])/(T-B)*a.shape[0]).astype(int).clip(0, a.shape[0]-1)
        j = ((lon[m]-L)/(R-L)*a.shape[1]).astype(int).clip(0, a.shape[1]-1)
        c[m] = a[i, j]; g[m] = gg[i, j]
    return c, g
def is_land(c): return c >= 4
def in_atoll(c): return c >= 1
