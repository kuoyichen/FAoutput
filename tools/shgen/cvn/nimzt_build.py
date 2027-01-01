#!/usr/bin/env python3
"""NIMZT.SH + _NIMZT.PIC: the Nimitz island. FA.EXE spawns ~nimzt.OT for nimz.NT at world (360, 0, -195) from the ship
origin, heading 0, standing on the ship's deck (stock NIMZT.SH reaches 59 vu below its origin = down to the waterline of
the stock 25 m deck). So this SH is drawn in ISLAND-LOCAL coordinates: local = (X - 90, f + 49, z - ZD).
Island measured from the 3-view (footprint X 56..84, f -178..-94; roof z 95; main mast to z 140; aft mast f -188) and
Kuoyi's CVN 76/77 island picture. SPS-48 (planar array, 15 rpm) and SPS-49 (aft mast, 11 rpm) rotate: one F0 block writes
both C4 headings from the FA game clock 0x552928 (1/256 s; same for every ship, so writing the shared SH bytes is safe).
usage: python3 nimzt_build.py WASP.SH template256.PIC NIMZT.SH _NIMZT.PIC [pic.png]"""
import sys, os, struct, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [HERE, os.path.join(HERE, '..', 'invincible'), os.path.join(HERE, '..', 'ww2cv')]
import essex_build as E
import nimz_geom as G
import inv_pic as IP
from shasm import Asm
from bsp import count

OX, OF, OZ = 90, -49, G.ZD                    # island origin in ship vu (EXE spawn point, on the deck)
def L(X, f, z): return (X - OX, f - OF, z - OZ)

# ---------------------------------------------------------------- texture
TILES = {
    'ISL':    (0, 63, 0, 31),       # wall: portholes, doors, frames
    'ISLU':   (64, 127, 0, 31),     # upper wall with window band
    'BRIDGE': (128, 191, 0, 15),    # navigation / flag bridge glass
    'PRIFLY': (128, 191, 16, 31),   # primary flight control glass (angled)
    'NUM':    (192, 255, 0, 41),    # hull number (Kuoyi's number sheet, hullnum.py)
    'TOWER':  (0, 63, 32, 63),      # mast tower panels
    'SPS48':  (64, 95, 32, 63),     # SPS-48 planar array face
    'SPS49':  (96, 127, 32, 63),    # SPS-49 mesh
    'ROOF':   (128, 191, 32, 63),
    'JBDF':   (0, 63, 176, 239),    # NIMZ_24 JBD face toward the plane: deck non-skid + red/white border
    'JBDB':   (64, 127, 176, 207),  # JBD back: tan rib grid
    'JBDS':   (128, 255, 240, 247), # JBD edges: red/white stripes
    'WGRID':  (140, 203, 176, 191), # CVN65: one island level with a band of windows
    'PLAN':   (140, 203, 192, 223), # CVN65: flat planar-radar face (plain panels)
}
E.TILES = TILES
H, HL, HD, HDD, BLK, WHITE = 0x99, 0x97, 0x9b, 0x9c, 0x9f, 0x91     # NIMZ_14: 3 steps greyer (Kuoyi: island too white)
TEAL = 0x8d

def build_img():
    rng = np.random.default_rng(76)
    img = np.full((256, 256), H, np.uint8)
    def put(name, a):
        u0, u1, v0, v1 = TILES[name]; assert a.shape == (v1 - v0 + 1, u1 - u0 + 1), (name, a.shape); img[v0:v1 + 1, u0:u1 + 1] = a
    a = np.full((32, 64), H, np.uint8); a[0, :] = HL; a[31, :] = HD; a[15, :] = HD
    for u in range(3, 64, 7): a[5:7, u:u + 2] = BLK; a[20:22, u + 3:u + 5] = BLK
    for u0 in (12, 44): a[23:31, u0:u0 + 5] = HDD
    for u in range(0, 64, 21): a[1:31, u] = HD
    put('ISL', a)
    a = np.full((32, 64), H, np.uint8); a[0, :] = HL; a[31, :] = HD
    a[8:13, :] = 0x9e
    for u in range(0, 64, 5): a[8:13, u] = HD
    for u in range(2, 64, 9): a[20:22, u:u + 3] = BLK
    put('ISLU', a)
    a = np.full((16, 64), H, np.uint8); a[0:2, :] = HL; a[3:12, :] = TEAL
    for u in range(0, 64, 5): a[3:12, u] = HD
    a[13, :] = HD; put('BRIDGE', a)
    a = np.full((16, 64), TEAL, np.uint8); a[0:2, :] = HL; a[14:, :] = HD
    for u in range(0, 64, 6): a[2:14, u] = HD
    put('PRIFLY', a)
    # hull number (Kuoyi 2026-12-26: the island numbers of his number sheet, ref/hull_59_80.png, like CVN70): full tile
    # height, width from the sheet's proportions and the side quad's shape (CVN68 25 x 16 vu, CVN65 30 x 12 vu)
    a = np.full((42, 64), H, np.uint8)
    import hullnum, cv_pic
    qw, qh = (30, 12) if G.CVN == '65' else (25, 16)
    w = int(round(42 * hullnum.ASPECT * (qh / 42) / (qw / 64)))
    hullnum.paste(a, int(G.CVN), 0, (64 - w) // 2, 42, w, cv_pic.pal(), cv_pic.nearest)
    put('NUM', a)
    a = np.full((32, 64), H, np.uint8); a[0, :] = HL
    for u in range(0, 64, 8): a[:, u] = HD
    for v in range(4, 32, 8): a[v, :] = HD
    put('TOWER', a)
    a = np.full((32, 32), 0x9c, np.uint8)
    for k in range(1, 32, 3): a[k, 1:31] = 0x9d
    for k in range(2, 32, 4): a[1:31, k] = 0x9b
    a[0, :] = HL; a[31, :] = HD; a[:, 0] = HL; a[:, 31] = HD; put('SPS48', a)
    a = np.full((32, 32), 0xff, np.uint8)                         # mesh: transparent holes
    for k in range(0, 32, 3): a[k, :] = HD; a[:, k] = HD
    a[0, :] = HDD; a[31, :] = HDD; a[:, 0] = HDD; a[:, 31] = HDD; put('SPS49', a)
    a = np.full((32, 64), HD, np.uint8)
    t = IP.blobs(rng, 32, 64, 5, 3, 8); a[t > 0.5] = HDD
    for u in range(0, 64, 16): a[:, u] = HDD
    put('ROOF', a)
    for key, (uf, ub, r0) in CREW_TILE.items():                     # NIMZ_19: crew sprites = the factory catapult crewman
        pose = 'wave' if key == 'Yw' else 'stand'
        img[r0:r0 + CT_H, uf:uf + CT_W] = crew_recolor(CATGUY[pose + '_f'], key[0])
        img[r0:r0 + CT_H, ub:ub + CT_W] = crew_recolor(CATGUY[pose + '_b'], key[0])
    jbd_tiles(img)
    if G.CVN == '65':
        a = np.full((16, 64), H, np.uint8); a[0, :] = HL; a[15, :] = HD                    # window band (one level)
        for u in range(1, 64, 8): a[4:11, u:u + 6] = BLK; a[4, u:u + 6] = HDD
        put('WGRID', a)
        a = np.full((32, 64), H, np.uint8); a[0, :] = HL; a[31, :] = HD                    # planar array face: plain
        a[2:30, 3] = HD; a[2:30, 60] = HD; a[2, 3:61] = HD; a[29, 3:61] = HD
        put('PLAN', a)
        kitt_bridle_tiles(img)
    return img

RED, STW, TAN, TAND = 0xa1, 0x91, 0x56, 0x5a
def jbd_tiles(img):
    """NIMZ_24 (Kuoyi: JBD = a thick plate, deck texture on the face, red/white stripes round the edges)"""
    a = np.load(os.path.join(HERE, 'ref', 'jbd_deck.npy')).copy()          # plain non-skid from our _NIMZ.PIC deck
    yy, xx = np.mgrid[0:64, 0:64]
    border = (np.minimum(np.minimum(yy, 63 - yy), np.minimum(xx, 63 - xx)) < 3)
    stripe = ((xx + yy) // 3) % 2 == 0
    a[border & stripe] = RED; a[border & ~stripe] = STW
    u0, u1, v0, v1 = TILES['JBDF']; img[v0:v1 + 1, u0:u1 + 1] = a
    b = np.full((32, 64), TAN, np.uint8)
    for u in range(0, 64, 8): b[:, u:u + 2] = TAND
    for v in range(0, 32, 8): b[v:v + 2, :] = TAND
    b[:, :2] = RED; b[:, -2:] = RED
    u0, u1, v0, v1 = TILES['JBDB']; img[v0:v1 + 1, u0:u1 + 1] = b
    c = np.full((8, 128), STW, np.uint8)
    for u in range(0, 128, 8): c[:, u:u + 4] = RED
    u0, u1, v0, v1 = TILES['JBDS']; img[v0:v1 + 1, u0:u1 + 1] = c

# ---------------------------------------------------------------- geometry (all in local coordinates)
poly, box, frustum, tquad, rect_xy = E.poly, E.box, E.frustum, E.tquad, E.rect_xy
GREY = [0x97, 0x99, 0x9a, 0x9b]
DARK = [0x9b, 0x9c, 0x9d, 0x9e]
WHITES = [0x91, 0x92, 0x93, 0x94]

def blk(x0, x1, f0, f1, z0, z1, side=None, front=None, aft=None, top='ROOF', detail=2, skip=('b',)):
    """block given in ship coordinates; textured walls in the high LOD"""
    a = L(x0, f0, z0); b = L(x1, f1, z1)
    X0, F0, Z0 = a; X1, F1, Z1 = b
    if detail < 2 or not side:
        box(X0, X1, F0, F1, Z0, Z1, GREY, skip=skip); return
    S = {'l': ([(X0, F0, Z0), (X0, F1, Z0), (X0, F1, Z1), (X0, F0, Z1)], (-1, 0, 0), side, 1),
         'r': ([(X1, F0, Z0), (X1, F1, Z0), (X1, F1, Z1), (X1, F0, Z1)], (1, 0, 0), side, 1),
         'a': ([(X0, F0, Z0), (X1, F0, Z0), (X1, F0, Z1), (X0, F0, Z1)], (0, -1, 0), aft or side, 0),
         'f': ([(X0, F1, Z0), (X1, F1, Z0), (X1, F1, Z1), (X0, F1, Z1)], (0, 1, 0), front or side, 0)}
    for k, (q, o, tile, ax) in S.items():
        if k in skip: continue
        a0, a1 = (q[0][ax], q[1][ax])
        if o[0] < 0 or o[1] > 0: a0, a1 = a1, a0               # texts read left-to-right from outside
        tquad(q, o, tile, ax, a0, a1, 2, Z1, Z0, tcol=H)
    if 't' not in skip:
        q = [(X0, F0, Z1), (X1, F0, Z1), (X1, F1, Z1), (X0, F1, Z1)]
        tquad(q, (0, 0, 1), top, 0, X0, X1, 1, F0, F1, tcol=HD)

def ngon(cx, cy, r, n=6, rot=0.0):
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.arange(n) * 2 * math.pi / n + rot]

def dome(X, f, z, r):
    x, y, zz = L(X, f, z)
    o0, o1 = ngon(x, y, r), ngon(x, y, r * 0.55)
    frustum(o0, o0, zz, zz + r * 0.6, WHITES)
    frustum(o0, o1, zz + r * 0.6, zz + r * 1.1, WHITES)

def pole(X, f, z0, z1, w0, w1, ramp=GREY):
    x, y, a = L(X, f, z0); _, _, b = L(X, f, z1)
    frustum(rect_xy(x - w0, x + w0, y - w0, y + w0), rect_xy(x - w1, x + w1, y - w1, y + w1), a, b, ramp)

def fblk(x0, x1, f0, f1, z0, z1, ex=(0, 0, 0, 0), tiles=None, top='ROOF', bot=False, detail=2):
    """block (ship coords) whose top is wider by ex = (port, stbd, aft, fwd): the real island is narrow at the bottom and
    wide at the top (Kuoyi 2026-12-20). tiles = {'l','r','a','f'} wall tiles (high LOD)"""
    el, er, ea, ef = ex
    B = [L(x0, f0, z0), L(x1, f0, z0), L(x1, f1, z0), L(x0, f1, z0)]
    T = [L(x0 - el, f0 - ea, z1), L(x1 + er, f0 - ea, z1), L(x1 + er, f1 + ef, z1), L(x0 - el, f1 + ef, z1)]
    Z0, Z1 = z0 - OZ, z1 - OZ
    sides = {'a': (0, 1, (0, -1, 0)), 'r': (1, 2, (1, 0, 0)), 'f': (2, 3, (0, 1, 0)), 'l': (3, 0, (-1, 0, 0))}
    tiles = tiles or {}
    for k, (i, j, o) in sides.items():
        q = [B[i], B[j], T[j], T[i]]
        if q[0] == q[1]: continue
        tile = tiles.get(k) if detail >= 2 else None
        if tile:
            ax = 0 if k in 'af' else 1
            a0, a1 = q[0][ax], q[1][ax]
            tquad(q, o, tile, ax, a0, a1, 2, Z1, Z0, tcol=H)
        else:
            poly(q, o, GREY)
    if top:
        if detail >= 2 and top is not True:
            tquad(T, (0, 0, 1), top, 0, T[0][0], T[1][0], 1, T[0][1], T[2][1], tcol=HD)
        else:
            poly(T, (0, 0, 1), GREY)
    if bot: poly(B[::-1], (0, 0, -1), DARK)

def brace(X0, f, z0, X1, z1):
    """diagonal support strut under an outrigger platform"""
    a, b = L(X0, f, z0), L(X1, f, z1)
    poly([a, (a[0], a[1] + 0.8, a[2]), (b[0], b[1] + 0.8, b[2]), b], (0, -1, 0), DARK)
    poly([b, (b[0], b[1] + 0.8, b[2]), (a[0], a[1] + 0.8, a[2]), a], (0, 1, 0), DARK)

def outrigger(X0, X1, f0, f1, z, dome_r=0, detail=2):
    """platform sticking out of the island side, with a white dome and a brace"""
    fblk(X0, X1, f0, f1, z - 0.8, z, top=True, bot=True, detail=detail)
    if detail >= 2:
        if dome_r: dome((X0 + X1) / 2, (f0 + f1) / 2, z, dome_r)
        xo, xi = (X0, X1) if X0 < 60 else (X1, X0)
        brace(xi, (f0 + f1) / 2, z - 7, xo + (1 if xo < xi else -1), z - 0.8)

def island_body(detail):
    hi = detail >= 2
    W = {'l': 'ISL', 'r': 'ISL', 'a': 'ISL', 'f': 'ISL'}
    U = {'l': 'ISLU', 'r': 'ISLU', 'a': 'ISLU', 'f': 'ISLU'}
    # 01-03 levels: narrow trunk, a little stepped (doors / ladders recess on the port side)
    fblk(60, 82, -174, -100, 50, 62, tiles=W, top=None, detail=detail)
    fblk(58, 83, -176, -98, 62, 71, ex=(1, 1, 1, 1), tiles=U, top=None, bot=True, detail=detail)
    # 04-06 levels: wider, overhanging fore and aft, hull number
    fblk(57, 84, -177, -97, 71, 80, ex=(1.5, 1, 1, 2), tiles=U, top=None, bot=True, detail=detail)
    if hi:
        for X, o in ((56.2, -1), (85.2, 1)):                        # hull number 68 on both sides
            q = [L(X, -150, 63), L(X, -125, 63), L(X, -125, 79), L(X, -150, 79)]
            if o < 0: q = q[::-1]
            fa, fb = L(0, -150, 0)[1], L(0, -125, 0)[1]
            a0, a1 = (fa, fb) if o > 0 else (fb, fa)
            tquad(q, (o, 0, 0), 'NUM', 1, a0, a1, 2, 79 - OZ, 63 - OZ, tcol=H)
    # 07 level: navigation bridge (forward, flared glass, bridge wings) + flag bridge aft
    fblk(55, 86, -128, -95, 80, 87, ex=(1.5, 1.5, 0, 2), tiles={'l': 'BRIDGE', 'r': 'BRIDGE', 'f': 'BRIDGE', 'a': 'ISL'},
         bot=True, detail=detail)
    fblk(57, 84, -176, -128, 80, 86, ex=(0.5, 0.5, 1, 0), tiles={'l': 'ISLU', 'r': 'ISLU', 'a': 'ISLU'}, bot=True,
         detail=detail)
    # 08-09 levels: pri-fly, set back on the starboard side, glass cab overhanging to port (slanted out at the top)
    fblk(60, 82, -162, -102, 87, 95, ex=(0.5, 0, 0.5, 1), tiles={'l': 'PRIFLY', 'r': 'ISLU', 'f': 'BRIDGE', 'a': 'ISLU'},
         detail=detail)
    if hi:
        fblk(54, 60, -158, -136, 86, 93, ex=(2.5, 0, 1, 1), tiles={'l': 'PRIFLY', 'a': 'PRIFLY', 'f': 'PRIFLY'},
             bot=True, detail=detail)                                 # pri-fly cab
        # big round antenna platform forward on the port side (photos), domes on outriggers, SPN-46 / MK-95 domes
        x, y, zz = L(51, -104, 83)
        O = ngon(x, y, 4.5, 8, math.pi / 8)
        frustum(O, O, zz, zz + 1.2, GREY, skip_bot=False, cols={'b': 0x9a})
        brace(55, -104, 76, 50, 82.8)
        outrigger(50, 57, -168, -160, 72, 2.4, detail)
        outrigger(83, 90, -116, -108, 72, 2.4, detail)
        outrigger(83, 89, -170, -163, 80, 2.0, detail)
        for X, f in ((58, -97), (82, -99), (63, -170)): dome(X, f, 87, 2.2)
        fblk(76, 81, -175, -165, 95, 98, top=True, detail=detail)    # equipment house on the roof

def main_mast(detail):
    """CVN-76/77 style: square tower with three yardarm platforms (photos), pole mast on top"""
    pole(72, -145, 95, 128, 2.8, 1.8)
    if detail < 2: return
    pole(72, -145, 128, 141, 0.8, 0.4)
    for z, w, d in ((106, 9, 3.5), (116, 12, 3), (125, 8, 2.5)):
        x, y, zz = L(72, -145, z)
        fblk(72 - w, 72 + w, -145 - d, -145 + d, z - 0.7, z, top=True, bot=True, detail=detail)
        for xx in (-w + 1, w - 1):                                     # antennas hanging under the yard ends
            box(x + xx - 0.3, x + xx + 0.3, y - 0.3, y + 0.3, zz - 3, zz - 0.7, GREY)
    dome(72, -141, 107, 1.6); dome(72, -149, 117, 1.4)

def aft_mast(detail):
    pole(72, -188, 50, 95, 3.0, 2.2)                                    # lattice tower (solid stand-in)
    x, y, zz = L(72, -188, 95); box(x - 4, x + 4, y - 4, y + 4, zz, zz + 1.2, GREY)
    if detail >= 2: pole(72, -188, 96, 98, 1.2, 1.2)

def sps48_ped(detail):
    pole(70.5, -108, 95, 97, 2.0, 1.4)

# ---- rotating antennas (C4 parts, built around their pivot)
def sps48_part():
    """SPS-48E planar array 5.2 x 5 m (13 x 12.5 vu), leaning back 15 deg, backing frame; pivot = pedestal top"""
    E.reset()
    t = math.radians(15); w, h = 6.5, 12.5
    def P(x, y, z): return (x, y - z * math.sin(t), z * math.cos(t))
    face = [P(-w, 0, 0.5), P(w, 0, 0.5), P(w, 0, h), P(-w, 0, h)]
    face = [(x, y + 1.0, z) for x, y, z in face]
    back = [(x, y - 1.2, z) for x, y, z in face]
    u = lambda p: (64 + (p[0] + w) * 31 / (2 * w), 63 - (p[2] - 0.5 * math.cos(t)) * 31 / ((h - 0.5) * math.cos(t)))
    poly(face, (0, 1, 0.2), uv=u, tcol=0x9c)                             # array face (forward)
    poly(back[::-1], (0, -1, -0.2), GREY)
    for k in range(4):
        a, b, c, d = face[k], face[(k + 1) % 4], back[(k + 1) % 4], back[k]
        o = np.mean([a, b], 0) - np.mean(face, 0); o[1] = 0
        poly([a, b, c, d], tuple(o), GREY)
    box(-1, 1, -2.5, 0.5, 0, 2, GREY, skip=('b',))                    # yoke
    return list(E.V), list(E.FACES)

def sps49_part():
    """SPS-49 parabolic mesh 7.3 x 4.3 m (18 x 11 vu) as a bent sheet + feed boom; pivot = mast top"""
    E.reset()
    w, h = 9.0, 5.5
    xs = [-w, -w / 2, w / 2, w]
    def bow(x): return 1.6 * (x / w) ** 2
    u = lambda p: (96 + (p[0] + w) * 31 / (2 * w), 63 - (p[2] - 2) * 31 / (2 * h))
    for a, b in zip(xs[:-1], xs[1:]):
        q = [(a, bow(a), 2), (b, bow(b), 2), (b, bow(b), 2 + 2 * h), (a, bow(a), 2 + 2 * h)]
        poly(q, (0, 1, 0), uv=u, tcol=0)
        poly(q[::-1], (0, -1, 0), uv=u, tcol=0)
    box(-0.4, 0.4, 0, 6.5, 2 + h - 0.4, 2 + h + 0.4, GREY)              # feed boom
    box(-0.8, 0.8, -0.8, 0.8, 0, 2, GREY, skip=('b',))
    return list(E.V), list(E.FACES)

PIV48 = L(70.5, -108, 97)
PIV49 = L(72, -188, 98)
RNG = (60, 120, 120)                # part range header (x, up, fwd), like the model's extent x2.4
RPM48, RPM49 = 64, 48               # heading units per 1/256 s tick (65536 = one turn): 15 and 11.25 rpm


# ---- deck crew (NIMZ_19, Kuoyi: "the catapult crewman has textures, just recolour his yellow jersey"): every crewman
# is a camera-facing sprite (SH op EA, as in the factory CATGUY.SH) of the factory catapult crewman (CATF/CATB.PIC
# cells, saved in ref/catguy.npz), jersey recoloured by job; front or back picture chosen from the eye position.
CREW = [  # job colour, (X0, f0), (X1, f1), phase ticks   (Yw = director waving)
    ('Yw', (30, 108), (46, 108), 0),      ('Yw', (-24, 100), (-24, 84), 700),  # catapult 1 / 2 directors
    ('Yw', (-30, -122), (-14, -132), 300), ('Y', (8, -58), (32, -58), 1500),   # waist catapult director, taxi director
    ('G', (36, 126), (36, 126), 0),       ('G', (-58, -98), (-58, -98), 0),    # catapult hook-up crew
    ('G', (-70, -205), (-70, -218), 900), ('G', (-62, -182), (-62, -182), 0),  # arresting gear crew (port edge)
    ('N', (68, 6), (68, 26), 200),        ('N', (40, -2), (40, 18), 1100),     # parking row crew (NIMZ_32: FA palette has no purple; red/blue dither looked like a checker -> brown)
    ('R', (76, 12), (60, 12), 400),       ('R', (-41, 120), (-41, 110), 0),    # ordnance (2nd: Kuoyi 2026-12-21, port side of the plane on the catapult)
    ('B', (44, 24), (44, -10), 600),      ('B', (28, -88), (44, -88), 1800),   # tractor / chock crew
    ('W', (20, 150), (20, 150), 0),       ('W', (-76, -170), (-76, -150), 2500), # safety, LSO
    ('N', (62, 132), (62, 132), 0), ('N', (-47, 115), (-47, 115), 0),  # plane captains (Kuoyi 2026-12-21: the bow one -> port side of the plane on the catapult)
]
ZCREW = G.ZD                        # crew stand on the flight deck
WALK = 3.3                          # vu per second (1.3 m/s)
CATGUY = dict(np.load(os.path.join(HERE, 'ref', 'catguy.npz')))       # 54 x 30 cells, 255 = transparent
CT_H, CT_W = 54, 30
CREW_TILE = {k: (i % 4 * 60, i % 4 * 60 + 30, 64 + i // 4 * CT_H) for i, k in enumerate(['Y', 'G', 'R', 'B', 'W', 'N', 'P', 'Yw'])}
SPR_W, SPR_H = 1, 2                 # EA sprite half width / half height in vertex units (vu = 0.4 m): 1.6 m tall (Kuoyi: 3/6 was taller than a plane)
SPR_VTX = 899                       # scratch vertex slot for the sprites
JERSEY = [0xab] + list(range(0xb8, 0xc0))                          # factory jersey yellows
RAMP = dict(G=[0xa7, 0xa6, 0xa5, 0xa5], R=[0xb1, 0xb2, 0xa1, 0xa1], B=[0xaa, 0xaa, 0xa9, 0xa8],
            W=[0x95, 0x93, 0x91, 0x90], N=[0x5d, 0x5c, 0x5a, 0x58])

def crew_recolor(a, key):
    a = a.copy()
    if key == 'Y': return a
    pal = open(os.path.join(HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()
    lum = {i: pal[3 * i] + pal[3 * i + 1] for i in JERSEY}
    order = sorted(JERSEY, key=lum.get)
    rank = {i: min(3, k * 4 // len(order)) for k, i in enumerate(order)}
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    for i in JERSEY:
        m = a == i
        if key == 'P':                                                  # purple: red / blue dither
            a[m & ((yy + xx) % 2 == 0)] = RAMP['R'][rank[i]]; a[m & ((yy + xx) % 2 == 1)] = RAMP['B'][rank[i]]
        else:
            a[m] = RAMP[key][rank[i]]
    return a

def crew_period(c):
    d = math.hypot(c[2][0] - c[1][0], c[2][1] - c[1][1])
    return max(9, int(math.ceil(math.log2(2 * d / WALK * 256))))      # T = 2^k ticks, half T >= walk time

# ---------------------------------------------------------------- emission
def emit_t(a, t):
    """E.emit_tree plus ('raw', fn) leaves (crew C4 groups)"""
    if t[0] == 'raw': t[1](a); return
    if t[0] != 'node': E.emit_tree(a, t); return
    _, n, d, A, Bt, coF, coB = t
    la, lb, lend = a.new('A'), a.new('B'), a.new('E')
    p = np.array(n) * d
    a.node3([int(round(n[0] * 32767)), int(round(n[2] * 32767)), int(round(n[1] * 32767))],
            [-int(round(p[0])), -int(round(p[2])), -int(round(p[1]))], la, lb); a.jmp(lend)
    a.label(la)
    for f in coB: E.emit_face(a, f)
    emit_t(a, A); a.ret()
    a.label(lb)
    for f in coF: E.emit_face(a, f)
    emit_t(a, Bt); a.ret()
    a.label(lend)

CREW_FWD_F, CREW_PORT_X = -90, 46     # ship f / X planes between the island and the crew groups (painter order)
def crew_group(c):
    fs = (c[1][1], c[2][1]); xs = (c[1][0], c[2][0])
    if min(fs) > CREW_FWD_F: return 'fwd'
    assert max(xs) < CREW_PORT_X, c; return 'port'
def tree_of(faces):
    def add_vertex(p, i, j, t): return E.vid(p)
    B = E.Ord(E.V, add_vertex); return B.build(faces, [])

# ---- NIMZ_24 jet blast deflectors (moved here from NIMZ.SH, which is full). Kuoyi: a plate ~2 vu thick, not a wedge;
# deck texture on the face toward the plane, red/white stripes round the edges, hydraulic arms behind it that are bent
# while it rises and straight when it is up. Up while a plane waits on that catapult and 2 s after it leaves; each pose
# is static (25 / 55 deg). x86 JLOG scans the aircraft in ISLAND-local coordinates (this SH is drawn as the island).
JBD_HINGE, JBD_LEN, JBD_W, JBD_T = G.JBD_HINGE, G.JBD_LEN, G.JBD_W, 1     # vu: hinge behind the launch point, plate length, width, thickness
JBD_ARM_S, JBD_ARM_X = 0.62, (-0.3, 0.3)             # arm top along the plate (x length), arm positions (x width)
JBD_ZONE_F, JBD_ZONE_X, JBD_SLOW = 12 * 4, 10 * 4, 0x2800
JBD_HOLD, JBD_RISE = 3 * 256, 48
JBD_RISE_SH, JBD_DOWN_SH = 6, 7                     # NIMZ_26: rise 1 pose per 64 ticks, lower 1 pose per 128 ticks after the hold
JBD_POSES = (('A', 12), ('H', 25), ('M', 40), ('U', 55))   # NIMZ_26 (Kuoyi: stay up until the plane is off the bow, then lower slowly)
JBD_ARMS = False                                    # NIMZ_25 (Kuoyi: too thick, no arms, stripes half as wide)
JBD_FORCE = os.environ.get('JBD_FORCE', '')         # preview only: H / U = always draw that pose
ARMC = 0x91

def jbd_parts(k, ang):
    """(pit, plate, arms) face lists in island-local coords for catapult k at angle ang"""
    (f0, x0), (f1, x1) = G.CATS[k]
    d = np.array([x1 - x0, f1 - f0, 0.0]); d /= np.linalg.norm(d)            # (x, f, z) launch direction
    n = np.array([-d[1], d[0], 0.0]); z = np.array([0.0, 0.0, 1.0])
    h = np.array([x0, f0, G.ZD]) - d * JBD_HINGE
    a_ = math.radians(ang)
    up = -d * math.cos(a_) + z * math.sin(a_)                                  # along the plate, hinge -> top edge
    fn = d * math.sin(a_) + z * math.cos(a_)                                   # face normal toward the plane
    w = JBD_W / 2
    Lp = lambda p: L(*p)
    H1, H2 = h - n * w, h + n * w
    T1, T2 = H1 + up * JBD_LEN, H2 + up * JBD_LEN
    # NIMZ_28 (Kuoyi: the plate looked narrow at the bottom, wide at the top): vertices are whole vu, so round the front
    # corners first and offset the back ones by ONE rounded vector -> the same thickness everywhere (the back's lower
    # edge dips <= 1 vu into the pit drawn under it)
    rnd = lambda p: np.round(np.array(L(*p), float)) + np.array([OX, OF, OZ])
    H1, H2, T1, T2 = rnd(H1), rnd(H2), rnd(T1), rnd(T2)
    off = np.round(fn * JBD_T)
    if not off.any(): off = np.array([0.0, 0.0, 1.0])
    U1, U2 = T1 - off, T2 - off
    B1, B2 = H1 - off, H2 - off
    F1, F2 = H1 - d * JBD_LEN, H2 - d * JBD_LEN                               # where the plate lies when flush
    fp, pl, ar = [], [], []
    def face(lst, pts, out, col=None, uvs=None):
        P = [Lp(p) for p in pts]; n0 = len(E.FACES)          # poly may split a thin quad into triangles
        if uvs is None:
            poly(P, tuple(out), col=col)
        else:
            m = {tuple(int(round(c)) for c in p): uv for p, uv in zip(P, uvs)}
            poly(P, tuple(out), uv=lambda q, m=m: m[tuple(int(round(c)) for c in q)], tcol=0x9a)
        lst.extend(E.FACES[n0:])
    E.FACES.clear()
    face(fp, [H1, H2, F2, F1], z, col=0x9e)                                    # open pit under the raised plate
    u0, u1, v0, v1 = TILES['JBDF']
    face(pl, [H1, H2, T2, T1], fn, uvs=[(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
    u0, u1, v0, v1 = TILES['JBDB']
    face(pl, [B1, U1, U2, B2], -fn, uvs=[(u0, v1), (u0, v0), (u1, v0), (u1, v1)])
    s0, s1, t0, t1 = TILES['JBDS']; sl = lambda L_: s0 + (s1 - s0) * min(1.0, L_ / (JBD_W * 1.0))
    face(pl, [T1, T2, U2, U1], up, uvs=[(s0, t0), (sl(JBD_W), t0), (sl(JBD_W), t1), (s0, t1)])   # top edge
    for (A, Tt, Uu, Bq), o in (((H1, T1, U1, B1), -n), ((H2, T2, U2, B2), n)):                   # side edges
        face(pl, [A, Tt, Uu, Bq], o, uvs=[(s0, t0), (sl(JBD_LEN), t0), (sl(JBD_LEN), t1), (s0, t1)])
    # arms: lower pivot on the deck under the plate's UP pose, upper pivot on the plate back; straight at 55 deg
    aU = math.radians(JBD_POSES[-1][1])
    upU = -d * math.cos(aU) + z * math.sin(aU); fnU = d * math.sin(aU) + z * math.cos(aU)
    for ax in (JBD_ARM_X if JBD_ARMS else ()):
        c = h + n * (ax * JBD_W)
        topU = c + upU * (JBD_LEN * JBD_ARM_S) - fnU * JBD_T
        foot = c - d * (np.dot(topU - c, -d) + 1.5); foot[2] = G.ZD
        top = c + up * (JBD_LEN * JBD_ARM_S) - fn * JBD_T
        Lr = np.linalg.norm(topU - foot); dist = np.linalg.norm(top - foot)
        mid = (top + foot) / 2
        if dist < Lr - 0.05:
            e = (top - foot) / dist; perp = np.cross(n, e)
            if np.dot(perp, -d) < 0: perp = -perp                                # knee bends aft
            knee = mid + perp * math.sqrt((Lr / 2) ** 2 - (dist / 2) ** 2)
        else:
            knee = mid
        for p, q in ((foot, knee), (knee, top)):
            e = q - p; side = np.cross(e, n); side /= np.linalg.norm(side)
            ww = n * 0.6
            face(ar, [p - ww, p + ww, q + ww, q - ww], side, col=ARMC)
            face(ar, [p - ww, p + ww, q + ww, q - ww], -side, col=0x93)
    return fp, pl, ar, (h, fn)

def jbd_variant(a, k, ang, base):
    """82 block at slot base + the pit, then a node on the plate's back plane: arms behind it, the plate in front"""
    E.reset()
    fp, pl, ar, (h, fn) = jbd_parts(k, ang)
    V_ = list(E.V)
    a.emit(struct.pack('<BBHH', 0x82, 0, len(V_), base * 8))
    for v in V_: a.emit(struct.pack('<hhh', *v))
    keep = list(E.V); E.V[:] = [None] * base + V_
    for f in fp + pl + ar:
        f.ids = [i + base for i in f.ids]; f.verts = [E.V[i] for i in f.ids]
    for f in fp: E.emit_face(a, f)
    hp = np.array(L(*h)) - fn * JBD_T                                           # a point on the back plane
    def faces_raw(lst):
        def fn_(a):
            for f in lst: E.emit_face(a, f)
        return fn_
    emit_t(a, ('node', fn, float(np.dot(fn, hp)), ('raw', faces_raw(ar)), ('raw', faces_raw(pl)), [], []))
    E.V[:] = keep
    a.ret()
    return len(V_)

def jbd_group(k): return 'fwd' if G.CATS[k][0][0] - JBD_HINGE > CREW_FWD_F else 'port'

def x86(a, src, syms, ks):
    """keystone + symbolic absolute operands (labels / CODE offsets) -> abs32 relocs (as nimz_build.x86)"""
    dummy = {}
    for i, k in enumerate(syms):
        dummy[k] = 0x5A000000 + 0x10 * i
        src = src.replace('{' + k + '}', hex(dummy[k]))
    src = '\n'.join(l.strip() for l in src.splitlines() if l.strip())
    code = bytes(ks.asm(src, 0x10000000)[0])
    b0 = len(a.b); a.emit(code)
    for k, v in dummy.items():
        pat = struct.pack('<I', v); i = code.find(pat); assert i >= 0, k
        t, add = syms[k]
        while i >= 0: a.abs.append((b0 + i, t, add)); i = code.find(pat, i + 4)

def jbd_stub(a, k, thunk_va, ks, island=True):
    """island=True: the call inside the island tree; it draws nothing once FA_JB1 inserted the JBDs as their own
    depth-sorted entries (flag JDSC+4 set by the EXE). island=False: the stub of the MINI{k} shape (always draws)."""
    a.emit(b'\xF0\x00')
    if island:
        x86(a, f"""
            push ecx
            mov eax, {{HK}}
            cmp byte ptr [eax], 0
            jne hooked
            mov ecx, {k}
            mov eax, {{LOG}}
            call eax
            jmp go
        hooked:
            mov eax, {{NONE}}
        go:
            pop ecx
            push eax
            push {{THUNK}}
            ret
        """, dict(HK=('JDSC', 4), LOG=('JLOG', 0), NONE=('JNONE', 0), THUNK=(thunk_va, 0)), ks)
        return
    x86(a, f"""
        push ecx
        mov ecx, {k}
        mov eax, {{LOG}}
        call eax
        pop ecx
        push eax
        push {{THUNK}}
        ret
    """, dict(LOG=('JLOG', 0), THUNK=(thunk_va, 0)), ks)

# NIMZ_29 (Kuoyi: from the side the plane on the catapult is drawn THROUGH the raised JBD, from straight behind it is
# fine): FA sorts whole objects by the distance of their origin (0x4D0494), and the JBDs were part of the island object,
# whose origin is far from the catapults. FA_JB1.EXE (FA_BIG/fa_jbd_sort.py) finds the descriptor JDSC in this SH (magic
# 'JBD1') when it inserts the island, and inserts each MINI{k} shape as an extra entry: sorted at the JBD plate centre,
# drawn at the island origin (the JBD geometry stays in island-local coordinates).
# JDSC: 'JBD1', flag byte (+4, the EXE sets 1), 3 pad, then 4 x (abs32 MINI{k}, i32 x, up, fwd: plate centre in island-
# local F2 units). MINI{k}: 14-byte SH header (copy of the island's, bias 0, radius MINI_R vu), E2 texture, call JM{k}, end.
MINI_R = 16
JBD_SORT = False     # Kuoyi 2026-12-20: every EXE with this hung in his test -> dropped (JBD see-through accepted); True = NIMZ_29 build
HDR = None                                          # island header (14 B), set by main() from the template

def jbd_key_point(k):
    (f0, x0), (f1, x1) = G.CATS[k]
    d = np.array([x1 - x0, f1 - f0, 0.0]); d /= np.linalg.norm(d)
    h = np.array([x0, f0, G.ZD]) - d * JBD_HINGE
    a_ = math.radians(JBD_POSES[-1][1])
    c = h + (-d * math.cos(a_) + np.array([0, 0, 1.0]) * math.sin(a_)) * (JBD_LEN / 2)
    x, f, z = L(*c)
    return int(round(x * 4)), int(round(z * 4)), int(round(f * 4))

def jbd_minis(a, thunk_va, ks):
    a.label('JDSC'); a.emit(b'JBD1' + bytes(4))
    for k in range(4):
        a.abs32(f'MINI{k}'); a.emit(struct.pack('<3i', *jbd_key_point(k)))
    for k in range(4):
        h = bytearray(HDR); struct.pack_into('<hh', h, 2, 0, MINI_R)
        a.emit(bytes(h)); a.label(f'MINI{k}')            # the EXE passes MINI{k} - 14 as the shape (code at +0x0E)
        a.emit(b'\xE2\x00' + f'_CVN{G.CVN}T.PIC'.encode().ljust(14, b'\0'))
        a.call(f'JM{k}'); a.ret()
        a.label(f'JM{k}'); jbd_stub(a, k, thunk_va, ks, island=False)

def jbd_code(a, ks):
    """JPAR (zones in island-local F2 units + pose labels), JST (state), JLOG (ecx = catapult -> eax = what to draw)"""
    a.label('JNONE'); a.ret()
    a.label('JPAR')
    for k in range(4):
        (f0, x0), _ = G.CATS[k]
        lx, lf = int((x0 - OX) * 4), int((f0 - OF) * 4)
        a.emit(struct.pack('<4i', lx - JBD_ZONE_X, lx + JBD_ZONE_X, lf - JBD_ZONE_F, lf + JBD_ZONE_F))
        for nm, _ in JBD_POSES: a.abs32(f'J{nm}{k}')
    a.label('JST'); a.emit(bytes(4 * 4 * 8))          # slot (island object idx & 3) x catapult: first, last clock
    a.label('JLOG')
    x86(a, f"""
        pushad
        sub esp, 0x40
        imul ecx, ecx, 32
        add ecx, {{PAR}}
        mov dword ptr [esp + 0x3c], ecx
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz none
        and ecx, 3
        shl ecx, 5
        mov edi, dword ptr [esp + 0x3c]
        sub edi, {{PAR2}}
        xor edx, edx
        mov eax, edi
        mov ebx, 32
        div ebx
        lea edi, [ecx + eax*8]
        add edi, {{JST}}
        movzx eax, word ptr [esi + 0x21]
        push eax
        movzx eax, word ptr [esi + 0x1f]
        push eax
        movzx eax, word ptr [esi + 0x1d]
        push eax
        lea eax, [esp + 12]
        push eax
        mov eax, 0x4d5e58
        call eax
        mov dword ptr [esp + 0x34], 0
        xor ebx, ebx
    scan:
        movzx eax, word ptr [0x553838]
        cmp ebx, eax
        jae scanned
        mov eax, dword ptr [ebx*4 + 0x553848]
        test eax, eax
        jz next
        cmp byte ptr [eax], 4
        jne next
        test byte ptr [eax + 1], 1
        jz next
        mov ecx, dword ptr [eax + 0x34]
        add ecx, {JBD_SLOW}
        cmp ecx, {2 * JBD_SLOW}
        ja next
        mov ecx, dword ptr [eax + 0x11]
        sub ecx, dword ptr [esi + 0x11]
        sar ecx, 8
        cmp ecx, 3000
        jg next
        cmp ecx, -3000
        jl next
        mov dword ptr [esp + 0x20], ecx
        mov ecx, dword ptr [eax + 0x15]
        sub ecx, dword ptr [esi + 0x15]
        sar ecx, 8
        add ecx, 40
        cmp ecx, 440
        ja next
        sub ecx, 40
        mov dword ptr [esp + 0x24], ecx
        mov ecx, dword ptr [eax + 0x19]
        sub ecx, dword ptr [esi + 0x19]
        sar ecx, 8
        cmp ecx, 3000
        jg next
        cmp ecx, -3000
        jl next
        mov dword ptr [esp + 0x28], ecx
        movsx eax, word ptr [esp + 0]
        imul eax, dword ptr [esp + 0x20]
        mov ecx, eax
        movsx eax, word ptr [esp + 2]
        imul eax, dword ptr [esp + 0x24]
        add ecx, eax
        movsx eax, word ptr [esp + 4]
        imul eax, dword ptr [esp + 0x28]
        add ecx, eax
        sar ecx, 15
        movsx eax, word ptr [esp + 12]
        imul eax, dword ptr [esp + 0x20]
        mov ebp, eax
        movsx eax, word ptr [esp + 14]
        imul eax, dword ptr [esp + 0x24]
        add ebp, eax
        movsx eax, word ptr [esp + 16]
        imul eax, dword ptr [esp + 0x28]
        add ebp, eax
        sar ebp, 15
        mov eax, dword ptr [esp + 0x3c]
        cmp ecx, dword ptr [eax]
        jl next
        cmp ecx, dword ptr [eax + 4]
        jg next
        cmp ebp, dword ptr [eax + 8]
        jl next
        cmp ebp, dword ptr [eax + 12]
        jg next
        mov dword ptr [esp + 0x34], 1
    next:
        inc ebx
        jmp scan
    scanned:
        mov eax, dword ptr [0x552928]
        mov ebx, dword ptr [esp + 0x3c]
        cmp dword ptr [esp + 0x34], 0
        je absent
        cmp dword ptr [edi], 0
        jne have_first
        mov dword ptr [edi], eax
    have_first:
        mov dword ptr [edi + 4], eax
        mov ecx, eax
        sub ecx, dword ptr [edi]
        js reset
        shr ecx, {JBD_RISE_SH}
        inc ecx
        cmp ecx, 4
        jbe lvl
        jmp up4
    absent:
        mov dword ptr [edi], 0
        mov ecx, dword ptr [edi + 4]
        test ecx, ecx
        jz none
        neg ecx
        add ecx, eax
        js reset
        cmp ecx, {JBD_HOLD}
        jb up4
        sub ecx, {JBD_HOLD}
        shr ecx, {JBD_DOWN_SH}
        neg ecx
        add ecx, 3
        cmp ecx, 0
        jle reset
        jmp lvl
    up4:
        mov ecx, 4
    lvl:
        mov eax, dword ptr [ebx + ecx*4 + 12]
        jmp out
    reset:
        mov dword ptr [edi], 0
        mov dword ptr [edi + 4], 0
    none:
        mov eax, {{NONE}}
    out:
        mov dword ptr [esp + 0x40 + 28], eax
        add esp, 0x40
        popad
        ret
    """, dict(PAR=('JPAR', 0), PAR2=('JPAR', 0), JST=('JST', 0), NONE=('JNONE', 0)), ks)

# ---------------------------------------------------------------- CVN65 USS Enterprise island (2000s fit)
# v2 (Kuoyi 2026-12-21, model photos port/front/aft + deck photo): TWO boxes, the small trunk below, the big block on
# top, joined by a level (horizontal) underside, no slanted skirt. The block's lower part = the flat planar-radar
# faces (former SCANFAR, plain, 65 on the sides); windows only on the top two levels; tall mast with three yard
# platforms, SPS-48E on the mast front, SPS-49 on the roof aft/port. Same island origin as CVN68 (the EXE spawn
# point), everything aft of f -90 and starboard of X 46 (crew painter planes).
# v3 (Kuoyi: trunk half as tall, i.e. cut off the upper half of the lower box): everything above it drops by DZ
DZ = -16
E_TRUNK, E_PLAN, E_WIN1, E_ROOF = 82 + DZ, 97 + DZ, 102.5 + DZ, 108 + DZ
PIV48_65 = L(74, -121, 117 + DZ)
PIV49_65 = L(63, -166, E_ROOF + 2)

def ent_body(detail):
    hi = detail >= 2
    W = dict.fromkeys('lraf', 'ISL')
    fblk(64, 85, -154, -118, 50, E_TRUNK, tiles=W, top=None, detail=detail)                # small box: the trunk
    fblk(56, 94, -176, -100, E_TRUNK, E_PLAN, tiles=dict.fromkeys('lraf', 'PLAN'), top=None, bot=True,
         detail=detail)                                                                     # big box: planar radar faces
    if hi:
        for X, o in ((55.8, -1), (94.2, 1)):                                                # 65 on both sides
            q = [L(X, -154, 84 + DZ), L(X, -124, 84 + DZ), L(X, -124, 96 + DZ), L(X, -154, 96 + DZ)]
            if o < 0: q = q[::-1]
            fa, fb = L(0, -154, 0)[1], L(0, -124, 0)[1]
            a0, a1 = (fa, fb) if o > 0 else (fb, fa)
            tquad(q, (o, 0, 0), 'NUM', 1, a0, a1, 2, 96 + DZ - OZ, 84 + DZ - OZ, tcol=H)
    win = dict.fromkeys('lraf', 'WGRID')
    fblk(56, 94, -176, -100, E_PLAN, E_WIN1, tiles=win, top=None, detail=detail)            # window level 1
    fblk(55.5, 94.5, -176.5, -99.5, E_WIN1, E_ROOF, tiles=win, bot=True, detail=detail)     # window level 2 (a bit wider)
    if hi:
        fblk(51, 55.5, -150, -130, E_PLAN, E_ROOF - 1, tiles={'l': 'PRIFLY', 'a': 'PRIFLY', 'f': 'PRIFLY'},
             bot=True, detail=detail)                                                       # pri-fly glass bay to port
        outrigger(49, 56, -170, -160, 88 + DZ, 2.4, detail)                                      # dome platforms on the sides
        outrigger(49, 56, -112, -104, 86 + DZ, 2.0, detail)
        outrigger(94, 101, -172, -162, 88 + DZ, 2.4, detail)
        outrigger(94, 100, -112, -104, 92 + DZ, 2.0, detail)
        for X, f in ((60, -104), (90, -104), (88, -170), (70, -172)): dome(X, f, E_ROOF, 1.8)
        fblk(78, 88, -168, -150, E_ROOF, E_ROOF + 4, top=True, detail=detail)               # roof house

def ent_mast(detail):
    pole(74, -132, E_ROOF, 150 + DZ, 2.0, 1.1)                                                   # taller mast (Kuoyi)
    if detail < 2: return
    pole(74, -132, 150 + DZ, 162 + DZ, 0.6, 0.3)
    for z, w, d in ((125 + DZ, 9, 3.0), (138 + DZ, 11, 2.5), (148 + DZ, 8, 2.0)):                          # yard platforms
        fblk(74 - w, 74 + w, -132 - d, -132 + d, z - 0.6, z, top=True, bot=True, detail=detail)
    fblk(73, 75, -124, -119, 113.4 + DZ, 114 + DZ, top=True, bot=True, detail=detail)                 # SPS-48E bracket on the mast front
    dome(74, -129, 140 + DZ, 1.3); dome(74, -135, 150 + DZ, 1.2)

def ent_ped(detail):
    pole(74, -121, 114 + DZ, 117 + DZ, 1.4, 1.0)
    pole(63, -166, E_ROOF, E_ROOF + 2, 1.2, 1.2)

# CVN65 bridle catchers (Kuoyi 2026-12-21: "two bridle arresters at the bow, textured"): two horns sticking forward
# of the bow at the ends of catapults 1 and 2, flat textured top at deck level, deep tapering underside. They live in
# this SH (CVN65.SH is full) and are drawn with the forward crew group (painter: forward of the island).
# v4 (Kuoyi: "not that big, not a triangle - use the Kitty Hawk bridle catchers and their texture"): the factory
# KITT.SH horns (same 0.4 m unit as ours) copied face by face with their _KITT.PIC texels: KITT deck z 58 -> ZD,
# bow edge f 409 -> 414, X -13.6 so each slot continues our painted catapult line (port -23.6 / stbd 13.8 at f 414).
KITT_BR = [  # (x, f, z) KITT units, (u, v) in _KITT.PIC; per horn: top, two sides, bottom
    [((-5, 425, 52), (239, 19)), ((-5, 409, 58), (239, 4)), ((-15, 409, 58), (229, 4)), ((-12, 425, 52), (229, 19))],
    [((-12, 425, 52), (171, 65)), ((-15, 409, 58), (231, 105)), ((-10, 409, 51), (231, 52))],
    [((-10, 409, 51), (231, 52)), ((-5, 409, 58), (231, 105)), ((-5, 425, 52), (171, 65))],
    [((-10, 409, 51), (242, 14)), ((-5, 425, 52), (254, 17)), ((-12, 425, 52), (254, 17))],
    [((30, 425, 52), (239, 19)), ((32, 409, 58), (239, 4)), ((23, 409, 58), (229, 4)), ((23, 425, 52), (229, 19))],
    [((23, 425, 52), (171, 65)), ((23, 409, 58), (231, 105)), ((28, 409, 51), (231, 52))],
    [((28, 409, 51), (231, 52)), ((32, 409, 58), (231, 105)), ((30, 425, 52), (171, 65))],
    [((28, 409, 51), (242, 14)), ((30, 425, 52), (254, 17)), ((23, 425, 52), (254, 17))],
]
BR_EDGE_F = 414.0                                   # bow edge of the flight deck (horn roots)
KB_DX, KB_DF, KB_DZ = -14, 414 - 409, G.ZD - 58
# v6 (Kuoyi: "too big, the bottom does not join the bow; 2/3 size"): each horn scaled by KB_S about its root (KITT f 409,
# deck z 58, horn centre X) and its bottom root vertex pulled back onto the hull bow surface, so the underside runs
# from the hull to the tip (the deck overhangs the stem by ~10 vu there).
KB_S = 2.0 / 3.0
KB_XC = (-10.0, 27.5)                               # KITT horn centre X (port, starboard)
# v7 (Kuoyi: move the starboard catcher outboard so its outer edge meets the white edge of the catapult line)
KB_DXS = (KB_DX, KB_DX + 3)

def bow_hull_f(X, z):
    """f of the hull bow surface at (X, z) for z >= ZK: faces between hull station 400 and the stem (nimz_build ring)"""
    s = 1 if X > 0 else -1
    fs = 400.0
    w_k = lambda f: min(float(np.interp(f, [p[0] for p in G.W_K], [p[1] for p in G.W_K])), abs(G.edge_x(f, s)) - 1.5)
    t = (fs - G.F_FLARE) / (G.F_FWD - G.F_FLARE)
    xe = abs(G.edge_x(fs, s)); w0 = w_k(G.F_FLARE)
    xk = min(xe * 0.95, w0 * (1 - t) + xe * 0.9 * t)
    xr = xk + (xe - xk) * (z - G.ZK) / (G.ZD - G.ZK)
    fz = G.stem(z)
    return fz + (fs - fz) * min(1.0, abs(X) / xr)

def kb_point(x, f, z, side, back=True):
    xc = KB_XC[side]
    X = xc + (x - xc) * KB_S + KB_DXS[side]
    F = 409 + (f - 409) * KB_S + KB_DF
    Z = 58 + (z - 58) * KB_S + KB_DZ
    if back and f == 409 and z == 51:               # bottom root -> on the hull surface
        F = bow_hull_f(X, Z) - 0.5
    return L(X, F, Z)
# where the KITT texel rectangles go in _CVN65T.PIC: (src u0, v0, w, h) -> (dst u0, v0, w, h) (side tile scaled down)
KB_MAP = [((226, 2, 16, 20), (64, 208, 16, 20)), ((171, 52, 61, 54), (204, 178, 48, 44)), ((240, 12, 16, 8), (84, 208, 16, 8))]
def kb_uv(u, v):
    for (su, sv, sw, sh), (du, dv, dw, dh) in KB_MAP:
        if su <= u <= su + sw - 1 and sv <= v <= sv + sh - 1:
            return (du + (u - su) * (dw - 1) / (sw - 1), dv + (v - sv) * (dh - 1) / (sh - 1))
    raise ValueError((u, v))

def kitt_bridle_tiles(img):
    from stock_proj import load_pic_fa
    K = load_pic_fa(os.path.join(HERE, '..', '..', '..', 'PIC', '_KITT.PIC'))
    for (su, sv, sw, sh), (du, dv, dw, dh) in KB_MAP:
        src = K[sv:sv + sh, su:su + sw]
        ri = (np.arange(dh) * sh / dh).astype(int); ci = (np.arange(dw) * sw / dw).astype(int)
        img[dv:dv + dh, du:du + dw] = src[ri][:, ci]

def bridle_faces():
    """v7: each horn = TIP (the KITT horn, root closed at the bow edge f 414) + ROOT fairing (two side faces from the
    bow-edge root down/back to the hull surface, under the deck overhang). Returns verts, tip faces, root faces."""
    E.reset()
    sides = lambda k: 0 if k < 4 else 1
    def outward(P, side):
        horn = [kb_point(x, f, z, side, False) for fc in KITT_BR[4 * side:4 * side + 4] for (x, f, z), _ in fc]
        return tuple(np.mean(np.array(P, float), 0) - np.mean(np.array(horn, float), 0))
    for k, face in enumerate(KITT_BR):
        side = sides(k)
        P = [kb_point(x, f, z, side, False) for (x, f, z), _ in face]
        U = {tuple(int(round(c)) for c in p): kb_uv(*uv) for p, (_, uv) in zip(P, face)}
        poly(P, outward(P, side), uv=lambda p, U=U: U[tuple(int(round(c)) for c in p)], tcol=H)
    ntip = len(E.FACES)
    for k, face in enumerate(KITT_BR):
        if k % 4 not in (1, 2): continue                            # the two side faces of each horn
        side = sides(k)
        A = next(q for q in face if q[0][2] == 58 and q[0][1] == 409)
        Ef = next(q for q in face if q[0][2] == 51)
        T = next(q for q in face if q[0][1] == 425)
        pa, pe = kb_point(*A[0], side, False), kb_point(*Ef[0], side, False)
        pb = kb_point(*Ef[0], side, True)
        P = [pa, pe, pb]
        U = {tuple(int(round(c)) for c in pa): kb_uv(*A[1]), tuple(int(round(c)) for c in pe): kb_uv(*Ef[1]),
             tuple(int(round(c)) for c in pb): kb_uv(*T[1])}
        poly(P, outward([kb_point(*q[0], side, False) for q in face], side),
             uv=lambda p, U=U: U[tuple(int(round(c)) for c in p)], tcol=H)
    return list(E.V), list(E.FACES[:ntip]), list(E.FACES[ntip:])

def bridle_emit(a, base):
    """entries (from the BRG guard): +0 ret = hidden, +2 = whole horns (root fairing + tip), +5 = tip only"""
    pv, tip, root = bridle_faces()
    keep = E.V; E.V = [None] * base + pv
    for f in tip + root: f.ids = [i + base for i in f.ids]; f.verts = [E.V[i] for i in f.ids]
    def raw(lst):
        def fn_(a):
            for f in lst: E.emit_face(a, f)
        return fn_
    xm = L(KB_DX + 9, 0, 0)[0]                                              # between the two horns
    split = lambda lst: ('node', np.array([-1.0, 0.0, 0.0]), float(-xm),
                         ('raw', raw([f for f in lst if np.mean([v[0] for v in f.verts]) < xm])),
                         ('raw', raw([f for f in lst if np.mean([v[0] for v in f.verts]) >= xm])), [], [])
    def verts():
        a.emit(struct.pack('<BBHH', 0x82, 0, len(pv), base * 8))
        for v in pv: a.emit(struct.pack('<hhh', *v))
    a.ret()                                                                 # +0 hidden
    a.jmp('BRFULL')                                                         # +2 whole
    verts()                                                                 # +5 tip only
    a.label('BRTIPT')
    emit_t(a, split(tip))
    a.ret()
    a.label('BRFULL')
    verts()
    emit_t(a, split(root))                                                  # fairing first (behind the tip from outside)
    a.jmp('BRTIPT')
    E.V = keep
    return len(pv)

def lod(detail, base, thunk_va=None):
    """returns (blob, relocs, verts). High LOD: island tree, then the F0 radar block + 2 C4 calls."""
    E.reset()
    if G.CVN == '65':
        ent_body(detail); ent_mast(detail); ent_ped(detail)
        zroof = E_ROOF - OZ
    else:
        island_body(detail)
        main_mast(detail)
        sps48_ped(detail)
        aft_mast(detail)
        zroof = 95 - OZ
    faces = list(E.FACES)
    # aft mast group behind plane f = -180 (local), the rest in front; roof plane separates the mast from the body
    aft_faces = [f for f in faces if np.mean([E.V[i][1] for i in f.ids]) < -180 - OF]
    fwd_faces = [f for f in faces if f not in aft_faces]
    top = [f for f in fwd_faces if min(E.V[i][2] for i in f.ids) >= zroof - 0.01]
    low = [f for f in fwd_faces if f not in top]
    t_low, t_top = tree_of(low), tree_of(top)
    tree_fwd = ('node', np.array([0.0, 0.0, 1.0]), float(zroof), t_low, t_top, [], [])
    tree = ('node', np.array([0.0, -1.0, 0.0]), float(180 + OF), tree_fwd, tree_of(aft_faces), [], []) if aft_faces else tree_fwd
    V = list(E.V)
    assert len(V) <= 900
    a = Asm(base)
    a.emit(struct.pack('<BBHH', 0x82, 0, len(V), 0))
    for v in V: a.emit(struct.pack('<hhh', *v))
    crew_on = detail >= 2 and thunk_va is not None
    Lspr = [a.new('SP%d' % i) for i in range(len(CREW))]
    Ljs = [a.new('JS%d' % k) for k in range(4)]
    def crew_raw(grp):
        def fn(a):
            if grp == 'fwd' and G.CVN == '65': a.call('BRDL')     # bridle catchers at the bow (drawn first: on the hull)
            for k in range(4):                                  # NIMZ_24: JBDs first (on the deck), then the crew
                if jbd_group(k) == grp: a.call(f'J{JBD_FORCE}{k}' if JBD_FORCE else Ljs[k])
            for ci, c in enumerate(CREW):
                if crew_group(c) == grp: a.call(Lspr[ci])
        return fn
    if crew_on:
        t_port = ('node', np.array([-1.0, 0.0, 0.0]), float(-(CREW_PORT_X - OX)), tree, ('raw', crew_raw('port')), [], [])
        tree = ('node', np.array([0.0, 1.0, 0.0]), float(CREW_FWD_F - OF), t_port, ('raw', crew_raw('fwd')), [], [])
        # NIMZ_33 (Kuoyi: SPS-48 plate drew over the bridge windows seen from the deck): the radars were drawn after
        # the whole island -> roof-plane node: eye below the roof draws the radars first, eye above draws them last
        Lrad = a.new('RAD')
        tree = ('node', np.array([0.0, 0.0, 1.0]), float(zroof), tree, ('raw', lambda a: a.call(Lrad)), [], [])
    if not crew_on: emit_t(a, tree)
    if crew_on:
        from keystone import Ks, KS_ARCH_X86, KS_MODE_32
        ks = Ks(KS_ARCH_X86, KS_MODE_32)
        # F0: eax = clock; hdg48 = clock*RPM48, hdg49 = clock*RPM49 -> C4 heading words (C4 +8); then the crew loop
        Lc4a, Lc4b, Lres = a.new('C4A'), a.new('C4B'), a.new('RES')
        a.emit(b'\xF0\x00\xE8\x00\x00\x00\x00'); pop_at = a.here()
        a.emit(b'\x5B')                                        # pop ebx  (ebx = VA of pop)
        a.emit(b'\xA1' + struct.pack('<I', 0x552928))          # mov eax, [clock]
        a.emit(b'\x8B\xD0')                                    # mov edx, eax
        a.emit(b'\x6B\xC0' + bytes([RPM48]))                   # imul eax, eax, RPM48
        a.emit(b'\x6B\xD2' + bytes([RPM49]))                   # imul edx, edx, RPM49
        a.emit(b'\x66\x89\x83'); fa = len(a.b); a.b += b'\0\0\0\0'   # mov [ebx+d48], ax
        a.emit(b'\x66\x89\x93'); fb = len(a.b); a.b += b'\0\0\0\0'   # mov [ebx+d49], dx
        # crew table (36 B each): +0 vertex field rel, +4 UV rel, +8 x0 +10 f0 +12 dx +14 df, +16 phase, +20 T-1,
        # +24 shift, +25 moving, +26 u front, +28 u back, +30 fx, +32 ff (facing when standing)
        loop = f"""
            pushad
            lea esi, [ebx + 0x12345678]
            mov ecx, {len(CREW)}
        nxt:
            push ecx
            movsx eax, word ptr [esi + 8]
            movsx edx, word ptr [esi + 10]
            movsx edi, word ptr [esi + 30]
            movsx ebp, word ptr [esi + 32]
            cmp byte ptr [esi + 25], 0
            je still
            mov ecx, dword ptr [0x552928]
            add ecx, dword ptr [esi + 16]
            and ecx, dword ptr [esi + 20]
            mov eax, dword ptr [esi + 20]
            inc eax
            shr eax, 1
            movsx edi, word ptr [esi + 12]
            movsx ebp, word ptr [esi + 14]
            cmp ecx, eax
            jl outw
            neg ecx
            add ecx, dword ptr [esi + 20]
            inc ecx
            neg edi
            neg ebp
        outw:
            movsx eax, word ptr [esi + 12]
            imul eax, ecx
            movsx edx, word ptr [esi + 14]
            imul edx, ecx
            mov cl, byte ptr [esi + 24]
            sar eax, cl
            sar edx, cl
            movsx ecx, word ptr [esi + 8]
            add eax, ecx
            movsx ecx, word ptr [esi + 10]
            add edx, ecx
        still:
            mov ecx, dword ptr [esi]
            mov word ptr [ebx + ecx], ax
            mov word ptr [ebx + ecx + 2], dx
            movsx ecx, word ptr [0x51cdaa]
            sub ecx, eax
            imul ecx, edi
            movsx eax, word ptr [0x51cdae]
            sub eax, edx
            imul eax, ebp
            add eax, ecx
            movzx ecx, word ptr [esi + 26]
            test eax, eax
            jge front
            movzx ecx, word ptr [esi + 28]
        front:
            mov eax, dword ptr [esi + 4]
            mov word ptr [ebx + eax], cx
            mov word ptr [ebx + eax + 4], cx
            add ecx, {CT_W - 1}
            mov word ptr [ebx + eax + 8], cx
            mov word ptr [ebx + eax + 12], cx
            add esi, 36
            pop ecx
            dec ecx
            jnz nxt
            popad
        """
        code = bytes(ks.asm('\n'.join(l.strip() for l in loop.splitlines() if l.strip()), 0)[0])
        k = code.index(struct.pack('<I', 0x12345678)); tab_fix = len(a.b) + k
        a.emit(code)
        a.f0_resume(Lres, thunk_va)
        a.label(Lres)
        emit_t(a, tree)                                         # F0 (headings + crew) now runs before the island
        a.jmp('END')
        a.label(Lrad)
        sx = lambda p: tuple(int(round(c)) for c in (p[0], p[2], p[1]))      # C4 position order = (x, up, fwd)
        p48, p49 = (PIV48_65, PIV49_65) if G.CVN == '65' else (PIV48, PIV49)
        c4a = a.c4(sx(p48), (0, 0, 0), Lc4a)
        c4b = a.c4(sx(p49), (0, 0, 0), Lc4b)
        a.ret()
        struct.pack_into('<I', a.b, fa, c4a + 8 - pop_at)
        struct.pack_into('<I', a.b, fb, c4b + 8 - pop_at)
        # sprite blocks: 82 (1 vertex) + E4 (4 UVs: BL TL TR BR, v counted from the PIC bottom) + EA sprite
        vrel, uvrel = [], []
        for ci, c in enumerate(CREW):
            uf, ub, r0 = CREW_TILE[c[0]]
            x, f, zc = L(*c[1], ZCREW)
            a.label(Lspr[ci])
            vrel.append(a.here() + 6 - pop_at)
            a.emit(struct.pack('<BBHH3h', 0x82, 0, 1, SPR_VTX * 8, int(round(x)), int(round(f)), int(round(zc)) + SPR_H))   # 82 vertex = (x, fwd, up)
            vb, vt = r0 + CT_H - 1, r0                          # EA/E4 v = image row from the top (checked in fa_render)
            uvrel.append(a.here() + 4 - pop_at)
            a.emit(struct.pack('<BBH8H', 0xE4, 0, 4, uf, vb, uf, vt, uf + CT_W - 1, vt, uf + CT_W - 1, vb))
            # NIMZ_19 guard: EA divides the screen x/y by the depth with no overflow check (idiv fault = FA crash when
            # a crewman lies near the eye plane; CATGUY is its own object and FA culls it first) -> F0 SPRG skips
            # EE+EA unless depth > 16 and |x|, |y| < 8 depth (checked in tools/fa_render). ecx = interpreter state: keep it
            a.emit(b'\xF0\x00\xE8\x00\x00\x00\x00\x5B\xE9'); a.rel.append((len(a.b), 'SPRG', 'r32')); a.b += b'\0\0\0\0'
            a.emit(b'\xEE\x00')                                 # EE: next face skips colour 255 (as in CATGUY.SH)
            a.emit(struct.pack('<BBHhh', 0xEA, 0, SPR_VTX * 8, SPR_W, SPR_H))
            a.ret()
        TV = 0x515F90 + SPR_VTX * 8                             # transformed vertex: x, y, depth words
        grd = f"""
            push ecx
            movsx eax, word ptr [{TV + 4:#x}]
            cmp eax, 16
            jle skip
            shl eax, 3
            movsx ecx, word ptr [{TV:#x}]
            mov edx, ecx
            sar edx, 31
            xor ecx, edx
            sub ecx, edx
            cmp ecx, eax
            jge skip
            movsx ecx, word ptr [{TV + 2:#x}]
            mov edx, ecx
            sar edx, 31
            xor ecx, edx
            sub ecx, edx
            cmp ecx, eax
            jge skip
            lea eax, [ebx + 6]
            jmp go
        skip:
            lea eax, [ebx + 16]
        go:
            pop ecx
            push eax
        """
        a.label('SPRG')
        a.emit(bytes(ks.asm('\n'.join(l.strip() for l in grd.splitlines() if l.strip()), 0)[0]))
        a.emit(b'\x68'); a.abs32(thunk_va); a.emit(b'\xC3')
        a.label('CTAB'); tab_at = a.here()
        struct.pack_into('<i', a.b, tab_fix, tab_at - pop_at)
        for ci, c in enumerate(CREW):
            uf, ub, r0 = CREW_TILE[c[0]]
            (x0, f0), (x1, f1) = L(*c[1], 0)[:2], L(*c[2], 0)[:2]
            dx, df = int(round(x1 - x0)), int(round(f1 - f0))
            mv = (dx, df) != (0, 0)
            kk = crew_period(c) if mv else 9
            X = c[1][0]
            fx, ff = (0, -1) if abs(X) < 10 else (-int(np.sign(X)), 0)          # standing: face inboard
            a.emit(struct.pack('<ii4hiiBB4h2x', vrel[ci], uvrel[ci], int(round(x0)), int(round(f0)), dx, df,
                               c[3], (1 << kk) - 1, kk - 1, int(mv), uf, ub, fx, ff))
        base_idx = len(V)
        for lab, fn in ((Lc4a, sps48_part), (Lc4b, sps49_part)):
            pv, pf = fn()
            a.emit(struct.pack('<3h', *RNG)); a.label(lab)        # C4 reads the 6-byte range header before the part
            a.emit(struct.pack('<BBHH', 0x82, 0, len(pv), base_idx * 8))
            for v in pv: a.emit(struct.pack('<hhh', *v))
            saveV = E.V
            E.V = [None] * base_idx + pv
            for f in pf:
                f.ids = [i + base_idx for i in f.ids]
                a.emit(E.face_bytes(f))
            E.V = saveV
            a.ret()
            base_idx += len(pv)
            assert base_idx < SPR_VTX
        jnv = 0
        for k in range(4):
            a.label(Ljs[k]); jbd_stub(a, k, thunk_va, ks, island=JBD_SORT)
            for nm, ang in JBD_POSES:
                a.label(f'J{nm}{k}'); nv = jbd_variant(a, k, ang, base_idx); jnv = max(jnv, nv)
                assert base_idx + nv < SPR_VTX
        jbd_mx = base_idx + jnv
        if G.CVN == '65':
            # v5 (Kuoyi: the catchers showed through the ship from the deck): this SH is drawn after the carrier, so
            # nothing of the carrier can hide them -> draw them only while the eye is ahead of the bow edge (eye fwd
            # word 0x51cdae, island-local vu), where nothing of the ship is in front of them.
            a.label('BRDL')
            a.emit(b'\xF0\x00\xE8\x00\x00\x00\x00\x5B\xE9'); a.rel.append((len(a.b), 'BRG', 'r32')); a.b += b'\0\0\0\0'
            nb = bridle_emit(a, jbd_mx); assert jbd_mx + nb < SPR_VTX   # ebx+6 hidden / +8 whole / +11 tip only
            thr = int(round(L(0, BR_EDGE_F, 0)[1]))
            # v7 (Kuoyi: they vanished when the view turned): eye ahead of the bow edge or below the deck plane (up word
            # 0x51cdac, deck = 0) -> whole horns; eye above the deck behind the bow but steep enough to see past the bow
            # edge onto the horn tops (top slope 4 / 10.7 = 3/8: 8 * up > 3 * (thr - fwd)) -> tips only (the root fairing
            # is under the deck overhang there); otherwise the deck hides them -> nothing.
            g = f"""
                movsx eax, word ptr [0x51cdae]
                cmp eax, {thr}
                jg whole
                movsx ecx, word ptr [0x51cdac]
                test ecx, ecx
                jl whole
                mov edx, {thr}
                sub edx, eax
                lea edx, [edx + edx * 2]
                shl ecx, 3
                cmp ecx, edx
                jg tiponly
                lea eax, [ebx + 6]
                jmp go
            tiponly:
                lea eax, [ebx + 11]
                jmp go
            whole:
                lea eax, [ebx + 8]
            go:
                push eax
            """
            a.label('BRG')
            a.emit(bytes(ks.asm('\n'.join(l.strip() for l in g.splitlines() if l.strip()), 0)[0]))
            a.emit(b'\x68'); a.abs32(thunk_va); a.emit(b'\xC3')
        jbd_code(a, ks)
        if JBD_SORT: jbd_minis(a, thunk_va, ks)
        a.label('END')
    a.ret()
    blob, rel = a.link()
    return blob, rel, np.array(V, float)

def f2_table(allv):
    A = np.array(allv, float)
    rad = int(np.sqrt((A[:, :2] ** 2).sum(1)).max() * 4) + 8
    lo, hi = A.min(0) * 4, A.max(0) * 4
    xs = int(max(abs(lo[0]), abs(hi[0]))) + 1
    R = [struct.pack('<BB6h', 0x80, 0x24, *[int(v) for v in (lo[0], hi[0], 0, hi[2], lo[1], hi[1])])]
    hdr = struct.pack('<I6h', rad * 256, int(lo[0]), int(hi[0]), int(lo[2]), int(hi[2]), int(lo[1]), int(hi[1]))
    return hdr + b''.join(R)

def main(src, tmpl, dst, picout, png=None):
    import cv_pic
    img = build_img(); cv_pic.write_pic(tmpl, picout, img)
    if png: cv_pic.save_png(img, png, 3)
    d = open(src, 'rb').read()
    pe, opt, secs = E.pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    R0, R1 = E.R0, E.R1
    global HDR; HDR = bytes(c[:14])
    import inv_build as IB
    E.poly = IB._poly0; E.TILES = TILES
    def layout(thunk):
        hi, rel_hi, vh = lod(2, R0, thunk)
        p_end_hi = R0 + len(hi)
        mid, rel_m, _ = lod(1, p_end_hi + 2)
        p_mid = p_end_hi + 2
        p_low = p_mid + len(mid) + 2
        low, rel_l, _ = lod(0, p_low)
        p_f2 = p_low + len(low)
        f2 = f2_table(vh)
        return hi + b'\x1e\x1e' + mid + b'\x1e\x1e' + low + f2, rel_hi + rel_m + rel_l, (p_end_hi, p_mid, p_low, p_f2), vh
    region, rel, P_, vh = layout(0x1000)
    delta = len(region) - (R1 - R0)
    room = min(s['va'] for s in secs if s['va'] > code['va']) - code['va']
    if len(c) + delta > room:
        grow = (len(c) + delta - room + 0xFFF) // 0x1000 * 0x1000
        d = E.grow_vas(d, grow)
        pe, opt, secs = E.pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE')
        c = bytes(d[code['ro']:code['ro'] + code['vs']])
    th_iat = IB.import_va(d, b'do_start_interp')
    th = next(i for i in range(len(c) - 5) if c[i:i + 2] == b'\xff\x25' and struct.unpack_from('<I', c, i + 2)[0] == th_iat)
    th += delta if th >= R1 else 0
    region, rel, (p_end_hi, p_mid, p_low, p_f2), vh = layout(th)            # Asm.abs32 takes CODE offsets (adds the CODE VA itself)
    rel = [r for r in rel]
    print('NIMZT region', R0 + len(region), 'bytes (limit 32700); hi verts', len(vh))
    assert R0 + len(region) < 32700
    nc = bytearray(c[:R0] + region + c[R1:])
    def setrel(at, target, end): struct.pack_into('<h', nc, at, target - end)
    setrel(0x10, p_f2, 0x12); setrel(0x39, p_low, 0x3b); setrel(0x41, p_mid, 0x43)
    setrel(0x45, p_end_hi, 0x47); setrel(0x61, p_mid, 0x63)
    nc[0x7e:0x8c] = f'_CVN{G.CVN}T.PIC'.encode().ljust(14, b'\0')
    A = vh; lo, hi_ = A.min(0), A.max(0)
    CP = np.array([L(*p, ZCREW + 5) for c in CREW for p in (c[1], c[2])], float)     # crew reach the bow: keep them in the sphere
    if G.CVN == '65': CP = np.vstack([CP, np.array(bridle_faces()[0], float)])     # bridle catchers at the bow too
    rad = int(math.ceil(np.sqrt((np.vstack([A, CP]) ** 2).sum(1)).max() * 1.16))
    AB = np.vstack([A, CP]); lo, hi_ = AB.min(0), AB.max(0)
    cen = (lo + hi_) / 2; half = (hi_ - lo) / 2 * 1.2
    hx, hf, hz = (int(half[0]), int(half[1]), int(half[2]))
    # header +2 = depth-sort bias (FA 0x4D0494: key = distance + word[+2] << 8). Stock NIMZT has 0; we had rad*4 = 1688,
    # which sorted the island (and the crew/JBDs in it) behind the carrier (bias 1940) whenever the eye was on the far
    # side -> the deck painted over them (Kuoyi NIMZ_26: "JBD vanishes from some angles"). 0 = drawn after the carrier.
    struct.pack_into('<hh', nc, 2, 0, rad)
    struct.pack_into('<3h', nc, 8, 2 * hx + 1, 2 * hz + 1, 2 * hf + 1)
    struct.pack_into('<3h', nc, 0x1f, int(cen[0]), int(cen[1]), int(cen[2]))
    struct.pack_into('<3h', nc, 0x2b, hx, hz, hf)
    out = E.replace_code(d, bytes(nc), R0, R1, delta)
    out = IB.add_relocs(out, rel)
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B, relocs {len(rel)}')


if __name__ == '__main__':
    if len(sys.argv) < 5: sys.exit(__doc__)
    main(*sys.argv[1:6])
