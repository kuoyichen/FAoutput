#!/usr/bin/env python3
"""A-7 Corsair II pylons and stores (Kuoyi 2026-12-26: "依據我給你的 PT 做派龍 武器掛載", outermost pylon right at the
wing fold).  Same machinery and store shapes as the approved A-4 (tools/shgen/a4/a4_stores.py on f18_stores.py: the SH
reads the drawn aircraft's station records and draws what is loaded, pylons hidden while their station was empty at
take-off, X fins on every finned store, store BODY top on the pylon bottom).

Kuoyi's A7.PT stations (x, up, fwd = FA launch point = default store centre; each a mirrored pair, count 2):
  hp4  AIM-9 (AIM9M.JT = AIM-9L)  (+-8, -12, 2)   fuselage-side rails below the wing root (fuselage side x 7)
  hp5  F350.GAS 300 gal tank       (+-13, -4, 11)  inboard wing pylons (wing underside up 3.5)
  hp6  MK84.JT                     (+-22, -4, 6)   middle pylons (underside 2.8)
  hp7  AGM88.JT HARM               (+-31, -4, 3)   outboard pylons (underside 2.2), outer side x 32 at the fold (x 33/34)
Right store of a pair = rank 2 (FA fires it first), left = rank 1.  Pylon tops stay between the wing LE and the flap
hinge (LE fwd 18 / 12 / 5, hinge -17 / -18 / -19 at x 13 / 22 / 31); the AIM-9 rail is a 2-wide block on the fuselage
side.  Rocket pods get the A-4 tube-mouth front (picture painted into _A7.PIC by a7_pic.py); AGM-65 = Maverick shape.
Usage: python3 a7_stores.py IN.SH OUT.SH [--static]
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [HERE, SG, os.path.join(SG, 'a4')]
import f18_stores as S
import a4_stores as A                     # store shapes / names / X fins (configures S for the A-4: slots redone below)
import f4j_stores as F4
import fa_weapons
from f18g_growler import lathe

T, A9, ARM, K84, ROCKET = S.TANK, S.AIM9, S.ARM, A.K84, A.ROCKET
S.KIND_POS.clear()


LAU_UV = (220, 480, 251, 519)             # free white block in _A7.PIC (no face UV there); a7_pic.py paints the tubes
A.LAU_UV = LAU_UV                         # a4_stores.faces_bytes maps HOLE faces onto it


def pod():
    """LAU-10/61/68 rocket pod, flat front with the tube-mouth picture (Kuoyi 2026-12-27 "火箭筒前面有孔洞")"""
    r = 2.5; e = r * .7
    sec = [(0, r), (e, e), (r, 0), (e, -e), (0, -r), (-e, -e), (-r, 0), (-e, e)]
    V, F, rings = lathe(sec, [(13, 1, -r), (11, 1, -r), (-13, 1, -r)], A.WHITE)
    front = set(rings[0])
    return V, [(fl, A.HOLE if set(q) == front else col, q) for fl, col, q in F]


S.SHAPES[ROCKET] = pod
S.SHAPES[ARM] = A.xfin('HARM.SH')         # default AGM-88 HARM (the A-4 used the Maverick shape for every AGM)
# Kuoyi 2026-12-27 "Maverick 畫成 Maverick 的外型": AGM-65 gets the (unused, empty) JDAM kind with the Maverick shape
MAV = S.JDAM
S.SHAPES[MAV] = A.mav
S.NAMES.insert(0, (b'AGM-', b'6', MAV))
S.XFIN_KINDS = tuple(S.XFIN_KINDS) + (MAV,)
S.SHAPES[A.K83] = A._empty                # file-size budget (65,024 B): MK-83 is drawn with the Mk-82 shape
S.SHAPES[A.LGB] = A._empty                # file-size budget for the Maverick: Paveway (GBU-) drawn with the Mk-82 shape too
S.NAMES[:] = [(n, k, A.BOMB if kind in (A.K83, A.LGB) else kind) for n, k, kind in S.NAMES]

import numpy as np
import struct
import sh_crashfix as CF
TRI_T = float(os.environ.get('A7_TRI_T', '0.7'))
STATS = [0, 0]


def no_lines(fn):
    """Drop zero-area faces (all corners on one line) from a store shape.  A-4 X fins turned 45 deg and rounded to whole
    units can collapse a small fin into a line (HARM mid fins: (1,-12,-2) (1,-13,-2) (1,-9,-2)); FA's flat filler ran
    off the screen on it and wrote over the SH's own tank part (fa_render, A7_3 build), so such faces are removed and the
    X-fin draw groups are renumbered."""
    def f():
        fa_weapons.LAST_GROUPS = None
        V, F = fn()
        G = fa_weapons.LAST_GROUPS
        def area(q):
            n = [0.0, 0.0, 0.0]
            for k in range(len(q)):
                a, b = V[q[k]], V[q[(k + 1) % len(q)]]
                n[0] += a[1] * b[2] - a[2] * b[1]; n[1] += a[2] * b[0] - a[0] * b[2]; n[2] += a[0] * b[1] - a[1] * b[0]
            return sum(x * x for x in n)
        keep = [k for k, x in enumerate(F) if area(x[2]) > 1e-9]
        # Kuoyi 2026-12-27 crash dump (external view from behind, A7_4): FA's flat filler 0x4C6ECC leaked 16 B of
        # stack on a small store-shape pentagon squeezed concave by eye-space rounding (classic negative-span crash).
        # Store faces with >= 4 corners and a corner closer than TRI_T units to its neighbours' line are drawn as
        # triangles (sh_crashfix.triangulate fan), only in these new store shapes.
        out, new = [], {}
        for k in keep:
            fl, col, q = F[k]
            q = [q[j] for j in range(len(q)) if tuple(V[q[j]]) != tuple(V[q[j - 1]])]   # repeated corner
            if len(q) < 3: new[k] = []; continue
            if col == A.HOLE:                      # pod front picture: keep one face, straight-edge corners dropped
                P = [np.array(V[i], float) for i in q]
                q = [q[j] for j in range(len(q)) if np.linalg.norm(np.cross(P[j] - P[j - 1], P[(j + 1) % len(q)] - P[j])) > 1e-9]
                new[k] = [len(out)]; out.append((fl, col, q)); continue
            P = [np.array(V[i], float) for i in q]
            if len(q) >= 4 and CF.metric(P) < TRI_T:
                tris = CF.triangulate(P)
                new[k] = list(range(len(out), len(out) + len(tris)))
                out += [(fl, col, [q[i] for i in t]) for t in tris]
                STATS[0] += 1; STATS[1] += len(tris) - 1
            else:
                new[k] = [len(out)]; out.append((fl, col, q))
        if G: fa_weapons.LAST_GROUPS = {g: [j for k in ks if k in new for j in new[k]] for g, ks in G.items()}
        if len(keep) < len(F): print('  store shape: %d zero-area face(s) dropped' % (len(F) - len(keep)))
        return V, out
    return f


for _k in list(S.SHAPES): S.SHAPES[_k] = no_lines(S.SHAPES[_k])

PT = {4: (8, -12, 2), 5: (13, -4, 11), 6: (22, -4, 6), 7: (31, -4, 3)}
DEF = {4: A9, 5: T, 6: K84, 7: ARM}
UNDER = {4: -11, 5: 3.5, 6: 2.8, 7: 2.2}          # fuselage lower corner / wing underside over the station
LE = {5: 18, 6: 12, 7: 5}                          # wing leading edge fwd at the pylon
HINGE = {5: -17, 6: -18, 7: -19}                   # flap hinge fwd
# Kuoyi 2026-12-27 (A7_3 in game): inner pylons came out through the wing, outer top 1 unit shorter.  Kuoyi's edit
# moved the LE back (real LE ~17 / 9 / 2 at x 13 / 22 / 31), so the old LE limit let the pylon tops stick out ahead of
# the LE.  TOPF = top front where the wing upper surface (ray-cast on his A7_2 faces) is >= ~1 unit above the
# pylon top at both pylon sides; the bottom front is at most 4 ahead of it.  Outer pylon top 1 lower (upper surface
# 4.1-4.3 there, underside 2.1).
TOPF = {5: 12, 6: 5, 7: -2}
TOP_DROP = {5: 0, 6: 0, 7: 1}
ATT = {st: round(u + S.top_of(DEF[st])) for st, (x, u, f) in PT.items()}
S.SLOTS = {}
for st, (x, u, f) in PT.items():
    S.SLOTS['R%d' % st] = (st, 2, DEF[st], (x, ATT[st], f))
    S.SLOTS['L%d' % st] = (st, 1, DEF[st], (-x, ATT[st], f))
# Kuoyi 2026-12-27 15:21: the A-7E carries the A-6's six-pack too: MK82X2.JT (short "MK-82", long "Mk-82 Slick x2",
# 2 bombs a round) x 6 on the middle wing pylons (station 6), drawn bomb by bomb in two T groups of 3 (no rack beam,
# like the A-6: one Mk-82 each side of the pylon and one under it), and each round takes a pair off.  Kind PAIR = a
# part that only C4-calls the Mk-82 part; the station's main slot is the rear lower bomb.
PAIR = len(S.SHAPES) + 1
S.SHAPES[PAIR] = S.SHAPES[A.BOMB]
S.RAW_PARTS = dict(getattr(S, 'RAW_PARTS', {}) or {})
S.RAW_PARTS[PAIR] = lambda HDR: (HDR + struct.pack('<BB6h', 0xC4, 0, 0, 0, 0, 0, 0, 0) + b'\0\0' + b'\0\0', [(0, A.BOMB)])
S.MULTI = list(S.MULTI) + [(b'MK-8', b'x2', PAIR)]
PAIR_ST = (6,)
SH_L, SH_R, SH_UP = -4, 5, 6                       # shoulder C4 x from the pylon's low-x edge, up from the pylon bottom
G_F, G_R = 15, -7                                  # front / rear group C4 fwd from the PT point (bomb part fwd -13..7)
PER = [('fo', 'out', G_F), ('fi', 'in', G_F), ('fl', 'low', G_F), ('ro', 'out', G_R), ('ri', 'in', G_R)]
for st in PAIR_ST:
    x, u, f = PT[st]
    for nm, sx in (('R', 1), ('L', -1)):
        s = '%s%d' % (nm, st); r0 = S.SLOTS[s][1]
        X0 = x if sx > 0 else -x - 1
        S.KIND_POS[(s, PAIR)] = (X0, ATT[st], f + G_R)
        for i, (key, where, g) in enumerate(PER):
            dx = {'low': 0, 'out': SH_R if sx > 0 else SH_L, 'in': SH_L if sx > 0 else SH_R}[where]
            S.SLOTS[s + key] = (st, r0 + 2 * (2 - i // 2), A.BOMB, (X0 + dx, ATT[st] + (0 if where == 'low' else SH_UP), f + g))
            S.SLOT_KINDS[s + key] = (PAIR,)
# fuselage rails carry AIM-9 only (real A-7 stations 4/5); Maverick not on the inboard pylons (file-size budget)
_NK = len(S.SHAPES) + 1
for _s in ('R4', 'L4'): S.SLOT_KINDS[_s] = (0, A9)
for _s in ('R5', 'L5'): S.SLOT_KINDS[_s] = tuple(k for k in range(_NK) if k != MAV)
S.FALL_SLOTS = {'R5': 0, 'L5': 1, 'R6': 2, 'L6': 3}

S.PYLONS = {}
for st, (x, u, f) in PT.items():
    h = math.ceil(UNDER[st] - ATT[st]) + 1         # 1 unit into the wing / fuselage
    if st == 4:                                    # rail: x 7..9 (fuselage side 7), 14 long
        bot = top = (f + 7, f - 7)
        for side, nm in ((1, 'R'), (-1, 'L')):
            S.PYLONS['py%s4' % nm] = F4.solid([(side, h, -side, h, top[0], top[1]), (side, 0, -side, 0, bot[0], bot[1])])
        continue
    h -= TOP_DROP[st]
    bot = (min(f + 7, TOPF[st] + 4), f - 8)
    top = (min(f + 7, LE[st] - 1, TOPF[st]), max(f - 8, HINGE[st] + 2))
    print('pylon', st, 'height', h, 'bottom', bot, 'top', top)
    for side, nm in ((1, 'R'), (-1, 'L')):
        S.PYLONS['py%s%d' % (nm, st)] = A.vpylon(side, h, bot, top)


def pylon_units():
    out = []
    for s, (st, rank, d, ps) in S.SLOTS.items():
        if len(s) > 2: continue                    # the six-pack's extra bomb slots have no pylon
        out.append(('py' + s, 'py' + s, (ps[0], ps[1], 0), UNDER[st] if st != 4 else -10))
    return out


S.PYLON_UNITS = pylon_units


# Kuoyi 2026-12-27: the inner pylons showed through the wing from above.  The default placer put them at 0xe95
# behind an x plane (x + at 13 / 22), so with the eye outboard of the pylon it was drawn after the wing.  Use the
# measured placer (tools/shgen/sh_order.py: painter vs depth from ~80 eye positions), pylons first.
def placer(c, ROOT, ugeo, ubox):
    import sh_order
    big = sorted(ugeo, key=lambda u: -(ubox[u][1][0] - ubox[u][0][0]) * (ubox[u][1][1] - ubox[u][0][1]) * (ubox[u][1][2] - ubox[u][0][2]))
    order = [u for u in big if u.startswith('py')] + [u for u in big if not u.startswith('py')]
    plan, refs, *_ = sh_order.place(c, ROOT, ugeo, ubox, order)
    plan = {T: [(u, n, tuple(int(math.floor(v + 0.5)) for v in d)) for u, n, d in L] for T, L in plan.items()}
    return plan, refs


S.PLACER = placer

if __name__ == '__main__':
    S.main()
