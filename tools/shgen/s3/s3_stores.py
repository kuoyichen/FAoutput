#!/usr/bin/env python3
"""S-3 Viking wing pylons and stores (Kuoyi 2026-12-28 "做外部掛架，要有派龍，要掛炸彈、魚叉飛彈、魚雷").
Same machinery and store shapes as the approved A-4 / A-6 / A-7 (f18_stores.py: the SH reads the drawn aircraft's
station records and draws what is loaded, pylon hidden while its station was empty at take-off, X fins, store BODY
top on the pylon bottom, zero-area faces dropped).

S3.PT (ours, s3_pt.py) wing station hp5 = one symmetrical pair (x, up, fwd) (+-42, ATT, 3): pylon 1 unit thick
under the inner wing (underside up ~1.8 at x 42, LE fwd ~14, flap hinge ~ -4), outboard of the nacelle (x 32,
r ~4.3) and inboard of the fold hinge (x 46).  Right store = rank 2, left = rank 1.
Kinds drawn: Mk-82 (every MK-8x / CBU / generic ground weapon), AGM-84 Harpoon (HARPN.SH with X fins, every AGM-),
Mk-46 torpedo (new lathe shape, short name "Mk-46"), 300-gal tank; the rest hidden (file-size budget).
Placement: NOT the generic BSP placer.  The S-3 root draws the body behind two engine planes (s3_engine N2 -> N1 ->
body); each wing store goes next to its own engine: N1/N2's engine branch becomes a node on the vertical plane
x = +-37 between nacelle and pylon (eye outboard -> engine then store; inboard -> store then engine), so store and
engine are ordered against the body by the engine's tilted plane (both hang below the wing on the same side).
Bay stations (hp3/hp4) are built here too (slots R3 / L3, not placed) and drawn by s3_bay.py inside the open bay.
Usage: python3 s3_stores.py IN.SH OUT.SH   (writes s3_stores.json = leaf offsets for s3_bay.py)
"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [HERE, SG, os.path.join(SG, 'a4')]
import f18_stores as S
import a4_stores as A
import fa_weapons
from f18g_growler import lathe
from sh_subdivide import pe_sections, insert_blocks
from f14_gear import node, SIG

T, A9, ARM, BOMB, ROCKET = S.TANK, S.AIM9, S.ARM, S.BOMB, A.ROCKET


def torpedo():
    """Mk-46 torpedo: 24 long, radius 1.5 (0.32 m), blunt nose, short tail cone, 4 small X fins"""
    r = 1.5; e = r * .7
    sec = [(0, r), (e, e), (r, 0), (e, -e), (0, -r), (-e, -e), (-r, 0), (-e, e)]
    V, F, rings = lathe(sec, [(12, .45, -r), (11, .85, -r), (9, 1, -r), (-8, 1, -r), (-11, .6, -r), (-12, .45, -r)], A.WHITE)
    for k in (1, 3, 5, 7):                              # X fins on the tail cone
        a, b = rings[3][k], rings[4][k]
        x, z = sec[k]; L = math.hypot(x, z)
        V.append((round(x + x / L * 1.5), -11, round(z - r + z / L * 1.5)))
        tri = [a, b, len(V) - 1]
        F += [(A.FLAT, A.DARK, tri), (A.FLAT, A.DARK, tri[::-1])]
    fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 0
    return V, F


import f18g_growler as G
S.BASE = G.BASE = 770                                           # part vertex slots: the S-3 model uses 0..761 (f18g_growler BASE 480 would
                                                       # overwrite body slots that later faces still read)
TORP = len(S.SHAPES) + 1
S.SHAPES[TORP] = torpedo
_harpn = A.xfin('HARPN.SH')


def harpoon():
    """v10 (Kuoyi: Harpoon fins vanish = one-sided): FA's HARPN.SH fin faces come as pairs with the SAME winding,
    so every X fin showed from one side only.  Turn the second face of each pair over (groups keep their indices)."""
    V, F = _harpn()
    seen = set(); F = list(F)
    for k, js in (fa_weapons.LAST_GROUPS or {}).items():
        if k == 'body': continue
        for j in js:
            fl, col, q = F[j]; key = tuple(q)
            if key in seen: F[j] = (fl, col, q[::-1])
            seen.add(key)
    return V, F
S.SHAPES[ARM] = harpoon
for k in (A9, ROCKET, A.K83, A.K84, A.LGB): S.SHAPES[k] = A._empty
S.NAMES[:] = [(b'Mk-4', None, TORP), (b'MK-4', None, TORP)] + \
             [(n, k, BOMB if kd in (A.K83, A.K84, A.LGB) else kd) for n, k, kd in S.NAMES]
S.XFIN_KINDS = (ARM, BOMB)
S.KIND_POS.clear()
_top = S.top_of
S.top_of = lambda kind: 0 if kind == TORP else _top(kind)

WX, WFWD = 42, 3                                       # wing station centre (x, fwd)
UNDER = 1.8                                            # wing underside up at x 42
ATT = -2                                               # pylon bottom = store body top
BAY = {'L': (-4, -11, 22), 'R': (4, -11, 22)}          # bay stores: body top at the bay roof (s3_bay.py)
# v11 (Kuoyi's S3.PT, S3_kuoyi.PT): hp3 = internal bay MK46 x2 (one station, both bays), hp4 = wing pair AGM84A
WING_ST, BAY_ST = 4, 3
S.SLOTS = {'R4': (WING_ST, 2, ARM, (WX, ATT, WFWD)), 'L4': (WING_ST, 1, ARM, (-WX, ATT, WFWD))}
BAY_STORES = False                                     # v12 Kuoyi: bay torpedoes not drawn (bay doors only)
if BAY_STORES: S.SLOTS.update({'R3': (BAY_ST, 2, TORP, BAY['R']), 'L3': (BAY_ST, 1, TORP, BAY['L'])})
S.FALL_SLOTS = {}
S.MERGE_PYLONS = True
S.PYLONS = {}
H = math.ceil(UNDER - ATT) + 1                         # 1 unit into the wing
for side, nm in ((1, 'R'), (-1, 'L')):
    S.PYLONS['py%s4' % nm] = A.vpylon(side, H, (12, -7), (11, -3))
S.PYLON_UNITS = lambda: [('py%s4' % nm, 'py%s4' % nm, (sx * WX, ATT, 0), UNDER) for nm, sx in (('R', 1), ('L', -1))]
S.PLACER = lambda c, ROOT, ugeo, ubox: ({}, {})         # placed by hand below (engine branches)

src, dst = sys.argv[1:3]
d = open(src, 'rb').read()
b12 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(src)), 's3_body.json')))['body12']
_ml = S.main_lod
S.main_lod = lambda c: [(0, 0, 0, b12)]                # root = the engine-plane node behind the body call (HOOK)
out, at = S.make(d)
S.main_lod = _ml
d = bytearray(out)
pe, opt, secs = pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
c = bytearray(d[code['ro']:code['ro'] + code['vs']])


def ref(p, which):                                     # 06 node branch field, base, target
    assert c[p:p + 2] == b'\x06\x00', hex(p)
    f = p + (14 if which == 'A' else 16); base = f + 2
    return f, base, base + struct.unpack_from('<h', c, f)[0]


BODY = b12 + 4 + struct.unpack_from('<h', c, b12 + 2)[0]   # f18_stores' copy of N2 (left engine)
_, _, N1 = ref(BODY, 'B')
tail = bytes(c).find(SIG)
blk = bytearray(); new = {}
for side, nd in (('L', BODY), ('R', N1)):
    fA, bA, eng = ref(nd, 'A')
    sx = -1 if side == 'L' else 1
    NS = tail + len(blk); U = NS + 20
    blk += node(NS, (sx * 16384, 0, 0), (-sx * 37, 0, 0), eng, U)  # sx*(x - sx*37) >= 0: eye outboard -> engine first
    blk += b'\x12\x00' + struct.pack('<h', at['%s4' % side] - (U + 4)) + b'\x1e'
    if len(blk) % 2: blk += b'\x00'
    new[side] = (fA, bA, NS)
while len(blk) % 4: blk += b'\x00'
assert len(blk) <= nxt - code['va'] - len(c), 'no room'
for side, (fA, bA, NS) in new.items(): struct.pack_into('<h', c, fA, NS - bA)
out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk))
open(dst, 'wb').write(out)
json.dump({k: v for k, v in at.items() if isinstance(k, str) and k in ('R3', 'L3', 'R4', 'L4')},
          open(os.path.join(os.path.dirname(os.path.abspath(dst)), 's3_stores.json'), 'w'))
print(f'{dst}: wing stores at x +-{WX}, bay slots R3/L3 unplaced, {len(out)} B')
