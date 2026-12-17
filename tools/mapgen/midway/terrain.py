# Terrain for MDW: land cells, 64 ground tiles' pictures, T2. All heights 0 (the atolls rise < 12 m; 1 step = 256 ft).
# A cell is "land" when >= 30% of it is atoll (reef + lagoon + islands) or it holds any island: the lagoons are painted
# as water on those cells (FA sea only shows on sea cells), so the whole reef ring, lagoon and islands are seen.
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
landcell = (atf >= 0.30) | lnd
np.save('/tmp/mw/landcell.npy', landcell)
print('land cells', landcell.sum(), 'with islands', lnd.sum())
# ---- tiles (4x4 cells, 256 px, 128 ft/px, PIC row 0 = north)
def rd(n): return np.frombuffer(open('/tmp/fa1/%s.PIC' % n, 'rb').read()[64:64+65536], np.uint8).reshape(256, 256)
GRASS = rd('WTA30'); SHRUB = rd('WTA32')
rng = np.random.default_rng(42)
tiles = []
tl = landcell.reshape(64, 4, 64, 4).any(axis=(1, 3))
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
    cellrow = ty*4 + (255-i)//64; cellcol = tx*4 + j//64
    lc_ = landcell[cellrow[:, None], cellcol[None, :]]
    # v2 (Kuoyi 2026-12-18: v1 too speckled): no per-pixel random colours. Smooth classes (3x3 majority), smooth
    # world-space noise blobs (seamless across tiles), ocean = FA's own sea blues so the painted sea matches the real one.
    cl = ndimage.median_filter(cl.astype(np.uint8), 3)
    gy = (tx*256+j)[None, :]*1.0; gx = (16383-(ty*256+i))[:, None]*1.0      # world pixel coords (x east, y north)
    def blob(f, ph):            # smooth noise in -1..1, scale ~ 1/f px
        return (np.sin(gy*f+ph)*np.cos(gx*f*1.3+2*ph)+np.sin((gy+gx)*f*0.7+3*ph)*0.6+np.cos((gy-gx)*f*1.7+ph)*0.4)/2.0
    n1 = blob(0.045, 0.3); n2 = blob(0.11, 1.7)
    ocean = np.where(n1+0.5*n2 > 0.55, 253, 252)
    deep = np.where(n1 > 0.4, 249, 250)
    gs = ndimage.gaussian_filter(gg, 2.0)
    sh = np.clip(np.round(217+(gs-90)/150*4.0+0.6*n2), 217, 221)
    surf = np.full((256, 256), 198); sand = np.where(n2 > 0.5, 200, 199)
    veg = np.where(n1+0.6*n2 > 0.75, 199, np.where(n1 > 0.1, 192, np.where(n1 > -0.4, 193, 194)))
    img = np.choose(cl, [ocean, deep, sh, surf, sand, veg]).astype(np.uint8)
    # sea-cell pixels are never drawn (tdic mask 2) but keep FA sea blue there, not 255 white: the edge texels
    # of the land cells are sampled from them (v1 white lines along the land-cell border)
    img[~lc_] = ocean[~lc_]
    seamask = ~lc_
    tiles.append((tx, ty, img, seamask))
print('tiles', len(tiles))
np.save('/tmp/mw/tiles.npy', np.array([t[2] for t in tiles])); np.save('/tmp/mw/tilesea.npy', np.array([t[3] for t in tiles])); np.save('/tmp/mw/tilepos.npy', np.array([(t[0], t[1]) for t in tiles]))
# ---- T2: header from KURILE.T2, grid [colour, type, height] rows south first, then 32x32 block table
col = np.full((256, 256), 255, np.uint8); col[landcell] = 210
typ = np.zeros((256, 256), np.uint8); sea = ~landcell
typ[sea] = 1; typ[sea & ndimage.binary_dilation(landcell)] = 0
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
