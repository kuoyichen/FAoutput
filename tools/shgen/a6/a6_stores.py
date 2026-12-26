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
Right store of a pair = rank 2, left = rank 1.  Wing pylon bottom (= store body top) at up -3.
MER (multiple ejector rack): FA's 6-bomb JTs are ONE weapon whose short name is just "MK-82" (MK82AIR = "Mk-82 Slick
x6", MK82HD = "x3", Rockeye SAN11 x6 / R440 x3), so f18_stores.MULTI looks at the long name's last 2 characters:
  x6 -> MER kind: rack beam + two groups (front / rear) of three Mk-82 in a T (left and right shoulder, one below),
  x3 -> TER kind: rack + one T group.  Bombs = the A-4 Mk-82 part (X fins) placed by C4s inside the rack part, with
  their own small BSP (shoulders above the bottom bomb, left / rack / right by x, rear / front by fwd).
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

# ---------------------------------------------------------------- MER / TER
BOMB_C = (5, -3, 9)          # shoulder axis |x| 5, up -3 (bomb top = rack top 0); bottom axis up -9 (top = rack bottom -6)
RACK_UP = -6
GROUPS = {MER: (16, -6), TER: (5,)}        # C4 fwd of each T group (Mk-82 part spans fwd -13..7 -> front 3..23, rear -19..1)
RACK_F = {MER: (18, -14), TER: (8, -3)}    # rack beam fwd front / rear


def rack_bounds(kind):
    g = GROUPS[kind]
    return (-8, 8), (RACK_UP - 6, 0), (min(g) - 13, max(g) + 7)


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


def rack_part(kind):
    def build(HDR):
        bb, nb = bomb_body()
        RB = S.BASE + nb + 2                     # rack vertices after the bomb's (the bomb C4s reload BASE..)
        assert RB + 8 < 900
        f0, f1 = RACK_F[kind]
        RV = [(x, fw, u) for x in (-1, 1) for fw in (f0, f1) for u in (0, RACK_UP)]
        # boxes: x(-1,1) fw (f0,f1) u (0,RACK_UP); index = 4*ix + 2*ifw + iu
        q = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        RF = F4.orient(RV, [(FLAT, GREY, x) for x in q]) if hasattr(F4, 'orient') else S.orient(RV, [(FLAT, GREY, x) for x in q])
        rack = b''.join(face_bytes(fl, col, [RB + i for i in idx], [RV[i] for i in idx]) for fl, col, idx in RF)
        sx, su, bu = BOMB_C
        gs = GROUPS[kind]

        def c4s(x, u):                           # one bomb per group: rear group first (eye ahead of the plane fwd 2)
            return [('c4', (x, u, g)) for g in sorted(gs)]

        def fsplit(items):
            if len(items) == 1: return items
            mid = (sorted(gs)[0] + 7 + sorted(gs)[1] - 13) // 2
            return [('node', (0, 0, 16384), (0, 0, -mid), [items[0]], [items[1]])]
        upper = [('node', (16384, 0, 0), (-1, 0, 0),
                  [('node', (-16384, 0, 0), (1, 0, 0), [('raw', rack)], fsplit(c4s(-sx, su)))],
                  fsplit(c4s(sx, su)))]
        tree = [('node', (0, -16384, 0), (0, -RACK_UP, 0), upper, fsplit(c4s(0, bu)))]
        head = struct.pack('<BBHH', 0x82, 0, len(RV), RB * 8) + b''.join(struct.pack('<hhh', *v) for v in RV)
        body = bytearray(head)

        def isz(it):
            if it[0] == 'node': return 21 + sum(isz(x) for x in it[3]) + 1 + sum(isz(x) for x in it[4]) + 1
            return 16 if it[0] == 'c4' else len(it[1])
        tlen = sum(isz(x) for x in tree) + 2
        sub_at = len(body) + tlen + (len(body) + tlen) % 2 + len(HDR)    # inner bomb 82, relative to the part's 82

        def emit(items, o):
            out = bytearray()
            for it in items:
                if it[0] == 'c4':
                    out += struct.pack('<BB6h', 0xC4, 0, *it[1], 0, 0, 0) + struct.pack('<h', sub_at - (o + 16)); o += 16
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
        assert len(body) + len(HDR) == sub_at, (len(body), sub_at)
        return HDR + bytes(body) + HDR + bb
    return build


S.SHAPES[MER] = hull(MER)
S.SHAPES[TER] = hull(TER)
S.RAW_PARTS = {MER: rack_part(MER), TER: rack_part(TER)}
S.MULTI = [(b'MK-8', b'x6', MER), (b'MK-2', b'x6', MER), (b'MK-8', b'x3', TER), (b'MK-2', b'x3', TER)]
assert sorted(S.SHAPES) == list(range(1, len(S.SHAPES) + 1))


def top(kind):
    if kind in (T, ROCKET): return {T: 3, ROCKET: 2.5}[kind]
    if kind in (MER, TER): return 0
    S.SHAPES[kind]()
    return fa_weapons.LAST_TOP


S.top_of = top

# ---------------------------------------------------------------- stations
PT = {3: (-1, -15, 10), 4: (25, -5, 4), 5: (36, -5, -6)}
DEF = {3: T, 4: K84, 5: MER}
UNDER = {3: -10, 4: 2.8, 5: 2.6}
LE = {4: 9, 5: 3}
HINGE = {4: -16, 5: -18}
ATT_W = -3                                   # wing pylon bottom = every wing store's body top
ATT = {3: round(PT[3][1] + top(T)), 4: ATT_W, 5: ATT_W}
MER_FWD = 2                                  # rack origin this far ahead of the PT point (rear bombs end near the hinge)
S.SLOTS = {'C3': (3, 1, T, (PT[3][0], ATT[3], PT[3][2]))}
for st in (4, 5):
    x, u, f = PT[st]
    S.SLOTS['R%d' % st] = (st, 2, DEF[st], (x, ATT[st], f))
    S.SLOTS['L%d' % st] = (st, 1, DEF[st], (-x, ATT[st], f))
for s, (st, rank, d, ps) in S.SLOTS.items():
    if st != 3:
        for k in (MER, TER): S.KIND_POS[(s, k)] = (ps[0], ps[1], ps[2] + MER_FWD)
S.FALL_SLOTS = {'C3': 0, 'R4': 1, 'L4': 2}   # tanks: centreline + inboard wing pylons
S.FALL_NSTATE = 64                           # falling-tank state per aircraft index & 63 (file size)

S.PYLONS = {}
for st in (4, 5):
    x, u, f = PT[st]
    h = math.ceil(UNDER[st] - ATT[st]) + 1
    bot = (f + 7, f - 8)
    tp = (min(f + 7, LE[st] - 1), max(f - 8, HINGE[st] + 2))
    print('pylon', st, 'height', h, 'bottom', bot, 'top', tp)
    for side, nm in ((1, 'R'), (-1, 'L')):
        S.PYLONS['py%s%d' % (nm, st)] = A.vpylon(side, h, bot, tp)
_hc = math.ceil(UNDER[3] - ATT[3]) + 1
_f = PT[3][2]
S.PYLONS['pyC3'] = F4.solid([(1, _hc, -1, _hc, _f + 6, _f - 7), (1, 0, -1, 0, _f + 5, _f - 6)])


def pylon_units():
    out = []
    for s, (st, rank, d, ps) in S.SLOTS.items():
        out.append(('py' + s, 'py' + s, (ps[0], ps[1], 0), UNDER[st]))
    return out


S.PYLON_UNITS = pylon_units

if __name__ == '__main__':
    S.main()
