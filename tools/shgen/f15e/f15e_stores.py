#!/usr/bin/env python3
"""F-15E Strike Eagle stores (Kuoyi 2026-12-24: F-15 base, weapons as proposed, MK-82 -> MK-84).

Same machinery as f15_stores.py (f18_stores.py: the SH reads this aircraft's stations at run time and draws the
loaded weapon's shape), with the station layout of the stock F15E.PT / F15E2.PT so every PT that uses f15e.SH
draws its stores in the right place:
  hp4  centreline       (0, -14, 0)     tank / MK-84 / GBU-31 / GBU-12 ...
  hp5  CFT x4           (19, -15, 18)   two per side under the intake / conformal tank, front fwd 18, rear fwd -19
  hp6  wing pylon x2    (29, -7, 12)    tank / bombs / AGM-65 / GBU-39
  hp7  inner rail x2    (25, -2, 19)    AIM-9X
  hp8  outer rail x2    (34, -2, 12)    AIM-120
The CFTs are drawn as fixed parts (like the pylons), placed in the draw-order tree before their stores.
Shapes (file size limit ~64 KB, so low-poly where it is ours):
  tank (8 sides, 6 stations), AIM-9 = FA's SIDEM, AAM = FA's AMRAM (also AIM-7 / AIM-54 / unknown names),
  BOMB = the F15_10 MK-84 (MK-8x, CBU, GBU-31/32 JDAM, GBU-28), LGB = GBU-12 Paveway (GBU-1x / GBU-2x),
  ARM = AGM-65 Maverick (all AGM), JDAM kind = GBU-39 SDB x4 on a BRU-61 rack (name GBU-39 needs the 6th letter:
  the name table is widened to 6 letters here).
usage: python3 f15e_stores.py IN.SH OUT.SH
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'f15'))
sys.path.insert(0, os.path.dirname(HERE))
import f15_stores as B          # sets up f18_stores for the F-15 (pylon shapes, MK-84, placer)
import fa_weapons
from f18g_growler import lathe, orient, FLAT, GREY
S = B.S

T, A9, AAM, BOMB, LGB, ARM, SDB, NONE = S.TANK, S.AIM9, S.AAM, S.BOMB, S.LGB, S.ARM, S.JDAM, S.NONE
BODY = int(os.environ.get('CFT_COL', 157))   # F-15E grey (CFT); F-15I: 151 (build_f15i.sh)


def _plain(VF, top=1):
    fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = top
    return VF


def _fins(V, F, col, fins):
    """two-sided flat fins: [(p0, p1, p2[, p3]) in (x, fwd, up)]"""
    for q in fins:
        i = len(V); V += [tuple(round(c) for c in p) for p in q]
        idx = list(range(i, i + len(q)))
        F += [(FLAT, col, idx), (FLAT, col, idx[::-1])]
    return V, F


def tank():
    """F15E tank, low-poly (FA 480-gal was 72 verts): octagon r ~3.5, pointed both ends; origin = top"""
    r = 3.5; e = r * .7
    sec = [(0, r), (e, e), (r, 0), (e, -e), (0, -r), (-e, -e), (-r, 0), (-e, e)]
    V, F, _ = lathe(sec, [(25, 0, -r), (18, .6, -r), (10, .95, -r), (-12, 1, -r), (-20, .6, -r), (-25, 0, -r)], S.WHITE)
    return _plain((V, F), 3.5)


GREEN, YELLOW, RED = 108, 164, 161     # Kuoyi 2026-12-24: bomb green with a yellow band, grey stores with a red band


def _band(F, n, seg, col):
    """lathe faces of segment seg (between station seg and seg+1, n sides) -> band colour"""
    F = list(F)
    for k in range(seg * n, seg * n + n):
        fl, _, idx = F[k]; F[k] = (fl, col, idx)
    return F


def mk84():
    """F15_10 MK-84 (f15_stores._mk84) in bomb green, yellow nose band (ring added at fwd 7: band 9..7)"""
    sec = [(0, 4), (3, 0), (0, -4), (-3, 0)]
    V, F, R = lathe(sec, [(15, 0, -4), (9, .8, -4), (7, .85, -4), (0, 1, -4), (-12, 1, -4), (-19, .4, -4)], GREEN)
    V = list(V); F = _band(F, 4, 1, YELLOW)
    for p in ((5, -4), (-5, -4), (0, 2), (0, -10)):
        x, u = p
        rx, ru = (round(x * .3), -4) if u == -4 else (0, round(-4 + (u + 4) * .3))
        i = len(V); V += [(rx, -13, ru), (x, -17, u), (x, -21, u), (rx, -20, ru)]
        q = [i, i + 1, i + 2, i + 3]
        F += [(FLAT, GREEN, q), (FLAT, GREEN, q[::-1])]
    return _plain((V, F))


def gbu12():
    """GBU-12 Paveway II: 31 long, diamond body (x +-2, up 0..-5), seeker nose, canards, pop-out tail wings"""
    sec = [(0, 2.5), (2, 0), (0, -2.5), (-2, 0)]
    V, F, _ = lathe(sec, [(17, .4, -2.5), (13, 1, -2.5), (11, 1, -2.5), (-11, 1, -2.5), (-14, .6, -2.5)], GREEN)
    V, F = list(V), _band(F, 4, 1, YELLOW)
    fins = []
    for sx, su in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        bx, bu = 2 * sx, -2.5 + 2.5 * su                                  # root on the body edge
        fins.append(((bx, 12, bu), (bx, 9, bu), (bx + 2 * sx, 10, bu + 2 * su)))          # canard
        fins.append(((bx, -8, bu), (bx, -14, bu), (bx + 4 * sx, -15, bu + 4 * su), (bx + 4 * sx, -12, bu + 4 * su)))  # tail wing
    return _plain(_fins(V, F, GREEN, fins))


def agm65():
    """AGM-65 Maverick: 24 long, blunt glass nose, long-chord delta wings to the tail"""
    sec = [(0, 2.5), (2, 0), (0, -2.5), (-2, 0)]
    V, F, _ = lathe(sec, [(12, .5, -2.5), (10, 1, -2.5), (8, 1, -2.5), (-12, 1, -2.5)], GREY)
    V, F = list(V), _band(F, 4, 1, RED)
    fins = []
    for sx, su in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        bx, bu = 2 * sx, -2.5 + 2.5 * su
        fins.append(((bx, 3, bu), (bx, -12, bu), (bx + 3 * sx, -11, bu + 3 * su)))        # long-chord delta wing (F15E_3: one fin set, span 3)
    return _plain(_fins(V, F, GREY, fins))


def sdb4():
    """GBU-39 SDB x4: two layers of two slim triangular bombs (red noses)"""
    V, F = [], []
    # F15E_3: no rack box (file size), the four bombs hang straight from the pylon
    for x in (-2, 2):
        for top in (0, -3):
            i = len(V)
            ring = lambda f: [(x - 1, f, top), (x + 1, f, top), (x, f, top - 2)]   # slim triangular bomb
            V += [(x, 9, top - 1)] + ring(5) + ring(-8)
            q = []
            for j in range(3):
                a, b = i + 1 + j, i + 1 + (j + 1) % 3
                q += [(FLAT, RED, [i, a, b]), (FLAT, GREY, [a, b, b + 3, a + 3])]   # red nose, grey body
            q.append((FLAT, GREY, [i + 4, i + 5, i + 6]))
            F += orient(V, q, (x, 0, top - 1))
    return _plain((V, F))


S.SHAPES[T] = tank
S.SHAPES[BOMB] = mk84
S.SHAPES[LGB] = gbu12
S.SHAPES[ARM] = agm65
S.SHAPES[SDB] = sdb4
S.SHAPES[S.AIM7] = B._empty          # AIM-7 / AIM-54 are drawn as AIM-120 (name table)
S.SHAPES[S.AIM54] = B._empty

# name table, first match wins: (4 letters, 5th, 6th, kind); None = any
NAMES6 = [(b'AIM-', b'9', None, A9), (b'AIM-', None, None, AAM),
          (b'GBU-', b'3', b'9', SDB), (b'GBU-', b'3', None, BOMB), (b'GBU-', b'2', b'8', BOMB), (b'GBU-', None, None, LGB),
          (b'AGM-', None, None, ARM), (b'MK-8', None, None, BOMB), (b'CBU-', None, None, BOMB)]


def name_table():
    t = b''
    for pre, c5, c6, k in NAMES6: t += pre + (c5 or b'\0') + (c6 or b'\0') + bytes([k])
    return t + b'\0' * 4


S.name_table = name_table
_asm = S.asm
_OLD_LOAD = 'mov dl, byte ptr [esi + 4]'
_OLD_CMP = '''        mov al, byte ptr [esi + 4]
        test al, al
        je HIT
        cmp al, dl
        je HIT
    NEXT:
        add esi, 6
        jmp LOOP
    HIT:
        movzx eax, byte ptr [esi + 5]'''
_NEW_CMP = '''        mov al, byte ptr [esi + 4]
        test al, al
        je HIT
        cmp al, dl
        jne NEXT
        mov al, byte ptr [esi + 5]
        test al, al
        je HIT
        cmp al, dh
        je HIT
    NEXT:
        add esi, 7
        jmp LOOP
    HIT:
        movzx eax, byte ptr [esi + 6]'''
_seen = set()


def asm6(src, addr=0):
    if _OLD_LOAD in src: src = src.replace(_OLD_LOAD, 'mov dx, word ptr [esi + 4]'); _seen.add('load')
    if _OLD_CMP in src: src = src.replace(_OLD_CMP, _NEW_CMP); _seen.add('cmp')
    return _asm(src, addr)


S.asm = asm6

# ---------------------------------------------------------------- stations
# F15E_3 (Kuoyi 2026-12-24): outer AIM-120 rail x 34 -> 36 (its fins came within 1 unit of the hp6 pylon = poked through)
PT = {4: (0, -14, 0), 5: (19, -15, 18), 6: (29, -7, 12), 7: (25, -2, 19), 8: (36, -2, 12)}
CFT_X, CFT_BOT = 19, -11        # CFT store attach (F15E_5: 1 up, tight under the intake)
CFT_REAR = -37                  # rear pair: 37 behind the front pair (MK-84 36 long + 1)
# F15E_4 (Kuoyi 2026-12-24): like the F-15C intake missiles, the front bomb's nose sits just behind the intake lip
#   (nose fwd 51 = F-15C front AIM-120 nose) and the rear bomb's nose 1 unit behind the front bomb's fins: hp5 fwd 12 -> 36
# F15E_5 (Kuoyi): half a bomb further back and 1 up, close under the intake: fwd 36 -> 18, top -12 -> -11
B.PT.clear(); B.PT.update(PT)
att = B.att
S.SLOTS = {
    'BFL': (5, 3, BOMB, (-CFT_X, CFT_BOT, PT[5][2])),            'BFR': (5, 4, BOMB, (CFT_X, CFT_BOT, PT[5][2])),
    'BRL': (5, 1, BOMB, (-CFT_X, CFT_BOT, PT[5][2] + CFT_REAR)), 'BRR': (5, 2, BOMB, (CFT_X, CFT_BOT, PT[5][2] + CFT_REAR)),
    'L6': (6, 1, T, att(6, T, -1)),    'R6': (6, 2, T, att(6, T, 1)),
    'L7': (7, 1, A9, att(7, A9, -1)),  'R7': (7, 2, A9, att(7, A9, 1)),
    'L8': (8, 1, AAM, att(8, AAM, -1)), 'R8': (8, 2, AAM, att(8, AAM, 1)),
    'C4': (4, 1, NONE, att(4, T)),
}


def cft(side=1):
    """conformal tank against the intake / fuselage side (x 16) under the wing root, closed against the fuselage.
    F15E_13 (Kuoyi 2026-12-25): his hand-tuned rings (front ring at fwd 47 blended into the body, rear ring flat on the
    wall = F15E_9) and a nose point TIP on the wall: the front ring's outer points fan to TIP (5 triangles) instead of a
    flat cap. The rear ring lies flat on the wall, so no rear cap; the inner wall faces stay (holes from below without them)."""
    prof = [(16, -1), (21, 0), (22, 0), (22, -9), (19, -12), (16, -12)]     # F15E_14: his 3rd point (23,-4) -> (22,0)
    front = [(16, 3), (17, 3), (20, 2), (20, -9), (17, -10), (16, -10)]
    mid = [(16, -1), (21, 0), (22, -4), (21, -9), (19, -12), (16, -12)]
    rear = [(16, -2), (16, -3), (16, -5), (16, -9), (16, -10), (16, -11)]
    TIP = (16, 58, 2)
    WALL_K = {int(k) for k in os.environ.get('CFT_WALLS', '012')}   # inner walls only where the body behind is open (file size)                                    # (x, fwd, up)
    secs = [(47, front), (22, prof), (-34, mid), (-44, rear)]
    V = []
    for f, P in secs:
        V += [(side * x, f, u) for x, u in P]
    n = len(prof); F = []
    for k in range(len(secs) - 1):
        for j in range(n if k in WALL_K else n - 1):    # j = n-1 = inner wall (x 16)
            a, b = k * n + j, k * n + (j + 1) % n
            F.append((FLAT, BODY, [a, b, b + n, a + n]))
    V.append((side * TIP[0], TIP[1], TIP[2])); t = len(V) - 1
    for j in range(n - 1):
        F.append((FLAT, BODY, [j, j + 1, t]))
    return V, orient(V, F, (side * 19, -7, -7))


def no_top(part):
    """drop the pylon's top cap: it sits 1 unit inside the wing, never seen (F15E_13: the bytes pay for the CFT inner wall)"""
    V, F = part; top = max(p[2] for p in V)
    return V, [f for f in F if not all(V[i][2] == top for i in f[2])]


def no_end(part):
    """drop a side rail's end face at the wing pylon (it lies against the pylon's side, never seen)"""
    V, F = part; xs = [p[0] for p in V]; xe = max(xs, key=abs)
    return V, [f for f in F if not all(V[i][0] == xe for i in f[2])]


_x6 = S.SLOTS['R6'][3][0]
S.PYLONS = {
    'pyW6R': no_top(B.wing_pylon(6, (10, -10), (12, -8))), 'pyW6L': no_top(B.wing_pylon(6, (10, -10), (12, -8), -1)),
    'pyC': B.S.PYLONS['pyC'],
    'rI_R': no_end(B.rail(_x6 + B.PW[0] - S.SLOTS['R7'][3][0])), 'rI_L': no_end(B.rail(-(_x6 + B.PW[0] - S.SLOTS['R7'][3][0]))),
    'rO_R': no_end(B.rail(_x6 + B.PW[1] - S.SLOTS['R8'][3][0])), 'rO_L': no_end(B.rail(-(_x6 + B.PW[1] - S.SLOTS['R8'][3][0]))),
    'cftR': cft(1), 'cftL': cft(-1),
}


def pylon_units():
    out = [('cftR', 'cftR', (0, 0, 0), 0), ('cftL', 'cftL', (0, 0, 0), 0)]
    for s in ('R6', 'L6'):
        x, u, f = S.SLOTS[s][3]
        out.append(('py' + s, 'pyW6' + s[0], (x, u, f), u + 8))
    for s, part in (('R7', 'rI_R'), ('L7', 'rI_L'), ('R8', 'rO_R'), ('L8', 'rO_L')):
        x, u, f = S.SLOTS[s][3]
        out.append(('py' + s, part, (x, u, f), u + 1))
    x, u, f = S.SLOTS['C4'][3]
    out.append(('pyC4', 'pyC', (x, u, f), u + 2))
    return out


S.PYLON_UNITS = pylon_units
B.WING_SEQ = ('py%s7', '%s7', 'py%s6', '%s6', 'py%s8', '%s8')


def placer(c, ROOT, ugeo, ubox):
    """CFTs first (later units see them as part of the model), then f15_stores.placer for the rest"""
    import sh_order
    first = ['cftR', 'cftL']
    plan0, refs0, *_ = sh_order.place(c, ROOT, {u: ugeo[u] for u in first}, ubox, first)
    rest_geo = dict(ugeo)
    plan, refs = _base_placer(c, ROOT, rest_geo, ubox, plan0)
    for T_, r in refs0.items(): refs.setdefault(T_, r)
    return plan, refs


def _base_placer(c, ROOT, ugeo, ubox, pre):
    import sh_order
    wing = {side: [f % side for f in B.WING_SEQ] for side in 'RL'}
    wnames = {u for v in wing.values() for u in v}
    done = {u for v in pre.values() for u, *_ in v}
    big = sorted(ugeo, key=lambda u: -(ubox[u][1][0] - ubox[u][0][0]) * (ubox[u][1][1] - ubox[u][0][1]) * (ubox[u][1][2] - ubox[u][0][2]))
    rest = [u for u in big if u not in wnames and u not in done]
    plan, refs, M, *_ = sh_order.place(c, ROOT, ugeo, ubox, [u for u in rest if u.startswith('py')] + [u for u in rest if not u.startswith('py')], pre=pre)
    for T_, lst in pre.items():
        for e in lst:
            if e not in plan.get(T_, []): plan.setdefault(T_, []).insert(0, e)
    for side, seq in wing.items():
        T_ = B.WING_T[side]
        assert T_ in M.refs, hex(T_)
        for u in seq:
            if u not in ugeo: continue
            plan.setdefault(T_, []).append((u, (0, -16384, 0), (0, -B.WING_EYE, 0)))
        refs[T_] = M.refs[T_]
    return plan, refs


# F15E_3 (Kuoyi 2026-12-24): with the flaps down, the wing stores were painted over the lowered flap seen from behind.
# The stock flap-down gadget (F0 cmp flap,-1 / 12 call part / F0, then 1E) is called again as the last entry of each wing
# store group, drawn after everything there while the eye is behind the flap hinge (fwd -21): the flap then covers the stores.
FLAP_DOWN = {'R': 0x4130, 'L': 0x4594}
FLAP_HINGE = -21
S.RAW_CALLS = {'FL' + k: v for k, v in FLAP_DOWN.items()}


def groups(leaves, ubox):
    for k in FLAP_DOWN: leaves['FL' + k] = [('call', 'FL' + k)]


S.GROUPS = groups
_placer0 = placer


def placer2(c, ROOT, ugeo, ubox):
    for k, off in FLAP_DOWN.items():
        assert c[off:off + 2] == b'\xf0\x00' and c[off + 0x28] == 0x1E, (k, hex(off))
    plan, refs = _placer0(c, ROOT, ugeo, ubox)
    for k in FLAP_DOWN:
        plan.setdefault(B.WING_T[k], []).append(('FL' + k, (0, 0, -16384), (0, 0, -FLAP_HINGE)))
    return plan, refs


S.PLACER = placer2
S.FALL_SLOTS = {'C4': 0, 'R6': 1, 'L6': 2}

if __name__ == '__main__':
    S.main()
    assert _seen == {'load', 'cmp'}, _seen      # the 6-letter name lookup was patched in
