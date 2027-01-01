#!/usr/bin/env python3
"""A-6E Intruder pylons and stores on Kuoyi's A6.SH (Kuoyi 2026-12-26: "依據我給你PT 繪製武器，MK 82 83 84 小牛飛彈 火箭筒，
比較特別的是要有六連裝 mk82 實體，有點像F15的T型掛架，左右各一，下方也一個，都是MK82，前後兩組").
Same machinery and store shapes as the approved A-4 / A-7 (f18_stores.py: the SH reads the drawn aircraft's station
records and draws what is loaded; pylons hidden while their station was empty at take-off; X fins; store BODY top on
the pylon bottom; zero-area faces dropped like a7_stores.no_lines).

Kuoyi's A6.PT stations (x, up, fwd = FA launch point):
  hp3  F350.GAS tank   (-1, -15, 10)  centreline (belly up -10)
  hp4  MK84.JT         (+-25, -5, 4)  inboard wing pylons (wing underside 2.8, LE fwd 9, flap hinge -16)
  hp5  MK82AIR.JT      (+-36, -5, -6) outboard wing pylons (underside 2.6, LE 3, hinge -18)
Right store of a pair = rank 2, left = rank 1.  Wing pylon bottom (= store body top) at up -4.
MER (multiple ejector rack): FA's 6-bomb JTs are ONE weapon whose short name is just "MK-82" (MK82AIR = "Mk-82 Slick
x6", MK82HD = "x3", Rockeye SAN11 x6 / R440 x3), so f18_stores.MULTI looks at the long name's last 2 characters:
  x6 -> MER kind: two groups (front / rear) of three Mk-82 in a T: one at each side of the pylon, one under it (no
  rack beam, Kuoyi 02:59), x3 -> TER kind: one T group.  Bombs = the A-4 Mk-82 part (X fins) placed by C4s inside the
  kind's part, with their own small BSP (shoulders above up 0, left / right by x, rear / front by fwd).
Rocket pod front = LAU tube picture painted by a6_pic.py into a free _A6.PIC block (LAU_UV).
Usage: python3 a6_stores.py IN.SH OUT.SH [--static]
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [HERE, SG, os.path.join(SG, 'a4')]
import f18_stores as S
import a4_stores as A                     # store shapes / names / X fins (configures S for the A-4: slots redone below)
import f4j_stores as F4
import fa_weapons
from f18g_growler import FLAT, GREY, DARK
from f14_nose import face_bytes

T, A9, ARM, BOMB, K83, K84, ROCKET = S.TANK, S.AIM9, S.ARM, S.BOMB, A.K83, A.K84, A.ROCKET
MER, TER = 13, 14
S.KIND_POS.clear()
A.LAU_UV = (68, 308, 99, 347)             # free white block of _A6.PIC (a6_pic.lau paints the tube mouths there)


def no_lines(fn):
    """drop zero-area faces (A-7 lesson: a 45-deg fin rounded into a line made FA's flat filler run off the screen)"""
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
        if len(keep) == len(F): return V, F
        new = {k: j for j, k in enumerate(keep)}
        if G: fa_weapons.LAST_GROUPS = {g: [new[k] for k in ks if k in new] for g, ks in G.items()}
        return V, [F[k] for k in keep]
    return f


for _k in list(S.SHAPES): S.SHAPES[_k] = no_lines(S.SHAPES[_k])
# A6_6 (wing fold) needs the room (FA's 65,024-byte SH limit): AIM-9 is not drawn on the A-6 (hidden part, the kind
# number stays).  Laser-guided bombs (Kuoyi 2026-12-27: A-6E inner pylons carry LGBs, two LGB shapes): our Mk-82 /
# Mk-84 parts plus a Paveway seeker (diamond prism + dome) and 4 X canards, grouped like the fins for xfin_code:
#   LGB  (kind 5)  = GBU-12 look (Mk-82 body): every GBU-xx short name (GBU-12D, GBU-16, SA16 "GBU-12D x2")
#   GB10 (kind 15) = GBU-10 look (Mk-84 body): long names ending " I" (GBU-10A Paveway I) or "09" (GBU-24A/B BLU-109)
S.SHAPES[A9] = A._empty
from f18g_growler import orient


def tree_bytes(tree, o0, subs=None):
    """06-node tree (branches end with 1E) of ('node', n, d, A, B) / ('c4', pos, kind) / ('raw', bytes) items, starting
    at offset o0 after the part's 82; returns (bytes, links) - links = [(C4 offset, kind)] for f18_stores RAW_PARTS"""
    links = []

    def isz(it):
        if it[0] == 'node': return 21 + sum(isz(x) for x in it[3]) + 1 + sum(isz(x) for x in it[4]) + 1
        return 16 if it[0] == 'c4' else 4 if it[0] == 'call' else len(it[1])

    subs = subs or {}
    tlen = sum(isz(x) for x in tree) + 2                  # tree + part end 00 00, then the subs (each ends with 1E)
    sub_at, q = {}, o0 + tlen
    for k, v in subs.items(): sub_at[k] = q; q += len(v) + 1

    def emit(items, o):
        out = bytearray()
        for it in items:
            if it[0] == 'c4':
                links.append((o, it[2]))
                out += struct.pack('<BB6h', 0xC4, 0, *it[1], 0, 0, 0) + b'\0\0'; o += 16
            elif it[0] == 'call':
                out += b'\x12\x00' + struct.pack('<h', sub_at[it[1]] - (o + 4)); o += 4
            elif it[0] == 'node':
                _, nn, dd, Aa, Bb = it
                la = sum(isz(x) for x in Aa) + 1; lb = sum(isz(x) for x in Bb) + 1
                out += struct.pack('<BB6h', 0x06, 0, nn[0], dd[0], nn[1], dd[1], nn[2], dd[2])
                out += struct.pack('<hh', 5, la + 3) + b'\x38' + struct.pack('<h', la + lb)
                out += emit(Aa, o + 21) + b'\x1e' + emit(Bb, o + 21 + la) + b'\x1e'; o += 21 + la + lb
            else:
                out += it[1]; o += len(it[1])
        return out
    out = bytes(emit(tree, o0)) + b'\0\0' + b''.join(v + b'\x1e' for v in subs.values())
    return out, links


def gbu(base, name, sk_fw, sk_len, can):
    """Laser-guided bomb = a Paveway kit part that C4-calls the plain bomb part (kind `base`, SH `name`): seeker radius 2
    from sk_fw (where the bomb nose is 2 wide) for sk_len, dome 2 long, 4 X canards can = (root rear fwd, root front fwd,
    tip offset).  Returns (shape fn: bomb + kit vertices with one face, for the unit box and the hanging top;
    RAW_PARTS builder)."""
    def kit():
        V, G = A.bomb(name)()
        top, grp = fa_weapons.LAST_TOP, fa_weapons.LAST_GROUPS
        from collections import Counter
        fl, col = Counter((G[j][0], G[j][1]) for j in grp['body']).most_common(1)[0][0]     # the olive body colour
        au = -top; f0, f1 = sk_fw, sk_fw + sk_len
        K = []
        for fw in (f0, f1):
            K += [(2, fw, au), (0, fw, au + 2), (-2, fw, au), (0, fw, au - 2)]
        K.append((0, f1 + 2, au))
        cen = (0, (f0 + f1) / 2, au)
        sk = orient(K, [(fl, col, [k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k]) for k in range(4)], cen) + \
            orient(K, [(FLAT, GREY, [4 + k, 4 + (k + 1) % 4, 8]) for k in range(4)], cen)
        cans = {}
        cr, cf, ct = can
        for sx in (1, -1):
            for su in (1, -1):
                a = len(K)
                K += [(sx, cr, au + su), (sx, cf, au + su), (sx * (1 + ct), cr, au + su * (1 + ct))]
                q = [a, a + 1, a + 2]
                cans[sx] = cans.get(sx, []) + [(FLAT, col, q), (FLAT, col, q[::-1])]
        return V, top, K, sk, cans

    def shape():
        V, top, K, sk, cans = kit()
        fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = top
        V2 = list(V) + K
        return V2, [(FLAT, GREY, [len(V), len(V) + 1, len(V) + 2])]

    def build(HDR):
        V, top, K, sk, cans = kit()
        KB = S.BASE + len(V) + 2
        fb = lambda F: b''.join(face_bytes(fl, col, [KB + i for i in q], [K[i] for i in q]) for fl, col, q in F)
        # a 06 node draws BOTH branches, A then B when n.(eye + d) >= 0, else B then A
        X = (16384, 0, 0), (0, 0, 0)
        kitt = [('node', *X, [('raw', fb(cans[-1]))],                                   # eye x >= 0: L, seeker, R
                 [('node', *X, [('raw', fb(sk))], [('raw', fb(cans[1]))])])]            # eye x < 0: R, seeker, L
        tree = [('node', (0, 0, 16384), (0, 0, -sk_fw), [('c4', (0, 0, 0), base)], kitt)]   # eye ahead: bomb, then kit
        head = struct.pack('<BBHH', 0x82, 0, len(K), KB * 8) + b''.join(struct.pack('<hhh', *v) for v in K)
        tb, links = tree_bytes(tree, len(head))
        b = head + tb
        return HDR + b + b'\0' * (len(b) % 2), links
    return shape, build


GB10 = 15
S.SHAPES[S.LGB], _lgb = gbu(BOMB, 'MK82.SH', 5, 6, (7, 10, 2))
S.SHAPES[GB10], _gb10 = gbu(K84, 'MK84.SH', 12, 7, (15, 18, 3))

# ---------------------------------------------------------------- MER layout (Kuoyi 2026-12-27)
# No rack beam: the 1-unit pylon is the only rectangle; per T group one Mk-82 at each side of the pylon and one under it.
# Frame = MER origin O: x on the pylon's x0 face (R slot x, L slot x - 1 -> the pylon is local x 0..1 on both sides),
# up 0 = pylon bottom, fwd = the PT point.  Bomb part (A-4 Mk-82, X fins): body top at its local up 0, spans fwd -13..7.
SH_L, SH_R, SH_UP = -4, 5, 6      # shoulder C4 x (axes 4.5 from the pylon centre), C4 up 6 (body 6..0, beside the pylon)
GROUPS = {MER: (25, 3), TER: (3,)}   # C4 fwd: rear group centred on the PT point (-10..10), front group 12..32
PY_BOT, PY_TOP = (7, -8), (4, -8)    # wing pylon fwd (front, rear) at its bottom / top, relative to the PT point
PY_H = 8                             # wing pylon height (up -4 -> 1 unit into the wing)


def pylon_vf():
    return A.vpylon(1, PY_H, PY_BOT, PY_TOP)


def rack_bounds(kind):
    g = GROUPS[kind]
    return (SH_L - 3, SH_R + 3), (-6, SH_UP), (min(g) - 13, max(g) + 7)


def hull(kind):
    def f():
        (x0, x1), (u0, u1), (f0, f1) = rack_bounds(kind)
        V = [(x, fw, u) for x in (x0, x1) for fw in (f0, f1) for u in (u0, u1)]
        fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 0
        return V, [(FLAT, GREY, [0, 1, 3, 2])]
    return f


def bomb_body():
    """the Mk-82 part as f18_stores builds it for an X-fin kind: 82 + vertices + fa_weapons.xfin_code faces"""
    V, F = S.SHAPES[BOMB]()
    G, top = fa_weapons.LAST_GROUPS, fa_weapons.LAST_TOP
    b = struct.pack('<BBHH', 0x82, 0, len(V), S.BASE * 8) + b''.join(struct.pack('<hhh', *v) for v in V)
    b += fa_weapons.xfin_code(V, F, G, top, S.faces_bytes)
    return b + b'\0' * (len(b) % 2), len(V)


def fsplit(gs, items):
    """rear group first when the eye is ahead of the gap between the groups (items in sorted(gs) order)"""
    if len(items) == 1: return items if not isinstance(items[0], list) else items[0]
    g = sorted(gs); mid = (g[0] + 7 + g[1] - 13) // 2
    br = lambda it: it if isinstance(it, list) else [it]
    return [('node', (0, 0, 16384), (0, 0, -mid), br(items[0]), br(items[1]))]


def t_tree(gs, low, left, pylon, right, up0=0, x0=0, d=None):
    """eye above up0: lower bombs, then (left | pylon | right by x planes x0, x0+1); below: the other way round"""
    side = [('node', (16384, 0, 0), (-x0, 0, 0), left, [('node', (16384, 0, 0), (-(x0 + 1), 0, 0), pylon, right)])]
    return [('node', (0, 16384, 0), (0, -up0, 0), low, side)]


def rack_part(kind):
    """MER / TER (rack JTs, all bombs go at once): the T groups + a copy of the pylon in the right draw order"""
    def build(HDR):
        bb, nb = bomb_body()                 # only for its vertex count: the bombs are C4 calls of the Mk-82 part
        RB = S.BASE + nb + 2
        PV, PF = pylon_vf()
        pyl = b''.join(face_bytes(fl, col, [RB + i for i in idx], [PV[i] for i in idx]) for fl, col, idx in PF)
        gs = GROUPS[kind]
        c4s = lambda x, u: fsplit(gs, [('c4', (x, u, g)) for g in sorted(gs)])
        tree = t_tree(gs, c4s(0, 0), c4s(SH_L, SH_UP), [('raw', pyl)], c4s(SH_R, SH_UP))
        body = bytearray(struct.pack('<BBHH', 0x82, 0, len(PV), RB * 8) + b''.join(struct.pack('<hhh', *v) for v in PV))

        def isz(it):
            if it[0] == 'node': return 21 + sum(isz(x) for x in it[3]) + 1 + sum(isz(x) for x in it[4]) + 1
            return 16 if it[0] == 'c4' else len(it[1])
        tlen = sum(isz(x) for x in tree) + 2
        links = []

        def emit(items, o):
            out = bytearray()
            for it in items:
                if it[0] == 'c4':
                    links.append((o, BOMB))
                    out += struct.pack('<BB6h', 0xC4, 0, *it[1], 0, 0, 0) + b'\0\0'; o += 16
                elif it[0] == 'node':
                    _, nn, dd, Aa, Bb = it
                    la = sum(isz(x) for x in Aa) + 1; lb = sum(isz(x) for x in Bb) + 1
                    out += struct.pack('<BB6h', 0x06, 0, nn[0], dd[0], nn[1], dd[1], nn[2], dd[2])
                    out += struct.pack('<hh', 5, la + 3) + b'\x38' + struct.pack('<h', la + lb)
                    out += emit(Aa, o + 21) + b'\x1e' + emit(Bb, o + 21 + la) + b'\x1e'; o += 21 + la + lb
                else:
                    out += it[1]; o += len(it[1])
            return out
        body += emit(tree, len(body)) + b'\0\0'
        body += b'\0' * (len(body) % 2)
        return HDR + bytes(body), links
    return build


S.SHAPES[MER] = hull(MER)
S.SHAPES[TER] = hull(TER)
# Kuoyi 2026-12-27 15:14: the A-6s carry MK82X2.JT (short name "MK-82", long "Mk-82 Slick x2": 2 bombs per round), so
# kind PAIR = a part that only C4-calls the Mk-82 part, with its own extra slots whose ranks drop 2 bombs per round.
PAIR = 16
S.SHAPES[PAIR] = S.SHAPES[BOMB]


def pair_part(HDR):
    return HDR + struct.pack('<BB6h', 0xC4, 0, 0, 0, 0, 0, 0, 0) + b'\0\0' + b'\0\0', [(0, BOMB)]


S.RAW_PARTS = {MER: rack_part(MER), TER: rack_part(TER), S.LGB: _lgb, GB10: _gb10, PAIR: pair_part}
S.MULTI = [(b'MK-8', b'x6', MER), (b'MK-2', b'x6', MER), (b'MK-8', b'x3', TER), (b'MK-2', b'x3', TER),
           (b'GBU-', b' I', GB10), (b'GBU-', b'09', GB10),
           (b'MK-8', b'x2', PAIR)]
assert sorted(S.SHAPES) == list(range(1, len(S.SHAPES) + 1))


def top(kind):
    if kind in (T, ROCKET): return {T: 3, ROCKET: 2.5}[kind]
    if kind in (MER, TER): return 0
    S.SHAPES[kind]()
    return fa_weapons.LAST_TOP


S.top_of = top

# ---------------------------------------------------------------- stations
PT = {3: (-1, -15, 10), 4: (25, -5, 4), 5: (36, -5, -6)}
BOMB_AFT = int(os.environ.get('BOMB_AFT', '10'))   # A6_12 (Kuoyi 14:48): every wing Mk-82 / MER / TER bomb half a bomb aft (pylon stays)
DEF = {3: T, 4: K84, 5: BOMB}
UNDER = {3: -10, 4: 2.8, 5: 2.6}
ATT_W = -4                                   # wing pylon bottom = every wing store's body top
ATT = {3: round(PT[3][1] + top(T)), 4: ATT_W, 5: ATT_W}
S.SLOTS = {'C3': (3, 1, T, (PT[3][0], ATT[3], PT[3][2]))}
# Kuoyi 2026-12-27 "六枚彈能否投一發，外觀就少一發": MK82.JT x 12 on a wing pair (6 a side) is drawn as the same T
# layout, one bomb per slot, so every release takes one bomb off.  Order a side loses them (R ranks 12..2, L 11..1):
# front outer, front inner, front lower, rear outer, rear inner, rear lower (= the station's main slot, which is also
# where a single Mk-82 hangs and where every other store kind is drawn).
PER = [('fo', 'out', 25), ('fi', 'in', 25), ('fl', 'low', 25), ('ro', 'out', 3), ('ri', 'in', 3)]
MEMBERS = {}
for st in (4, 5):
    x, u, f = PT[st]
    for nm, sx in (('R', 1), ('L', -1)):
        r0 = 2 if sx > 0 else 1
        s = '%s%d' % (nm, st)
        X0 = x * sx if sx > 0 else -x - 1                # MER origin x (pylon local 0..1)
        S.SLOTS[s] = (st, r0, DEF[st], (x * sx, ATT[st], f))
        for k in (MER, TER): S.KIND_POS[(s, k)] = (X0, ATT[st], f - BOMB_AFT)
        S.KIND_POS[(s, BOMB)] = (X0, ATT[st], f + 3 - BOMB_AFT)    # single Mk-82 = the rear lower position (centred on the PT point)
        S.KIND_POS[(s, PAIR)] = S.KIND_POS[(s, BOMB)]
        pos = {}
        for i, (key, where, g) in enumerate(PER):
            dx = {'low': 0, 'out': SH_R if sx > 0 else SH_L, 'in': SH_L if sx > 0 else SH_R}[where]
            du = 0 if where == 'low' else SH_UP
            ss = s + key
            S.SLOTS[ss] = (st, r0 + 2 * (5 - i), BOMB, (X0 + dx, ATT[st] + du, f + g - BOMB_AFT))
            S.SLOT_KINDS[ss] = (BOMB,)
            # the same position for MK82X2 x 6 (3 rounds a side): pairs fo+fi, fl+ro, ri+main slot.  File room: the
            # outer pylons get both sets; the inner ones (A6_15, Kuoyi 15:20 "四個翼下掛架均需有此能力") only the pair set,
            # so a MK82.JT x 12 there shows just the main slot's bomb
            if st == 5:
                S.SLOTS[ss + '2'] = (st, r0 + 2 * (2 - i // 2), BOMB, S.SLOTS[ss][3])
                S.SLOT_KINDS[ss + '2'] = (PAIR,)
            else:
                S.SLOTS[ss] = (st, r0 + 2 * (2 - i // 2), BOMB, S.SLOTS[ss][3])
                S.SLOT_KINDS[ss] = (PAIR,)
            pos[key] = ss
        MEMBERS[s] = pos
S.FALL_SLOTS = {'C3': 0, 'R4': 1, 'L4': 2}   # tanks: centreline + inboard wing pylons
S.FALL_NSTATE = 64                           # falling-tank state per aircraft index & 63 (file size)

S.PYLONS = {}
for st in (4, 5):
    x, u, f = PT[st]
    for side, nm in ((1, 'R'), (-1, 'L')):
        S.PYLONS['py%s%d' % (nm, st)] = A.vpylon(side, PY_H, (f + PY_BOT[0], f + PY_BOT[1]), (f + PY_TOP[0], f + PY_TOP[1]))
_hc = math.ceil(UNDER[3] - ATT[3]) + 1
_f = PT[3][2]
S.PYLONS['pyC3'] = F4.solid([(1, _hc, -1, _hc, _f + 6, _f - 7), (1, 0, -1, 0, _f + 5, _f - 6)])


def pylon_units():
    out = []
    for s, (st, rank, d, ps) in S.SLOTS.items():
        if s in MEMBERS or s == 'C3':
            out.append(('py' + s, 'py' + s, (ps[0], ps[1], 0), UNDER[st]))
    return out


S.PYLON_UNITS = pylon_units


def groups(leaves, ubox):
    """each wing station side = one leaf with a hand-made order (the main slot, its 5 extra bomb slots and the pylon):
    eye above the pylon bottom: lower bombs (and any single store) first, then inner shoulder | pylon | outer shoulder"""
    for s, pos in MEMBERS.items():
        st = S.SLOTS[s][0]; x, u, f = PT[st]; sx = 1 if s[0] == 'R' else -1
        X0 = S.KIND_POS[(s, MER)][0]
        call = lambda k: [('call', k)]
        gs = GROUPS[MER]
        mem = [s, 'py' + s] + list(pos.values()) + [v + '2' for v in pos.values() if v + '2' in S.SLOTS]
        two = lambda k: [('call', k), ('call', k + '2')] if k + '2' in S.SLOTS else [('call', k)]
        low = fsplit(gs, [call(s)[0], two(pos['fl'])])
        rear_f = lambda a, b: fsplit(gs, [two(a), two(b)])
        left = rear_f(pos['ro'], pos['fo']) if sx < 0 else rear_f(pos['ri'], pos['fi'])
        right = rear_f(pos['ri'], pos['fi']) if sx < 0 else rear_f(pos['ro'], pos['fo'])
        tree = t_tree(gs, low, left, leaves['py' + s], right, up0=ATT[st], x0=X0)
        # fsplit planes are relative to the PT point here
        def shift(items):
            out = []
            for it in items:
                if it[0] == 'node':
                    n, d = it[1], it[2]
                    if n == (0, 0, 16384): d = (0, 0, d[2] - f + BOMB_AFT)
                    out.append(('node', n, d, shift(it[3]), shift(it[4])))
                else: out.append(it)
            return out
        tree = shift(tree)
        bs = [ubox.pop(m) for m in mem]
        for m in mem: leaves.pop(m)
        leaves['G' + s] = tree
        ubox['G' + s] = ([min(b[0][j] for b in bs) for j in range(3)], [max(b[1][j] for b in bs) for j in range(3)])


S.GROUPS = groups

if __name__ == '__main__':
    S.main()
