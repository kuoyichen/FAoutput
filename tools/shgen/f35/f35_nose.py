#!/usr/bin/env python3
"""F35A_51 / F35C_7 chined nose (Kuoyi 2026-12-06: "the F-35 nose has a clear line along each side, like F22.SH's
nose; make it F-22 style").  Used by f35a.py (CHINE):

  * dropped(F): the Yak nose faces ahead of RING (every corner on the ring or at fwd >= 72), not the windscreen /
    canopy (colour 0) and not the EOTS pod under the chin
  * faces(): the new nose as f35_order EXTRA_FACES with their own Gouraud (F6) normals

Nose rule (Kuoyi 2026-12-06): few long panels, one mid ring, Gouraud.  Section = chine section: flat top, upper
flank down and out to the chine (the widest point), lower flank in and down to a flat bottom.  Two normal groups:
upper (top + upper flank) and lower (lower flank + bottom); a chine corner gets each group's own normal (own vertex
slot), so FA shades the chine as a crisp line while each side stays smooth.
Coordinates (x, fwd, up), final (after f35a.NOSE61).  The model's centre line is x 0.5 (left side 1 inboard).
"""
import os
import numpy as np

# ring behind the new nose, right side top -> bottom, then the left side bottom -> top (existing points)
R = {'top': (3, 74, 1), 'sh': (5, 70, 1), 'ch': (6, 71, -1), 'lo': (5, 71, -9), 'bot': (6, 66, -11)}
L = {'top': (-2, 74, 1), 'sh': (-4, 70, 1), 'ch': (-5, 71, -1), 'lo': (-4, 71, -9), 'bot': (-5, 66, -11)}
RING = set(R.values()) | set(L.values())
MID = 84
MR = {'top': (2, MID, -2), 'ch': (4, MID, -4), 'lo': (3, MID, -7), 'bot': (1, MID, -8)}   # top on the 3-view profile; bottom above the EOTS top (up -10 at fwd 74)
ML = {k: (1 - v[0],) + v[1:] for k, v in MR.items()}
TIP_R, TIP_L = (1, 95, -6), (0, 95, -6)
COL = 155
FL = int(os.environ.get('F35_NOSE_FL', '663'), 16)   # 0x663: u16 index, byte plane point, normal, lit, Gouraud, colour


def dropped(F):
    P = [tuple(q) for q in F['P']]
    col = F['col'] & 0xFF
    if col in (88, 92) or (col == 156 and all(q[2] <= -10 for q in P)): return False      # EOTS
    return all(q in RING or q[1] >= 72 for q in P)


def _side(S, M, T):
    """faces of one side: (points, group)"""
    U = [([S['top'], S['sh'], S['ch']], 'U'), ([S['top'], S['ch'], M['ch']], 'U'), ([S['top'], M['ch'], M['top']], 'U'),
         ([M['top'], M['ch'], T], 'U')]
    W = [([S['ch'], S['lo'], M['lo']], 'W'), ([S['ch'], M['lo'], M['ch']], 'W'),
         ([S['lo'], S['bot'], M['bot']], 'W'), ([S['lo'], M['bot'], M['lo']], 'W'),
         ([M['ch'], M['lo'], T], 'W'), ([M['lo'], M['bot'], T], 'W')]
    return U + W


def geometry():
    F = _side(R, MR, TIP_R) + _side(L, ML, TIP_L)
    F += [([R['top'], L['top'], ML['top'], MR['top']], 'U'), ([MR['top'], ML['top'], TIP_L, TIP_R], 'U'),
          ([R['bot'], L['bot'], ML['bot'], MR['bot']], 'W'), ([MR['bot'], ML['bot'], TIP_L, TIP_R], 'W')]
    return F


def _normal(P, hint):
    P = [np.array(q, float) for q in P]
    n = np.zeros(3)
    for j in range(len(P)): n += np.cross(P[j], P[(j + 1) % len(P)])
    a = np.linalg.norm(n); n /= a
    if np.dot(n, hint) < 0: n = -n
    return n, a / 2


def _hint(P):
    c = np.mean(np.array(P, float), 0)
    return c - np.array((0.5, c[1] - 6, -4.0))        # outward and a little forward


def faces():
    G = geometry()
    for P, g in G:                                     # quads must be planar
        if len(P) == 4:
            n, _ = _normal(P, _hint(P))
            d = [float(np.dot(n, np.array(q, float) - np.array(P[0], float))) for q in P]
            assert max(map(abs, d)) < 0.05, (P, d)
    acc = {}
    for P, g in G:
        n, a = _normal(P, _hint(P))
        for q in P: acc[(q, g)] = acc.get((q, g), 0) + n * a
    out = []
    for P, g in G:
        recs = []
        for q in P:
            v = acc[(q, g)]; v = v / np.linalg.norm(v)
            # F6: colour, i8 normal (x, up, fwd); the file frame here is (x, fwd, up)
            recs.append(bytes([COL]) + np.array([round(v[0] * 127), round(v[2] * 127), round(v[1] * 127)], np.int8).tobytes())
        out.append((list(P), COL, FL, tuple(_hint(P)), recs))
    return out


if __name__ == '__main__':
    for e in faces(): print(e[0], [r.hex() for r in e[4]])
