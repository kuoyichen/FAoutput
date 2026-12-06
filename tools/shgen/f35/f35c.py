#!/usr/bin/env python3
"""F35C (carrier version) from the F35A build (Kuoyi 2026-12-03: "start F35C.SH from this version: bigger wing,
wing fold, arresting hook like the F18; the picture is the F-35C reference for the wing size").

Wing size from the reference plan view (normalised to this model's length, nose 95 .. tailplane tip -62):
leading edge one straight line from the root (18, 20) to the tip (66, -9), tip chord -9 .. -23.4, trailing edge
(14, -37) .. (66, -23.4); the F35A wing is root (18, 20), LE kink (30, 7), tip (55, -11) .. (55, -25), TE
(14, -37) (30, -32) (55, -25).  WMAP keeps every point at |x| <= 18 (body) and moves a wing point by its span
station (stretched from x 18) and its chord fraction (between the A's LE and TE at that station, placed between
the C's).  The left wing is 1 inboard of the right in this model (tip -54), kept.

Usage: f35c.py SH/F35A.SH p.PIC OUT.SH OUT.PIC
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f35a, f35_ctl

X0 = 18                                         # wing root station (unchanged inboard of it)
A_LE = [(18, 20), (30, 7), (55, -11)]
A_TE = [(14, -37), (30, -32), (55, -25)]
C_TIP = 66
C_LE = [(18, 20), (66, -9)]
C_TE = [(14, -37), (66, -23.4)]
# F35C_2 (Kuoyi 2026-12-04: "start F-35C again from F35A_50; the differences are mainly the wing and the tails",
# with an F-35C 3-view; registered on the fuselage, ~2 px per unit): wing tip +-67 chord -9 .. -25.5, leading edge
# (30, 14) (48.5, 3) (67, -9), trailing edge (23.5, -35.6) .. (59, -26.7); tailplane tip +-44.5 chord -48 .. -57;
# fin (side) LE (-33, up 5) .. (-48, up 22), TE (-54, up 3) .. (-64, up 22), front view tip x ~23.6 at up 22
C_TIP = 67
C_LE = [(18, 20), (30, 14), (67, -9)]
C_TE = [(14, -37), (67, -25.5)]
# tailplane tips (final main-LOD points (x, fwd, up)); the left side is 1 inboard as the rest of the model
STAB_C = {(38, -50, -6): (44, -48, -6), (38, -62, -6): (44, -57, -6),
          (-37, -50, -6): (-43, -48, -6), (-37, -62, -6): (-43, -57, -6)}
# fins: root on the back crease (x 11 / -10, up -2) fwd -27 .. -51 (the 3-view's LE / TE lines down to up -2), tip
# up 19 (the A's 17 + the 3-view's 2 extra height), chord -45 .. -62, x 22 / -21
FIN_C = {(11, -20, -2): (11, -27, -2), (11, -46, -2): (11, -51, -2), (21, -39, 17): (22, -45, 19), (21, -55, 17): (22, -62, 19),
         (-10, -20, -2): (-10, -27, -2), (-10, -46, -2): (-10, -51, -2), (-20, -39, 17): (-21, -45, 19),
         (-20, -55, 17): (-21, -62, 19)}
S = (C_TIP - X0) / (55 - X0)
FMIN = -40                                      # wing only: the tailplanes (fwd <= -41) get STAB_C instead


def _pl(P, x):
    """piecewise-linear through P (extended past both ends)"""
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        if x <= x1 or (x1, y1) == P[-1]: return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def wmap_f(x, fwd):
    ax = abs(x) + (1 if x < 0 else 0)            # left wing 1 inboard: work in right-wing stations
    if ax <= X0 or fwd < FMIN: return x, fwd
    le, te = _pl(A_LE, ax), _pl(A_TE, ax)
    t = (le - fwd) / (le - te)
    ax2 = X0 + (ax - X0) * S
    le2, te2 = _pl(C_LE, ax2), _pl(C_TE, ax2)
    f2 = le2 - t * (le2 - te2)
    x2 = ax2 if x > 0 else -(ax2 - 1)
    return int(round(x2)), int(round(f2))


def setup():
    f35a.WMAP = wmap_f
    f35a.HOOK = True
    f35a.TEXNAME = b'_f35c.PIC'
    # plan-view texture: the wing now reaches +-67; 1.25 px per unit keeps it left of the fin texture (u 176)
    f35a.TEX_X = (-68, 68); f35a.TEX_S = 1.25
    f35a.C_MAP = {**STAB_C, **FIN_C}
    f35a.STAB_TIP = ((44, -48), (44, -57))
    f35a.FIN_POLY = [(-27, -2), (-45, 19), (-62, 19), (-51, -2)]
    f35a.FIN_F = (-64, -26)
    f35a.ORDER_EPS = 1.0                       # F35C_9: 1.0 like F35A_59 (intake-ramp see-through); was 0.8 (checker: 0.5 -> 4964 px, 0.8 -> 3124)
    # ailerons: the A's hinge line through the map; outer wing faces start outboard of the A's x 30 station
    f35_ctl.HINGE = {k: tuple(wmap_f(*p) for p in v) for k, v in f35_ctl.HINGE.items()}
    f35_ctl.WING_XMIN = wmap_f(28.5, -10)[0] - 0.5
    f35_ctl.WING_FMAX = 14
    # F35C_3 (Kuoyi: "make the folding wing, the ailerons may have to shrink to the folding part"): fold hinge x 48 /
    # -47 (f35_fold.py); the ailerons only on the panel, x 50 .. 64 on the same hinge line
    f35a.FOLD = True
    (a, b) = f35_ctl.HINGE['R']; f35_ctl.HINGE['R'] = ((50, round(a[1] + (b[1] - a[1]) * (50 - a[0]) / (b[0] - a[0]))), b)
    (a, b) = f35_ctl.HINGE['L']; f35_ctl.HINGE['L'] = ((-49, round(a[1] + (b[1] - a[1]) * (-49 - a[0]) / (b[0] - a[0]))), b)


if __name__ == '__main__':
    import hashlib
    setup()
    pb = bytearray(open(sys.argv[2], 'rb').read())
    out = f35a.build(open(sys.argv[1], 'rb').read(), pic=pb)
    open(sys.argv[3], 'wb').write(out); open(sys.argv[4], 'wb').write(pb)
    print(hashlib.md5(out).hexdigest(), len(out), 'hinge', f35_ctl.HINGE, 'xmin', f35_ctl.WING_XMIN)
