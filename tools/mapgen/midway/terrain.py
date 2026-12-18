# Terrain for MDW: land cells, 64 ground tiles' pictures, T2. All heights 0 (the atolls rise < 12 m; 1 step = 256 ft).
# v3 (Kuoyi 2026-12-18: black edges on the sea): drawn like the stock coasts. Stock coast tiles leave sea water as 255
# (transparent) and sit on SEA cells (T2 colour 255), with the land drawn opaque over those sea cells; land cells are
# (almost) always 100% land texture. v1/v2 made atoll cells land cells and painted the water inside them, and a seam
# showed where painted water met FA's sea. No Midway cell is more than 29% island, so EVERY cell is a sea cell now:
# islands, beaches, surf and the shallow lagoon are opaque tile texels, ocean and deep lagoon are 255 = FA's own sea.
import numpy as np, collections, os
from scipy import ndimage
exec(open('geo.py').read()); atoll_load()
OUT = '/tmp/mw/out'; os.makedirs(OUT+'/tiles', exist_ok=True)
S = 16
c = (np.arange(256*S)+0.5)*CELL_FT/S
X, Z = np.meshgrid(c, c)                       # rows = Z (south first)
lon, lat = ft2ll(X, Z)
C, _ = cls_at(lon, lat)
atf = in_atoll(C).reshape(256, S, 256, S).mean(axis=(1, 3))
lnd = is_land(C).reshape(256, S, 256, S).any(axis=(1, 3))
atcell = (atf > 0) | lnd                        # cells that get a tile
landcell = np.zeros_like(atcell)                # no land cells (max island fraction 0.29)
# v5 (Kuoyi 2026-12-18: parked on the runway over a SEA cell = sank at once): the cells under objects are not sea.
# MDW_VARIANT=A (default, CONFIRMED): colour stays 255 (looks like sea) but type 0 -> no sinking;  B: real land cells (colour 210, type 0) with
# the water inside them painted opaque in FA sea / lagoon blues.
VARIANT = os.environ.get('MDW_VARIANT', 'A')   # Kuoyi 2026-12-18: A works (no sinking), looks unchanged
OBJCELLS = [(131, 91), (131, 92), (132, 92), (133, 91), (133, 92)]   # (col, row) of every runway/building/gun
objcell = np.zeros_like(atcell)
for c_, r_ in OBJCELLS: objcell[r_, c_] = True
if VARIANT == 'B': landcell = objcell.copy()
np.save('/tmp/mw/landcell.npy', landcell)
print('tile cells', atcell.sum(), 'with islands', lnd.sum())
# ---- tiles (4x4 cells, 256 px, 128 ft/px, PIC row 0 = north)
def rd(n): return np.frombuffer(open('/tmp/fa1/%s.PIC' % n, 'rb').read()[64:64+65536], np.uint8).reshape(256, 256)
GRASS = rd('WTA30'); SHRUB = rd('WTA32')
exec(open('objects.py').read().split('AIRFIELDS = []')[0])        # RUNWAYS
RWY_PAINT = [(a, b, 200.0) for nm, a, b in RUNWAYS]         # 1942 coral runways ~200 ft wide
tiles = []
tl = atcell.reshape(64, 4, 64, 4).any(axis=(1, 3))
for ty, tx in zip(*np.nonzero(tl)):
    j = np.arange(256); i = np.arange(256)
    # 3x3 samples per pixel (~13 m): majority class
    sub = (np.arange(3)+0.5)/3
    Xp = tx*4*CELL_FT + (j[None, :, None]+sub[None, None, :])*128.0
    Zp = ty*4*CELL_FT + (255-i[:, None, None]+sub[None, None, :])*128.0
    XX = np.broadcast_to(Xp[:, :, :, None], (256, 256, 3, 3)); ZZ = np.broadcast_to(Zp[:, :, None, :], (256, 256, 3, 3))
    lo, la = ft2ll(XX, ZZ); cc, gg = cls_at(lo, la)
    cc = cc.reshape(256, 256, 9); gg = gg.reshape(256, 256, 9).mean(-1)
    cnt = np.stack([(cc == k).sum(-1) for k in range(6)], -1)
    cl = cnt.argmax(-1)
    cl[(cnt[..., 4]+cnt[..., 5] >= 3) & (cl < 4)] = np.where(cnt[..., 5] > cnt[..., 4], 5, 4)[(cnt[..., 4]+cnt[..., 5] >= 3) & (cl < 4)]  # keep thin islets
    cl[(cnt[..., 3] >= 2) & (cl < 3)] = 3                                                        # keep the surf line
    cl = ndimage.median_filter(cl.astype(np.uint8), 3)
    gy = (tx*256+j)[None, :]*1.0; gx = (16383-(ty*256+i))[:, None]*1.0      # world pixel coords (x east, y north)
    def blob(f, ph):            # smooth noise in -1..1, scale ~ 1/f px (seamless across tiles, no per-pixel random)
        return (np.sin(gy*f+ph)*np.cos(gx*f*1.3+2*ph)+np.sin((gy+gx)*f*0.7+3*ph)*0.6+np.cos((gy-gx)*f*1.7+ph)*0.4)/2.0
    n1 = blob(0.045, 0.3); n2 = blob(0.11, 1.7)
    gs = ndimage.gaussian_filter(gg, 2.0)
    sh = np.clip(np.round(217+(gs-90)/150*4.0+0.6*n2), 217, 221)
    surf = np.full((256, 256), 198); sand = np.where(n2 > 0.5, 200, 199)
    veg = np.where(n1+0.6*n2 > 0.75, 199, np.where(n1 > 0.1, 192, np.where(n1 > -0.4, 193, 194)))
    T = np.full((256, 256), 255)                                  # ocean + deep lagoon = transparent = FA sea
    img = np.choose(cl, [T, T, sh, surf, sand, veg]).astype(np.uint8)
    # Eastern Island's 1942 runway triangle painted into the ground (one airfield object stands on the main runway)
    for (a, b, w) in RWY_PAINT:
        ax, az = ll2ft(*a); bx, bz = ll2ft(*b)
        px = tx*4*CELL_FT + (j[None, :]+0.5)*128.0; pz = ty*4*CELL_FT + (255-i[:, None]+0.5)*128.0
        dx, dz = bx-ax, bz-az; L2 = dx*dx+dz*dz
        t_ = np.clip(((px-ax)*dx+(pz-az)*dz)/L2, 0, 1)
        d = np.hypot(px-(ax+t_*dx), pz-(az+t_*dz))
        img[(d <= w/2+64) & (img != 255)] = 198
    if VARIANT == 'B':
        cellrow = ty*4 + (255-i)//64; cellcol = tx*4 + j//64
        lc_ = landcell[cellrow[:, None], cellcol[None, :]]
        ocean = np.where(n1+0.5*n2 > 0.55, 253, 252); deep = np.where(n1 > 0.4, 249, 250)
        img[lc_ & (cl == 0)] = ocean[lc_ & (cl == 0)]; img[lc_ & (cl == 1)] = deep[lc_ & (cl == 1)]
    seamask = (img == 255)
    if seamask.all(): continue                                     # nothing to draw: FA sea only
    tiles.append((tx, ty, img, seamask))
print('tiles', len(tiles))
np.save('/tmp/mw/tiles.npy', np.array([t[2] for t in tiles])); np.save('/tmp/mw/tilesea.npy', np.array([t[3] for t in tiles])); np.save('/tmp/mw/tilepos.npy', np.array([(t[0], t[1]) for t in tiles]))
# ---- T2: header from KURILE.T2, grid [colour, type, height] rows south first, then 32x32 block table
col = np.full((256, 256), 255, np.uint8); col[landcell] = 210
typ = np.ones((256, 256), np.uint8)                # all sea (stock: type 1 = sea + coastal band)
typ[objcell] = 0                                    # cells under objects: not sea (see v5)
H = np.zeros((256, 256), np.uint8)
hdr = bytearray(open('/home/user/FAoutput/MAP/KURILE.T2', 'rb').read()[:149])
hdr[4:0x54] = b'Midway'.ljust(80, b'\0'); hdr[0x54:0x61] = b'mdw.PIC'.ljust(13, b'\0')
g = np.stack([col, typ, H], -1)
bt = bytearray()
for br in range(32):
    for bc in range(32):
        b = g[br*8:(br+1)*8, bc*8:(bc+1)*8]
        t = collections.Counter(b[:, :, 1].ravel().tolist()).most_common(1)[0][0]
        bt += bytes([b[0, 0, 0], t, 0])
out = bytes(hdr)+g.tobytes()+bytes(bt)
assert len(out) == 199829
open(OUT+'/MDW.T2', 'wb').write(out)
print('T2 ok')
# in-flight map source: same T2 with the atoll cells (>= 30% atoll or any island) marked land, so IFMMDW.PIC still shows
# the atolls (../pearl/ifm.py reads land/sea from the T2) -> python3 ../pearl/ifm.py /tmp/mw/ifm_src.T2 ...
gi = g.copy(); gi[(atf >= 0.30) | lnd, 0] = 210; gi[(atf >= 0.30) | lnd, 1] = 0
open('/tmp/mw/ifm_src.T2', 'wb').write(bytes(hdr)+gi.tobytes()+bytes(bt))
