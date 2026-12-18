# RAB theater (New Britain / New Guinea 1942): 320 x 320 cells of 8192 ft, true scale, equirectangular around 7.0 S.
import numpy as np, math, glob, os, rasterio
from rasterio.enums import Resampling
NC = int(os.environ.get('RAB_NC', '320'))   # cells per side (RAB_NC=256: same area squeezed, SC = 320/NC)
SC = 320.0/NC                               # real metres per game metre
LON0, LAT0 = 145.45, -10.65                 # SW corner
LAT_REF = -7.0
FT = 0.3048
MLAT = 110574.0; MLON = 111320.0*math.cos(math.radians(LAT_REF))
CELL_FT = 8192.0
WCDIR = os.environ.get('RB_WC', '/tmp/rb/wc')
def ft2ll(X, Z):
    return LON0 + np.asarray(X)*FT*SC/MLON, LAT0 + np.asarray(Z)*FT*SC/MLAT
def ll2ft(lon, lat):
    return (lon-LON0)*MLON/FT/SC, (lat-LAT0)*MLAT/FT/SC
_WC = None
def wc_load(dec=4):
    global _WC
    _WC = []
    for f in sorted(glob.glob(WCDIR+'/*.tif')):
        r = rasterio.open(f); n = 36000//dec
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
