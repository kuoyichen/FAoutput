import numpy as np, math, rasterio
from rasterio.enums import Resampling
LAT_C, LON_C = 21.3649, -157.9603          # Ford Island
X_OFF_M, Y_OFF_M = 274000.0, 200000.0       # Ford Island position from the SW corner (m)
FT = 0.3048
MLAT = 110574.0; MLON = 111320.0*math.cos(math.radians(LAT_C))
CELL_FT = 8192.0
def ft2ll(X, Z):
    xm = np.asarray(X)*FT - X_OFF_M; ym = np.asarray(Z)*FT - Y_OFF_M
    return LON_C + xm/MLON, LAT_C + ym/MLAT
def ll2ft(lon, lat):
    return ((lon-LON_C)*MLON + X_OFF_M)/FT, ((lat-LAT_C)*MLAT + Y_OFF_M)/FT
_WC = None
def wc_load(dec=4):
    global _WC
    _WC = []
    for t in ['N21W159','N18W156','N18W159','N21W162']:
        r = rasterio.open('/tmp/ph/wc/%s.tif'%t); n = 36000//dec
        a = r.read(1, out_shape=(n, n), resampling=Resampling.nearest)
        _WC.append((r.bounds, a, n))
def lc(lon, lat):
    lon = np.asarray(lon, float); lat = np.asarray(lat, float)
    out = np.zeros(lon.shape, np.uint8)
    for (b, a, n) in _WC:
        m = (lon >= b.left) & (lon < b.right) & (lat > b.bottom) & (lat <= b.top)
        if not m.any(): continue
        i = ((b.top-lat[m])/(b.top-b.bottom)*n).astype(int).clip(0, n-1)
        j = ((lon[m]-b.left)/(b.right-b.left)*n).astype(int).clip(0, n-1)
        out[m] = a[i, j]
    return out
def is_land(c): return (c != 0) & (c != 80)
