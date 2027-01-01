#!/usr/bin/env python3
"""F-16XL stores = f16_stores.py (XL=1) + the A-6 style six-pack Mk-82 (Kuoyi 2026-12-29 "我要讓 XL 能掛 A-6 那種六連裝
MK82").

FA's rack JTs are ONE weapon whose short name is just "MK-82" (MK82AIR = "Mk-82 Slick x6", MK82HD = "Mk-82 Slick x3",
Rockeye SAN11 = "x6", R440 = "x3"), so f18_stores.MULTI looks at the long name's last 2 characters, as on the A-6:
  x6 -> MER kind: two T groups (front / rear) of three Mk-82: one at each side of the pylon, one under it, no rack beam
        (Kuoyi's A-6 MER, A6_4); x3 -> TER kind: one T group.
The bombs are C4 calls of the Mk-82 part (FA / Kuoyi's symmetric MK82.SH, as on the F-14) inside the rack part, which has
its own small BSP and its own copy of the pylon, long enough to reach the wing from the lowered rack (the shoulder bombs
must hang under the wing, so the rack sits lower than the station's normal store top).  Single MK-82 JTs stay drawn as
the Mk-83 (Kuoyi F16_20).  MER / TER can be drawn on the inner and mid wing stations (PT hp4 / hp5).
usage: [XL_RACK=mer] python3 f16xl_stores.py IN.SH OUT.SH [--static]   (mer = F16XL_6, default = F16XL_7 one bomb at a time)
"""
import os, struct, sys
os.environ['XL'] = '1'
os.environ.setdefault('BOMBFIX', '1')          # F16XL_8
os.environ.setdefault('XL_TIPF', '-35')        # F16XL_8: tip missile 3 back
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f16_stores as F
import f18_stores as S
import fa_weapons
from f14_nose import face_bytes
from f18g_growler import FLAT, GREY

MODE = os.environ.get('XL_RACK', 'single')   # 'mer' = F16XL_6 (rack JTs, all 6 at once), 'single' = F16XL_7
MK82 = F.BOMB
S.SHAPES[MK82] = (F.two_sided_fins if F.BOMBFIX else (lambda f: f))(S._W('MK82.SH', 21))   # FA / Kuoyi's symmetric MK82.SH (as on the F-14), fins both sides

SH_L, SH_R, SH_UP = -4, 5, 6                   # shoulder bomb C4 x (axes 4.5 from the pylon centre x 0..1), up
RACK_DROP = int(os.environ.get('RACK_DROP', '8'))   # rack origin (= lower bomb top) this far under the wing underside
RACK_UP = F.WING_UNDER - RACK_DROP
PY_FWD = ((8, -10), (5, -9))                   # rack pylon fwd (front, rear) at the bottom / at the wing, from the PT point


def rack_pylon(f_pt=0):
    """1-unit pylon (local x 0..1) from the rack origin (up 0) 1 unit into the wing; fwd relative to the PT point"""
    (b0, b1), (t0, t1) = PY_FWD
    H = RACK_DROP + 1
    return F.solid([(1, H, 0, H, t0, t1), (1, 0, 0, 0, b0, b1)])


def node(nn, dd, A, B): return ('node', nn, dd, A, B)


_top = S.top_of

if MODE == 'mer':
    # ---------------------------------------------------------------- F16XL_6 MER / TER racks
    MER, TER = 16, 17

    SH_L, SH_R, SH_UP = -4, 5, 6                   # shoulder bomb C4 x (axes 4.5 from the pylon centre x 0..1), up
    GROUPS = {MER: (11, -11), TER: (0,)}           # C4 fwd of the T groups (Mk-82 spans fwd -13..7): MER fwd -24..18
    RACK_DROP = int(os.environ.get('RACK_DROP', '8'))   # rack origin (= lower bomb top) this far under the wing underside
    RACK_UP = F.WING_UNDER - RACK_DROP
    PY_FWD = ((8, -10), (5, -9))                   # rack pylon fwd (front, rear) at the bottom / at the wing, from the PT point


    def rack_bounds(kind):
        g = GROUPS[kind]
        return (SH_L - 3, SH_R + 4), (-6, RACK_DROP + 1), (min(g) - 13, max(g) + 7)


    def hull(kind):
        def f():
            (x0, x1), (u0, u1), (f0, f1) = rack_bounds(kind)
            V = [(x, fw, u) for x in (x0, x1) for fw in (f0, f1) for u in (u0, u1)]
            fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 0
            return V, [(FLAT, GREY, [0, 1, 3, 2])]
        return f


    def rack_pylon(f_pt):
        """1-unit pylon (local x 0..1) from the rack origin (up 0) 1 unit into the wing; fwd relative to the rack origin,
        top front kept behind the wing leading edge is not needed here: the inner / mid stations sit far behind it"""
        (b0, b1), (t0, t1) = PY_FWD
        H = RACK_DROP + 1
        return F.solid([(1, H, 0, H, t0, t1), (1, 0, 0, 0, b0, b1)])


    def node(nn, dd, A, B): return ('node', nn, dd, A, B)


    def rack_part(kind):
        def build(HDR):
            V, _ = S.SHAPES[MK82]()
            RB = S.BASE + len(V) + 2
            PV, PF = rack_pylon(0)
            pyl = b''.join(face_bytes(fl, col, [RB + i for i in idx], [PV[i] for i in idx]) for fl, col, idx in PF)
            gs = sorted(GROUPS[kind])

            def grp(x, u):                         # rear group first when the eye is ahead of the gap between them
                if len(gs) == 1: return [('c4', (x, u, gs[0]))]
                mid = (gs[0] + 7 + gs[1] - 13) // 2
                return [node((0, 0, 16384), (0, 0, -mid), [('c4', (x, u, gs[0]))], [('c4', (x, u, gs[1]))])]
            # eye above the rack origin: lower bombs, then left | pylon | right (x planes 0 and 1); below: the reverse
            side = [node((16384, 0, 0), (0, 0, 0), grp(SH_L, SH_UP),
                         [node((16384, 0, 0), (-1, 0, 0), [('raw', pyl)], grp(SH_R, SH_UP))])]
            tree = [node((0, 16384, 0), (0, 0, 0), grp(0, 0), side)]
            body = bytearray(struct.pack('<BBHH', 0x82, 0, len(PV), RB * 8) + b''.join(struct.pack('<hhh', *v) for v in PV))

            def isz(it):
                if it[0] == 'node': return 21 + sum(isz(x) for x in it[3]) + 1 + sum(isz(x) for x in it[4]) + 1
                return 16 if it[0] == 'c4' else len(it[1])
            links = []

            def emit(items, o):
                out = bytearray()
                for it in items:
                    if it[0] == 'c4':
                        links.append((o, MK82))
                        out += struct.pack('<BB6h', 0xC4, 0, *it[1], 0, 0, 0) + b'\0\0'; o += 16
                    elif it[0] == 'node':
                        _, nn, dd, A, B = it
                        la = sum(isz(x) for x in A) + 1; lb = sum(isz(x) for x in B) + 1
                        out += struct.pack('<BB6h', 0x06, 0, nn[0], dd[0], nn[1], dd[1], nn[2], dd[2])
                        out += struct.pack('<hh', 5, la + 3) + b'\x38' + struct.pack('<h', la + lb)
                        out += emit(A, o + 21) + b'\x1e' + emit(B, o + 21 + la) + b'\x1e'; o += 21 + la + lb
                    else:
                        out += it[1]; o += len(it[1])
                return out
            body += emit(tree, len(body)) + b'\0\0'
            body += b'\0' * (len(body) % 2)
            return HDR + bytes(body), links
        return build


    S.SHAPES[MER] = hull(MER)
    S.SHAPES[TER] = hull(TER)
    S.RAW_PARTS = {**S.RAW_PARTS, MER: rack_part(MER), TER: rack_part(TER)}
    S.MULTI = [(b'MK-8', b'x6', MER), (b'MK-8', b'x3', TER), (b'MK-2', b'x6', MER), (b'MK-2', b'x3', TER)]
    assert sorted(S.SHAPES) == list(range(1, len(S.SHAPES) + 1)), sorted(S.SHAPES)

    _top = S.top_of


    def top(kind):
        return 0 if kind in (MER, TER) else _top(kind)


    S.top_of = top
    RACK_ST = ('5', '6')                           # SH stations 5 / 6 = PT hp4 (17,-7,0) / hp5 (26,-7,-12)
    for st in RACK_ST:
        for side in 'RL':
            s = side + st
            x, u, f = S.SLOTS[s][3]
            X0 = x if x > 0 else x - 1             # rack origin on the pylon's x0 face (pylon local x 0..1 both sides)
            S.SLOT_KINDS[s] = list(S.SLOT_KINDS[s]) + [MER, TER]
            for k in (MER, TER): S.KIND_POS[(s, k)] = (X0, RACK_UP, f)


else:
    # ---------------------------------------------------------------- F16XL_7: one bomb at a time
    # Kuoyi 2026-12-29 "六連裝應該要一顆一顆的消失，A6 有這個能力": as A6_5, MK82.JT x 12 on the mid wing pair (6 a side)
    # is drawn as the T layout, one bomb per slot, so every release takes one bomb off.  A side loses them (R ranks 12..2,
    # L 11..1): front outer, front inner, front lower, rear outer, rear inner, rear lower.  The station's main slot draws
    # the tall rack pylon for a Mk-82 (f18_stores.SLOT_PART); any other store there hangs as before.  A single Mk-82
    # anywhere is now the Mk-82 shape (was the Mk-83, F16_20: there was no Mk-82 part then).
    PYL = 16
    def _pyl():
        fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = 0
        return rack_pylon()
    S.SHAPES[PYL] = _pyl
    assert sorted(S.SHAPES) == list(range(1, len(S.SHAPES) + 1)), sorted(S.SHAPES)
    i83 = [k for k, e in enumerate(F.NAMES6) if e[0] == b'MK-8' and e[1] is None][0]
    F.NAMES6.insert(i83, (b'MK-8', b'2', None, MK82))
    S.top_of = lambda kind: 0 if kind == PYL else _top(kind)
    for s_ in S.SLOT_KINDS:                        # a single Mk-82 wherever a Mk-83 can hang
        if F.MK83 in S.SLOT_KINDS[s_] and MK82 not in S.SLOT_KINDS[s_]: S.SLOT_KINDS[s_] = list(S.SLOT_KINDS[s_]) + [MK82]
    S.FALL_NSTATE = 8                              # falling-tank state for 8 aircraft (16: 384 B more; file room)
    GR = (11, -11)                                 # front / rear group C4 fwd from the PT point (Mk-82 spans -13..7)
    PER = [('fo', 'out', GR[0]), ('fi', 'in', GR[0]), ('fl', 'low', GR[0]),
           ('ro', 'out', GR[1]), ('ri', 'in', GR[1]), ('rl', 'low', GR[1])]
    MEMBERS = {}
    st = '6'                                       # SH station 6 = PT hp5 (26,-7,-12)
    for side in 'RL':
        s = side + st; sx = 1 if side == 'R' else -1
        stn, r0, dflt, (x, u, f) = S.SLOTS[s]
        X0 = x if x > 0 else x - 1
        S.SLOT_KINDS[s] = [k for k in S.SLOT_KINDS[s] if k != MK82] + [MK82]
        S.KIND_POS[(s, MK82)] = (X0, RACK_UP, f)
        S.SLOT_PART[(s, MK82)] = PYL
        pos = {}
        for i, (key, where, g) in enumerate(PER):
            dx = {'low': 0, 'out': SH_R if sx > 0 else SH_L, 'in': SH_L if sx > 0 else SH_R}[where]
            du = 0 if where == 'low' else SH_UP
            ss = s + key
            S.SLOTS[ss] = (stn, r0 + 2 * (5 - i), MK82, (X0 + dx, RACK_UP + du, f + g))
            S.SLOT_KINDS[ss] = (MK82,)
            pos[key] = ss
        MEMBERS[s] = (pos, X0, f)

    def fsplit(f, rear, front):
        """rear group first when the eye is ahead of the PT point"""
        return [node((0, 0, 16384), (0, 0, -f), rear, front)]

    def groups(leaves, ubox):
        """each mid station side = one hand-made order: eye above the rack: lower bombs, then left shoulder | pylon
        (rack pylon in the main slot + the station's own pylon) | right shoulder; eye below: the reverse"""
        for s, (pos, X0, f) in MEMBERS.items():
            sx = 1 if s[0] == 'R' else -1
            L = lambda k: leaves[k]
            low = fsplit(f, L(pos['rl']), L(pos['fl']))
            inner = fsplit(f, L(pos['ri']), L(pos['fi'])); outer = fsplit(f, L(pos['ro']), L(pos['fo']))
            left, right = (inner, outer) if sx > 0 else (outer, inner)
            pyl = L('py' + s) + L(s)
            side = [node((16384, 0, 0), (-X0, 0, 0), left, [node((16384, 0, 0), (-(X0 + 1), 0, 0), pyl, right)])]
            tree = [node((0, 16384, 0), (0, -RACK_UP, 0), low, side)]
            mem = [s, 'py' + s] + list(pos.values())
            bs = [ubox.pop(m) for m in mem]
            for m in mem: leaves.pop(m)
            leaves['G' + s] = tree
            ubox['G' + s] = ([min(b[0][j] for b in bs) for j in range(3)], [max(b[1][j] for b in bs) for j in range(3)])
    S.GROUPS = groups

if __name__ == '__main__':
    S.main()
    assert F._seen == {'load', 'cmp'}, F._seen
