#!/usr/bin/env python3
"""F-100C stores and pylons from Kuoyi's PT (2026-12-27 00:15 "放一組MK84，同時依據我給你的 PT 重新繪製武器和派龍
（特別注意武器彼此間與起落架、機身的遮檔穿透問題）").

f18_stores.py machinery (the SH reads this aircraft's stations at run time and draws the loaded store's shape; a
dropped tank falls away) as an aircraft module like f101/v8/f101_stores.py, with pylons.  Run on an SH whose
ww2auto store slots were switched off (f100_nostores.py).
  hp3  F250.GAS x2  PT (±24, -6, 1)    tank330 (r 3, 39 long), pylon 2 high into the wing (underside up -2)
  hp4  AIM9B.JT x2  PT (±44, -6, -16)  FA's SIDEM (native size, turned 45 deg: X fins clear of the pylon), launcher pylon
  hp5  MK84.JT x2   PT (±34, -6, -9)   new default (MK-84 2,000 lb, 38 long r 3, X fins); MK-82 on the same station is drawn
                                        as the f101 MK-82 (r 2, 1 unit higher so it hangs on the same pylon)
Every store centre sits on its PT point (FA launches the weapon there).  Clearances: main gear x <= 18 (tank inner side
x 21), tank outer 27 / MK-84 fins 29..39 / AIM-9 fins 42..46; wing underside up -2, store tops up -3 (AIM-9 -5).
Draw order: each slot (pylon, then store) is put into the aircraft's own BSP tree (f18_stores.place_units) below the
flame node's body copy (F100C_5 root = F0 jump -> N1 -> BODY).  The parts are written over the dead ww2auto store
parts (f18_stores.HOLES) so the file stays < 64 KB.
usage: f100_stores.py IN.SH OUT.SH"""
import os, struct, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'), os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../u2')]
import f18_stores as S
import fa_weapons
from f18g_growler import lathe, orient, FLAT, GREY

T, A9, BOMB, MK84 = S.TANK, S.AIM9, S.BOMB, S.AIM54        # MK-84 uses the (unused here) AIM-54 kind number
GREEN, YELLOW, METAL = 108, 164, 150
PT = {3: (24, -6, 1), 4: (44, -6, -16), 5: (34, -6, -9)}
WING_UNDER = -2


def _plain(VF, top, groups=None):
    fa_weapons.LAST_GROUPS = groups; fa_weapons.LAST_TOP = top
    return VF


def _band(F, n, seg, col):
    F = list(F)
    for k in range(seg * n, seg * n + n):
        fl, _, idx = F[k]; F[k] = (fl, col, idx)
    return F


OCT = lambda r: [(0, r), (r * .7, r * .7), (r, 0), (r * .7, -r * .7), (0, -r), (-r * .7, -r * .7), (-r, 0), (-r * .7, r * .7)]


def tank():
    """275-gal class drop tank: f18_stores.tank330 (octagon r 3, fwd -19..20), origin = top, natural metal"""
    V, F, _ = lathe(OCT(3), [(20, 0, -3), (17, .45, -3), (13, .8, -3), (8, 1, -3), (-9, 1, -3), (-15, .6, -3), (-19, 0, -3)], METAL)
    return _plain((V, F), 3)


def _xfins(V, F, rings, a, b, rad, tip, col, zc):
    """four two-sided X fins between rings a (front root) and b (rear root), tips at radius tip, front / rear tip fwd
    tip[1] / tip[2].  Returns V, F and the draw-order groups of fa_weapons.xfin_code: body faces, then each fin's two
    faces under its quadrant (x > 0, up > axis): far fin, body, near fin"""
    V = list(V); F = list(F); G = {'body': list(range(len(F)))}
    for k in (1, 3, 5, 7):
        x, z = OCT(1)[k]; L = (x * x + z * z) ** .5; ux, uz = x / L, z / L
        i = len(V)
        V += [(round(ux * tip[0]), tip[1], round(zc + uz * tip[0])), (round(ux * tip[0]), tip[2], round(zc + uz * tip[0]))]
        q = [rings[a][k], i, i + 1, rings[b][k]]
        G.setdefault((ux > 0, uz > 0), []).extend([len(F), len(F) + 1])
        F += [(FLAT, col, q), (FLAT, col, q[::-1])]
    return V, F, G


def mk82():
    """f101 MK-82 (octagon r 2, fwd -11..11, X tail fins) in bomb green with a yellow nose band; origin = top"""
    V, F, R = lathe(OCT(2), [(11, 0, -2), (9, .6, -2), (7.5, .85, -2), (6, 1, -2), (-5, 1, -2), (-11, .4, -2)], GREEN)
    F = _band(F, 8, 1, YELLOW)
    V, F, G = _xfins(V, F, R, 4, 5, 2, (3, -9, -11), S.DARK, -2)
    return _plain((V, F), 2, G)


def mk84():
    """MK-84 2,000 lb (3.84 m x 0.46 m -> 38 x r 3, a touch fat so it reads next to the MK-82): octagon lathe, ogive
    nose, yellow band, boat tail, four X fins (tips radius 4.2: top tips level with the bomb top, clear of the
    pylon and 1 unit under the wing); origin = top"""
    V, F, R = lathe(OCT(3), [(19, 0, -3), (16, .5, -3), (13, .8, -3), (11, .92, -3), (9, 1, -3), (-8, 1, -3), (-15, .65, -3),
                             (-19, .4, -3)], GREEN)
    F = _band(F, 8, 3, YELLOW)
    V, F, G = _xfins(V, F, R, 6, 7, 3, (4.3, -17, -20), GREEN, -3)
    return _plain((V, F), 3, G)


def aim9():
    V, F = fa_weapons.load('SIDEM.SH', None, roll=45, balance=True)     # balance: fins grouped for xfin_code
    return _plain((V, F), fa_weapons.LAST_TOP, fa_weapons.LAST_GROUPS)


def _empty():
    return _plain(([(0, 0, 0), (0, 1, 0), (0, 0, 1)], [(FLAT, GREY, [0, 1, 2])]), 1)


S.NATIVE = True
for k in list(S.SHAPES): S.SHAPES[k] = _empty
S.SHAPES.update({T: tank, A9: aim9, S.AAM: aim9, S.AIM7: aim9, BOMB: mk82, S.ARM: mk82, MK84: mk84, S.LGB: mk84, S.JDAM: mk84})
# name table (first match wins): AIM-9x, other AIM, MK-84 before the other MK-8x, AGM, GBU, CBU
S.NAMES = [(b'AIM-', b'9', A9), (b'AIM-', None, S.AAM), (b'MK-8', b'4', MK84), (b'MK-8', None, BOMB),
           (b'AGM-', None, S.ARM), (b'GBU-', None, S.LGB), (b'CBU-', None, BOMB)]
TOP = {T: 3, A9: 1, BOMB: 2, MK84: 3}


def att(st, kind, side=1):
    x, u, f = PT[st]
    return (side * x, u + TOP[kind], f)


S.SLOTS = {'R3': (3, 2, T, att(3, T, 1)), 'L3': (3, 1, T, att(3, T, -1)),
           'R5': (5, 2, MK84, att(5, MK84, 1)), 'L5': (5, 1, MK84, att(5, MK84, -1)),
           'R4': (4, 2, A9, att(4, A9, 1)), 'L4': (4, 1, A9, att(4, A9, -1))}
# (MK-82 and MK-84 both have their origin at the top, so a MK-82 on the MK-84 station also hangs from the pylon)


def pylon(h, bot, top, half=1, rail=None):
    """Pylon slab 2*half wide: bottom edge on the store top (local up 0, fwd bot[0]..bot[1]), top edge inside the
    wing (up h, fwd top[0]..top[1]).  rail = (front, rear): AIM-9 launcher rail, 1 unit deep under the slab."""
    V = []
    for (f, r), u in ((bot, 0), (top, h)):
        for x in (-half, half): V += [(x, f, u), (x, r, u)]
    q = [[0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5], [0, 1, 3, 2]]   # sides, front, back, bottom
    F = orient(V, [(FLAT, GREY, f) for f in q], (0, (bot[0] + bot[1] + top[0] + top[1]) / 4, h / 2))
    return V, F


def u_att(s): return S.SLOTS[s][3][1]


H3 = WING_UNDER - u_att('R3')                # top edge ON the wing underside: a pylon reaching into the wing showed
H5 = WING_UNDER - u_att('R5')                # through the underside from low side views (z-buffer check)
H4 = WING_UNDER - u_att('R4')
S.PYLONS = {
    'py3': pylon(H3, (PT[3][2] + 9, PT[3][2] - 11), (PT[3][2] + 3, PT[3][2] - 13)),     # tank: fwd 10..-10 on the tank, 4..-12 in the wing
    'py5': pylon(H5, (PT[5][2] + 8, PT[5][2] - 8), (PT[5][2] + 1, PT[5][2] - 11)),      # bomb: chord at x 34 is fwd -6..-31
    'py4': pylon(H4, (PT[4][2] + 8, PT[4][2] - 10), (PT[4][2] - 2, PT[4][2] - 13)),     # AIM-9: chord at x 44 is fwd -17..-33
}


def pylon_units():
    out = []
    for s in S.SLOTS:
        x, u, f = S.SLOTS[s][3]
        out.append(('py' + s, 'py' + s[1], (x, u, 0), WING_UNDER))
    return out


# ---- F100C_9 (Kuoyi 2026-12-27 "移除主翼上的 USAF字樣與美國國徽 ... 在主翼上下加入FA的內建國徽貼圖面"): FA's own insignia
# faces as stock F22.SH / ww2auto DECALS: slot 3 = left wing top, slot 4 = right wing bottom; `E0 00 slot 00`, one face
# textured with FA's nation art (u 3..124 along +x, v 0..127 along +fwd), `E2 00 _F100C.PIC` back to the plane PIC.
# Square x 36..42 (centre ±39), fwd -25..-19: between the MK-84 pylon (x 33..35) and the AIM-9 pylon (43..45), 1 unit
# off the 2-unit wing (top 0 -> up 1, underside -2 -> up -3).  Drawn as fixed parts placed in the tree like the stores.
DECALS = {'dcL': (3, -1, 1), 'dcR': (4, 1, -3)}          # unit: (E0 slot, side, up)
DX, DF = (36, 42), (-25, -19)


def _decal(side, up):
    xs = sorted(side * x for x in DX)
    V = [(xs[0], DF[0], up), (xs[1], DF[0], up), (xs[1], DF[1], up), (xs[0], DF[1], up)]
    return V, [(FLAT, GREY, [0, 1, 2, 3])]


def _decal_bytes(slot, side, up):
    from f18g_growler import BASE
    import u2_core
    V, _ = _decal(side, up)
    W = {BASE + i: v for i, v in enumerate(V)}
    x0 = min(v[0] for v in V); f0 = DF[0]
    uv = [(int(round(3 + (v[0] - x0) * 121 / (DX[1] - DX[0]))), int(round((v[1] - f0) * 127 / (DF[1] - DF[0])))) for v in V]
    face = u2_core.tex_face(list(W), W, (0, 0, 1 if up > 0 else -1), uv)
    body = struct.pack('<BBHH', 0x82, 0, len(V), BASE * 8) + b''.join(struct.pack('<hhh', *v) for v in V)
    body += bytes([0xE0, 0, slot, 0]) + face + b'\xE2\x00' + b'_F100C.PIC'.ljust(14, b'\0') + b'\x00\x00'
    return lambda HDR: HDR + body + b'\0' * (len(body) % 2)


for u, (slot, side, up) in DECALS.items():
    S.PYLONS['p' + u] = _decal(side, up)
    S.PART_BYTES['p' + u] = _decal_bytes(slot, side, up)
S.STATIC_UNITS = set(DECALS)


def pylon_units_and_decals():
    return pylon_units() + [(u, 'p' + u, (0, 0, 0), None) for u in DECALS]


S.PYLON_UNITS = pylon_units_and_decals
S.MERGE_PYLONS = True                        # pylon in its slot's leaf ...
S.XFIN_KINDS = (A9, S.AAM, S.AIM7, BOMB, S.ARM, MK84, S.LGB, S.JDAM)   # far fin, body, near fin


def groups(leaves, ubox):
    """... ordered by a plane at the store top (attach point): eye above -> store, then pylon; below -> pylon, store"""
    for s in S.SLOTS:
        it = leaves[s]; py = [x for x in it if x == ('call', 'py' + s)]; rest = [x for x in it if x not in py]
        assert len(py) == 1
        leaves[s] = [('node', (0, 16384, 0), (0, -u_att(s), 0), rest, py)]


S.GROUPS = groups
S.FALL_SLOTS = {'R3': 0, 'L3': 1}
S.FALL_PIVOT = (-3, -19)                     # tank330 tail
S.FALL_NSTATE = 32                           # falling-tank state for 32 aircraft (object index & 31): 1 KB, fits the hole


# ---- root: F100C_5 replaced the root 06 node by an F0 jump to the flame node N1, whose A branch (aircraft first) is a
# copy of the old root node (BODY).  The stores hook BODY like f18_stores hooks a root (12 call + 38 to what follows).
_main_lod = S.main_lod


def _body(c):
    o0, n, t, e = _main_lod(c)[0]
    p = e
    while c[p] == 0xF6: p += 7
    assert c[p] == 0x38 and struct.unpack_from('<h', c, p + 1)[0] == 20 and c[p + 23] == 0x38, 'main LOD entry'
    r = p + 26 + struct.unpack_from('<h', c, p + 24)[0]                 # old root: F0 jump to N1
    assert c[r:r + 3] == b'\xf0\x00\x68', 'root is not the F100C_5 F0 jump'
    n1 = struct.unpack_from('<I', c, r + 3)[0] - 0x1000
    assert c[n1] == 0x06 and struct.unpack_from('<6h', c, n1 + 2) == (0, 0, 0, 0, -16384, 66), 'N1'
    body = n1 + 16 + struct.unpack_from('<h', c, n1 + 14)[0]
    assert c[body] == 0x06 and c[body + 1] == 0
    return [(o0, n, t, body)]


S.main_lod = _body


def holes(c):
    """dead ww2auto store parts (tank, bomb, pod, torpedo; slots switched off by f100_nostores.py): each from its
    6-byte header to the 00 00 that ends it; the first new part of each hole starts at the old target."""
    import re
    out = []
    for a in (0xa4f5, 0xb0a7, 0xbe95, 0xc363):
        assert c[a] == 0x82 and c[a - 6:a] == b'\x84\x00\x52\x00\xd5\x00', hex(a)
        p = a + 6 + 6 * struct.unpack_from('<H', c, a + 2)[0]
        st, seen, end = [p], set(), p
        while st:                                       # walk faces / nodes to the end markers
            q = st.pop()
            while q not in seen:
                seen.add(q); op = c[q]
                if op == 0xF6: q += 7; continue
                if op == 0xFC:
                    fl = struct.unpack_from('<H', c, q + 1)[0]; z = q + 5
                    if fl & 0x60: z += 6 + (3 if fl & 0x200 else 6)
                    k = c[z]; z += 1 + (2 * k if fl & 0x400 else k)
                    if fl & 4: z += k * (2 if fl & 0x100 else 4)
                    q = z; continue
                if op == 0x06 and c[q + 1] == 0:
                    st += [q + 16 + struct.unpack_from('<h', c, q + 14)[0], q + 18 + struct.unpack_from('<h', c, q + 16)[0]]; q += 18; continue
                if op == 0x38: q = q + 3 + struct.unpack_from('<h', c, q + 1)[0]; continue
                if op == 0 and c[q + 1] == 0: end = max(end, q + 2); break
                raise SystemExit('hole walk: op %#x at %#x' % (op, q))
        out.append((a - 6, end))
    return out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    d = open(src, 'rb').read()
    from sh_subdivide import pe_sections
    pe, opt, secs = pe_sections(bytearray(d)); code = next(s for s in secs if s['name'] == 'CODE')
    c = d[code['ro']:code['ro'] + code['vs']]
    # every old store C4 must be dead: f100_nostores.py zeroed the slot routines' default kind
    assert d.count(b'\xc6\x07\x00\x31\xc9\x90\x90\x90\x90\x90') == 4, 'run f100_nostores.py first'
    H = holes(c)                     # tank / bomb / pod / torpedo parts
    print('holes', [(hex(a), b - a) for a, b in H])
    S.HOLES = H[:3]                  # store parts + plane nodes
    S.IN_PLACE = H[3]                # everything else (leaves, slot stubs, routines, fall state)
    out, _ = S.make(d)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print('wrote', dst, len(out), 'B')


if __name__ == '__main__':
    main()
