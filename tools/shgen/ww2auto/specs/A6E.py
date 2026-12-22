# Grumman A-6E Intruder (TRAM era), tactical paint: medium grey upper / light grey lower, white radome, black
# anti-glare panel, spine stripe and fin (Kuoyi's A6E_color.png, VMA(AW) "WL").  Geometry: A6_geom.py (shared with A6A).
NAME = BASE = 'A6E'
exec(open(os.path.join(HERE, 'specs', 'A6_geom.py')).read())
FOLD = dict(x=HINGE, roll=120.0, extra=fold_extra)

LGG, LGG2, WHT, BLK, YEL, DGR = 154, 153, 149, 158, 145, 155
FRAMES = (5.4, 13.6, 20.9, 30.5, 40.1)


def _side(s, z, left):
    if s < 4.6 and z < 1.6: return YEL                                   # yellow radome
    if 4.6 <= s < 6.6 and z > 1.25: return BLK                           # anti-glare panel ahead of the windscreen
    if 6.9 < s < 7.5 and -0.9 < z < 1.55: return BLK                     # intake lips
    if 29.9 < s < 30.7 and -2.7 < z < -0.6: return BLK                   # J52 nozzles
    if s > 43.0 and z > 2.5: return BLK                                  # black fin
    if z < -2.0: return WHT                                              # light grey belly / keels
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(LGG, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 4.6: return YEL
    on_fus = ax < fus_w(s) + 0.15
    if not bottom and 4.6 <= s < 6.6 and on_fus: return BLK              # anti-glare panel
    if bottom: return seam_col(WHT, seam_wing_generic(s, ax, True, panels=(HINGE,)) if not on_fus else None)
    if on_fus and 13.6 < s < 54 and ax < 0.35: return BLK                # black spine stripe
    if on_fus: return seam_col(LGG, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 42.0 and ax < 10.6: return seam_col(LGG, None)                # stabilator
    if on(ax, HINGE, 0.06): return LGG2                                  # fold line
    return seam_col(LGG, seam_wing_generic(s, ax, False, panels=(HINGE,)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
