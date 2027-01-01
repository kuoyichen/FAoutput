#!/usr/bin/env python3
"""F-8 Crusader stores (Kuoyi 2026-12-22: only AIM-9, drop tanks, unguided bombs and rocket pods).

Runs after f8_wing.py on its output (f8_wing calls add() unless STORES=0).  Same runtime machinery as
f18_stores.py / f35_stores.py: each slot's F0 stub reads the drawn aircraft's station record and branches to the
C4 leaf of the kind that is loaded (PT default when no aircraft object is drawn, e.g. a menu); a pylon is drawn
while its station holds a weapon type (also after firing).

Stations (F8J.PT / F8EFN.PT, mirrored pairs = count 2):
    hp5 / hp6  fuselage sides, two AIM-9 (or Zuni pods) per side, upper forward, lower aft (staggered), no rack
    hp7 (x -19) / hp8 (x +19)  wing pylons: tank, Mk-82/83/84, LAU-10/61 pod (also an AIM-9 if one is loaded)
    hp4 (centreline, ECM/chaff on F8EFN) is not drawn: the F-8 had no centreline store.

Draw order: the stock hi LOD is one BSP (Q0).  The root here draws BEFORE, Q0, AFTER.  Every pylon and store is
listed in both passes; a gate (F0 x86) tests the eye (model units, 0x51cdaa x / up / fwd) against the slot's
planes and draws the item only in the pass that fits: AFTER when nothing of the aircraft can lie in front of it
(below the wing, on the store's side of the fuselage), else BEFORE so the wing / fuselage paint over it.
Wing raise: the wing pylons and stores turn with the wing about its hinge (fwd -22, up 12); an F0 at the root
reads the pose f8_wing.py stores each draw (0 raised .. 1024 flat) and writes the C4 positions and pitch.
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..')):
    if p not in sys.path: sys.path.insert(0, p)
import keystone
import f18_stores as S
import fa_weapons
from f18g_growler import lathe, orient, faces_bytes, grow_vas, SIG, FLAT, BASE
from sh_subdivide import pe_sections, insert_blocks

NONE, TANK, AIM9, AAM, ARM, LGB, BOMB, AIM7, AIM54, JDAM = range(10)
BOMB83, BOMB84, ROCKET = 10, 11, 12
NK = 13
WHITE, GREY = 150, 149
S.NAMES = [(b'AIM-', b'9', AIM9), (b'R.55', None, AIM9), (b'S.53', None, AIM9),
           (b'MK-8', b'3', BOMB83), (b'MK-8', b'4', BOMB84), (b'MK-8', None, BOMB),
           (b'LAU-', None, ROCKET), (b'Mk 4', None, ROCKET)]
S.GENERIC = NONE                     # any other weapon: nothing drawn (pylon stays)
EYE = 0x51cdaa
HOOK = {'R': (0x4b4c, 14), 'L': (0x54a3, 18)}      # stock wing subtree nodes (2D 10-node / 3D 06-node)
HOOK_BYTES = {'R': '1000ecf3e7ff9580f6ff0800a600', 'L': '0600e80b0f009180f5fff4ff0f0008006203'}
HINGE = (12, -22)                    # wing raise hinge (up, fwd), as f8_wing.py
RAISE = float(os.environ.get('RAISE', '7.0'))
HDR = b'\x99\x00\x48\x00\xf2\x00'   # C4 range header before a part's 82 (stock gear header)


def tank():                          # ~300 gal drop tank, top at up 0
    r = 3; e = r * .7
    sec = [(0, r), (e, e), (r, 0), (e, -e), (0, -r), (-e, -e), (-r, 0), (-e, e)]
    V, F, _ = lathe(sec, [(20, 0, -r), (17, .45, -r), (13, .8, -r), (8, 1, -r), (-9, 1, -r), (-15, .6, -r), (-19, 0, -r)], WHITE)
    return V, F


def lau10():                         # LAU-10 Zuni pod: 2.6 m, 0.4 m wide, frangible nose fairing, blunt rear
    r = 2; e = r * .7
    sec = [(0, r), (e, e), (r, 0), (e, -e), (0, -r), (-e, -e), (-r, 0), (-e, e)]
    V, F, _ = lathe(sec, [(13, .3, -r), (12, .7, -r), (10, 1, -r), (-13, 1, -r)], WHITE)
    return V, F


def native(name):
    V, F = fa_weapons.load(name)[:2]
    return V, [f[:3] for f in F]


BLUE = 170
def aim9():
    """FA's AIM-9B (SIDEB.SH).  F8_9 (Kuoyi): a blue band (the grey ring at fwd 8..9 -> blue) and fins seen from
    both sides (FA gives each fin as two same-facing faces; orient() by the centre left them one-sided, so they
    vanished from above)."""
    V, F = native('SIDEB.SH')
    G = []
    for fl, col, q in F:
        if col in (152, 155, 156) and all(V[i][1] in (8, 9) for i in q): col = BLUE
        G.append((fl, col, q))
    fins = {tuple(sorted(q)) for fl, col, q in G if col == 148}
    seen = set()
    for fl, col, q in list(G):
        k = tuple(sorted(q))
        if k in fins and k not in seen:
            seen.add(k); G.append((fl, col, q[::-1]))
    return V, G


SHAPES = {TANK: tank, AIM9: aim9, BOMB: lambda: native('MK82.SH'),
          BOMB83: lambda: native('MK83.SH'), BOMB84: lambda: native('MK84.SH'), ROCKET: lau10}
KEEP = list(SHAPES)


def box(x0, x1, u0, u1, f0, f1, col=GREY):
    V = [(x, f, u) for x in (x0, x1) for f in (f0, f1) for u in (u0, u1)]
    q = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
    return V, orient(V, [(FLAT, col, f) for f in q])


# ---- slots: name -> station, rank (right side 2: FA fires the right store first), C4 attach (x, up, fwd) =
#      store top, kinds drawn there, side (+1 right), group (W wing / C cheek), default kind (menus)
WING_K = [TANK, AIM9, BOMB, BOMB83, BOMB84, ROCKET]
CHEEK_K = [AIM9, ROCKET]
W_ATT = (19, 6, -19)                 # wing pylon bottom: wing underside at x 19 is up ~10.6 (pylon ~0.5 m)
# F8_9 (Kuoyi): no Y rack plate; both missiles 6 higher (the old plate's height) and against the fuselage side.
# Cheek slots give the store CENTRE; each kind hangs with its own top above it (CTOP).
C_UP, C_LO = (8, 5, 31), (8, -1, 25)          # F8_12 (Kuoyi): 1 more inboard (flap view)
CTOP = {AIM9: 1, ROCKET: 2}
mx = lambda p: (-p[0],) + tuple(p[1:])
SLOTS = {
    'R8': (8, 1, W_ATT, WING_K, 1, 'W', NONE), 'L7': (7, 1, mx(W_ATT), WING_K, -1, 'W', NONE),
    'R5': (5, 2, C_UP, CHEEK_K, 1, 'C', AIM9), 'L5': (5, 1, mx(C_UP), CHEEK_K, -1, 'C', AIM9),
    'R6': (6, 2, C_LO, CHEEK_K, 1, 'C', AIM9), 'L6': (6, 1, mx(C_LO), CHEEK_K, -1, 'C', AIM9),
}
# pylons: (station shown with, C4 attach, shape key)
WPYL = S.pylon(5, (4, -6), (6, -7))          # slab bottom fwd -15..-25, top (5 up, inside the wing) -13..-26
PYL = {'R8': (8, W_ATT, 'W'), 'L7': (7, mx(W_ATT), 'W')}
PSHAPE = {'W': WPYL}


def planes(slot, item='S'):
    """After-pass test: every plane value n.eye + d > 0 (eye x, up, fwd in model units)."""
    st, rank, att, kinds, sd, grp, _ = SLOTS[slot]
    # F8_16 (Kuoyi: tank / pylon showed through the fuselage from low quarter views): the line past the
    # fuselage bottom corner let a very low eye on the OTHER side draw the far store after everything, over the
    # belly / intake; the after pass now also needs the eye not beyond the other fuselage side (x*sd > -FAR_X;
    # F8_17: x*sd > +FAR_X lost the pylon seen from straight ahead).  Beyond the other side and below the wing the
    # far wing + its stores are drawn first of all instead (E list in add()).
    side = [(sd, 0, 0, FAR_X)] if EARLY else []
    if grp == 'W' and item == 'P':
        # F8_9 (Kuoyi: the wing pylon showed through the wing): the pylon top is inside the wing, so it is drawn
        # after the aircraft only while the eye is below the wing underside (up 10 at the pylon)
        return [(0, -1, 0, 10), (10 * sd, -26, 0, -112)] + side
    if grp == 'W':
        # below the line from the store top (19, 6) to the wing tip underside (54, 10.5): the wing can't cover it;
        # below the line from the store (19, 3) past the fuselage bottom corner (-7, -7): the fuselage can't
        return [(9 * sd, -70, 0, 249), (10 * sd, -26, 0, -112)] + side
    # cheek missiles stick out of the fuselage side: eye on that side, and not behind-above (the wing root
    # would cover them: that case is the hook pass, before the wing)
    if item == 'H':
        # F8_13 (Kuoyi: from straight behind the cheek missiles showed over the aft fuselage): the hook pass only
        # outside a ~10 deg cone behind the missile (and not on the far side); inside it they are drawn first of
        # all ('F', before the stock tree) so the fuselage paints over them
        return [(CONE[0] * sd, 0, CONE[1], CONE[2])]
    if item == 'F':
        return [(-CONE[0] * sd, 0, -CONE[1], -CONE[2])]
    return [(sd, 0, 0, 0), (0, -1, 1, -4)]


FAR_X = int(os.environ.get('FAR_X', '8'))      # F8_16 far-side early draw: eye x beyond the other side by this
FAR_UP = int(os.environ.get('FAR_UP', '8'))    # ... and below this up
EARLY = os.environ.get('EARLY', '1') == '1'
CONE = eval(os.environ.get('CONE', '(50, 9, -680)'))   # 50 x*sd + 9 fwd - 680 > 0: hook pass


def raise_delta(up, fwd):
    a = math.radians(RAISE); vu, vf = up - HINGE[0], fwd - HINGE[1]
    return vf * math.sin(a) + vu * (math.cos(a) - 1), vf * (math.cos(a) - 1) - vu * math.sin(a)


def asm(src):
    enc, _ = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32).asm(src, 0)
    return bytes(enc)


def add(d, pose, nr, q0, log=print):
    """d = f8_wing output; pose = CODE offset of the pose word; nr = CODE offset of the N_R wall node (its relA
    points at Q0, the stock hi-LOD root); returns the new file."""
    d = bytearray(grow_vas(d, int(os.environ.get("SGROW", "0x4000"), 16)))
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG)
    assert struct.unpack_from('<h', c, nr + 14)[0] == q0 - (nr + 16), 'N_R relA is not Q0'
    thunk_old = S.find_thunk(c, tail)
    for sd, (node, ln) in HOOK.items(): assert c[node:node + ln].hex() == HOOK_BYTES[sd], sd

    def part(V, F):
        b = bytearray(struct.pack('<BBHH', 0x82, 0, len(V), BASE * 8))
        for v in V: b += struct.pack('<hhh', *v)
        b += faces_bytes(V, F) + b'\x00\x00'
        return HDR + bytes(b)
    SH = {k: f() for k, f in SHAPES.items()}
    parts = {('K', k): part(*v) for k, v in SH.items()}
    parts.update({('P', k): part(*v) for k, v in PSHAPE.items()})

    # ---------------- layout (two passes: sizes first, then bytes)
    sub, sub_rel = S.sub_bytes(0, 0)
    gate_src = '''
        pop ebx
        push ecx
        push edx
        push esi
        push edi
        push ebp
        movzx ecx, byte ptr [ebx + 1]
        lea esi, [ebx + 2]
        mov ebp, 1
    L:
        test ecx, ecx
        jz D
        movsx eax, word ptr [esi]
        movsx edx, word ptr [%d]
        imul eax, edx
        movsx edi, word ptr [esi + 2]
        movsx edx, word ptr [%d]
        imul edi, edx
        add eax, edi
        movsx edi, word ptr [esi + 4]
        movsx edx, word ptr [%d]
        imul edi, edx
        add eax, edi
        movsx edi, word ptr [esi + 6]
        add eax, edi
        test eax, eax
        jg K
        xor ebp, ebp
    K:
        add esi, 8
        dec ecx
        jmp L
    D:
        movzx eax, byte ptr [ebx]
        cmp eax, ebp
        lea eax, [esi + 2]
        je G
        mov eax, esi
    G:
        pop ebp
        pop edi
        pop esi
        pop edx
        pop ecx
        push eax
        push 0x7fffffff
        ret
    ''' % (EYE, EYE + 2, EYE + 4)
    gate = asm(gate_src); g_rel = gate.index(struct.pack('<I', 0x7fffffff))

    WL = [(s, k) for s in SLOTS if SLOTS[s][5] == 'W' for k in SLOTS[s][3]] + [(s, 'P') for s in PYL if PYL[s][2] == 'W']
    NR_ = len(WL)

    def root_x86(pose_rel, tbl_rel, root2_rel):
        return asm(f'''
            call N
        N:
            pop ebx
            push ecx
            push edx
            push esi
            push edi
            push ebp
            movzx eax, word ptr [ebx + {pose_rel}]
            mov ecx, 1024
            sub ecx, eax
            jg T
            xor ecx, ecx
        T:
            lea esi, [ebx + {tbl_rel}]
            mov edi, {NR_}
        LP:
            movsx edx, word ptr [esi]
            movsx eax, word ptr [esi + 4]
            imul eax, ecx
            add eax, 8192
            sar eax, 14
            movsx ebp, word ptr [esi + 2]
            add eax, ebp
            mov word ptr [ebx + edx + 4], ax
            movsx eax, word ptr [esi + 8]
            imul eax, ecx
            add eax, 8192
            sar eax, 14
            movsx ebp, word ptr [esi + 6]
            add eax, ebp
            mov word ptr [ebx + edx + 6], ax
            movsx eax, word ptr [esi + 10]
            imul eax, ecx
            sar eax, 10
            mov word ptr [ebx + edx + 10], ax
            add esi, 12
            dec edi
            jnz LP
            lea eax, [ebx + {root2_rel}]
            pop ebp
            pop edi
            pop esi
            pop edx
            pop ecx
            push eax
            push 0x7fffffff
            ret
        ''')

    def build(at):
        """at: label -> CODE offset (zeros on the first pass).  Returns (bytes, relocs within the block)."""
        b = bytearray(); relocs = []; lab = {}
        here = lambda: tail + len(b)
        def mark(name): lab[name] = here()
        rel16 = lambda tgt, frm: struct.pack('<h', at.get(tgt, frm) - frm)
        # ROOT: F0 raise x86 -> ROOT2
        mark('ROOT')
        rx = root_x86(at.get('POSEREL', 0x100), at.get('TBLREL', 0x100), at.get('R2REL', 0x100))
        b += b'\xf0\x00'; x0 = len(b); b += rx
        relocs.append(x0 + rx.index(struct.pack('<I', 0x7fffffff)))
        lab['N'] = tail + x0 + 5
        mark('R2')
        for tgt in ('E', 'F', 'Q0', 'A'):
            b += b'\x12\x00'; b += rel16(tgt, here() + 2)
        b += b'\x00\x00'
        mark('E')                                                # F8_16: far-side wing + its stores first
        for sd in 'LR':
            b += b'\x12\x00' + rel16(('EG', sd), here() + 4)
        b += b'\x00\x00'
        mark('TBL')
        for s, k in WL:
            o = at.get(('C4', s, k), 0) - at.get('N', 0)
            if k == 'P': x, up, fw = PYL[s][1]
            else: x, up, fw = SLOTS[s][2]
            du, df = raise_delta(up, fw)
            b += struct.pack('<6h', o, up, round(du * 16), fw, round(df * 16), round(RAISE * 65536 / 360))
        mark('F')                                                # F8_13: cheek missiles first (behind cone)
        for s in ('L6', 'L5', 'R6', 'R5'):
            b += b'\x12\x00' + rel16(('G', 2, 'S', s), here() + 4)
        b += b'\x00\x00'
        # pass lists
        for ps in (0, 1):
            P = 'BA'[ps]
            mark(P)                                              # fwd node: eye ahead of fwd 7 -> wing first
            n = here(); b += struct.pack('<BB6h', 6, 0, 0, 0, 0, 0, 16384, -7)
            b += rel16(P + 'W', n + 16) + rel16(P + 'C', n + 18) + b'\x00\x00'
            for g in 'WC':
                mark(P + g)                                      # x node: eye right -> left side first
                n = here(); b += struct.pack('<BB6h', 6, 0, 16384, 0, 0, 0, 0, 0)
                b += rel16(P + g + 'L', n + 16) + rel16(P + g + 'R', n + 18) + b'\x00\x00'
                for sd in 'LR':
                    mark(P + g + sd)
                    if g == 'W':
                        s = sd + ('7' if sd == 'L' else '8')
                        items = [('S', s), ('P', s)] if ps == 0 else [('P', s), ('S', s)]
                        for it in items:
                            b += b'\x12\x00' + rel16(('G', ps) + it, here() + 4)
                        b += b'\x00\x00'
                    else:
                        # the two missiles ordered by an up node between them (eye above up 2: lower first)
                        n = here(); b += struct.pack('<BB6h', 6, 0, 0, 0, 16384, -2, 0, 0)
                        b += rel16(('G', ps, 'S', sd + '6'), n + 16) + rel16(('G', ps, 'S', sd + '5'), n + 18)
                        b += b'\x00\x00'
        # F8_10 hooks: the hook pass is drawn right before the stock wing subtree of that side (the 2D node
        # 0x4b4c = right wing, the 06 node 0x54a3 = left wing), i.e. after the fuselage side behind the store and
        # before the wing that covers it from above.  The node is copied here; its first 3 bytes jump here.
        for sd in 'LR':
            mark('H' + sd)
            n = here(); b += struct.pack('<BB6h', 6, 0, 0, 0, 0, 0, 16384, -7)
            b += rel16('BW' + sd, n + 16) + rel16('BC' + sd, n + 18) + b'\x00\x00'
            node, ln = HOOK[sd]
            s = sd + ('7' if sd == 'L' else '8'); ssd = SLOTS[s][4]

            def node_copy():
                q = here(); nb = bytearray(c[node:node + ln])
                if ln == 14:
                    A = node + 12 + struct.unpack_from('<h', c, node + 10)[0]; B = node + 14 + struct.unpack_from('<h', c, node + 12)[0]
                    struct.pack_into('<hh', nb, 10, A - (q + 12), B - (q + 14))
                else:
                    A = node + 16 + struct.unpack_from('<h', c, node + 14)[0]; B = node + 18 + struct.unpack_from('<h', c, node + 16)[0]
                    struct.pack_into('<hh', nb, 14, A - (q + 16), B - (q + 18))
                return bytes(nb)

            def egate(pass_):
                # F8_16 (Kuoyi: the far wing tank / pylon showed through the fuselage from low quarter views):
                # eye beyond the other fuselage side and below the wing -> that wing and its stores are drawn
                # first of all (E list), and skipped at the hook in the stock tree
                pl = [(-ssd, 0, 0, -FAR_X), (0, -1, 0, FAR_UP)] if EARLY else []
                o = here(); r = b'\xf0\x00\xe8' + struct.pack('<i', at.get('GATE', o + 7) - (o + 7))
                return r + bytes([pass_, len(pl)]) + b''.join(struct.pack('<4h', *q) for q in pl) + b'\x00\x00'
            mark(('HK', sd))
            b += b'\x12\x00'; b += rel16(('HN', sd), here() + 2)
            b += b'\x38'; b += rel16(('END', sd), here() + 2)
            lab[('END', sd)] = node + ln
            mark(('HN', sd))
            b += egate(0 if EARLY else 1)          # no planes: ebp 1 -> always drawn
            b += b'\x12\x00'; b += rel16('H' + sd, here() + 2)
            b += node_copy() + b'\x00\x00'
            mark(('EG', sd))
            b += egate(1 if EARLY else 2)
            b += node_copy()
            for it in ('P', 'S'):
                b += b'\x12\x00' + rel16(('G', 0, it, s), here() + 4)
            b += b'\x00\x00'
        # items: gate + stub
        b += b'\x00' * (len(b) % 2)
        mark('EMPTY'); b += b'\x00\x00'
        for ps in (0, 1, 2):
            for s in SLOTS:
                for kind in ('S', 'P'):
                    if kind == 'P' and s not in PYL: continue
                    cheek = SLOTS[s][5] == 'C'
                    if ps == 2 and not cheek: continue
                    mark(('G', ps, kind, s))
                    pl = planes(s, kind) if not (cheek and ps != 1) else planes(s, 'H' if ps == 0 else 'F')
                    o = here(); b += b'\xf0\x00\xe8' + struct.pack('<i', at.get('GATE', o + 7) - (o + 7))
                    b += bytes([1 if cheek else ps, len(pl)]) + b''.join(struct.pack('<4h', *q) for q in pl) + b'\x00\x00'
                    o = here()
                    st, rank, att, kinds, sd, grp, dflt = SLOTS[s]
                    if kind == 'S':
                        b += b'\xf0\x00\x68' + struct.pack('<I', st | rank << 8 | dflt << 16)
                        b += b'\xe8' + struct.pack('<i', at.get('SUB', o + 12) - (o + 12))
                        for k in range(NK):
                            b += struct.pack('<h', at.get(('L', s, k) if k in kinds else 'EMPTY', o + 12) - (o + 12))
                    else:
                        b += b'\xf0\x00\x68' + struct.pack('<I', PYL[s][0] | 1 << 8 | 1 << 16 | 1 << 24)
                        b += b'\xe8' + struct.pack('<i', at.get('SUB', o + 12) - (o + 12))
                        b += struct.pack('<hh', at.get('EMPTY', o + 12) - (o + 12), at.get(('L', s, 'P'), o + 12) - (o + 12))
        # leaves
        for s in SLOTS:
            for k in SLOTS[s][3] + (['P'] if s in PYL else []):
                mark(('L', s, k)); lab[('C4', s, k)] = here()
                pos = PYL[s][1] if k == 'P' else SLOTS[s][2]
                if k != 'P' and SLOTS[s][5] == 'C': pos = (pos[0], pos[1] + CTOP[k], pos[2])
                key = ('P', PYL[s][2]) if k == 'P' else ('K', k)
                q = here(); b += struct.pack('<BB6h', 0xC4, 0, *pos, 0, 0, 0) + rel16(key, q + 16) + b'\x00\x00'
        mark('GATE'); x0 = len(b); b += gate; relocs.append(x0 + g_rel)
        b += b'\x00' * (len(b) % 2)
        mark('SUB'); x0 = len(b)
        sb, sr = S.sub_bytes(at.get('SUB', tail) , thunk_old + at.get('_L', 0))
        b += sb; relocs.append(x0 + sr)
        b += b'\x00' * (len(b) % 2)
        for k, pb in parts.items():
            lab[k] = here() + len(HDR); b += pb
            b += b'\x00' * (len(b) % 2)
        lab['Q0'] = q0
        lab['_L'] = len(b)
        lab['POSEREL'] = pose - lab['N']; lab['TBLREL'] = lab['TBL'] - lab['N']; lab['R2REL'] = lab['R2'] - lab['N']
        return b, relocs, lab

    at = {}
    for it in range(5):
        b, relocs, lab = build(at)
        if lab == at: break
        at = lab
    else:
        raise RuntimeError('layout did not settle')
    # thunk pushes: patch the placeholder 0x7fffffff with the thunk VA (after the insert it moves by len(b))
    thv = 0x1000 + thunk_old + len(b)
    for r in relocs:
        if struct.unpack_from('<I', b, r)[0] == 0x7fffffff: struct.pack_into('<I', b, r, thv)
        else: assert struct.unpack_from('<I', b, r)[0] == thv, hex(struct.unpack_from('<I', b, r)[0])
    for sd, (node, ln) in HOOK.items():
        c[node:node + 3] = b'\x38' + struct.pack('<h', at[('HK', sd)] - (node + 3))
    # N_R's A: Q0 -> our root
    struct.pack_into('<h', c, nr + 14, at['ROOT'] - (nr + 16))
    out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(b), extra_relocs=relocs)
    _, _, s2 = pe_sections(out); c2 = next(x for x in s2 if x['name'] == 'CODE')
    assert c2['va'] + max(c2['vs'], c2['rs']) <= min(x['va'] for x in s2 if x['va'] > c2['va']), 'grow_vas more'
    log(f'stores: block {len(b)} B, {len(parts)} shapes, {NR_} raised C4s, file {len(out)} B')
    return out
