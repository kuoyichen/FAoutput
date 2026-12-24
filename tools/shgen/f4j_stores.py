#!/usr/bin/env python3
"""F-4J Phantom pylons and stores (Kuoyi 2026-12-24: "以我給你的 PT 為準繪製武掛與派龍，如同F18 但沒有鳳凰",
same method as the approved F15_8, which is f15/f15_stores.py over f18_stores.py).

Kuoyi's F4J.PT (x, up, fwd = store centre = FA launch point):
  hp4  (7, -10, 28)    AIM-7E x4: forward wells (+-7, 28) and aft wells (+-11, -19)  (PT v2 2026-12-24)
  hp5  (18, -12, 16)   AIM-9B inboard rail on the inboard wing pylon (x 21), L/R
  hp6  (24, -12, 7)    AIM-9B outboard rail on the same pylon, L/R
  hp7  (36, -14, -7)   F350 wing tank on the outboard pylon, L/R
The AIM-7s sit against the belly (up -8/-9) with no pylon. AIM-54 is drawn with the AIM-7 shape (no Phoenix).

Draw order: the F4J's wing is a flat plate at up -8/-9. The root node (6C eye up vs -8) draws the underside
subtree (A) first while the eye is above the wing and last while it is below. All stores form one group 'W'
that hangs on the root A branch with an eye up = -8 plane (eye below: after the underside, otherwise first =
covered by the wing). Inside W a small BSP sorts the stores by x (left/right, inboard/outboard: F15 lesson,
nearer stores are painted last), fore/aft between the two AIM-7 pairs, and pylon above store.
Usage: python3 f4j_stores.py IN.SH OUT.SH [--static]
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f18_stores as S
import fa_weapons
from f18g_growler import orient, FLAT, GREY

T, A9, A7 = S.TANK, S.AIM9, S.AIM7
BLUE = 170


def twosided_fins(V, F):
    """FA weapon fins are flat faces in the x = 0 or up = 0 plane, one-sided: add the reverse face (F8_9 lesson:
    fins vanished from above)."""
    G = list(F); have = {tuple(q) for _, _, q in F}
    for fl, col, q in F:
        if all(V[i][0] == 0 for i in q) or all(V[i][2] == 0 for i in q):
            r = q[::-1]
            if tuple(r) not in have: G.append((fl, col, r)); have.add(tuple(r))
    return V, G


def aim9b():
    """FA's AIM-9B (SIDEB.SH) with the F8_9 blue band and two-sided fins."""
    V, F = fa_weapons.load('SIDEB.SH')[:2]
    F = [(fl, BLUE if col in (152, 155, 156) and all(V[i][1] in (8, 9) for i in q) else col, q) for fl, col, q, *_ in F]
    return twosided_fins(V, F)


def aim7():
    V, F = fa_weapons.load('SPAR.SH')[:2]
    return twosided_fins(V, [f[:3] for f in F])


def _aim7_top():
    aim7(); return fa_weapons.LAST_TOP


def axis_fins(V, F):
    """make flat faces whose plane contains the weapon's long axis two-sided (X or + fins of bombs)"""
    import math
    cx = sum(v[0] for v in V) / len(V); cu = sum(v[2] for v in V) / len(V)
    G = list(F); have = {tuple(q) for _, _, q, *r in F}
    for f in F:
        fl, col, q = f[0], f[1], f[2]
        P = [V[i] for i in q]
        n = [0.0, 0.0, 0.0]
        for k in range(len(P)):
            a, b = P[k], P[(k + 1) % len(P)]
            n[0] += a[1] * b[2] - a[2] * b[1]; n[1] += a[2] * b[0] - a[0] * b[2]; n[2] += a[0] * b[1] - a[1] * b[0]
        L = math.sqrt(sum(v * v for v in n))
        if L < 1e-6: continue
        n = [v / L for v in n]
        dist = abs(n[0] * (P[0][0] - cx) + n[2] * (P[0][2] - cu))
        if abs(n[1]) < 0.05 and dist < 0.6 and tuple(q[::-1]) not in have:
            G.append((fl, col, q[::-1])); have.add(tuple(q[::-1]))
    return V, G


def _normal(V, q):
    P = [V[i] for i in q]; n = [0.0, 0.0, 0.0]
    for k in range(len(P)):
        a, b = P[k], P[(k + 1) % len(P)]
        n[0] += a[1] * b[2] - a[2] * b[1]; n[1] += a[2] * b[0] - a[0] * b[2]; n[2] += a[0] * b[1] - a[1] * b[0]
    return n


def _turns(V, q, n=None):
    """Corner turns of face q measured along normal n (default: its own area normal); all >= 0 = convex
    and wound like n."""
    P = [V[i] for i in q]; n = n or _normal(V, q)
    out = []
    for k in range(len(P)):
        a, b, d = P[k - 1], P[k], P[(k + 1) % len(P)]
        e1 = [b[j] - a[j] for j in range(3)]; e2 = [d[j] - b[j] for j in range(3)]
        cr = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
        out.append(sum(cr[j] * n[j] for j in range(3)))
    return out


def convex_split(V, F):
    """FA's polygon filler only takes convex faces: a concave face (MK84.SH's yellow nose 6-gon, F4E_4 crash
    2026-12-24 in the flat filler 0x4c6ecc) is cut along an inside diagonal into convex pieces (same flags and
    colour, same winding as the original)."""
    def split(q, nrm):
        ok = lambda p: min(_turns(V, p, nrm)) >= -1e-6 and max(_turns(V, p, nrm)) > 1e-6
        if ok(q): return [q]
        m = len(q)
        cuts = [(q[i:j + 1], q[j:] + q[:i + 1]) for i in range(m) for j in range(i + 2, m - (i == 0))]
        for a, b in cuts:
            if ok(a) and ok(b): return [a, b]
        for a, b in cuts:        # inside diagonal: both halves keep the original winding (positive area)
            if all(sum(x * y for x, y in zip(_normal(V, p), nrm)) > 0 for p in (a, b)) and (ok(a) or ok(b)):
                return split(a, nrm) + split(b, nrm)
        return [q]
    return [(fl, col, p) for fl, col, q in F for p in split(list(q), _normal(V, q))]


def mk84():
    """Kuoyi's symmetric MK84.SH (Kuoyi 2026-12-24: bombs drawn as MK84), fins two-sided, concave faces split."""
    V, F = fa_weapons.load('MK84.SH')[:2]
    return axis_fins(V, convex_split(V, [f[:3] for f in F]))


S.SHAPES[A9] = aim9b
S.SHAPES[S.BOMB] = mk84            # every MK-8x / CBU bomb -> MK-84
# GBU (laser and GBU-3x) -> PAVE (f18_stores' LGB part with its X-fin draw order); AGM -> the generic AIM shape
# (the F-4J carries no HARM): the HARM and JDAM parts are dropped to keep the file under 64 KB
S.NAMES[:] = [(a, b, (S.LGB if k == S.JDAM else S.AAM if k == S.ARM else k)) for a, b, k in S.NAMES]
S.SHAPES[S.ARM] = S.SHAPES[S.AAM]
S.SHAPES[S.JDAM] = S.SHAPES[S.AAM]
S.SHAPES[A7] = aim7
S.SHAPES[S.AIM54] = aim7          # no Phoenix: an AIM-54 on these stations is drawn as a Sparrow

PT = {3: (0, -14, -2), 4: (11, -10, -19), 5: (7, -10, 28), 6: (18, -12, 16), 7: (24, -12, 7), 8: (36, -14, -7)}
WING = {21: -8, 36: -9}            # wing plate height under each pylon (flat plate, up -8 at the root .. -9)
PX = 21                            # inboard pylon centre (between the two AIM-9 rails)


def att(st, kind, side=1):
    x, u, f = PT[st]
    return (side * x, round(u + S.top_of(kind)), f)


# Kuoyi's PT v2 (2026-12-24 17:10): hp4 = ALL FOUR Sparrows (count 4, drawn at the fore pair (+-7, 28) and the aft
# pair (+-11, -19)), hp5 inner AIM-9 (18), hp6 outer AIM-9 (24), hp7 tank (36); "掛幾枚就畫幾枚" -> count >= rank.
# Slot names keep the geometry keys of PT (4 aft, 5 fore, 6/7 AIM-9, 8 tank); the first field is the PT station.
S.SLOTS = {
    'R5': (4, 4, A7, att(5, A7, 1)), 'L5': (4, 3, A7, att(5, A7, -1)),
    'R4': (4, 2, A7, att(4, A7, 1)), 'L4': (4, 1, A7, att(4, A7, -1)),
    'R6': (5, 2, A9, att(6, A9, 1)), 'L6': (5, 1, A9, att(6, A9, -1)),
    'R7': (6, 2, A9, att(7, A9, 1)), 'L7': (6, 1, A9, att(7, A9, -1)),
    # hp7's PT x is -36 (the rails' +18/+24): FA releases its pair the other way round -> ranks swapped (Kuoyi 12-25
    # "外側掛架的投放順序跟掛載物消失順序相反")
    'R8': (7, 1, T, att(8, T, 1)),   'L8': (7, 2, T, att(8, T, -1)),
    # PT v3 (2026-12-24 17:22 "讓中線掛點可掛重物", "這個點不用畫派龍"): hp3 (0, -14, -2) centreline, any heavy
    # store, centred on the PT point, no pylon (belly flat at up -8)
    'C3': (3, 1, T, att(3, T, 1)),
}


def solid(sections, col=GREY):
    """Closed slab from top to bottom sections [(x out, up out, x in, up in, fwd front, fwd back)] (f15_stores)."""
    V = []
    for xo, uo, xi, ui, f0, f1 in sections:
        V += [(xo, f0, uo), (xo, f1, uo), (xi, f0, ui), (xi, f1, ui)]
    F = []
    for k in range(len(sections) - 1):
        a, b = 4 * k, 4 * k + 4
        seg = [(FLAT, col, [a, a+1, b+1, b]), (FLAT, col, [a+2, a+3, b+3, b+2]),
               (FLAT, col, [a, a+2, b+2, b]), (FLAT, col, [a+1, a+3, b+3, b+1])]
        if k == 0: seg.append((FLAT, col, [a, a+1, a+3, a+2]))
        if k == len(sections) - 2: seg.append((FLAT, col, [b, b+1, b+3, b+2]))
        cen = [sum(V[i][j] for i in range(a, b + 4)) / 8 for j in range(3)]
        F += orient(V, seg, cen)
    return V, F


def box(xs, us, fs, col=GREY):
    V = [(x, f, u) for x in xs for f in fs for u in us]
    q = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
    cen = (sum(xs) / 2, sum(fs) / 2, sum(us) / 2)
    return V, orient(V, [(FLAT, col, f) for f in q], cen)


# vertical pylons 1 unit wide (F15_8 "都縮到1"): right side x centre..+1, left -1..centre (mirror pair)
def vpylon(side, h, bot, top):
    xo, xi = (1, 0) if side > 0 else (-1, 0)
    return solid([(xo, h, xi, h, top[0], top[1]), (xo, 0, xi, 0, bot[0], bot[1])])


A9U = S.SLOTS['R6'][3][1]          # AIM-9 tops (= rail bottom)
TU = S.SLOTS['R8'][3][1]           # tank top
H9 = WING[PX] - A9U - 1            # inboard pylon: rail tops up to the wing plate (Kuoyi 12-25: shorter)
HT = WING[36] - TU                 # tank pylon: tank top up to the wing plate
F9 = (21, -1)                      # inboard pylon, fwd at the rails: covers both rails (inner 10..20, outer 1..11)
F9T = (16, -2)                     # .. at the wing (wing chord there ~17..-30)
FT = (6, -16)                      # tank pylon at the tank (tank fwd 18..-32)
FTT = (2, -18)                     # .. at the wing


def rail(dx):
    """1-unit thick rail from the missile top (part origin) sideways to the pylon face; dx = to the face."""
    return box((0, dx) if dx > 0 else (dx, 0), (0, 1), (-6, 4))


def wing_le(x):
    """stock F4J wing leading edge fwd at span |x| (LE (13,26) -> (44,-8))"""
    return 26 - (abs(x) - 13) * 34 / 31


def le_clamp(x_out, bot, top):
    """Kuoyi 2026-12-24 (F-15 rule): a pylon must not stick out ahead of the wing LE -> top front <= LE - 1 at its
    outer x; the bottom front moves back by the same amount (keeps its sweep offset)."""
    d = max(0, top[0] - math.floor(wing_le(x_out) - 1))
    return (bot[0] - d, bot[1]), (top[0] - d, top[1])


F9, F9T = le_clamp(PX + 1, F9, F9T)
FT, FTT = le_clamp(37, FT, FTT)
print('pylons (bottom, top fwd): inboard', F9, F9T, 'tank', FT, FTT)

S.PYLONS = {
    'py9R': vpylon(1, H9, F9, F9T), 'py9L': vpylon(-1, H9, F9, F9T),
    'pyTR': vpylon(1, HT, (FT[0] + 7, FT[1] + 7), (FTT[0] + 7, FTT[1] + 7)),
    'pyTL': vpylon(-1, HT, (FT[0] + 7, FT[1] + 7), (FTT[0] + 7, FTT[1] + 7)),
    'r6R': rail(PX + 1 - PT[6][0]), 'r6L': rail(-(PX + 1 - PT[6][0])),     # rails run under the pylon
    'r7R': rail(PX - PT[7][0]), 'r7L': rail(-(PX - PT[7][0])),
}


def pylon_units():
    """(unit, pylon part, position (x, up, fwd), top for the box). Named py<slot> -> hidden while that station
    was empty at take-off."""
    out = []
    for sd, sg in (('R', 1), ('L', -1)):
        out.append(('pq%s' % sd, 'py9' + sd, (sg * PX, A9U + 1, 0), WING[PX]))             # inboard pylon (always)
        out.append(('py%s7' % sd, 'r7' + sd, S.SLOTS[sd + '7'][3], A9U + 1))
        out.append(('pr%s6' % sd, 'r6' + sd, S.SLOTS[sd + '6'][3], A9U + 1))         # inner rail (always)
        x, u, f = S.SLOTS[sd + '8'][3]
        out.append(('py%s8' % sd, 'pyT' + sd, (x, u, -7), WING[36]))
    return out


S.PYLON_UNITS = pylon_units
# Kuoyi 2026-12-25 04:00: nothing hangs under the inboard pylon (F-4: two side-rail missiles only; bombs under rail
# missiles came with the F-15) -> bombs go on the outboard pylon (hp7, slot R8/L8, in place of the tank): store top
# at the tank top (the tank pylon's bottom), same fore/aft point; missiles there (F-4G HARM) likewise.  (The PTs' rail stations no longer take bombs.)
for _sd in ('R', 'L'):
    for _k in [k for k in S.SHAPES if k and k != T]:       # bombs, and missiles (F-4G HARM) the same way
        _x, _u, _f = S.SLOTS[_sd + '8'][3]
        # part origin = the store's BODY top (fins stick out above it: Kuoyi 04:05, pylon must meet the body)
        S.KIND_POS[(_sd + '8', _k)] = (_x, TU, _f)
# Kuoyi 2026-12-25 04:12: the inboard pylon is multi-role again (bombs and missiles, no tank): a bomb on hp5 hangs under
# the pylon centre, its body top at the pylon bottom (A9U + 1), x 20 (fins clear the main wheel at x 25).
BOMB_X = 20
for _sd, _sg in (('R', 1), ('L', -1)):
    for _k in (S.BOMB, S.LGB, S.JDAM):
        S.KIND_POS[(_sd + '6', _k)] = (_sg * BOMB_X, A9U + 1, 12)
S.FALL_SLOTS = {'R8': 0, 'L8': 1}
for _k in S.SHAPES:
    if _k: S.KIND_POS[('C3', _k)] = att(3, _k, 1)


# ---------------------------------------------------------------- one store group, sorted by a small BSP
def xsplit(c, left, right):        # eye x > c: left part is farther -> drawn first
    return ('node', (16384, 0, 0), (-c, 0, 0), left, right)


def fsplit(c, aft, fwd):           # eye fwd > c: aft part first
    return ('node', (0, 0, 16384), (0, 0, -c), aft, fwd)


def usplit(c, upper, lower):       # eye up < c (eye below): upper part first
    return ('node', (0, -16384, 0), (0, c, 0), upper, lower)


def groups(leaves, ubox):
    L = lambda *names: [it for n in names for it in leaves.pop(n)]

    def side(sd, sg):
        tank = usplit(TU, L('py%s8' % sd), L(sd + '8'))                               # pylon above the tank
        inner = L('pr%s6' % sd, sd + '6')                                              # rail, then missile
        outer = L('py%s7' % sd, sd + '7')
        pyl = L('pq%s' % sd)
        a7 = fsplit(5, L(sd + '4'), L(sd + '5'))                          # aft / fwd Sparrow
        # x order from the centre line out: Sparrows | inner AIM-9 + rail | pylon | outer AIM-9 + rail | tank
        # the tank is its own unit (TR/TL, see placer): it must be painted after the main gear seen from outboard
        leaves['T' + sd] = [tank]
        # Kuoyi 2026-12-25 "機輪跟掛載物和派龍有穿透": the inboard pylon + its store (x 15..25) sit just inboard of the main
        # wheel (x 25..27): own unit I<sd>, painted after the underside (gear) unless the eye is outboard and above (placer)
        # (the outer AIM-9 rail x 24 goes with them, so it keeps its place in front of / behind the bomb)
        leaves['I' + sd] = [xsplit(PX, inner, [xsplit(PX + 1, pyl, outer)]) if sg > 0 else
                            xsplit(-PX - 1, outer, [xsplit(-PX, pyl, inner)])]
        leaves['G' + sd] = [('call', 'G' + sd)]
        return a7

    cen = L('C3')                                                                     # centreline store (no pylon)
    # centre store between the Sparrow pairs (|x| <= 4 vs >= 6): eye x > 5 -> L side, centre, R side
    leaves['W'] = [xsplit(5, [xsplit(-5, [side('L', -1)], cen)], [side('R', 1)])]
    lo = [min(b[0][j] for b in ubox.values()) for j in range(3)]; hi = [max(b[1][j] for b in ubox.values()) for j in range(3)]
    for k in list(ubox): ubox.pop(k)
    ubox['W'] = (lo, hi)


S.GROUPS = groups
WING_EYE = -8                       # wing plate height: eye below it -> stores after the underside
TANK_GAP = 32                       # between the main gear door (x 31) and the tank (x 32.5..39.5)
WHEEL_GAP = 25                      # between the inboard store (x <= 25) and the main wheel (x 25..27)
GEAR_GADGET = {'GR': 0x37e2, 'GL': 0x36c3}     # stock main gear gadgets (F0 gearDown -> C4 part -> F0 -> 1E)
S.RAW_CALLS = dict(GEAR_GADGET)


def placer(c, ROOT, ugeo, ubox):
    import struct
    assert c[ROOT] == 0x6C and struct.unpack_from('<hh', c, ROOT + 2) == (8, -8), 'F4J root is the eye-up test'
    TA = ROOT + 8 + struct.unpack_from('<h', c, ROOT + 6)[0]          # underside subtree
    print(f'  W -> root A {hex(TA)}  plane eye up < {WING_EYE}; TR/TL tilted planes through (+-{TANK_GAP}, {WING_EYE})')
    # Kuoyi 2026-12-24 "主機輪跟油箱有穿透": with the eye just above the wing plane W comes first, so the main gear
    # (in the underside subtree) was painted over the wing tanks.  A tank goes after the underside + W when the eye is
    # outboard of the gear/tank gap (x 32) or below the wing: one plane through (x +-32, up -8), normal out-and-down.
    k = 11585
    for k_, off in GEAR_GADGET.items():
        assert c[off:off + 5] == b'\xf0\x00\x66\x83\x3d', (k_, hex(off))
    return {TA: [('W', (0, -16384, 0), (0, -WING_EYE, 0)),
                 # Kuoyi 2026-12-25 "機輪跟掛載物和派龍有穿透": the far main wheel (underside subtree) was painted over the
                 # near inboard pylon + store.  Inboard units I<sd> go after the underside when the eye is on their own
                 # side (outboard of the wheel gap x 25) or below the wing: tank-style plane through (x +-25, up -8) ...
                 ('IR', (k, -k, 0), (-WHEEL_GAP, -WING_EYE, 0)),
                 ('IL', (-k, -k, 0), (WHEEL_GAP, -WING_EYE, 0)),
                 # ... and the near main gear is drawn once more after them while the eye is outboard of it (x +-25);
                 # the gear stays in the stock tree too (a 'before' copy is painted over by the underside)
                 ('GR', (16384, 0, 0), (-WHEEL_GAP, 0, 0)),
                 ('GL', (-16384, 0, 0), (WHEEL_GAP, 0, 0)),
                 ('TR', (k, -k, 0), (-TANK_GAP, -WING_EYE, 0)),
                 ('TL', (-k, -k, 0), (TANK_GAP, -WING_EYE, 0))]}, {TA: (None, None)}


S.PLACER = placer

if __name__ == '__main__':
    S.main()
