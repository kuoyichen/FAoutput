"""TCS Tiger's Claw CV-07 (Bengal class strike carrier, Wing Commander) - shared geometry constants.
Kuoyi 2026-12-22: all-new shape from his 4 references (render, 3-view, CV-07 concept art, WC1 sprite views);
only the arresting wires / JBD / carrier collision boxes are borrowed from our CVN68 work.

Coordinates: vu = 0.4 m, (x starboard, f forward, z up), origin = object origin (FA PT centre).
Length 850 vu = 340 m (stern f -425, prong tips f +425); flight deck between the two forward prongs.
"""

L_AFT, L_FWD = -425.0, 425.0

# stern block (engines + bridge base)
SB_F0, SB_F1 = -425.0, -215.0          # aft face .. front face
SB_HW, SB_HW2 = 120.0, 100.0           # half width at mid / at chamfer
SB_ZT, SB_ZB = 38.0, -36.0             # top / bottom

# forward deck section + prongs
D_F0, D_F1 = -425.0, 345.0             # flight deck (landable) aft end .. front end
# v2 (Kuoyi 2026-12-22): the deck runs through the stern block to the stern (landing from behind)
H_F0 = -215.0                          # deck hull starts at the stern block front face
ZD = 8.0                               # flight deck top
DECK_HW = 55.0                         # flight deck half width (= prong inner face)
RAIL_Z = 22.0                          # prong top
PR_OUT = 80.0                          # prong outer top edge
PR_MID = 88.0                          # prong outer mid (widest)
PR_BOT = 78.0                          # prong outer bottom
HULL_ZB = -30.0                        # deck hull bottom
KEEL_HW = 42.0

# side arms + leg pods
ARM = [(SB_HW, -405.0), (182.0, -372.0), (192.0, -262.0), (SB_HW, -228.0)]   # plan outline (x, f), stbd
ARM_Z0, ARM_Z1 = 6.0, 20.0
POD = (166.0, 202.0, -385.0, -240.0, -46.0, 12.0)    # x0 x1 f0 f1 z0 z1 (stbd)

# bridge tower on the stern block
# v2: smaller, on the starboard side block (the deck runs between the side blocks)
BR1 = (68.0, 110.0, -300.0, -248.0, SB_ZT, 50.0)
BR2 = (76.0, 102.0, -292.0, -260.0, 50.0, 62.0)
BR_X = 89.0                            # bridge centre line
EYE = (89.0, -259.0, 59.0)             # cockpit eye: front of the upper bridge level

# landing gear (always down in v1): pads touch z = ZG
ZG = -72.0
GEAR = [(184.0, -312.0, POD[4]), (-184.0, -312.0, POD[4]), (70.0, 255.0, -24.0), (-70.0, 255.0, -24.0)]

# carrier ops (F2 units = vu * 4)
WIRES_F = [-352.0, -325.0, -298.0, -271.0]       # 0x12 (aft) .. 0x15 (fwd); v2: moved aft with the deck
WIRE_X = (-46.0, 46.0)
CAT = (0.0, 190.0)                               # catapult start (x, f)
JBD_F = 164.0                                    # JBD hinge line behind the cat start (tc_jbd: CAT - 26)
# v7 (Kuoyi 2026-12-22): the prong tops of the middle third are pressed down to the deck = parking aprons,
# 3 spots per side, marked at 45 deg pointing forward (nose toward the bow and the deck centre); the bow spots in
# front of the catapult are gone.  JBD removed.
MID_F = (-142.0, 142.0)                          # flattened rail zone (deck level)
MID_RAMP = 6.0                                   # rail top ramps down over 6 vu at each end
PARK_X = 66.0                                    # spot centre |x| on the apron (apron x 55..80)
PARK_F = [-96.0, 0.0, 96.0]
SPOTS = [(s * PARK_X, f) for f in PARK_F for s in (1, -1)]

# palette
GREYR = [0x91, 0x93, 0x95, 0x97]
GREYD = [0x95, 0x97, 0x99, 0x9b]
GREEN = [0x66, 0x67, 0x68, 0x6a]
DARK = [0x9b, 0x9c, 0x9d, 0x9e]
C_DECK, C_UNDER, C_NOZ, C_GLOW = 0x96, 0x99, 0x9d, 0xa8
