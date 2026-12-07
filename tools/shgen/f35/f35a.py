#!/usr/bin/env python3
"""F-35A from Kuoyi's F35A.SH (a stretched Y141 / Yak-141).  Step 1 (F35A_1):

  1. remove the two dorsal plates of the Yak (faces at x = +-10..12, up 3..6, fwd -65..13; incl. the cyan strip)
  2. grey radome: nose faces colour 159 -> 155 and the F6 colour of their vertices
  3. fatter belly: every vertex below up 0 between fwd -40 and 66 is pushed down (x1.3 in the middle,
     tapering to x1 at both ends), in the main LOD and the middle LOD; normals recomputed (sh_renormal)
  4. EOTS: small faceted pod under the chin with gold glass facets, in a new block hooked on the chin face
     (06 node: eye below the chin -> chin then pod, else pod then chin)

Usage: python3 f35a.py F35A.SH out.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, parse_face, insert_blocks
from sh_scale import walk
from f14_nose import normal_point
import sh_renormal

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
MAIN = 0x81            # main LOD vertex buffer
MID = 0x3E77           # middle LOD vertex buffer
GREY = 155
EOTS_BASE = 600        # vertex slots for the EOTS pod
HUMP_BASE = 720        # vertex slots for the dorsal hump (F35A_10: after the gear parts, more points)

# outer outline of the old flat top (x, up, fwd), from the boundary edges of the removed faces
RIGHT = [(14, 3, 47), (14, 3, 28), (14, 3, 9), (14, 3, -26), (14, 3, -31), (14, 3, -37), (11, 3, -38), (6, 3, -49)]
LEFT = [(-13, 3, 47), (-13, 3, 28), (-12, 3, 9), (-13, 3, -26), (-13, 3, -31), (-13, 3, -37), (-10, 3, -38), (-5, 3, -49)]
FRONT = [(-13, 3, 47), (-5, 3, 47), (-3, 6, 45), (1, 7, 44), (4, 6, 45), (6, 3, 47), (14, 3, 47)]


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def vbuf(c, o):
    n, t = struct.unpack_from('<HH', c, o + 2)
    return {t // 8 + i: list(struct.unpack_from('<hhh', c, o + 6 + 6 * i)) for i in range(n)}   # (x, fwd, up)


def put_vbuf(c, o, V):
    n, t = struct.unpack_from('<HH', c, o + 2)
    for i in range(n): struct.pack_into('<hhh', c, o + 6 + 6 * i, *V[t // 8 + i])


def f6_records(c, o):
    n = struct.unpack_from('<H', c, o + 2)[0]; p = o + 6 + 6 * n; r = {}
    while c[p] == 0xF6:
        r.setdefault(struct.unpack_from('<H', c, p + 1)[0], []).append(p); p += 7
    return r


def skip_face(c, f):
    o, e = f['o'], f['end']
    c[o:e] = b'\x38' + struct.pack('<h', e - (o + 3)) + b'\x1e' * (e - o - 3)


def main_faces(c):
    ops, unk, c4t = walk(c)
    lim = min(c4t)
    return [parse_face(c, p) for p in sorted(ops) if ops[p] == 'FC' and p < lim]


def belly_w(fwd):
    if fwd <= -40 or fwd >= 66: return 0.0
    if fwd < -25: return (fwd + 40) / 15
    if fwd > 40: return (66 - fwd) / 26
    return 1.0


def fatten(V, k=0.35):
    moved = set()
    for i, (x, f, u) in V.items():
        if u >= 0: continue
        nu = round(u * (1 + k * belly_w(f)))
        if nu != u: V[i][2] = nu; moved.add(i)
    return moved


# ---- mid wing (F35A_4): wing and chine down to the nose-tip level, upper body squashed into a hill
LOW = 0x4D0A           # low LOD vertex buffer
FLAPS = (0x3CC8, 0x3D1D, 0x3D8B, 0x3DE0)    # flap parts (absolute coordinates, no C4)
DROP = 9               # wing up 3 -> -6 (nose tip)
FLOOR = -14            # below this nothing moves; between FLOOR and 3 the side is squashed


def _ramp(v, a, b):
    return min(1.0, max(0.0, (v - a) / (b - a)))


def drop_at(x, fwd):
    sx = _ramp(abs(x), 5, 13)                             # spine stays, full drop at the chine / wing root
    sf = _ramp(fwd, -40, -37) * (1 - _ramp(fwd, 48, 56))  # wing region only (tail and forebody stay)
    return DROP * sx * sf


def warp_up(x, up, fwd):
    D = drop_at(x, fwd)
    if up >= 3: return up - D
    if up <= FLOOR: return up
    return FLOOR + (up - FLOOR) * (3 - D - FLOOR) / (3 - FLOOR)


# intake mouth: square Yak box -> canted polygon (top lip out to the chine, bottom outer corner in)
INTAKE_TOPS = (0x16E5, 0x2E47)
INTAKE = {(12, 57, 2): (14, -3), (-11, 57, 2): (-13, -3), (12, 48, -10): (10, -12), (-11, 48, -10): (-9, -12)}


def fin(x, fwd, up):
    """Vertical tail (Yak: root fwd -40..-63 at up 6, tip -55..-66 at up 27, 8 out) -> F-35 trapezoid from the
    3-view, standing on the lowered tail boom (F35A_6): root up -2 fwd -38..-58, tip up 14 fwd -53..-63,
    6 out (about 20 deg cant)."""
    t = (up - 6) / 21
    le, te = -40 - 15 * t, -63 - 3 * t
    s = (fwd - le) / (te - le)
    xr = 12 if x > 0 else -10
    nt_le, nt_te = -38 - 15 * t, -58 - 5 * t
    return round(xr + (x - xr) * 0.75), round(-2 + 16 * t), round(nt_le + s * (nt_te - nt_le))


# F35A_6 tail (Kuoyi 2026-11-29): the Yak's square boom ends become short pointed stingers beside the nozzle,
# the boom top runs from the back hill down to the tip, the tailplanes go down to the wing (up -6).
# key: (x, fwd, up) after fatten, before the warp -> new (x, up, fwd)
TAIL = {}
for _s, _m in ((1, {14: 14, 12: 12, 10: 10, 33: 33, 'le': 14}), (-1, {14: -13, 12: -11, 10: -9, 33: -32, 'le': -12})):
    TAIL.update({
        (_m[12], -69, 1): (_m[12], -5, -60),      # stinger tip
        (_m[14], -66, -1): (_m[14], -6, -58),     # bottom outer = tailplane root trailing edge
        (_m[14], -66, 2): (_m[14], -4, -58),      # top outer
        (_m[12], -65, 3): (_m[12], -2, -57),      # top ridge (fin root)
        (_m[10], -65, 2): (_m[10], -3, -57),      # top inner
        (_m[10], -65, -1): (_m[10], -5, -57),     # bottom inner
        (_m['le'], -41, -1): (_m['le'], -6, -41), # tailplane root leading edge
        (_m[33], -59, -1): (_m[33], -6, -59),     # tailplane tip
        (_m[33], -51, -1): (_m[33], -6, -51)})


# F35A_7 nozzle (Kuoyi: back runs straight onto the engine, no vertical face, F-14-like tapered nozzle instead of
# the Yak's straight can): the front ring (fwd -47) goes out onto the aft body outline (top = the hill's last row at
# up 3, fwd -49; bottom = the belly end, fwd -41) so the two aft bulkheads are covered; the exit ring (fwd -53)
# moves back to -57 and shrinks to radius ~4.  key (x, fwd, up) -> (x, up, fwd)
NOZ_EXIT = -57
NOZZLE = {
    (1, -47, 2): (1, 3, -49), (4, -47, 0): (6, 3, -49), (5, -47, -3): (6, -6, -43), (4, -47, -7): (6, -9, -41),
    (1, -47, -8): (1, -9, -41), (-3, -47, -7): (-5, -9, -41), (-4, -47, -3): (-5, -5, -44), (-3, -47, 0): (-5, 3, -49),
    (1, -53, 2): (1, 1, NOZ_EXIT), (4, -53, 0): (3, 0, NOZ_EXIT), (5, -53, -3): (4, -3, NOZ_EXIT),
    (4, -53, -7): (3, -6, NOZ_EXIT), (1, -53, -8): (1, -7, NOZ_EXIT), (-3, -53, -7): (-2, -6, NOZ_EXIT),
    (-4, -53, -3): (-3, -3, NOZ_EXIT), (-3, -53, 0): (-2, 0, NOZ_EXIT)}


def warp_v(x, fwd, up):
    """(x, fwd, up) vertex -> new (x, up).  Fin roots (left floating when the Yak fences went) go onto the body."""
    if (x, fwd, up) in INTAKE: return INTAKE[(x, fwd, up)]
    if (x, fwd, up) in TAIL: return TAIL[(x, fwd, up)]
    if (x, fwd, up) in NOZZLE: return NOZZLE[(x, fwd, up)]
    if 10 <= abs(x) <= 20 and up >= 6 and fwd <= -40:
        return fin(x, fwd, up)
    return x, round(warp_up(x, up, fwd))


# F35A_10 = Kuoyi's hand edit of F35A_9 (main LOD only): intake lip back 3, tailplane root trailing edge back 9/10,
# fin tips up 5 and back 5.  key / value: final (x, fwd, up)
KUOYI10 = {(14, 57, -3): (14, 54, -3), (-13, 57, -3): (-13, 54, -3), (14, -58, -6): (14, -67, -6),
           (-13, -58, -6): (-13, -68, -6), (18, -53, 14): (18, -58, 19), (18, -63, 14): (18, -68, 19),
           (-16, -63, 14): (-16, -68, 19), (-16, -53, 14): (-16, -58, 19)}


# F35A_12 = Kuoyi's second hand edit (on F35A_11), main LOD, final (x, fwd, up) after KUOYI10: nozzle front ring top
# down to 0 and a wider exit ring, intake lips in, canopy rear, body side at x 13
KUOYI12 = {(-5, -49, 3): (-5, -49, 0), (6, -49, 3): (6, -49, 0), (-2, -57, 0): (-3, -57, 1), (1, -57, 1): (1, -57, 2),
           (3, -57, 0): (4, -57, 1), (4, -57, -3): (5, -57, -3), (3, -57, -6): (4, -57, -7), (-3, -57, -3): (-4, -57, -3),
           (1, -57, -7): (1, -57, -8), (-2, -57, -6): (-3, -57, -7), (14, 54, -3): (12, 54, -3), (1, 44, 7): (3, 44, 6),
           (14, 29, -13): (13, 29, -13), (-3, 45, 6): (-2, 45, 6), (-13, 54, -3): (-11, 54, -3),
           (14, -36, -12): (13, -36, -12), (14, -25, -14): (13, -25, -14)}
# and the back / wing-root points of the hill block, (x, up, fwd) -> (x, up, fwd); (14,-3,-26) mirrors his left edit
HUMP12 = {(-17, -2, 28): (-17, -4, 28), (-2, 4, 28): (-2, 5, 28), (3, 4, 28): (3, 5, 28), (18, -2, 28): (18, -4, 28),
          (-17, -2, 20): (-17, -4, 20), (-5, 1, 20): (-6, 1, 20), (-2, 4, 20): (-2, 5, 20), (3, 4, 20): (3, 5, 20),
          (18, -2, 20): (18, -4, 20), (-18, -2, 9): (-14, -4, 9), (18, -2, 9): (14, -4, 9), (-18, -2, -9): (-14, -4, -9),
          (-5, 1, -9): (-6, 1, -9), (-2, 3, -9): (-3, 3, -9), (2, 3, -9): (3, 3, -9), (5, 1, -9): (6, 1, -9),
          (18, -2, -9): (14, -4, -9), (-13, -3, -26): (-13, -5, -26), (14, -3, -26): (14, -5, -26),
          (-4, 0, -26): (-6, 0, -26), (5, 0, -26): (6, 0, -26), (-4, 0, -37): (-5, 0, -37), (5, 3, -49): (5, 0, -49)}


# F35A_18 = Kuoyi's 3rd hand edit (on _17): ridge 1 lower (RIDGE) and the intake lip bottom corners wider
KUOYI18 = {(14, 47, -6): (17, 47, -6), (-13, 47, -6): (-15, 47, -6)}


# F35A_20 (Kuoyi on _19, after the real plan view): wing leading edge swept further back (underside sheet; the
# raised top is in add_hump), larger tailplanes (tip out to x 38, chord -50..-62), fins up to 23 along their edges
KUOYI20 = {(30, 11, -6): (30, 7, -6), (52, -5, -6): (52, -9, -6), (55, -7, -6): (55, -11, -6), (55, -21, -6): (55, -25, -6),
           (-29, 11, -6): (-29, 7, -6), (-52, -5, -6): (-52, -9, -6), (-54, -7, -6): (-54, -11, -6),
           (-54, -21, -6): (-54, -25, -6),
           (33, -51, -6): (38, -50, -6), (33, -59, -6): (38, -62, -6), (-32, -51, -6): (-37, -50, -6),
           (-32, -59, -6): (-37, -62, -6),
           (18, -58, 19): (19, -62, 23), (18, -68, 19): (19, -70, 23), (-16, -58, 19): (-17, -62, 23),
           (-16, -68, 19): (-17, -70, 23)}
# F35A_40 (Kuoyi: "lower the fin tips by 6 units"): fin tips straight down, up 23 -> 17
FIN_TOP = 17
FIN_POLY = None       # F35C: fin texture outline (fwd, up), set by f35c.py with FIN_F
STAB_TIP = None       # F35C: tailplane tip ((x, fwd LE), (x, fwd TE)) for the plan-view texture lines
ORDER_EPS = 1.0       # F35A_59: 1.0 (the intake-ramp face showed through the far side at 0.5); F35A_53: back to 0.5 (no chined-nose faces); F35A_49 painter-tree occlusion tolerance 0.5 (F35C_2: 0.8); F35A_51 chined nose: 0.65 (checker 3746 -> 3527)
C_MAP = {}            # F35C: final main-LOD point (x, fwd, up) -> new, after everything else (fins, tailplanes)
for _k, _v in list(KUOYI20.items()):
    if _v[2] == 23: KUOYI20[_k] = (_v[0], _v[1], FIN_TOP)
HUMP12.update({(14, -6, 47): (17, -6, 47), (-13, -6, 47): (-15, -6, 47)})     # F35A_18 root front = moved lip corner


# F35A_24 (Kuoyi: "make the nozzle rounder"): the exit ring's four diagonal points 1 in, so the octagon is round
# (centre x 0.5, up -3: top / bottom +-5, sides 4.5, diagonals 3.5 x 3)
# F35A_25 (Kuoyi: "the nozzle must taper, not be a can"): the exit ring shrinks to 7 x 8 (front ring 11 x 12), still
# round: centre x 0.5, up -3
NOZ24 = {(1, -57, 2): (1, -57, 1), (4, -57, 1): (3, -57, 0), (5, -57, -3): (4, -57, -3), (4, -57, -7): (3, -57, -6),
         (1, -57, -8): (1, -57, -7), (-3, -57, -7): (-2, -57, -6), (-4, -57, -3): (-3, -57, -3), (-3, -57, 1): (-2, -57, 0)}
# and the holes Kuoyi saw by the engine: the sliver between the back's last row and the nozzle's straight top
# edge (fwd -49), and a triangle on the right side under the nozzle (x, fwd, up)
HOLES24 = [([(-5, -49, 0), (-4, -49, 0), (-2, -49, 1), (0, -49, 2), (1, -49, 3)], 155, (0, -1, 0)),
           ([(1, -49, 3), (2, -49, 2), (4, -49, 1)], 155, (0, -1, 0)),
           ([(1, -49, 3), (4, -49, 1), (6, -49, 0)], 155, (0, -1, 0)),
           ([(4, -49, 1), (5, -49, 0), (6, -49, 0)], 155, (0, -1, 0)),
           ([(6, -41, -9), (8, -51, -6), (9, -53, -6)], 153, (1, 0, -1)),
           # F35A_27 (Kuoyi: still see-through in front of both fin roots and behind the canopy): the fin-root
           # fairing's front triangles only face outboard-aft, so from ahead the ground shows through; add the
           # forward-facing side.  The canopy's rear bulkhead leaves a sliver open on the left; the right lower
           # body has an open triangle at x 6
           ([(-13, -37, -6), (-10, -38, -1), (-5, -49, 0)], 155, (27355, 11145, -14184)),
           ([(6, -49, 0), (11, -38, -2), (14, -37, -6)], 155, (-26272, 8757, -17515)),
           ([(-1, 54, 7), (-2, 54, 7), (-3, 54, 6)], 155, (0, 1, 0)),
           ([(6, 41, -11), (6, 49, -11), (6, 50, -13)], 155, (1, 0, 0)),
           ([(14, -31, -6), (14, -26, -6), (14, -26, -5)], 155, (1, 0, 0)),
           ([(-13, -31, -6), (-13, -26, -6), (-13, -26, -5)], 155, (-1, 0, 0))]
# F35A_29 (Kuoyi: "make the frame outside the intake solid"): the intake's outer wall was a thin slanted plate seen
# edge-on from ahead; close the space under the wing root outboard of it with a solid cheek (front, outer side x 17,
# bottom up -12, aft end), so the front view is the wide F-35 body.  (x, fwd, up), right side, mirrored below
CHEEK = [([(17, 47, -6), (10, 48, -12), (17, 47, -12)], 155, (0, 1, 0)),
         ([(17, 47, -6), (17, 47, -12), (17, 29, -12), (17, 28, -6)], 155, (1, 0, 0)),
         ([(10, 48, -12), (17, 47, -12), (17, 29, -12), (13, 29, -13)], 153, (0, 0, -1)),
         ([(17, 28, -6), (17, 29, -12), (13, 29, -13), (14, 28, -6)], 155, (0, -1, 0))]
CHEEK += [([(-15, 47, -6), (-16, 47, -6), (-16, 47, -12), (-9, 48, -12)], 155, (0, 1, 0)),   # left: body is
          ([(-16, 47, -6), (-16, 47, -12), (-16, 29, -12), (-16, 28, -6)], 155, (-1, 0, 0)),   # 1 off centre
          ([(-9, 48, -12), (-16, 47, -12), (-16, 29, -12), (-13, 29, -13)], 153, (0, 0, -1)),
          ([(-16, 28, -6), (-16, 29, -12), (-13, 29, -13), (-13, 28, -6)], 155, (0, -1, 0))]
# F35A_30 (Kuoyi): cheek cancelled, back to the original outer wall; CHEEK kept here, not used


# F35A_48 (Kuoyi: "compare with the F-35A top view: the intake position, and the body side curve in front of the
# intakes is missing"; overlay of F35A_47 on his plan view): the forebody side (|x| 5..6) stays straight from fwd 75
# back to the intakes, the reference widens it to ~8 by fwd 55; the intake lips sit 2 further forward and out
# (reference lip apex fwd 55.5, x 14.5).  (x, fwd) offsets on the final main-LOD points
FORE_W = {66: 1, 64: 1, 63: 1, 58: 2, 56: 2, 55: 2}        # fwd -> outward offset of the side points
# F35A_49 (Kuoyi: the F-35A 3-view is the reference; "align the intake inner edge too, mind see-through"): lip apex
# (15, 48.5) in the 3-view (F35A_48 had it at 56 after the other plan view), the inner edge runs from the lip back
# to the body side at (10.5, 44): the intake's top-inner corners move out and back onto that edge
LIP48 = {(12, 54, -3): (15, 49, -3), (-11, 54, -3): (-14, 49, -3),
         (6, 50, 1): (9, 48, 1), (6, 47, 2): (10, 45, 2), (-5, 50, 2): (-8, 48, 2), (-5, 47, 3): (-9, 45, 3)}
A48 = True
# F35A_49: the right side's widened bottom point (8, 58, -12) stands out of the belly face (6, 50, -13) .. (7, 66, -11):
# close that sliver (see-through from below-front right)
HOLES48 = [([(6, 50, -13), (8, 58, -12), (7, 66, -11)], 155, (1, 0, -1))]


# F35A_49 fins after the 3-view (side: root LE fwd -22, TE -47 at the body, tip chord -42..-56.5; front: tip x ~21):
# Kuoyi's fin height (tip up 17, F35A_40) kept, the tip chord is the 3-view's at that height (-39..-55), tip x 21 (front view ~22: 28 deg cant).
# A canted fin can only sit on a straight crease with the faces on each side wholly inboard / outboard of its plane
# (else the painter's tree has no order for them): the root runs at x 11 / -10, up -2, fwd -20 .. -46 on the back's
# shoulder crease (raised from -4 / -5 to -2 at fwd -26 / -37, CREASE49) and the boom ridge behind it.
# Old final points -> new (x, fwd, up); the left side 1 inboard as the rest of the body
FIN49 = {(12, -38, -2): (11, -20, -2), (12, -58, -2): (11, -46, -2), (19, -62, 17): (21, -39, 17), (19, -70, 17): (21, -55, 17),
         (-10, -38, -2): (-10, -20, -2), (-10, -58, -2): (-10, -46, -2), (-17, -62, 17): (-20, -39, 17),
         (-17, -70, 17): (-20, -55, 17)}
CREASE49 = {(11, -4, -26): (11, -2, -26), (11, -5, -37): (11, -2, -37),       # back rows, (x, up, fwd)
            (-10, -4, -26): (-10, -2, -26), (-10, -5, -37): (-10, -2, -37)}
# the left boom fairing's apex was 1 higher than the right's (11, -2, -38): level with the left fin root
APEX49 = {(-10, -38, -1): (-10, -38, -2)}
# F35A_49 nozzle: the 3-view's exit is at fwd ~-50 (top view -50.5, side -49): the exit ring (|x| <= 5 at fwd -57)
# moves up to -50, the front ring (deck end -49, belly end -41) stays
NOZ49 = -50


def fore48(x, fwd, up):
    if not A48: return x, fwd, up
    p = _fore48(x, fwd, up); p = SH49.get(p, p)
    if CHINE: p = NOSE61.get(p, p)
    p = KUOYI53.get(p, p)
    return C_MAP.get(p, p)


# F35A_53 (Kuoyi 2026-12-06: drew the nose chine line himself on F35A_50, right side; "fill the holes, make the left
# side symmetric"): his right-side moves, mirrored about the centre line x 0.5 for the left (x -> 1 - x).  The chine
# runs (8, 71, -4) -> (7, 79, -4) -> tip; the chin narrows to (4, 66, -11).  His left-only point (-5, 72, -1) -> up -3.
_K53R = {(6, 71, -1): (8, 71, -4), (6, 71, -9): (8, 71, -4), (6, 79, -6): (7, 79, -4), (7, 66, -11): (4, 66, -11),
         (4, 87, -8): (2, 87, -8)}
KUOYI53 = dict(_K53R)
KUOYI53.update({(1 - k[0],) + k[1:]: (1 - v[0],) + v[1:] for k, v in _K53R.items()})
KUOYI53[(-5, 72, -1)] = (-5, 72, -3)
# F35A_55 (Kuoyi's next hand edit on _54): chin side (8, 58, -12) in to x 5 (mirrored), left tip ring (-3, 87, -5) in
_K55 = {(8, 58, -12): (5, 58, -12), (-7, 58, -12): (-4, 58, -12), (-3, 87, -5): (-2, 87, -5)}
KUOYI53.update(_K55)
# F35A_58 (Kuoyi's next hand edit on _57): the intake-lip top corners (+-14/15, 49, -3) forward to fwd 51, and the
# left nose points (-4, 79, -4) -> (-4, 81, -3), (-5, 72, -3) -> (-6, 73, -3) (the right side has no such points)
_K58 = {(15, 49, -3): (15, 51, -3), (-14, 49, -3): (-14, 51, -3), (-4, 79, -4): (-4, 81, -3), (-5, 72, -3): (-6, 73, -3)}
# F35A_60 (Kuoyi's next hand edit on _59): left nose ring at fwd 87 widened, (-2, 87, -5) and (-3, 87, -4) merge
_K60 = {(-1, 87, -8): (-2, 87, -8), (-2, 87, -5): (-4, 87, -4), (-3, 87, -4): (-4, 87, -4)}
# F35A_62 (Kuoyi): left chine points out by 1 (x -7 -> -8 at fwd 71, -6 -> -7 at fwd 79)
_K62 = {(-7, 71, -4): (-8, 71, -4), (-6, 79, -4): (-7, 79, -4)}
for _K in (_K58, _K60, _K62):
    for _a, _b in _K.items():
        for _k, _v in list(KUOYI53.items()):
            if _v == _a: KUOYI53[_k] = _b
        KUOYI53.setdefault(_a, _b)
NOSE_FLAT = False     # F35A_57 (Kuoyi: "without texture it is ugly, put the texture back")


def _area(P):
    import numpy as np
    P = [np.array(q, float) for q in P]
    return float(np.linalg.norm(sum(np.cross(P[i], P[(i + 1) % len(P)]) for i in range(len(P))))) / 2


# F35A_51 / F35C_7 (Kuoyi 2026-12-06, with photos: "the F-35 nose has a clear line along each side, like F22.SH's
# nose; the last F35A / F35C noses are conventional, make them F-22 style"): a chined nose.  The Yak radome and the
# nose sides ahead of the windscreen base / chin (ring CHINE_RING) are dropped (face_hook0) and rebuilt by
# f35_nose.py as a few long panels: the ring, one mid ring at fwd 84 and the tip; the section is a chine section
# (rounded top, sharp chine = widest point, lower flank sloping in to a flat bottom).  The chine runs tip (1, 95, -6)
# -> (4, 84, -4) -> (6, 71, -1) and on along the existing edge to (9, 48, -1) at the intake top.  On the ring the
# points above and below the chine move in by 1 so the chine is the widest point there too.
CHINE = False         # F35A_53: Kuoyi drew the chine himself on the A50 nose (KUOYI53); f35_nose.py kept for reference
NOSE61 = {(6, 70, 1): (5, 70, 1), (-5, 70, 1): (-4, 70, 1), (6, 71, -9): (5, 71, -9), (-5, 71, -9): (-4, 71, -9),
          (7, 66, -11): (6, 66, -11), (-6, 66, -11): (-5, 66, -11)}


# F35A_50 (Kuoyi on _49: "top and side are great, but the front outline is wrong, the canopy does not stand up and is
# not in the right place"): in the 3-view front the canopy is a narrow bubble (up 7 at the centre, 5.6 at 3.5 out,
# 2.5 at 6 out) on low shoulders (1.3 at 8 out, 0.3 at 10 out); the model's forebody fell in one straight slope from
# the canopy rail (+-3.5, up 6) to the intake tops / forebody sides (+-8..10, up 2..3).  Those outer points go down 2.
SH49 = {(8, 55, 3): (8, 55, 1), (8, 55, 2): (8, 55, 0), (9, 48, 1): (9, 48, -1), (10, 45, 2): (10, 45, 0),
        (-7, 55, 3): (-7, 55, 1), (-8, 48, 2): (-8, 48, 0), (-9, 45, 3): (-9, 45, 1)}
# and the canopy rail (+-3.5, up 6, fwd 45 / 54) and the glass's lower corners (fwd 62, up 5) become a sill at
# +-5.5, up 3 (the 3-view's glass reaches +-4.6 down to ~up 1): the bubble's sides run steeply from its top
# (up 7, x -2..3) to the sill, then the shoulders fall gently to the sides
SH49.update({(4, 45, 6): (6, 45, 3), (4, 54, 6): (6, 54, 3), (-2, 45, 6): (-5, 45, 3), (-3, 54, 6): (-5, 54, 3),
             (4, 62, 5): (5, 62, 3), (-3, 62, 5): (-4, 62, 3)})


def _fore48(x, fwd, up):
    if (x, fwd, up) in LIP48: return LIP48[(x, fwd, up)]
    if (x, fwd, up) in FIN49: return FIN49[(x, fwd, up)]
    if (x, fwd, up) in APEX49: return APEX49[(x, fwd, up)]
    if fwd == -57 and abs(x) <= 5: return x, NOZ49, up
    if 5 <= abs(x) <= 6 and fwd in FORE_W: x += FORE_W[fwd] * (1 if x > 0 else -1)
    return x, fwd, up


def main_override(x, fwd, up):
    for D in (KUOYI10, KUOYI12, KUOYI18, KUOYI20, NOZ24):
        if (x, fwd, up) in D: x, fwd, up = D[(x, fwd, up)]
    return fore48(x, fwd, up)


def warp_buf(c, o):
    V = vbuf(c, o); moved = set()
    for i, v in V.items():
        r = warp_v(*v)
        nx, nu = r[0], r[1]; nf = r[2] if len(r) > 2 else v[1]
        if o == MAIN: nx, nf, nu = main_override(nx, nf, nu)
        if WMAP is not None and nu <= 2: nx, nf = WMAP(nx, nf)     # F35C: not the fins
        if (nx, nu, nf) != (v[0], v[2], v[1]): v[0], v[2], v[1] = nx, nu, nf; moved.add(i)
    put_vbuf(c, o, V)
    return moved


def refresh_f6(c, o, lo, hi, moved):
    """F6 normals of moved vertices = mean of the (renormalled) normals of the faces using them, CODE lo..hi."""
    acc = {i: [0, 0, 0] for i in moved}
    n = struct.unpack_from('<H', c, o + 2)[0]
    for p in range(lo, hi):
        if c[p] != 0xFC: continue
        F = parse_face(c, p)
        if not F or not all(i in range(n + 1000) for i in F['idx']): continue
        if not any(i in acc for i in F['idx']): continue
        nrm = struct.unpack_from('<3h', c, p + 5)
        for i in F['idx']:
            if i in acc:
                for j in range(3): acc[i][j] += nrm[j]
    rec = f6_records(c, o)
    for i, a in acc.items():
        L = sum(v * v for v in a) ** 0.5
        if not L: continue
        for p in rec.get(i, []): struct.pack_into('<3b', c, p + 4, *[round(v / L * 127) for v in a])


def face_rec(P, idx, col, fl=0x661):
    """P in (x, up, fwd)."""
    nrm, pt = normal_point([(p[0], p[2], p[1]) for p in P], fl)
    b = struct.pack('<BHH', 0xFC, fl, col) + struct.pack('<hhh', *nrm)
    b += struct.pack('<bbb' if fl & 0x200 else '<hhh', *pt)
    return b + bytes([len(idx)]) + b''.join(struct.pack('<H', i) for i in idx) if fl & 0x400 else \
        b + bytes([len(idx)]) + bytes(idx)


def oriented(V, idx, cen):
    """FA: sum P x P in (x, y=fwd, z=up) points inward.  V in (x, up, fwd)."""
    P = [(V[i][0], V[i][2], V[i][1]) for i in idx]; n = [0, 0, 0]
    for k in range(len(P)):
        p, q = P[k], P[(k + 1) % len(P)]
        n[0] += p[1]*q[2]-p[2]*q[1]; n[1] += p[2]*q[0]-p[0]*q[2]; n[2] += p[0]*q[1]-p[1]*q[0]
    fc = [sum(p[j] for p in P) / len(P) for j in range(3)]
    cc = (cen[0], cen[2], cen[1])
    if sum(n[j] * (fc[j] - cc[j]) for j in range(3)) > 0: idx = idx[::-1]
    return idx


def eots():
    """Faceted EOTS pod under the chin.  Vertices (x, up, fwd).  Returns (verts, faces[(idx, col)])."""
    V = []
    def a(x, u, f): V.append((x, u, f)); return len(V) - 1
    # back ramp point on the chin, body box, front window facets
    R = a(0, -10, 65)
    B = [a(-2, -10, 67), a(3, -10, 67), a(2, -12, 68), a(-1, -13, 68)]   # (2,-12,68): Kuoyi F35A_12      # back ring
    F = [a(-2, -10, 74), a(3, -10, 74), a(2, -13, 73), a(-1, -13, 73)]      # front ring
    T = a(0, -12, 76)                                                       # window apex (forward, low)
    BODY, GLASS, GLASS2 = 156, 88, 92
    faces = [([R, B[1], B[2]], BODY), ([R, B[2], B[3]], BODY), ([R, B[3], B[0]], BODY),
             ([B[1], F[1], F[2], B[2]], BODY), ([B[2], F[2], F[3], B[3]], BODY), ([B[3], F[3], F[0], B[0]], BODY),
             ([F[0], F[1], T], GLASS), ([F[1], F[2], T], GLASS2), ([F[2], F[3], T], GLASS), ([F[3], F[0], T], GLASS2)]
    cen = [sum(v[j] for v in V) / len(V) for j in range(3)]
    return V, [(oriented(V, idx, cen), col) for idx, col in faces]


def edge_x(poly, f):
    """x of a side outline at fwd f (linear between outline points)."""
    for a, b in zip(poly, poly[1:]):
        if min(a[2], b[2]) <= f <= max(a[2], b[2]):
            if a[2] == b[2]: return a[0]
            t = (f - a[2]) / (b[2] - a[2]); return a[0] + t * (b[0] - a[0])
    raise ValueError(f)


# ---- F35A_5 back + wing-body blend (Kuoyi 2026-11-29, 3-view): few big faces (texture later)
ROWS = [47, 28, 20, 9, -9, -26, -37, -49]
CREST = {28: 5.0, 20: 4.7, 9: 4.3, -9: 3.7, -26: 3.2, -37: 3.0, -49: 3.0}   # high just behind the cockpit
# blend edge on the wing plane (up -6) per row; None = the old outline vertex (no blend)
EDGE_R = {47: None, 28: 18, 20: 18, 9: 18, -9: 18, -26: 14, -37: None, -49: None}     # 9/-9: 20 -> 18 (Kuoyi, F35A_10)
EDGE_L = {47: None, 28: -17, 20: -17, 9: -18, -9: -18, -26: -13, -37: None, -49: None}
# F35A_9: height of the blend edge per row (wing root -2; at -26, behind the wing root, -3 instead of the old -6 corner)
EDGE_UP = {28: -2, 20: -2, 9: -2, -9: -2, -26: -3}
COLS = [0, 0.14, 0.36, 0.64, 0.86, 1]
ROOT_UP = -2            # F35A_8: wing top at the hill edge (thick root); the wing bottom stays at -6
WING_PROFILE = [(18, -2), (30, -5), (41, -5), (52, -6)]    # F35A_12: x 30 at -5    # F35A_9: wing top height by |x| (right-side x)
WMAP = None             # F35C: plan-view wing map (x, fwd) -> (x, fwd), set by f35c.py (identity for |x| <= 18)


def wmap3(p):
    """(x, up, fwd) point through WMAP (unchanged when there is none)"""
    if WMAP is None: return p
    x, f = WMAP(p[0], p[2]); return (x, p[1], f)
WING_REDRAW = {}
WING_TOP = (0x350F, 0x3582, 0x35A9, 0x391A, 0x398D)      # inner wing top faces, rebuilt around the blend


# F35A_10 (Kuoyi: "like the SR-71's back, half a cylinder flowing smoothly into the wing"): each row = a round
# core (half cylinder of radius CORE_R about the crest) and a concave fillet from its side down to the blend edge,
# tangent to the wing.  8 points per row: edge, fillet, core side, core top | core top, core side, fillet, edge
CORE_R = {28: 6.5, 20: 6.5, 9: 6.5, -9: 6.0, -26: 5.5, -37: 5.0, -49: 4.0}


# F35A_17 (Kuoyi on _16: "the back has an obvious flat plane; make the centre the top, one line, then go down
# gently as a hill"): ridge line on the centreline at RIDGE[f], each side falls as (1-t)^2 (1 + 1.4 t) of the
# ridge-to-edge drop (t = 0 at the ridge, 1 at the blend edge): a crease on top, convex flanks, tangent to the wing
RIDGE = {28: 5, 20: 5, 9: 4, -9: 4, -26: 3, -37: 3, -49: 3}   # F35A_18: Kuoyi lowered the ridge by 1
RIDGE_T = (0.24, 0.5, 0.76)
RIDGE_FLANK = {28: 6, 20: 6, 9: 5, -9: 5, -26: 4, -37: 4, -49: 3}
RIDGE_X = 1                          # the centreline (canopy peak (1, 7, 44); the body runs x -13..14)


def back_row(L, R, f):
    L, R = HUMP12.get(L, L), HUMP12.get(R, R)
    xc = RIDGE_X; H = RIDGE_FLANK[f]        # flanks as on F35A_17; Kuoyi lowered only the ridge point
    def half(E, sg):
        w = abs(E[0] - xc); out = []
        for t in RIDGE_T[::-1]:
            g = (1 - t) ** 2 * (1 + 1.4 * t)
            out.append((round(xc + sg * t * w), round(E[1] + (H - E[1]) * g), f))
        return out
    row = [L] + half(L, -1) + [(xc, RIDGE[f], f)] + half(R, 1)[::-1] + [R]
    out = []
    for p in row:
        if not out or p != out[-1]: out.append(p)
    return out


def back_row_f35a11(L, R, f):
    cx = (L[0] + R[0]) / 2
    def half(E, sg):
        w = abs(E[0] - cx); r = min(CORE_R[f], 0.6 * w); b = CREST[f] - r
        x1, x2 = 0.4 * r, 0.87 * r
        u1, u2 = b + (r * r - x1 * x1) ** 0.5, b + (r * r - x2 * x2) ** 0.5
        xf = x2 + 0.45 * (w - x2)
        uf = max(E[1], u2 + 0.45 * (E[1] - u2) - 0.22 * (u2 - E[1]))      # below the chord: concave
        return [(round(cx + sg * x), round(u), f) for x, u in ((xf, uf), (x2, u2), (x1, u1))]
    row = [L] + half(L, -1) + half(R, 1)[::-1] + [R]
    out = []
    for p in row:
        if not out or p != out[-1]: out.append(p)
    return out


def _smooth(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def poly_dir(P):
    """Newell sum of P (x, up, fwd) in FA's (x, fwd, up) frame; its up component < 0 = face looks up."""
    Q = [(p[0], p[2], p[1]) for p in P]; n = [0, 0, 0]
    for k in range(len(Q)):
        p, q = Q[k], Q[(k + 1) % len(Q)]
        n[0] += p[1]*q[2]-p[2]*q[1]; n[1] += p[2]*q[0]-p[0]*q[2]; n[2] += p[0]*q[1]-p[1]*q[0]
    return n


# ---- F35A_6 back texture (Kuoyi 2026-11-29 "機背要有紋理"): plan-view panel texture in new PIC rows
TEX_S = 1.5                          # pixels per SH unit
TEX_X, TEX_F = (-57, 57), (-70, 50)  # x and fwd range covered (F35A_9: the whole wing; F35A_19: + tailplanes)
TEX_CX = 0.5                         # body centre of the plan pattern
FIN_U0, FIN_F, FIN_UP, FIN_S = 176, (-56, -18), (-3, 24), 2.0   # F35A_49: fins moved forward (was (-71, -36), (-3, 24))
EDGE_PX = 159                        # near-black edge lines
TEX_U0 = 0
BODY_PX, LINE_PX, DARK_PX = 156, 157, 158
TEX_V0 = None                        # first new PIC row (set by grow_pic)


def face_hook(F):
    G = face_hook0(F)
    if G is not None: G = drop_repeats(G)
    return split_twisted(level_wing(G)) if G is not None else None


def drop_repeats(F):
    """F35A_53: Kuoyi's nose edit merges corners ((6,71,-1) and (6,71,-9) -> (8,71,-4)); drop the repeated corner,
    and the face when fewer than 3 corners or no area is left."""
    import numpy as np
    keep = [i for i in range(len(F['P'])) if tuple(F['P'][i]) != tuple(F['P'][i - 1])]
    if len(keep) == len(F['P']): return F
    if len(keep) < 3: return None
    P = np.array([F['P'][i] for i in keep], float)
    n = sum(np.cross(P[i], P[(i + 1) % len(P)]) for i in range(len(P)))
    if np.linalg.norm(n) < 0.5: return None
    return dict(F, idx=[F['idx'][i] for i in keep], P=[F['P'][i] for i in keep],
                uv=[F['uv'][i] for i in keep] if F['uv'] else F['uv'], ptb=b'')


def level_wing(F):
    """F35A_39 (Kuoyi: two darker patches on the left wing top, it should be one colour like the right wing): the
    main wing top panels lean 3-5 deg outboard (anhedral), so FA's lighting makes the panels on the side away from
    the sun darker than their neighbours.  Wing top faces (|x| >= 13, up -7..-3, within 8 deg of level) get a
    level stored normal, so every panel of both wings shades the same."""
    if not F['nrm'] or not F['fl'] & 0x20: return F
    nx, nu, nf = F['nrm']
    P = F['P']
    if nu < 0.99 * 32767 or (nx, nu, nf) == (0, 32767, 0): return F
    if min(abs(q[0]) for q in P) < 13 or not all(-7 <= q[2] <= -3 for q in P) or not all(-40 <= q[1] <= 20 for q in P):
        return F
    return dict(F, nrm=(0, 32767, 0))


TWIST_DEV = 0.5


def split_twisted(F):
    """F35A_37 (Kuoyi: "holes on both sides of the intakes, two on the right, one on the left"): FA fills a face
    from its projected corners as one convex polygon.  The Yak's outer intake side panels are 5-corner faces bent
    up to 3 ft out of plane (warp + fatten moved their corners), and the right cheek in front of the intake is a
    flat but concave 6-corner face; from the front quarter they fold over themselves and part is not filled, so
    the ground shows through.  Such faces (more than TWIST_DEV out of plane, or concave in their plane) become flat
    triangles by ear clipping (same corners, UVs and colour; each its own normal, facing the same way)."""
    import numpy as np
    P = np.array(F['P'], float)
    if len(P) < 4 or not F['nrm']: return F
    m = P.mean(0); _, _, vt = np.linalg.svd(P - m)
    q = [((v - m) @ vt[0], (v - m) @ vt[1]) for v in P]
    cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
    turns = {cr(q[i], q[(i + 1) % len(q)], q[(i + 2) % len(q)]) > 0 for i in range(len(q))
             if abs(cr(q[i], q[(i + 1) % len(q)], q[(i + 2) % len(q)])) > 1e-6}
    if np.abs((P - m) @ vt[2]).max() <= TWIST_DEV and len(turns) <= 1: return F
    area = sum(cr((0, 0), q[i], q[(i + 1) % len(q)]) for i in range(len(q)))
    left = list(range(len(q))); tris = []
    while len(left) > 3:
        for j in range(len(left)):
            a, b, c = left[j - 1], left[j], left[(j + 1) % len(left)]
            if cr(q[a], q[b], q[c]) * area <= 0: continue                     # reflex corner
            if any(k not in (a, b, c) and cr(q[a], q[b], q[k]) * area > 0 and cr(q[b], q[c], q[k]) * area > 0
                   and cr(q[c], q[a], q[k]) * area > 0 for k in left): continue
            tris.append([a, b, c]); left.pop(j); break
        else: raise RuntimeError('ear clipping failed')
    tris.append(left)
    old = F['nrm']; out = []
    for ix in tris:
        tri = [F['P'][i] for i in ix]
        nrm, _ = normal_point(tri, F['fl'])
        if sum(a * b for a, b in zip(nrm, old)) < 0: nrm = [-v for v in nrm]
        out.append(dict(F, idx=[F['idx'][i] for i in ix], P=tri, uv=[F['uv'][i] for i in ix] if F['uv'] else F['uv'],
                        nrm=tuple(nrm), ptb=b''))
    return out


def face_hook0(F):
    """F35A_19 texture pass over the main-LOD faces (file frame x, fwd, up): drop the wing roundel decals (Kuoyi:
    "the strange texture on the left wing"), give the tailplane tops the plan-view texture and the fins the
    side-view one (edge lines)"""
    P = F['P']; xs = [p[0] for p in P]; fs = [p[1] for p in P]; us = [p[2] for p in P]; col = F['col'] & 0xFF
    if F['fl'] & 4 and col == 0 and min(abs(x) for x in xs) >= 29 and max(us) <= -4: return None
    # F35A_24 (Kuoyi: "the tail badge is garbage"): the Yak fin badge decals no longer sit on the reshaped fins
    if F['fl'] & 4 and col == 0 and min(fs) <= -36 and 10 <= min(abs(x) for x in xs) and max(abs(x) for x in xs) <= 20 \
            and min(us) >= -1: return None
    # F35A_25 (Kuoyi: "the badge on the nose is garbage too"): the Yak's nose-side decal (left side, x -6)
    if F['fl'] & 4 and col == 0 and max(xs) - min(xs) <= 1 and min(abs(x) for x in xs) >= 5 and min(fs) >= 60 and max(us) <= 0: return None
    if CHINE and A48 and col != 0:
        import f35_nose
        if f35_nose.dropped(F): return None
    if col == 0 or not F['nrm']: return F
    # F35A_56 (Kuoyi on _55: "strange texture on the right of the nose"): the Yak nose-side texture is stretched by
    # the chine moves; the nose ahead of the intakes (a corner at fwd >= 66, nothing above the windscreen base) is
    # plain lit colour 155 with flat shading, so the chine shows as a crisp edge
    if NOSE_FLAT and A48 and col in (153, 155) and max(fs) >= 66 and max(us) <= 2:
        return dict(F, fl=(F['fl'] & 0x600) | 0x61, col=(F['col'] & ~0xFF) | 155, uv=None)
    nx, nu, nf = F['nrm']
    if max(fs) <= -40 and all(u == -6 for u in us) and min(abs(x) for x in xs) >= 12 and nu > 0.9 * 32767:
        return dict(F, fl=(F['fl'] | 4) & ~0x100, uv=[tex_uv(x, f) for x, f, u in P])
    if max(fs) <= -15 and max(us) >= 15 and abs(nx) > 0.8 * 32767:
        return dict(F, fl=(F['fl'] | 4) & ~0x100, uv=[fin_uv(f, u) for x, f, u in P])
    return F


def fin_uv(fwd, up):
    return (int(round(FIN_U0 + (fwd - FIN_F[0]) * FIN_S)), int(round(TEX_V0 + (FIN_UP[1] - up) * FIN_S)))


def tex_uv(x, fwd):
    return (int(round(TEX_U0 + (x - TEX_X[0]) * TEX_S)), int(round(TEX_V0 + (TEX_F[1] - fwd) * TEX_S)))


# F35A_28 (Kuoyi: "the nozzle needs the F-14/F-18 nozzle texture, not black"): the exit face (UV u 207..238,
# v 2..34) gets the F-14's glowing nozzle disc.  (F35A_28 also repainted the intake mouth; F35A_29, Kuoyi: back to
# the original texture, the outer frame is made solid instead, see CHEEK)
NOZ_TEX = (207, 2, 239, 35)            # u0, v0, u1, v1 of the exit disc in _F35A.PIC
F14_GLOW = (46, 27, 80, 61)            # the F-14 nozzle disc in _F14.PIC


def nozzle_intake_texture(pb):
    import numpy as np
    T = pic_rows(pb)
    G = pic_rows(bytearray(open(os.path.join(HERE, '..', '..', '..', 'PIC', '_F14.PIC'), 'rb').read()))
    g = G[F14_GLOW[1]:F14_GLOW[3], F14_GLOW[0]:F14_GLOW[2]]
    u0, v0, u1, v1 = NOZ_TEX; W, H = u1 - u0, v1 - v0
    T[v0:v1, u0:u1] = g[(np.arange(H) * g.shape[0] // H)[:, None], (np.arange(W) * g.shape[1] // W)[None, :]]
    write_pic(pb, T)


SLOPE_NX = (0.45, 0.85)               # F35A_38: |nx| range (of the unit stored normal) of the dark back slopes
SLOPE_XMAX = 18                        # F35A_42: |x| limit (was 16, missed the right strip face (6,47,2)(17,47,-6)(14,28,-3))
SLOPE_STEP = 1                         # palette steps lighter (156 body -> 155, lines 157 -> 156, ...)


# F35A_60/62 (Kuoyi painted _F35A_62.PIC himself: canopy-top reflection strips): his texels (row v from the top, u, index)
PIC60 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'f35a_pic62.json')


def pic_patch(pb, path):
    import json
    if not os.path.exists(path): return
    T = pic_rows(pb)
    for v, u, k in json.load(open(path)): T[v, u] = k
    write_pic(pb, T)


def lighten_slopes(pb, els):
    """F35A_38 (Kuoyi: seen from above, the two strips each side of the spine, between the spine and the intake
    tops, are darker grey than the rest of the back; make them the same light grey).  It is FA's lighting: those
    faces slope about 40 deg outward, so with flag 0x20 they come out darker than the level spine.  Their stored
    normals also do the back-face culling and the painter order, so instead the back texture is made lighter
    under exactly those faces: every textured back face (plan-view UV) whose normal leans SLOPE_NX sideways and
    up gets its texels SLOPE_STEP palette steps lighter (grey ramp 155..159; the near-black edges 159 stay)."""
    import numpy as np
    from PIL import Image, ImageDraw
    T = pic_rows(pb); M = Image.new('L', (T.shape[1], T.shape[0]), 0); dr = ImageDraw.Draw(M); n = 0
    for f in els:
        F = f.col
        if not (F['fl'] & 4 and F.get('uvmap') and F.get('nrm')): continue
        nx, nu, nf = (v / 32767 for v in F['nrm'])
        P = np.array(F['P'], float)                       # (x, fwd, up)
        if not (SLOPE_NX[0] <= abs(nx) <= SLOPE_NX[1] and nu > 0.4 and P[:, 1].min() >= -40 and P[:, 1].max() <= 50
                and np.abs(P[:, 0]).max() <= SLOPE_XMAX): continue
        uv = list(F['uvmap'].values())
        if min(v for u, v in uv) < TEX_V0: continue        # not the back texture
        dr.polygon([tuple(q) for q in uv], fill=255); n += 1
    m = np.array(M) > 0
    for k in (156, 157, 158):
        T[m & (T == k)] = k - SLOPE_STEP if k - SLOPE_STEP >= 155 else 155
    write_pic(pb, T)
    print(f'slopes: {n} faces, {int(m.sum())} texels lighter')


def pic_rows(pb):
    import numpy as np
    w, h = struct.unpack_from('<II', pb, 2); rt = struct.unpack_from('<I', pb, 0x22)[0]
    rows = [struct.unpack_from('<I', pb, rt + 4 * r)[0] for r in range(h)]
    return np.array([np.frombuffer(bytes(pb[rows[h - 1 - v]:rows[h - 1 - v] + w]), np.uint8) for v in range(h)])


def write_pic(pb, T):
    """Rewrite pb in place: header 0x40, rows bottom-up, row table, palette (layout of the stock PICs)."""
    h, w = T.shape
    pal_off, pal_sz = struct.unpack_from('<II', pb, 18)
    pal = bytes(pb[pal_off:pal_off + pal_sz]) if pal_sz else b''
    hd = bytearray(pb[:0x40]); po = 0x40; ps = w * h; rt = po + ps
    struct.pack_into('<HIIIIII', hd, 0, 0, w, h, po, ps, rt + 4 * h if pal else 0, len(pal))
    struct.pack_into('<I', hd, 30, 10 * (h + 1))
    struct.pack_into('<II', hd, 0x22, rt, 4 * h)
    body = b''.join(T[h - 1 - r].tobytes() for r in range(h))
    table = b''.join(struct.pack('<I', po + r * w) for r in range(h))
    pb[:] = bytes(hd) + body + table + pal


def back_texture(pb):
    """Append rows to the PIC and paint the F-35 back (plan view, x -32..32, fwd 50..-62): body grey with panel
    lines after the top-view references (spine, chine line along the blend edge, the hexagon access panels)."""
    global TEX_V0
    import numpy as np
    from PIL import Image, ImageDraw
    T = pic_rows(pb); h, w = T.shape
    W = int((TEX_X[1] - TEX_X[0]) * TEX_S) + 2; H = int((TEX_F[1] - TEX_F[0]) * TEX_S) + 2
    TEX_V0 = h
    W = FIN_U0 - TEX_U0 + int((FIN_F[1] - FIN_F[0]) * FIN_S) + 2
    im = Image.new('L', (W, H), BODY_PX); dr = ImageDraw.Draw(im)
    def P(x, f): return ((x - TEX_X[0]) * TEX_S, (TEX_F[1] - f) * TEX_S)
    def line(pts, k=LINE_PX): dr.line([P(*q) for q in pts], fill=k)
    # F35A_19 (Kuoyi on _18: "align the back texture with the reference top view; give the wing texture too, black
    # lines along the wing leading and trailing edges and on the tails, so it is not so plain").  The pattern is
    # mirrored about the body centre x = TEX_CX (the body runs -13..14) and placed on this model's wing / deck
    # (the reference's features mapped from its wing root and trailing-edge root onto ours)
    C = TEX_CX
    def ln(pts, k=LINE_PX, wd=1): dr.line([P(C + x, f) for x, f in pts], fill=k, width=wd)
    def hexa(cx, fc, hw, hh, k=LINE_PX):
        ln([(cx - hw, fc), (cx - hw / 2, fc + hh), (cx + hw / 2, fc + hh), (cx + hw, fc), (cx + hw / 2, fc - hh),
            (cx - hw / 2, fc - hh), (cx - hw, fc)], k)
    def inset(pts, d):
        """polyline (x, fwd) moved d units to its right-hand side (inside for the edges listed below)"""
        out = []
        for k, (x, f) in enumerate(pts):
            ns = []
            for a, b in ((pts[k - 1], pts[k]) if k else (None, None), (pts[k], pts[k + 1]) if k + 1 < len(pts) else (None, None)):
                if a is None: continue
                dx, df = b[0] - a[0], b[1] - a[1]; L = (dx * dx + df * df) ** 0.5
                ns.append((df / L, -dx / L))
            nx, nf = sum(n[0] for n in ns) / len(ns), sum(n[1] for n in ns) / len(ns); L = (nx * nx + nf * nf) ** 0.5
            out.append((x + d * nx / L, f + d * nf / L))
        return out
    for sx in (1, -1):
        m = lambda pts: [(sx * x, f) for x, f in pts]
        # wing: black band just inside the leading and trailing edges, a thin panel line further in
        le = [(16, 38), (18, 28), (30, 7), (41, -1), (52, -9), (55, -11)]
        te = [(55, -25), (41, -29), (30, -32)]
        tip = [(55, -13), (55, -23)]
        if WMAP is not None: le, te, tip = ([WMAP(*q) for q in L] for L in (le, te, tip))
        for edge, sg in ((le, 1), (te, 1)):
            e = m(edge); s_ = sg * sx
            ln(inset(e, s_ * 1.0), EDGE_PX, 2); ln(inset(e, s_ * 3.5), LINE_PX)
        ln(m(tip), EDGE_PX, 2)                                                       # tip
        # tailplanes (plan view)
        (sxl, sfl), (sxt, sft) = STAB_TIP or ((38, -50), (38, -62))                # F35C: bigger tailplanes
        tl = [(13, -41), (sxl, sfl)]; tt = [(sxt, sft), (13.5, -67.5)]
        ln(inset(m(tl), sx * 1.0), EDGE_PX, 2); ln(inset(m(tt), sx * 1.0), EDGE_PX, 2)
        ln(inset(m(tl), sx * 3.0), LINE_PX); ln(m([(sxl, sfl), (sxt, sft)]), EDGE_PX, 2)
        # hexagon access panels: two columns of four on the aft deck, a pentagon on each LERX, one on each root
        for fc in (-8, -14.5, -21, -27.5): hexa(sx * 7.5, fc, 3.6, 3.0)
        ln(m([(16, 35), (18, 33), (18, 30.5), (14, 30.5), (14, 33), (16, 35)]))
        hexa(sx * 20, -15, 1.6, 2.6)
        # aft deck: stinger panel lines
        ln(m([(5, -37), (9, -52)])); ln(m([(11, -40), (12, -55)]), DARK_PX)
    # centre: a stack of hexagon panels behind the canopy (large, medium, small chevron)
    hexa(0, 30, 4.5, 3.2); hexa(0, 23.5, 3.5, 2.4); ln([(-2.5, 17), (0, 19.5), (2.5, 17), (0, 14.5), (-2.5, 17)])
    # engine bay doors across the aft deck
    ln([(-6, -37), (6, -37)]); ln([(-5, -46), (5, -46)])
    # fins: side view (fwd, up) beside the plan view, shared by both fins
    def FP(f, u): return (FIN_U0 - TEX_U0 + (f - FIN_F[0]) * FIN_S, (FIN_UP[1] - u) * FIN_S)
    t = FIN_TOP
    def fl(pts, k, wd=1): dr.line([FP(*q) for q in pts], fill=k, width=wd)
    if FIN_POLY:    # F35C: fin outline (fwd, up) root LE, tip LE, tip TE, root TE; edge band 1.2 inside, a panel line
        fin = FIN_POLY; cf = sum(q[0] for q in fin) / 4; cu = sum(q[1] for q in fin) / 4
        dr.polygon([FP(*q) for q in fin], fill=BODY_PX)
        def ins(q, d): L = ((q[0] - cf) ** 2 + (q[1] - cu) ** 2) ** 0.5; return (q[0] - (q[0] - cf) * d / L, q[1] - (q[1] - cu) * d / L)
        e = [ins(q, 1.6) for q in fin]
        fl(e[:3] + [e[3]], EDGE_PX, 2)
        fl([ins(fin[0], 4.5), ins(fin[1], 4.5)], LINE_PX)
    elif A48:     # F35A_49 fin (root -19 / -46 at up -6 / -4, tip -39 .. -55 at t): edge band inside LE / tip / TE
        fin = [(-20, -2), (-39, t), (-55, t), (-46, -2)]
        dr.polygon([FP(*q) for q in fin], fill=BODY_PX)
        fl([(-21.2, -1), (-39.6, t - 1.2)], EDGE_PX, 2); fl([(-39.4, t - 1.2), (-54, t - 1.2)], EDGE_PX, 2)
        fl([(-54.2, t - 1), (-45.6, -1)], EDGE_PX, 2); fl([(-24, -1), (-40.5, t - 3.7)], LINE_PX)
    else:
        fin = [(-38, -2), (-62, t), (-70, t), (-58, -2)]
        dr.polygon([FP(*q) for q in fin], fill=BODY_PX)
        fl([(-39.2, -1), (-62.4, t - 1.2)], EDGE_PX, 2); fl([(-62.2, t - 1.2), (-69, t - 1.2)], EDGE_PX, 2)
        fl([(-69.2, t - 1), (-58.8, -1)], EDGE_PX, 2); fl([(-42, -1), (-62.5, t - 3.7)], LINE_PX)
    A = np.full((H, w), 255, np.uint8); A[:, TEX_U0:TEX_U0 + W] = np.array(im)
    write_pic(pb, np.vstack([T, A]))
    print(f'back texture: {W}x{H} px at u {TEX_U0}, v {TEX_V0}; PIC {w}x{h + H}')


def add_hump(d, orig, textured=False):
    """Back + wing-body blend.  orig: main-LOD vertices before the mid-wing warp (used to find the old top faces
    and the outline vertices); every row runs from blend edge to blend edge, heights
    edge + (crest - edge) * (1 - smoothstep((|u| - 0.2) / 0.8)) (flat top, round shoulders, tangent to the wing)."""
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    faces = main_faces(c)
    MV = vbuf(c, MAIN)
    pos0 = {}
    for i, (x, f, u) in orig.items(): pos0.setdefault((x, u, f), i)
    posN = {}
    for i, (x, f, u) in MV.items(): posN.setdefault((x, u, f), i)
    top = []
    for f in faces:
        if c[f['o']] != 0xFC: continue
        P = [orig[i] for i in f['idx']]
        if all(p[2] >= 2 for p in P) and all(abs(p[0]) <= 14 for p in P) and all(-50 <= p[1] <= 47 for p in P):
            top.append(f)
    assert len(top) == 30, len(top)
    def W(p):
        r = warp_v(p[0], p[2], p[1]); f = r[2] if len(r) > 2 else p[2]
        x, f, u = main_override(r[0], f, r[1])
        return wmap3((x, u, f))
    share = {}                                     # final point -> existing vertex index
    def old(p0):
        q = W(p0); share[q] = pos0[p0]; return q
    G = []
    for f in ROWS:
        if f == 47:
            G.append([old(p) for p in FRONT]); continue
        xl0, xr0 = edge_x(LEFT, f), edge_x(RIGHT, f)
        if EDGE_L[f] is None: L = old((round(xl0), 3, f)) if (round(xl0), 3, f) in pos0 else None
        else: L = (EDGE_L[f], EDGE_UP[f], f)
        if EDGE_R[f] is None: R = old((round(xr0), 3, f)) if (round(xr0), 3, f) in pos0 else None
        else: R = (EDGE_R[f], EDGE_UP[f], f)
        assert L and R, f
        for p in (L, R):
            if p in posN and p not in share: share[p] = posN[p]
        G.append(back_row(L, R, f))
        if A48: G[-1] = [CREASE49.get(q, q) for q in G[-1]]
    polys = []
    def stitch(A, B):
        """triangles between two rows of different length (by x)"""
        i = j = 0; out = []
        while i < len(A) - 1 or j < len(B) - 1:
            if j == len(B) - 1 or (i < len(A) - 1 and A[i + 1][0] <= B[j + 1][0]): out.append([A[i], A[i + 1], B[j]]); i += 1
            else: out.append([A[i], B[j + 1], B[j]]); j += 1
        return out
    for r in range(len(G) - 1):
        A, B = G[r], G[r + 1]
        if len(A) != len(B): polys += stitch(A, B)
        else:
            for k in range(len(A) - 1):
                polys.append([A[k], A[k + 1], B[k + 1], B[k]])
        # outline corners skipped between the two rows (e.g. (14,3,-37) -> (11,3,-38))
        for poly, ka in ((LEFT, 0), (RIGHT, -1)):
            fa, fb = A[ka][2], B[ka][2]
            for q in poly:
                if fb < q[2] < fa and edge_x(poly, q[2]) == q[0]:
                    polys.append([A[ka], old(q), B[ka]])
    def clean(P):
        Q = []
        for p in P:
            if p not in Q: Q.append(p)
        return Q if len(Q) >= 3 else None
    polys = [q for q in map(clean, polys) if q]
    for P in polys:
        if poly_dir(P)[2] > 0: P.reverse()
    # F35A_9 wing (Kuoyi on _8: root -2, mid span -4, only the tip -6, no line or step between body and wing):
    # the whole wing top is a raised surface over the old flat sheet, which stays as the underside.  Heights: -2 at
    # the blend edge, -3 at x 30, -4 at x 41, -6 at the tip; closing faces along the leading and trailing edges, the
    # flap's outer side and hinge line, and the body side behind the root (the hill edge at -26 is now -3)
    wing = []; close = []; redraw = {}
    for s, xs in ((1, {14: 14, 18: 18, 20: 18, 30: 30, 41: 41, 52: 52, 55: 55}),
                  (-1, {14: -13, 18: -17, 20: -18, 30: -29, 41: -40, 52: -52, 55: -54})):
        X = lambda v: xs.get(v, v * s)
        RU = ROOT_UP
        u30, u41 = dict(WING_PROFILE)[30], dict(WING_PROFILE)[41]
        # F35A_20 (Kuoyi: "the leading edge should sweep back more, compare with the real plan view"): LE 4 further
        # aft (tip LE -11), tip trailing corner -25, TE point at x 41 -29 (see KUOYI20 for the underside)
        A_, B_, C_, D_ = (X(30), u30, 7), (X(41), u41, -1), (X(52), -6, -9), (X(55), -6, -11)
        E_, F_, G_, H_ = (X(55), -6, -25), (X(41), u41, -29), (X(30), u30, -32), (X(30), u30, -21)
        Q_ = (X(14), EDGE_UP[-26], -26)
        lo = lambda p: (p[0], -6, p[2])
        tops = [[(X(18), RU, 20), A_, (X(20), RU, 9)],
                [(X(20), RU, 9), A_, H_, (X(20), RU, -9)],
                [(X(20), RU, -9), H_, Q_],
                [A_, B_, F_, G_, H_], [B_, C_, F_], [C_, D_, E_, F_]]
        sides = [([(X(14), -6, 47), (X(18), RU, 28), (X(18), -6, 28)], (X(8), -5, 30)),
                 ([(X(18), RU, 28), (X(18), RU, 20), (X(18), -6, 20), (X(18), -6, 28)], (X(8), -5, 24)),
                 ([(X(18), RU, 20), A_, lo(A_), (X(18), -6, 20)], (X(24), -5, 0)),
                 ([A_, B_, lo(A_)], (X(36), -5, -8)), ([B_, C_, lo(A_)], (X(36), -5, -8)),
                 ([G_, F_, lo(G_)], (X(36), -5, -8)), ([F_, E_, lo(G_)], (X(36), -5, -8)),
                 ([H_, G_, lo(G_), lo(H_)], (X(36), -5, -26)),
                 ([H_, Q_, lo(Q_), lo(H_)], (X(22), -5, -10)),
                 ([Q_, (X(14), -6, -37), lo(Q_)], (X(8), -5, -30))]
        if WMAP is not None:                                                  # F35C: the bigger wing
            tops = [[wmap3(q) for q in P] for P in tops]
            sides = [([wmap3(q) for q in P], wmap3(ins)) for P, ins in sides]
        for P, ins in sides:
            n = poly_dir(P); cen = [sum(q[k] for q in P) / len(P) for k in range(3)]
            dv = (cen[0] - ins[0], cen[2] - ins[2], cen[1] - ins[1])          # FA frame (x, fwd, up)
            if sum(n[k] * dv[k] for k in range(3)) > 0: P.reverse()          # Newell sum points inward
            close.append(P)
        for P in tops:
            if poly_dir(P)[2] > 0: P.reverse()
            wing.append((P, 155))
        redraw[s] = tops
        bot = [[(X(14), -6, 47), (X(18), -6, 28), (X(14), -6, 28)],
               [(X(18), -6, 28), (X(18), -6, 20), (17 * s if s > 0 else -15, -6, 25)],
               [(X(18), -6, 28), (17 * s if s > 0 else -15, -6, 25), (X(14), -6, 28)]]
        if WMAP is not None: bot = [[wmap3(q) for q in P] for P in bot]
        for P in bot:
            if poly_dir(P)[2] < 0: P.reverse()
            wing.append((P, 153))
    # the old outer wing tops (and their roundel decals) at -6: skipped, decals lifted onto the new surface
    def wing_up(x):
        ax = abs(x) + (1 if x < 0 else 0)
        for (x0, u0), (x1, u1) in zip(WING_PROFILE, WING_PROFILE[1:]):
            if ax <= x1: return round(u0 + (u1 - u0) * max(0, ax - x0) / (x1 - x0))
        return -6
    old_top, decals = [], []
    for f in faces:
        if c[f['o']] != 0xFC or (f['col'] & 0xFF) not in (0, 155): continue
        P = [MV[i] for i in f['idx']]
        if not (all(q[2] == -6 for q in P) and all(abs(q[0]) >= 29 for q in P) and all(q[1] >= -33 for q in P)): continue
        F = parse_face(c, f['o']); assert F['fl'] & 4, hex(f['o'])
        old_top.append(f)
        if (f['col'] & 0xFF) == 0:
            decals.append(([(q[0], wing_up(q[0]), q[1]) for q in P], F))
    assert len(old_top) == 6 and len(decals) == 2, [hex(f['o']) for f in old_top]
    for P in [P for P, _ in wing] + close + [P for P, _ in decals]:
        for p in P:
            if p not in share and p in posN: share[p] = posN[p]
    # F35A_12: Kuoyi's hand-moved back / root points
    hm = lambda P: [HUMP12.get(p, p) for p in P]
    polys = [hm(P) for P in polys]; wing = [(hm(P), col) for P, col in wing]; close = [hm(P) for P in close]
    redraw = {k: [hm(P) for P in v] for k, v in redraw.items()}
    for P in polys + [P for P, _ in wing] + close:
        for p in P:
            if p not in share and p in posN: share[p] = posN[p]
    # vertex slots
    idx = dict(share); new = []
    for P in polys + [P for P, _ in wing] + close + [P for P, _ in decals]:
        for p in P:
            if p not in idx: idx[p] = HUMP_BASE + len(new); new.append(p)
    # F6: new vertices and shared ones without F6 (garbage shade -> speckles on Gouraud faces)
    f6 = f6_records(c, MAIN)
    acc = {p: [0.0, 0.0, 0.0] for p in idx if p in new or idx[p] not in f6}
    for P in polys:
        nrm, _ = normal_point([(p[0], p[2], p[1]) for p in P], 0x661)
        for p in P:
            if p in acc:
                for j in range(3): acc[p][j] += nrm[j]
    for p in acc:
        if not any(acc[p]): acc[p] = [0, 32767, 0]
    blk = bytearray(struct.pack('<BBHH', 0x82, 0, len(new), HUMP_BASE * 8))
    for x, u, f in new: blk += struct.pack('<hhh', x, f, u)
    for p, n in acc.items():
        L = sum(v * v for v in n) ** 0.5 or 1
        blk += struct.pack('<BHBbbb', 0xF6, idx[p], GREY, *[round(v / L * 127) for v in n])
    # F35A_6: the wing pieces first (the hill is drawn over them, never the other way round), then the hill;
    # textured with the plan-view back texture so they match the textured wing and fuselage
    def uvs(P): return b''.join(struct.pack('<HH', *tex_uv(p[0], p[2])) for p in P)
    # F35A_7: the body side walls under the wing root (intake sides, x = +-13/14 below up -3) were drawn after this
    # block and painted over the blend from above ("through the right wing I see the intake"); they are under the
    # wing, so from above they must come first: moved to the start of the block (same bytes, original skipped)
    walls = []
    for f in faces:
        if c[f['o']] != 0xFC or (f['col'] & 0xFF) != 155: continue
        P = [MV[i] for i in f['idx']]
        if not (all(abs(q[0]) >= 9 for q in P) and max(q[2] for q in P) <= -3 and all(-42 <= q[1] <= 58 for q in P)): continue
        if abs(struct.unpack_from("<h", c, f["o"] + 5)[0]) < 0.75 * 32767: continue      # F35A_18 lip corners make one wall lean
        walls.append(f)
    assert len(walls) == 12, [hex(f['o']) for f in walls]
    # F35A_9: the tailplanes and the boom side walls under them were drawn after this block, so from the front they
    # showed through the thick wing root.  They move into the block behind a plane test at fwd -38: eye ahead ->
    # tails first, then the rest; eye behind -> the rest, then the tails
    tails = []
    for f in faces:
        if c[f['o']] != 0xFC or (f['col'] & 0xFF) not in (153, 155) or f in walls: continue
        P = [MV[i] for i in f['idx']]
        if all(abs(q[0]) >= 12 for q in P) and all(q[1] <= -25 for q in P) and all(q[2] <= -6 for q in P): tails.append(f)
    assert len(tails) == 9, [hex(f['o']) for f in tails]
    tail_b = b''.join(bytes(c[f['o']:f['end']]) for f in tails)
    # 06 node (n, d per axis x, up, fwd): 16384 * (eye fwd + 38) >= 0 -> A then B.  A = tails (right after the
    # node and its 00 00), B = the rest of the block
    blk += struct.pack('<BB6h', 0x06, 0, 0, 0, 0, 0, 16384, 38) + struct.pack('<hh', 4, 4 + len(tail_b)) + b'\x00\x00'
    blk += tail_b + b'\x00\x00'
    # F35A_8: floor of the slot between the nozzle and each tail boom (seen from behind it was open: "transparent
    # triangle at the tail"); faces up, drawn first
    # F35A_12: removed again (Kuoyi: "two flat plates beside the nozzle"); his wider nozzle closes the slot
    for f in walls: blk += bytes(c[f['o']:f['end']])
    for P, col in wing:
        if textured and col == 155: blk += face_rec(P, [idx[p] for p in P], col, 0x6ED) + uvs(P)
        else: blk += face_rec(P, [idx[p] for p in P], col)
    for P in polys:
        if textured: blk += face_rec(P, [idx[p] for p in P], GREY, 0x6EE) + uvs(P)
        else: blk += face_rec(P, [idx[p] for p in P], GREY, 0x663)
    for P in close: blk += face_rec(P, [idx[p] for p in P], 156)
    dec_b = {}
    for P, F in decals:
        uvb = b''.join(bytes(u) if F['fl'] & 0x100 else struct.pack('<HH', *u) for u in F['uv'])
        blk += face_rec(P, [idx[p] for p in P], F['col'], F['fl']) + uvb
        dec_b.setdefault(1 if P[0][0] > 0 else -1, []).append((P, F['fl'], F['col'], uvb))
    blk += b'\x00\x00'
    global WING_REDRAW, TAIL_BYTES
    WING_REDRAW = {k: [(P, 0x6ED, 155, uvs(P)) for P in v] + dec_b[k] for k, v in redraw.items()}
    TAIL_BYTES = tail_b
    # hook the centre face, skip the other top faces and the inner wing top
    hook_f = next(f for f in top if {tuple(orig[i]) for i in f['idx']} == {(0, -1, 4), (11, -25, 3), (-10, -25, 3)})
    tail = c.find(SIG)
    for f in top:
        if f is not hook_f: skip_face(c, f)
    for f in walls + tails + old_top: skip_face(c, f)
    for o in WING_TOP:
        F = parse_face(c, o); assert (F['col'] & 0xFF) == 155 and all(MV[i][2] in (-6, -5) for i in F['idx']), hex(o)
        skip_face(c, F)
    o, e = hook_f['o'], hook_f['end']
    hook = struct.pack('<BBh', 0x12, 0, tail - (o + 4)) + b'\x38' + struct.pack('<h', e - (o + 7))
    c[o:e] = hook + b'\x1e' * (e - o - len(hook))
    print(f'back+blend: {len(new)} new vertices, {len(acc) - len(new)} F6 added, {len(polys)} + {len(wing)} faces, {len(blk)} bytes')
    assert HUMP_BASE + len(new) <= 899
    return insert_blocks(d, pe, secs, code, c, tail, bytes(blk))


FLAP_DOWN_CALLS = {1: (0x3882, 0x3CC8), -1: (0x3B3D, 0x3D8B)}   # `12` call of the lowered-flap part, per side
EYE_X = 0x51CDAA                                                # FA.EXE: eye x in model units (word)
REDRAW_SLOT = 530                                               # F35A_9: clear of the hump (400..)


def add_flap_redraw(d):
    """F35A_8: the lowered flap is drawn after the inner wing pieces (they moved into the hill block), so from the
    front its underside showed through the wing.  The lowered-flap call now goes to a block that draws the flap and
    then, when the eye is on that wing's side (eye x has the wing's sign), the inner wing pieces of that side again."""
    import f35_bay_ab as BA, f35_gear as FG
    from f35_imports import thunks
    d = bytearray(d)
    for side, (call, part) in FLAP_DOWN_CALLS.items():
        pe, secs, code, c = code_of(d)
        assert c[call] == 0x12 and c[call + 1] == 0 and call + 4 + struct.unpack_from('<h', c, call + 2)[0] == part
        tk = thunks(d)['do_start_interp'] + code['va']
        tail = c.find(SIG)
        faces = WING_REDRAW[side]
        pts = []
        for P, *_ in faces:
            for q in P:
                if q not in pts: pts.append(q)
        A = FG.Asm(tail)
        A.label('TOP'); A.f(4, lambda L: struct.pack('<BBh', 0x12, 0, part - (L['TOP'] + 4)))
        A.label('F0'); A.f(0, lambda L: b'')
        A.label('PIECES')
        A.b(struct.pack('<BBHH', 0x82, 0, len(pts), REDRAW_SLOT * 8) + b''.join(struct.pack('<hhh', x, f, u) for x, u, f in pts))
        # F35A_9: the whole wing top of that side (+ roundel), and the tails behind the same fwd -38 plane test as in
        # the hill block (eye ahead: tails, then the wing; behind: the wing, then the tails)
        pb_ = b''.join(face_rec(P, [REDRAW_SLOT + pts.index(q) for q in P], col, fl) + uv for P, fl, col, uv in faces)
        A.b(struct.pack('<BB6h', 0x06, 0, 0, 0, 0, 0, 16384, 38) + struct.pack('<hh', 4, 4 + len(TAIL_BYTES)) + b'\x00\x00')
        A.b(TAIL_BYTES + b'\x00\x00')
        A.b(pb_ + b'\x00\x00')
        A.label('END'); A.b(b'\x00\x00')
        def f0(L, nxt):
            src = f"""
                cmp word ptr [{EYE_X:#x}], 0
                {'jle' if side > 0 else 'jge'} off
                push {code['va'] + L['PIECES']:#x}
                push {tk:#x}
                ret
            off:
                push {code['va'] + L['END']:#x}
                push {tk:#x}
                ret
            """
            return b'\xf0\x00' + BA.ks_asm(src, code['va'] + L['F0'] + 2)
        b = BA.fit_f0(A, 'F0', f0)
        blk = A.build()
        o = A.lab['F0'] - tail
        relocs = [o + x for x in BA.abs_sites(b, [tk, code['va'] + A.lab['PIECES'], code['va'] + A.lab['END']])]
        struct.pack_into('<h', c, call + 2, tail - (call + 4))
        d = insert_blocks(d, pe, secs, code, c, tail, blk, extra_relocs=relocs)
        BA.fix_thunk_pushes(d, tail, relocs, len(blk), [tk])
        d = bytearray(d)
    print('flap redraw: 2 blocks')
    return d


FLAP_PARTS = (0x3CC8, 0x3D1D, 0x3D8B, 0x3DE0)     # R lowered, R raised, L lowered, L raised (82 + 2 faces + 1E)
FLAP_SLOT = 800
FLAP_BOX = {}


def add_thick_flaps(d):
    """F35A_12 (Kuoyi: flaps need thickness to match the wing): each flap part becomes a `12` call to a wedge -
    hinge 1 thick (bottom -6, top -5 = the wing top at the hinge), thin at the trailing edge; top textured like the
    wing, bottom 153, front and sides 156; convex and back-face culled, so no sorting."""
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    tail = c.find(SIG)
    blk = bytearray(); hooks = []
    for k, o in enumerate(FLAP_PARTS):
        assert c[o] == 0x82 and struct.unpack_from('<H', c, o + 2)[0] == 4, hex(o)
        V = list(vbuf(c, o).values())                          # (x, fwd, up)
        hinge = sorted(V, key=lambda v: -v[1])[:2]; te = [v for v in V if v not in hinge]
        hinge.sort(key=lambda v: abs(v[0])); te.sort(key=lambda v: abs(v[0]))
        h0, h1 = [(v[0], v[2], v[1]) for v in hinge]; t0, t1 = [(v[0], v[2], v[1]) for v in te]
        # F35A_14: a 1 ft slab (top = the wing top at the hinge and along the outer wing's trailing edge, -5)
        up1 = lambda p: (p[0], p[1] + 1, p[2])
        k0, k1, m0, m1 = up1(h0), up1(h1), up1(t0), up1(t1)
        pts = [h0, h1, k0, k1, t0, t1, m0, m1]; slot = FLAP_SLOT + 8 * k
        FLAP_BOX[o] = (tuple(min(p[j] for p in pts) for j in (0, 2, 1)), tuple(max(p[j] for p in pts) for j in (0, 2, 1)))
        at = tail + len(blk)
        hooks.append((o, at))
        cen = [sum(p[j] for p in pts) / len(pts) for j in range(3)]
        b = struct.pack('<BBHH', 0x82, 0, len(pts), slot * 8) + b''.join(struct.pack('<hhh', x, f, u) for x, u, f in pts)
        for P, col in (([k0, k1, m1, m0], 155), ([h0, h1, t1, t0], 153), ([h0, h1, k1, k0], 156),
                       ([t0, t1, m1, m0], 156), ([h0, k0, m0, t0], 156), ([h1, k1, m1, t1], 156)):
            n = poly_dir(P); fc = [sum(p[j] for p in P) / len(P) for j in range(3)]
            dv = (fc[0] - cen[0], fc[2] - cen[2], fc[1] - cen[1])
            if sum(n[j] * dv[j] for j in range(3)) > 0: P = P[::-1]
            ix = [slot + pts.index(p) for p in P]
            if col == 155: b += face_rec(P, ix, col, 0x6ED) + b''.join(struct.pack('<HH', *tex_uv(p[0], p[2])) for p in P)
            else: b += face_rec(P, ix, col)
        blk += b + b'\x00\x00'
    for o, at in hooks:
        c[o:o + 5] = struct.pack('<BBh', 0x12, 0, at - (o + 4)) + b'\x1e'
    print(f'thick flaps: {len(blk)} bytes')
    return insert_blocks(d, pe, secs, code, c, tail, bytes(blk))


def free_areas(c, pb, sizes=((32, 32), (24, 24))):
    """White (255) PIC areas (w, h) that no face's UV box touches (default: 32x32 and 24x24 for the hubs)."""
    import numpy as np
    sys.path.insert(0, HERE)
    w, h = struct.unpack_from('<II', pb, 2); rt = struct.unpack_from('<I', pb, 0x22)[0]
    rows = [struct.unpack_from('<I', pb, rt + 4 * r)[0] for r in range(h)]
    T = np.array([np.frombuffer(bytes(pb[rows[h - 1 - v]:rows[h - 1 - v] + w]), np.uint8) for v in range(h)])
    used = np.zeros((h, w), bool)
    for p in range(len(c) - 6):
        if c[p] != 0xFC: continue
        F = parse_face(c, p)
        if F and F['uv']:
            us = [u for u, v in F['uv']]; vs = [v for u, v in F['uv']]
            if max(us) < w and max(vs) < h: used[min(vs):max(vs) + 1, min(us):max(us) + 1] = True
    free = (T == 255) & ~used
    got = []
    for sw, sh in sizes:
        for v in range(0, h - sh, 2):
            ok = None
            for u in range(0, w - sw, 2):
                if free[v:v + sh, u:u + sw].all(): ok = (u, v); break
            if ok:
                got.append(ok); free[ok[1]:ok[1] + sh, ok[0]:ok[0] + sw] = False; break
        else: raise RuntimeError(f'no free {sw}x{sh} PIC area')
    return got


def add_gear(d, pb):
    import keystone
    import f35_gear as FG
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    FG.setup_textures(pb, c, free_areas(c, pb))
    print('hubs', FG.HUB_MAIN, FG.HUB_NOSE)
    header = bytes(c[FG.OLD['R'] - 6:FG.OLD['R']])
    for side, o in FG.OLD.items():
        assert c[o] == 0x82 and bytes(c[o - 6:o]) == header, side
        C = FG.OLD_C4[side]; assert c[C] == 0xC4 and C + 16 + struct.unpack_from('<h', c, C + 14)[0] == o
    assert struct.unpack_from('<3h', c, FG.OLD_C4['N'] + 2) == (0, -10, 63)
    struct.pack_into('<h', c, FG.OLD_C4['N'] + 6, FG.NOSE_FWD)      # F35A_44: nose gear further aft
    f0 = 0x3413                                   # existing F0: push ret; push do_start_interp; ret
    assert c[f0:f0 + 3] == b'\xf0\x00\x68' and c[f0 + 7] == 0x68 and c[f0 + 12] == 0xC3
    thunk = struct.unpack_from('<I', c, f0 + 8)[0]
    tail = c.find(SIG)
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    blk = bytearray(); relocs = []; starts = {}
    # the angle table first (needs a fixed address), then the three legs
    tbl = tail; blk += bytes(32 * 8)
    for side in 'RLN':
        at = tail + len(blk); starts[side] = at
        b, r = FG.leg_block(side, at, header, tbl, thunk, code['va'], ks)
        relocs += [at - tail + x for x in r]; blk += b
    # trampolines at the old part starts (only the old C4 jumps there)
    for side, o in FG.OLD.items():
        tr = b'\xf0\x00\x68' + struct.pack('<I', code['va'] + starts[side]) + b'\x68' + struct.pack('<I', thunk) + b'\xc3'
        c[o:o + len(tr)] = tr
        relocs += [o + 3 - tail, o + 8 - tail]
    # thunk VA moves with the signature: every absolute reference to it is reloc'd and insert_blocks fixes the
    # old ones; our new pushes (in blk) must already hold the moved value
    L = len(blk)
    for side in 'RLN':
        pass
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    # fix our own thunk pushes (insert_blocks only shifts values found at old reloc sites)
    pe2, secs2, code2, c2 = code_of(out)
    for r in relocs:
        p = tail + r; v = struct.unpack_from('<I', c2, p)[0]
        if v == thunk: struct.pack_into('<I', c2, p, thunk + L)
    out = bytearray(out); out[code2['ro']:code2['ro'] + code2['vs']] = c2
    print(f'gear: {L} bytes')
    return out


CTL = True      # F35A_46: moving stabilators + ailerons (f35_ctl.py)
HOOK = False    # F35C: tailhook (f35_hook.py)
LIFT = False    # F35B: lift-fan door + fan + aux doors (f35_lift.py), belly doors under the fan (f35_bay_ab BELLY)
NOZ = False     # F35B: three-bearing swivel nozzle (f35_noz.py), driven by _PLvtAngle
FOLD = False    # F35C: parked wing fold (f35_fold.py; the ailerons and the hp8 stores ride the outer panels)
TEXNAME = None  # F35C: texture file name in the E2 op (b'_f35c.PIC'), None = keep _f35a.PIC


def tree_faces(d):
    """The faces the painter tree will get (old tree walk + face_hook), as f35_order.add_order collects them."""
    import f35_order as FO
    pe, secs, code, c = code_of(d)
    root = 0xCDB; ab = root + 4 + struct.unpack_from('<h', c, root + 2)[0]
    if c[ab] == 0xF0:                  # F35B_6: PRE F0 (flame chain from this aircraft's angle) before node N
        import f35_bay_ab as BA_; ab = BA_.AT['node']
    faces = FO.collect(c, ab + 20)[0]
    return [H for G in map(face_hook, faces) if G is not None for H in (G if isinstance(G, list) else [G])]


def build(src_bytes, grow=0x8000, pic=None):   # F35A_23: 0x6000 -> 0x8000 for the stores
    from f18g_growler import grow_vas
    from f35_imports import add_imports
    d = bytearray(src_bytes)
    if pic is not None: d = bytearray(add_imports(d, ['_PLafterBurner', '_PLbayOpen', '_PLbayDoorPos'] + (['_PLhook'] if HOOK else []) + (['_PLvtAngle'] if NOZ else []))[0])
    d = bytearray(grow_vas(d, grow)) if grow else d
    pe, secs, code, c = code_of(d)
    faces = main_faces(c)
    MV = vbuf(c, MAIN)

    # 1. dorsal plates
    def P_of(f): return [MV[i] for i in f['idx']]            # (x, fwd, up)
    gone = []
    for f in faces:
        P = P_of(f)
        if all(10 <= abs(p[0]) <= 12 for p in P) and all(3 <= p[2] <= 6 for p in P) and all(-66 <= p[1] <= 13 for p in P):
            skip_face(c, f); gone.append(f['o'])
    assert len(gone) == 18, len(gone)

    # 2. grey radome
    f6 = f6_records(c, MAIN); nosev = set()
    for f in faces:
        if f['o'] in gone: continue
        if (f['col'] & 0xFF) == 159 and all(MV[i][1] >= 79 for i in f['idx']):
            struct.pack_into('<H', c, f['o'] + 3, (f['col'] & 0xFF00) | GREY); nosev |= set(f['idx'])
    for i in nosev:
        for p in f6.get(i, []): c[p + 3] = GREY

    # 3. fatter belly (main + middle LOD), then renormal against the unmodified vertices
    before = bytes(d[:code['ro']]) + bytes(c) + bytes(d[code['ro'] + code['vs']:])
    fatten(MV); put_vbuf(c, MAIN, MV)
    W = vbuf(c, MID); fatten(W); put_vbuf(c, MID, W)
    # 3b. mid wing: warp every LOD, the flap parts drop as a whole
    orig = {i: list(v) for i, v in MV.items()}
    moved = {o: warp_buf(c, o) for o in (MAIN, MID, LOW)}
    for o in FLAPS:
        V = vbuf(c, o)
        for v in V.values():
            v[2] -= DROP
            if WMAP is not None: v[0], v[1] = WMAP(v[0], v[1])
        put_vbuf(c, o, V)
    after = bytearray(d[:code['ro']]) + c + d[code['ro'] + code['vs']:]
    open('/tmp/_f35_a', 'wb').write(before); open('/tmp/_f35_b', 'wb').write(after)
    sh_renormal.main('/tmp/_f35_a', '/tmp/_f35_b', '/tmp/_f35_c')
    d = bytearray(open('/tmp/_f35_c', 'rb').read())
    pe, secs, code, c = code_of(d)
    refresh_f6(c, MAIN, MAIN, MID, moved[MAIN]); refresh_f6(c, MID, MID, LOW, moved[MID])
    MV = vbuf(c, MAIN)
    # 3c. faces touching the moved intake corners: fresh normal + plane point (sh_renormal leaves the mouth
    #     faces alone), keeping the stored facing
    ivs = {i for i, v in orig.items() if tuple(v) in INTAKE}
    for f in faces:
        o = f['o']
        if c[o] != 0xFC or not ivs & set(f['idx']) or o in INTAKE_TOPS: continue
        F = parse_face(c, o); fl = F['fl']
        nrm, pt = normal_point([tuple(MV[i]) for i in F['idx']], fl)
        old = struct.unpack_from('<3h', c, o + 5)
        if sum(a * b for a, b in zip(nrm, old)) < 0: nrm = [-v for v in nrm]
        struct.pack_into('<3h', c, o + 5, *nrm)
        struct.pack_into('<3b' if fl & 0x200 else '<3h', c, o + 11, *pt)
    # 3d. the intake top covers (textured, dark) now slope down to the chine and show: plain grey flat faces
    for o in INTAKE_TOPS:
        F = parse_face(c, o); assert F['fl'] == 0x7EE and any(tuple(orig[i]) in INTAKE for i in F['idx']), hex(o)
        P = [(MV[i][0], MV[i][2], MV[i][1]) for i in F['idx']]
        b = face_rec(P, F['idx'], GREY)
        b += b'\x38' + struct.pack('<h', F['end'] - (o + len(b) + 3))
        assert len(b) <= F['end'] - o
        c[o:F['end']] = b + b'\x1e' * (F['end'] - o - len(b))

    # 3d2. the sliver above it (x = 6, fwd 47..55, a 4-index face with a doubled corner) becomes the quad that also
    #      covers the small open triangle (6,47,2) (6,50,1) (6,55,2); flat grey in place, 38 jump over the rest
    F48 = lambda p: fore48(*p)                                          # F35A_48 forebody offsets
    want = {F48(p) for p in ((6, 55, 3), (6, 55, 2), (6, 47, 2))}
    f = next(f for f in faces if c[f['o']] == 0xFC and {tuple(MV[i]) for i in f['idx']} == want and len(f['idx']) == 4)
    F = parse_face(c, f['o']); o = f['o']
    at = {tuple(MV[i]): i for i in F['idx']}
    at[F48((6, 50, 1))] = next(i for i, v in MV.items() if tuple(v) == F48((6, 50, 1)))
    ring = [F48(p) for p in ((6, 47, 2), (6, 50, 1), (6, 55, 2), (6, 55, 3))]
    if normal_point(ring, 0x200)[0][0] < 0: ring = ring[::-1]          # faces +x (outboard)
    b = face_rec([(p[0], p[2], p[1]) for p in ring], [at[p] for p in ring], GREY)
    b += b'\x38' + struct.pack('<h', F['end'] - (o + len(b) + 3))
    assert len(b) <= F['end'] - o, (len(b), F['end'] - o)
    c[o:F['end']] = b + b'\x1e' * (F['end'] - o - len(b))

    # 3f. nozzle: the two aft bulkheads (colour 154, the vertical face under the end of the hill) and the nozzle's
    #     inner front cap (colour 93) are now inside the widened nozzle front ring: skipped
    gone_n = []
    for f in faces:
        if c[f['o']] != 0xFC or (f['col'] & 0xFF) not in (154, 93): continue
        P = [MV[i] for i in f['idx']]
        if all(-50 <= q[1] <= -40 and abs(q[0]) <= 6 for q in P): skip_face(c, f); gone_n.append(f['o'])
    assert len(gone_n) == 11, [hex(o) for o in gone_n]

    # 3e. right intake: the forebody wall at x = 6 has an open triangle (fwd 50..56) that the Yak's lip used to hide;
    #     F35A_5 showed it as a see-through triangle in front of the intake.  F35A_6 made the wall face a textured
    #     quad and FA drew it as colour noise, so F35A_7 keeps the original face and adds a plain grey triangle next
    #     to it (called block at the face, same place in the drawing order).
    out = bytearray(d[:code['ro']]) + c + d[code['ro'] + len(c):]     # keep the in-place edits above
    for want, tri in (({F48(p) for p in ((6, 50, -13), (6, 56, 0), (6, 58, -12))},
                       [F48(p) for p in ((6, 50, -13), (6, 50, 1), (6, 56, 0))]),):
        pe, secs, code, c = code_of(out); MV = vbuf(c, MAIN)
        f = next(f for f in main_faces(c) if c[f['o']] == 0xFC and {tuple(MV[i]) for i in f['idx']} == want)
        at = {p: next(i for i, v in MV.items() if tuple(v) == p) for p in tri}
        if normal_point(tri, 0x200)[0][0] < 0: tri = tri[::-1]              # faces +x (outboard)
        blk = bytes(c[f['o']:f['end']]) + face_rec([(p[0], p[2], p[1]) for p in tri], [at[p] for p in tri], GREY) + b'\x00\x00'
        tail = c.find(SIG); o, e = f['o'], f['end']
        hook = struct.pack('<BBh', 0x12, 0, tail - (o + 4)) + b'\x38' + struct.pack('<h', e - (o + 7))
        assert len(hook) <= e - o
        c[o:e] = hook + b'\x1e' * (e - o - len(hook))
        out = insert_blocks(out, pe, secs, code, c, tail, blk)
    d = bytearray(out)
    pe, secs, code, c = code_of(d); MV = vbuf(c, MAIN)

    # 4. EOTS on the chin face (bottom quad fwd 66..79)
    chin = next(f for f in faces if (f['col'] & 0xFF) == 153 and sorted(MV[i][1] for i in f['idx'])[0] >= 66)
    EV, EF = eots()
    tail = c.find(SIG)
    blk = bytearray()
    at = tail                                   # block address in c
    # layout: [82 verts] [06 node] 00 00 | A: chin face 00 00 | B: pod faces 00 00
    vb = struct.pack('<BBHH', 0x82, 0, len(EV), EOTS_BASE * 8) + b''.join(struct.pack('<hhh', x, f, u) for x, u, f in EV)
    chin_b = bytes(c[chin['o']:chin['end']])
    pod_b = b''.join(face_rec([EV[i] for i in idx], [EOTS_BASE + i for i in idx], col) for idx, col in EF)
    node_at = len(vb); a_at = node_at + 18 + 2; b_at = a_at + len(chin_b) + 2
    node = struct.pack('<BBhhhhhh', 0x06, 0, 0, 0, -16384, 11, 0, 0)        # eye up <= -11 -> A (chin) then B (pod)
    node += struct.pack('<hh', a_at - (node_at + 16), b_at - (node_at + 18))
    blk = vb + node + b'\x00\x00' + chin_b + b'\x00\x00' + pod_b + b'\x00\x00'
    # hook: chin face -> 12 call block ; 38 jump to face end
    o, e = chin['o'], chin['end']
    hook = struct.pack('<BBh', 0x12, 0, at - (o + 4)) + b'\x38' + struct.pack('<h', e - (o + 7))
    c[o:e] = hook + b'\x1e' * (e - o - len(hook))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk))

    # 5. rounded dorsal hump replacing the flat top
    if pic is not None: back_texture(pic); nozzle_intake_texture(pic)
    out = add_hump(out, orig, textured=pic is not None)
    if pic is not None: out = add_thick_flaps(out)
    if pic is not None:
        import f35_bay_ab as BA
        import f35_gear as FG
        # 6. weapon bays (header = the range header in front of the old gear parts)
        pe, secs, code, c = code_of(out)
        out = BA.add_bay(out, bytes(c[FG.OLD['R'] - 6:FG.OLD['R']]))
        # 7. afterburner flame: 3 frames 41x61 in free PIC areas
        pe, secs, code, c = code_of(out)
        # F35A_7: flame starts at the new nozzle exit (fwd -57, radius ~4), same 52 ft length
        BA.NOZ, BA.TAIL = NOZ_EXIT, NOZ_EXIT - 52
        if A48: BA.NOZ, BA.TAIL = NOZ49, NOZ49 - 52
        if NOZ:                                     # F35B: the swivel nozzle's exit is 2 further aft
            import f35_noz as NZ
            BA.NOZ, BA.TAIL = NZ.EXIT_F, NZ.EXIT_F - 52
            BA.CHAIN = NZ.pivots(); BA.HDR = bytes(c[FG.OLD['R'] - 6:FG.OLD['R']])   # F35B_2: flame follows the nozzle
        # F35A_19 (Kuoyi: "the flame must be as big as the engine now"): exit ring x -4..5, up -8..2, and the flame
        # texture is opaque over ~3/4 of its width at the nozzle end, so the sheets are 13-14 wide
        BA.FX0, BA.FX1, BA.FU0, BA.FU1, BA.FX, BA.FUP = -6, 7, -10, 4, 1, -3
        # F35A_24 (Kuoyi: "the flame is bigger than the nozzle, match it to the nozzle"): sheets 11 x 12 for the
        # round exit (x -4..5, up -8..2), the opaque core (~3/4) then fills the exit
        BA.FX0, BA.FX1, BA.FU0, BA.FU1 = -4, 5, -8, 2       # F35A_25: tapered exit 7 x 8
        # F35A_27 (Kuoyi: "the flame must match the nozzle now"): sheets exactly the exit (x -3..4, up -7..1)
        BA.FX0, BA.FX1, BA.FU0, BA.FU1 = -3, 4, -7, 1
        out = BA.add_ab(out, pic, free_areas(c, pic, [(41, 61)] * 3))
        # 8. 3D gear, spinning wheels, gear doors
        out = add_gear(out, pic)
        # 8a. F35A_46 (Kuoyi: "moving tails and ailerons like the F-18"): the surfaces leave the tree as boxed objects;
        # their blocks go before the stores so the tree's trampolines reach them (rel16)
        if CTL:
            import f35_ctl as CT
            repl, surf = CT.plan(tree_faces(out))
            if FOLD:
                import f35_fold as FD, f35_stores as ST_
                CT.NESTED, ST_.NESTED = FD.nested()
            out, ctl_boxes = CT.add_ctl(out, surf)
            ctl_h = CT.hook(repl)
        # 8b. F35A_23: underwing pylons and stores (Kuoyi's ASTOVL.PT stations 6..8), sorted with the tree below
        import f35_stores as ST
        out, store_boxes = ST.add_stores(out)
        if HOOK:                                    # 8c. F35C: tailhook (f35_hook.py), shown while _PLhook == 1
            import f35_hook as HK
            out, hook_boxes = HK.add_hook(out, pic)
            store_boxes.update(hook_boxes)
        if NOZ:                                     # 8e. F35B: the tail cone leaves the tree as the swivel nozzle
            import f35_noz as NZ
            noz_h = NZ.hook(NZ.plan(tree_faces(out)))
            out, noz_boxes = NZ.add_noz(out, flame=(BA.AT['chain'], BA.AT['node'], BA.FUP, BA.NOZ))
            store_boxes.update(noz_boxes)
        if LIFT:                                    # 8f. F35B: lift-fan door, fan, aux doors
            import f35_lift as LF
            lift_got = LF.plan(tree_faces(out))
            lift_h = LF.hook(lift_got)
            pe, secs, code, c = code_of(out)
            out, lift_boxes = LF.add_lift(out, lift_got, pic, free_areas(c, pic, [(32, 32)])[0])
            store_boxes.update(lift_boxes)
        if FOLD:                                    # 8d. F35C: outer wing panels (f35_fold.py), after the blocks they call
            def _flat(h, G):
                return [r for g in (G if isinstance(G, list) else [G]) if g is not None
                        for r in (lambda q: q if isinstance(q, list) else [q])(h(g))]
            ff = _flat(ctl_h, tree_faces(out))
            frepl, panel = FD.plan(ff)
            out, fold_at = FD.add_fold(out, panel, {sd: CT.AT['A' + sd] for sd in 'RL'},
                                       {sd: ST.AT[sd + '8'] for sd in 'RL'},
                                       {sd: CT.AT.get('A' + sd + '0') for sd in 'RL'} if CT.STATIC0 else None)
            fold_h = FD.hook(frepl)
        # 9. F35A_14: a fresh painter tree for the whole main LOD (the Yak tree no longer fits the shape)
        import f35_order as FO
        pe, secs, code, c = code_of(out)
        bay = next(p for p in range(0x3000, 0x3400) if c[p] == 0x12 and c[p + 1] == 0 and
                   c[p + 4 + struct.unpack_from('<h', c, p + 2)[0]] == 0xF0)
        # F35A_32 (Kuoyi: "the gear shows through the black intake"): unit 0x33D3 draws the C4 at 0x3403 (x -8) and
        # 0x3420 the one at 0x3453 (x +8); the two boxes were swapped, so each leg was sorted as the other side's
        gb = -21.5 - FG.DROP                                                    # F35A_43: longer legs
        boxes = {('unit', 0x33D3): ((-16, -21, gb), (-7, -3, -14.5)),          # left main leg (x, fwd, up)
                 ('unit', 0x3420): ((7, -21, gb), (16, -3, -14.5)),            # right main leg
                 ('unit', 0x3470): ((-4, FG.NOSE_FWD - 7, gb), (4, FG.NOSE_FWD + 14, -11.5)),  # nose leg; F35A_45: the box
                 # reaches 14 forward (real gear +3): with +7 the tree drew the intake insides after the far fuselage
                 # side and they showed through (Kuoyi on F35A_44); +14 gives 7 px of that in the checker
                 ('call', BA.AT['bay'] if BA.BELLY else bay + 4 + struct.unpack_from('<h', c, bay + 2)[0]): ((-6, 9, -22), (7, 32 if BA.BELLY else 51, -13.5))}
        if BA.BELLY:                                # F35B_2: the doors under the lift fan
            boxes[('call', BA.AT['belly'])] = ((-6, 30, -22), (7, 51, -12.5))
        for (s_, e_), o in zip(FO.FLAP_UNITS, (0x3D1D, 0x3CC8, 0x3DE0, 0x3D8B)):
            boxes[('unit', s_)] = FLAP_BOX[o]
        FO.FACE_HOOK = face_hook if pic is not None else None
        # F35A_49: the moved intake corners put the left mouth in a 400-face cycle; with the occlusion tolerance at
        # 0.5 (was 1.5) the tree no longer draws it over the right forebody (checker view 25: 207 -> 0 px)
        if A48 and 'F35_EPS' not in os.environ: FO.bsp.EPS = ORDER_EPS
        FO.EXTRA_FACES = [(pts, col, 0x661, hint) for pts, col, hint in [([APEX49.get(q, q) if A48 else q for q in P_], c_, h_) for P_, c_, h_ in HOLES24] + (HOLES48 if A48 else [])]
        if A48:                                     # F35A_56: the hole fills follow Kuoyi's nose moves too
            FO.EXTRA_FACES = [(e[0] if not isinstance(e[0], list) else [KUOYI53.get(q, q) for q in e[0]],) + tuple(e[1:])
                              for e in FO.EXTRA_FACES]
            FO.EXTRA_FACES = [e for e in FO.EXTRA_FACES if not isinstance(e[0], list) or _area(e[0]) > 0.5]  # HOLES48 sliver
        if A48 and CHINE:                           # F35A_51: chined nose (f35_nose.py), own Gouraud normals
            import f35_nose
            FO.EXTRA_FACES = [(e[0] if not isinstance(e[0], list) else [NOSE61.get(q, q) for q in e[0]],) + tuple(e[1:])
                              for e in FO.EXTRA_FACES] + f35_nose.faces()
        boxes.update(store_boxes)
        extra = list(store_boxes)
        if CTL:
            FO.FACE_HOOK = lambda F: (lambda G: [H for g in (G if isinstance(G, list) else [G]) if g is not None
                                                for H in (lambda r: r if isinstance(r, list) else [r])(ctl_h(g))])(face_hook(F))
            boxes.update(ctl_boxes); extra += list(ctl_boxes)
        if FOLD:
            _h1 = FO.FACE_HOOK
            FO.FACE_HOOK = lambda F: _flat(fold_h, _h1(F))
            FO.WRAP = FD.wrap(fold_at)
        if NOZ:
            _h2 = FO.FACE_HOOK
            FO.FACE_HOOK = lambda F: [H for g in (lambda G: G if isinstance(G, list) else [G])(_h2(F)) if g is not None
                                      for H in (lambda r: r if isinstance(r, list) else [r])(noz_h(g))]
            FO.EXTRA_FACES = FO.EXTRA_FACES + ([] if NZ.TUBE else [NZ.cap0()])   # F35B_3: the tube never opens
        if LIFT:
            _h3 = FO.FACE_HOOK
            FO.FACE_HOOK = lambda F: [H for g in (lambda G: G if isinstance(G, list) else [G])(_h3(F)) if g is not None
                                      for H in (lambda r: r if isinstance(r, list) else [r])(lift_h(g))]
            # F35B_5 (Kuoyi: "a see-through face behind the cockpit at some angles"): the triangle at the canopy's
            # rear left between the bulkhead's straight edge and the fairing (open in the tree since the A builds)
            FO.EXTRA_FACES = FO.EXTRA_FACES + [([(-5, 54, 3), (-2, 54, 7), (-1, 54, 7)], 159, 0x241, (0, 1, 0))]
        out = FO.add_order(out, boxes, code_of, extra=extra)
        sl_els = list(FO.DEBUG['els'])
        if LIFT:                                    # F35B_3: the door now holds the side slopes: same lighter texels
            from types import SimpleNamespace as _NS
            sl_els += [_NS(col=dict(F, uvmap=dict(enumerate(F['uv'])))) for F in
                       list(lift_got['D']) + [v[0] for v in lift_got['cut'].values()] if F.get('uv')]
        lighten_slopes(pic, sl_els)
        if A48: pic_patch(pic, PIC60)
    # F35A_19 (Kuoyi: "the wingtips must pull white lines"): the CE header's two vapour-trail points (int32 x, up,
    # fwd * 256 at CODE+0x22 / +0x2E; FA negates the first x) were the Yak's (+-54, 3, -36), now off the wing:
    # move them to this wing's trailing tips (55, -6, -25) / (-54, -6, -25) (F35A_20 tip)
    out = bytearray(out); pe, secs, code, c2 = code_of(out)
    assert c2[0x12:0x14] == b'\xce\x00'
    if pic is not None:
        # F35A_43: F2 bbox ymin (table +8) = ground = bottom of the longer wheels, so FA parks the jet higher
        import f35_gear as FG
        f2 = 0x10 + struct.unpack_from('<h', c2, 0x10)[0] + 2
        assert struct.unpack_from('<h', c2, f2 + 8)[0] == -21
        struct.pack_into('<h', out, code['ro'] + f2 + 8, -21 - FG.DROP)
        if WMAP is not None:                                     # F35C: bbox x = the bigger wing's tips (-54/55 before)
            assert struct.unpack_from('<2h', c2, f2 + 4) == (-54, 55)
            struct.pack_into('<2h', out, code['ro'] + f2 + 4, WMAP(-54, -25)[0], WMAP(55, -25)[0])
    for off, x in ((0x14 + 0xE, -54), (0x14 + 0x1A, 55)):
        # F35A_33 (Kuoyi: "bring the white wingtip lines back"): on the tip corner itself the trails no longer showed;
        # the Yak's points sat 15 aft of its tip trailing edge (-21 -> -36) at wing level, so do the same: -25 -> -40
        # F35A_36 (Kuoyi on _35: "the lines show but are not on the wingtips"): the 15-ft offset was a guess made
        # while the D0 ops were missing; start them on the tip trailing-edge corner (x -54/55, up -6, fwd -25)
        xf, ff = WMAP(x, -25) if WMAP is not None else (x, -25)                      # F35C: the bigger wing's tips
        struct.pack_into('<3i', out, code['ro'] + off, xf * 256, -6 * 256, ff * 256)
    if TEXNAME is not None:                         # F35C: its own PIC
        i = out.find(b'\xe2\x00_f35a.PIC\x00'); assert i > 0 and out.find(b'_f35a.PIC', i + 4) < 0
        assert len(TEXNAME) == 9; out[i + 2:i + 11] = TEXNAME
    out = bytes(out)
    pe, secs, code, c2 = code_of(out)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert code['va'] + code['vs'] <= nxt, 'CODE overlaps .idata'
    assert len(out) < 65536
    return out


if __name__ == '__main__':
    pb = bytearray(open(sys.argv[3], 'rb').read()) if len(sys.argv) > 4 else None
    out = build(open(sys.argv[1], 'rb').read(), pic=pb)
    open(sys.argv[2], 'wb').write(out)
    if pb is not None: open(sys.argv[4], 'wb').write(pb)
    print('wrote', sys.argv[2], len(out))
