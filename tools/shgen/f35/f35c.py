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
S = (C_TIP - X0) / (55 - X0)


def _pl(P, x):
    """piecewise-linear through P (extended past both ends)"""
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        if x <= x1 or (x1, y1) == P[-1]: return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def wmap_f(x, fwd):
    ax = abs(x) + (1 if x < 0 else 0)            # left wing 1 inboard: work in right-wing stations
    if ax <= X0: return x, fwd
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
    # plan-view texture: the wing now reaches +-66; 1.25 px per unit keeps it left of the fin texture (u 176)
    f35a.TEX_X = (-68, 68); f35a.TEX_S = 1.25
    # ailerons: the A's hinge line through the map; outer wing faces start outboard of the A's x 30 station
    f35_ctl.HINGE = {k: tuple(wmap_f(*p) for p in v) for k, v in f35_ctl.HINGE.items()}
    f35_ctl.WING_XMIN = wmap_f(28.5, -10)[0] - 0.5
    f35_ctl.WING_FMAX = 14


if __name__ == '__main__':
    import hashlib
    setup()
    pb = bytearray(open(sys.argv[2], 'rb').read())
    out = f35a.build(open(sys.argv[1], 'rb').read(), pic=pb)
    open(sys.argv[3], 'wb').write(out); open(sys.argv[4], 'wb').write(pb)
    print(hashlib.md5(out).hexdigest(), len(out), 'hinge', f35_ctl.HINGE, 'xmin', f35_ctl.WING_XMIN)
