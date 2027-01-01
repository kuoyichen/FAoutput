#!/usr/bin/env python3
"""Mirage 2000-5 (M2K5, Kuoyi's MR5 base) stores and pylons = f18_stores.py machinery with the M2K5 stations.

The SH reads the drawn aircraft's stations at run time and draws the loaded weapon (pylons only while their station holds
a weapon type, tanks fall away when dropped).  Real Mirage 2000-5 stations (Dassault): centreline tank, 4 fuselage MICA
stations, inner wing tank / MICA / Super 530D, outer wing Magic 2.  M2K5.PT (x, up, fwd = weapon centre = FA launch):
  hp4  (0, -10, 0)      centreline      F350.GAS (RPL-522 1300 L)
  hp5  (7, -6, 24)  x2  front fuselage  MICA.JT (Mica EM)
  hp6  (7, -6, -16) x2  rear fuselage   ADENIN.JT (Mica IR)
  hp7  (26, -10, -8) x2 inner wing      F500.GAS (RPL-501 1700 L) / MICA / Super 530D / Magic
  hp8  (33, -6, -15) x2 outer wing      R550.JT (Magic 2)
Shapes: FA's own MICA.SH / M55.SH / M53.SH (Kuoyi F16_15: keep FA's missile models), low-poly tank.
The LOD-0 root is already wrapped (nose + strakes, rootwrap.py); the units hang under the original root node's copy
inside that wrap (sh_bsp follows 6E calls).
usage: python3 m2k_stores.py IN.SH OUT.SH [--static]"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path.insert(0, SG)
import f18_stores as S
import fa_weapons
from f18g_growler import lathe, orient, FLAT, GREY, DARK

NONE, T, MAGIC, MICA, ARM, LGB, BOMB, S530, AIM54, JDAM = range(10)     # f18_stores kind numbers (AIM9 / AAM / AIM7)


def _plain(VF, top):
    fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = top
    return VF


def tank():
    """RPL-522 / RPL-501 style tank: octagon r 3.5, 40 long, pointed nose, tapered tail; origin = top"""
    r = 3.5; e = r * .7
    sec = [(0, r), (e, e), (r, 0), (e, -e), (0, -r), (-e, -e), (-r, 0), (-e, e)]
    V, F, _ = lathe(sec, [(20, 0, -r), (15, .6, -r), (9, .95, -r), (-9, 1, -r), (-16, .6, -r), (-20, .2, -r)], 157)
    return _plain((V, F), 3.5)


def _empty():
    fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 1
    return [(0, 0, 0), (0, 1, 0), (0, 0, 1)], [(FLAT, GREY, [0, 1, 2])]


S.SHAPES = {T: tank, MAGIC: S._W('M55.SH', 30), MICA: S._W('MICA.SH', 33), S530: S._W('M53.SH', 36),
            ARM: _empty, LGB: _empty, BOMB: _empty, AIM54: _empty, JDAM: _empty}
# Kuoyi 2026-12-29 (F16CC crash on a thin MK-83 fuze quad): every untextured store face with 4+ corners and a thin corner
# is drawn as triangles: f16_stores._split_thin (copied from its source, importing f16_stores would re-set f18_stores)
STSPLIT_T = float(os.environ.get('STSPLIT_T', '0.6'))
_src = open(os.path.join(SG, 'f16', 'f16_stores.py')).read()
_a = _src.index('def _split_thin(fn):'); _b = _src.index('\n\n\nif STSPLIT_T > 0:', _a)
exec(_src[_a:_b])
for _k in list(S.SHAPES): S.SHAPES[_k] = _split_thin(S.SHAPES[_k])
S.TANK = T
S.GENERIC = MICA
# JT short names: "Mica EM", "Mica IR", "R.550", "S.530D"; AIM-9 / AIM-120 style names too
S.NAMES = [(b'Mica', None, MICA), (b'R.55', None, MAGIC), (b'S.53', None, S530), (b'AIM-', b'9', MAGIC),
           (b'AIM-', b'7', S530), (b'AIM-', None, MICA)]
S.FALL_NSTATE = 16
S.XFIN_KINDS = ()

# ---------------------------------------------------------------- stations
PT = {4: (0, -10, 0), 5: (6, -8, 24), 6: (6, -8, -16),   # M2K5_9: st 5/6 1 inboard + 2 lower: under the fuselage, clear of the wing root (Kuoyi: seen through the seam from above)
      7: (26, -10, -8), 8: (33, -6, -15)}
DEF = {4: T, 5: MICA, 6: MICA, 7: T, 8: MAGIC}


def top_of(kind):
    if kind == T: return 3.5
    S.SHAPES[kind]()
    return fa_weapons.LAST_TOP


def att(st, side=1):
    x, u, f = PT[st]
    return (side * x, round(u + top_of(DEF[st])), f)


S.SLOTS = {'C4': (4, 1, T, att(4))}
for st in (5, 6, 7, 8):               # right rank 2, left rank 1: FA fires the right store of a pair first
    S.SLOTS['R%d' % st] = (st, 2, DEF[st], att(st, 1))
    S.SLOTS['L%d' % st] = (st, 1, DEF[st], att(st, -1))
S.SLOT_KINDS = {'C4': [T]}
for s in 'RL':
    S.SLOT_KINDS[s + '5'] = S.SLOT_KINDS[s + '6'] = [MICA, MAGIC]
    S.SLOT_KINDS[s + '7'] = [T, MICA, MAGIC, S530]
    S.SLOT_KINDS[s + '8'] = [MAGIC, MICA]


def wing_under(x):                    # wing lower surface: up -4 inboard (x 14..22), -3 at the tip (x 34..39)
    return -4 if abs(x) <= 26 else -3


def wing_le(x):                       # leading edge (8, fwd 46) -> tip (39, fwd -27)
    return 46 - (abs(x) - 8) * 73 / 31


HINGE = -27                           # elevon hinge line (m2k_ctl.py)
BELLY = -4                            # fuselage underside at x 7 (fwd -20..30)


def solid(sections, col=GREY):
    """closed slab from sections [(x out, up out, x in, up in, fwd front, fwd rear)], top to bottom"""
    V = []
    for xo, uo, xi, ui, f0, f1 in sections:
        V += [(xo, f0, uo), (xo, f1, uo), (xi, f0, ui), (xi, f1, ui)]
    F = []
    for k in range(len(sections) - 1):
        a, b = 4 * k, 4 * k + 4
        seg = [(FLAT, col, [a, a + 1, b + 1, b]), (FLAT, col, [a + 2, a + 3, b + 3, b + 2]),
               (FLAT, col, [a, a + 2, b + 2, b]), (FLAT, col, [a + 1, a + 3, b + 3, b + 1])]
        if k == len(sections) - 2: seg.append((FLAT, col, [b, b + 1, b + 3, b + 2]))
        cen = [sum(V[i][j] for i in range(a, b + 4)) / 8 for j in range(3)]
        F += orient(V, seg, cen)
    return V, F


def wing_pylon(slot, front, rear):
    """trapezoid pylon (long bottom on the store, short top into the wing 1 above its lower surface), 1 thick"""
    x, u, f = S.SLOTS[slot][3]
    H = round(wing_under(x) + 1 - u)
    ft = min(front - round(.4 * (front - rear)), round(wing_le(x + 1) - 1 - f)); rt = max(rear + 1, HINGE + 1 - f)
    xo, xi = (1, 0) if x > 0 else (0, -1)
    return solid([(xo, H, xi, H, ft, rt), (xo, 0, xi, 0, front, rear)])


def belly_rail(slot, front, rear):
    """fuselage MICA launcher: low rail from the missile top into the belly"""
    x, u, f = S.SLOTS[slot][3]
    H = round(BELLY + 1 - u)
    xo, xi = (1, 0) if x > 0 else (0, -1)
    return solid([(xo, H, xi, H, front - 1, rear + 1), (xo, 0, xi, 0, front, rear)])


S.PYLONS = {}
for s in 'RL':
    S.PYLONS['pyW7' + s] = wing_pylon(s + '7', 9, -12)
    S.PYLONS['pyW8' + s] = wing_pylon(s + '8', 6, -10)
    S.PYLONS['pyF5' + s] = belly_rail(s + '5', 8, -6)
    S.PYLONS['pyF6' + s] = belly_rail(s + '6', 8, -6)


def pylon_units():
    out = []
    for s in ('R7', 'L7', 'R8', 'L8'):
        x, u, f = S.SLOTS[s][3]
        out.append(('py' + s, 'pyW%s%s' % (s[1], s[0]), (x, u, f), round(wing_under(x) + 1)))
    for s in ('R5', 'L5', 'R6', 'L6'):
        x, u, f = S.SLOTS[s][3]
        out.append(('py' + s, 'pyF%s%s' % (s[1], s[0]), (x, u, f), BELLY + 1))
    return out


S.PYLON_UNITS = pylon_units
S.FALL_SLOTS = {'C4': 0, 'R7': 1, 'L7': 2}


# ---------------------------------------------------------------- root: the original root node's copy inside the wrap
def inner_root(c, e):
    """main_lod end e -> F6s -> `6E` (rootwrap) -> chain of wrap nodes (06, A = rest, B = unit) -> the copied root node
    (its two branches are `6E` trampolines into the original tree)"""
    r = e
    while c[r] == 0xF6: r += 7
    if c[r] != 0x6E: return r
    p = r + 6 + struct.unpack_from('<i', c, r + 2)[0]
    for _ in range(64):
        if c[p] == 0x6C:                                        # the copy of an eye-test root (MR5: 6C, NL 10)
            tA = p + 8 + struct.unpack_from('<h', c, p + 6)[0]; tB = p + 10 + struct.unpack_from('<h', c, p + 8)[0]
            assert c[tA] == 0x6E and c[tB] == 0x6E; return p
        assert c[p] == 0x06 and c[p + 1] == 0, hex(p)
        tA = p + 16 + struct.unpack_from('<h', c, p + 14)[0]; tB = p + 18 + struct.unpack_from('<h', c, p + 16)[0]
        if c[tA] == 0x6E and c[tB] == 0x6E: return p          # the copy: both branches are trampolines
        if c[tA] == 0x6E:                                       # rest of a wrap on a wrapped root: `6E` old chain
            p = tA + 6 + struct.unpack_from('<i', c, tA + 2)[0]
        else:
            p = tA
    raise AssertionError('root copy not found')


_main_lod = S.main_lod


def main_lod_inner(c):
    L = list(_main_lod(c))
    o0, n, t, e = L[0]
    L[0] = (o0, n, t, inner_root(c, e))
    return L


S.main_lod = main_lod_inner


# ---------------------------------------------------------------- placement: look through the wrap's `6E` trampolines
def _flat(items):
    """a branch that is only a `6E` trampoline (rootwrap) is replaced by what it calls, so place_units descends into
    the original BSP tree (its branch fields then get the store chains, rel16 from there to the CODE end)"""
    out = []
    for x in items:
        if x[0] == 'node': x = x[:5] + (_flat(x[5]), _flat(x[6])) + x[7:]
        elif x[0] == 'call': x = (x[0], x[1], _flat(x[2]))
        out.append(x)
    if len(out) == 1 and out[0][0] == 'call' and _CODE[0][out[0][1]] == 0x6E: return out[0][2]
    return out


_CODE = [None]
UNDER = set(os.environ.get('M2K_UNDER', 'R5 L5 R6 L6').split())


def placer(c, ROOT, ugeo, ubox):
    import sh_bsp
    parse = sh_bsp.parse
    _CODE[0] = bytes(c)
    sh_bsp.parse = lambda cc, start=None: (lambda r: (r[0], _flat(r[1])))(parse(cc, start))
    try:
        plan, refs = S.place_units(c, ROOT, ubox)
    finally:
        sh_bsp.parse = parse
    # Kuoyi M2K5_8: fuselage MICAs (st 5/6) showed through the wing-root seam from above: the placer split them from
    # the wing by an x plane (eye inboard of x 10 = drawn after the wing).  They hang BELOW the wing and belly, so
    # split them by the horizontal plane at the store's top: eye above -> store first, eye below -> store last.
    for T, L in plan.items():
        for k, (u, nn, dd) in enumerate(L):
            if u in UNDER and u in ubox:
                top = ubox[u][1][1]
                L[k] = (u, (0, -16384, 0), (0, -top, 0))
                print(f'  {u:5s} -> {hex(T)}  plane up - at {top} (under the wing/belly, M2K5_9)')
    return plan, refs


S.PLACER = placer

if __name__ == '__main__':
    S.main()
