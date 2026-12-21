#!/usr/bin/env python3
"""USS Nimitz CVN-68 (NIMZ) shared dimensions, measured from Kuoyi's vector-templates 3-view (2026-12-19, 3032x1884,
plan view bow LEFT, starboard up; side view bow left). Scale 6.91 px/m (deck 333 m = 2300 px), vu = 0.4 m -> K = 2.764 px/vu.
Coordinates (X starboard+, f forward+, z up), waterline z = 0:
  f = (1199 - px) / K   X = (315 - py_plan) / K   z = (449 - py_side) / K
World / F2 units = vu * 4 (0.1 m)."""
import os
import numpy as np

# 2026-12-21: the same builders make other Nimitz-pipeline carriers. CVN=68 (default) = USS Nimitz CVN68.*,
# CVN=65 = USS Enterprise CVN65.* (same hull/deck/elevators/x86, own island, hull number 65, names)
CVN = os.environ.get('CVN', '68')
NAME = dict(zip(['68', '65'], ['Nimitz', 'Enterprise']))[CVN]

K = 2.764
ZD = 50          # flight deck (side view y 311 -> 49.9; real ~20 m)
ZK = 34          # underside of the flight-deck overhang (sponsons)
ZH = 24          # hangar deck (elevator lower stop), 7.6 m hangar + 2.6 m gallery under the flight deck
ZB = -3          # drawn hull bottom (just under water)
F_AFT, F_FWD = -404.0, 414.0

# flight deck outline (f, X), bow -> starboard edge aft -> stern -> port edge forward (hand-cleaned from the plan mask)
STBD = [(414, 28), (400, 36), (370, 37), (332, 41), (310, 44), (276, 45), (231, 50), (220, 51), (167, 95), (110, 96),
        (98.4, 90), (31.5, 90), (28, 96), (-12, 96), (-16.6, 90), (-83.6, 90), (-88, 96), (-205, 97), (-210.6, 90),
        (-277.5, 90), (-281, 96), (-297, 88), (-320, 82), (-335, 77), (-381, 72), (-404, 72)]
PORT = [(-404, -46), (-381, -47), (-363, -50), (-340, -57), (-307, -85), (-297, -92), (-289.8, -87.5), (-224.7, -87.5),
        (-208, -91), (-180, -98), (-170, -91), (-37, -91), (11, -91), (36, -94), (56, -97), (80, -104), (131, -104),
        (146, -100), (163, -87), (170, -80), (211, -47), (231, -48), (273, -45), (316, -43), (344, -39), (400, -36), (414, -24)]
OUT = [(x, f) for f, x in STBD] + [(x, f) for f, x in PORT]        # (X, f) polygon, clockwise seen from above

def edge_x(f, side):
    """deck edge X at f on one side (side +1 starboard, -1 port)"""
    T = STBD if side > 0 else PORT[::-1]
    T = sorted(T, key=lambda p: p[0])
    fs = [p[0] for p in T]; xs = [p[1] for p in T]
    return float(np.interp(f, fs, xs))

# hull below the overhang: waterline and overhang-underside half widths
W_WL = [(-404, 30), (-370, 38), (-330, 45), (-250, 51), (150, 51), (250, 46), (300, 36), (340, 22), (366, 8), (375, 0)]
W_K = [(-404, 42), (-370, 47), (-330, 52), (-250, 55), (150, 55), (250, 50), (290, 44)]
STEM = [(ZB, 374.6), (0, 375), (8, 376.3), (16, 379.5), (24, 384.9), (ZK, 396.5), (42, 406), (ZD, 414)]
# bow profile (z, f): NIMZ_12 curve from the Kitty Hawk stem (near-vertical low, raked forward up top; Kuoyi 2026-12-20)
BOW_Z = [ZB, 0, 12, 24, ZK, 42, ZD]                               # extra hull levels forward of F_FLARE (high LOD) so the stem curves
F_STERN = -400                                                       # transom (side view x 2304..2322)
F_FLARE = 290                                                        # forward of this the hull flares straight up to the deck edge

def w_wl(f): return float(np.interp(f, [p[0] for p in W_WL], [p[1] for p in W_WL]))
def stem(z): return float(np.interp(z, [p[0] for p in STEM], [p[1] for p in STEM]))

# deck-edge elevators (Phase 1: drawn static at deck level). (f0, f1) aft/fwd, X inner/outer, chamfer corner
ELEV = [  # name, polygon (X, f)
    ('E1', [(89.4, 98.4), (68.7, 90.0), (50.6, 90.0), (50.6, 31.5), (89.4, 31.5)]),
    ('E2', [(89.4, -16.6), (68.7, -25.0), (50.6, -25.0), (50.6, -83.6), (89.4, -83.6)]),
    ('E3', [(89.4, -210.6), (68.7, -219.0), (50.6, -219.0), (50.6, -277.5), (89.4, -277.5)]),
    ('E4', [(-48.8, -234.8), (-85.7, -224.7), (-85.7, -289.8), (-48.8, -289.8)]),
]

# island footprint (plan) and EXE spawn point of ~nimzt.OT (world 360, 0, -195 -> vu 90, -48.75; origin on the deck)
ISL = dict(f0=-172.2, f1=-94.4, x0=56.1, x1=83.2)
NIMZT_ORIGIN = (90.0, -48.75)

# weapons sponsons (f, X, radius): Mk 29 NATO Sea Sparrow, RAM, Phalanx CIWS
SPONSONS = [('NSSM', 245, 60, 10), ('CIWS', 245, -58, 9), ('NSSM', -322, -66, 9), ('RAM', -292, 97, 7), ('CIWS', -395, -40, 6)]

# catapults ((start f, X), (bow end f, X)) from the plan: bow 1 (starboard, toes 6 deg to port) / 2, waist 3 / 4 on the angled deck
JBD_HINGE, JBD_LEN, JBD_W = 26, 11, 16     # jet blast deflector: hinge behind the launch point, plate length, width (vu)
JBD_FRAME_CATS = (1,)   # deck-map JBD frame only for the player catapult (F2 0x11)
CATS = [((121, 47.8), (401, 18.8)), ((115, -11.2), (401, -11.2)), ((-108.9, -45.9), (176.9, -68.7)), ((-163.2, -70.5), (155.2, -71.3))]
# angled-deck landing lane AS PAINTED on the deck map (NIMZ_18, Kuoyi 2026-12-20: wires were off the painted lane).
# The deck map is the factory deck squeezed 1.283x in X, so the stock lane (11 deg, F2 point 0x18 = -2002) is 8.7 deg here.
# Line through the factory wire boxes 0x12..0x15 mapped onto our deck; they also match the real 3-view (f -191..-269).
LAND = ((-391.0, 6.3), (169.7, -79.5))
LANG = 8.70
def lc(f):
    """landing centreline X at f"""
    (fa, xa), (fb, xb) = LAND
    return xa + (xb - xa) * (f - fa) / (fb - fa)
WIRES = [-272.5, -246.6, -218.1, -190.1]                              # 4 arresting wires (factory wire boxes mapped onto our deck)
