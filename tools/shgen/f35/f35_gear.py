#!/usr/bin/env python3
"""F-35A 3D landing gear with spinning wheels and gear doors (F35A_2), same method as f14_gear / f18_gear
(skill/SH_edit_note.MD section 16), adapted to the Yak-141 based F35A.SH:

  * old gear = one billboard part per leg (2 faces, 92 bytes):  R main C4 0x3453 (8,-3,-14) -> 0x3B8B,
    L main C4 0x3403 (-8,-2,-14) -> 0x3BF6, nose C4 0x34AF (0,-10,63) -> 0x3C62.  The old parts are too short
    for the spin x86, so each old part start becomes a 13-byte F0 trampoline (push new part; push
    do_start_interp; ret) and the spin x86 sits in an F0 at the start of the new part.
  * retraction stays as it was (F0 writes gearPos/2 into C4+0xA for the mains, +8 for the nose).
  * gear doors are a child C4 at the part origin whose angle field is written with minus the parent's angle
    every frame, so the doors stay fixed to the fuselage while the leg swings.
  * F2 bbox ymin is -21 (ground; F35A_43: -21 - DROP, every leg DROP longer): main wheel r4 centre up -17, nose wheel r3 centre up -18 (world).
  * hub textures go to an unused white area of _F35A.PIC (searched automatically).
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import f14_gear as G
from f14_gear import Part, prism, box, tread, wheel_part, read_pic, put

G.STRIP = None                     # struts plain light grey (no F-14 strut texture strip)
G.TEX = 0x65C                      # u16 UV: the free PIC area for the hubs is below v 255
STRUT, BRACE, DOOR, DOORIN = 147, 150, 155, 151
BASE, DBASE, WBASE = 594, 650, 668
# F35A_43 (Kuoyi: "the gear is a bit short, make it longer like the real jet"): every leg is DROP longer below
# the belly (strut, axle, brace foot, wheel); F2 ymin (ground) goes from -21 to -21 - DROP
DROP = 4
# F35A_44 (Kuoyi: "move the nose gear back a bit, behind the cockpit"): nose C4 fwd 63 -> NOSE_FWD (canopy
# top ends at fwd 54); its doors are 3 shorter at the front so they stay clear of the weapon bay (ends fwd 51)
NOSE_FWD = 52

OLD_C4 = {'R': 0x3453, 'L': 0x3403, 'N': 0x34AF}
OLD = {'R': 0x3B8B, 'L': 0x3BF6, 'N': 0x3C62}
ANG = {'R': 0xA, 'L': 0xA, 'N': 0x8}       # field the retract F0 writes


class Asm:
    """Two-pass assembler: items are bytes or (size, fn(labels) -> bytes); labels are names -> address."""
    def __init__(s, at): s.at, s.items, s.lab = at, [], {}
    def label(s, n): s.items.append(('L', n))
    def b(s, x): s.items.append(('B', bytes(x)))
    def f(s, size, fn): s.items.append(('F', size, fn))
    def build(s):
        p = s.at
        for it in s.items:
            if it[0] == 'L': s.lab[it[1]] = p
            elif it[0] == 'B': p += len(it[1])
            else: p += it[1]
        out = bytearray()
        for it in s.items:
            if it[0] == 'B': out += it[1]
            elif it[0] == 'F':
                x = it[2](s.lab); assert len(x) == it[1], (len(x), it[1]); out += x
        return bytes(out)


def node(at, n, d, a, b):
    return struct.pack('<BB6h', 0x06, 0, n[0], d[0], n[1], d[1], n[2], d[2]) + struct.pack('<hh', a - (at + 16), b - (at + 18))


def c4(at, pos, target, ang=(0, 0, 0)):
    return struct.pack('<BB6h', 0xC4, 0, *pos, *ang) + struct.pack('<h', target - (at + 16))


def NODE(A, name, n, d, a, b):
    A.label(name); A.f(18, lambda L, name=name: node(L[name], n, d, L[a], L[b])); A.b(b'\x00\x00')


def C4(A, name, pos, target):
    A.label(name); A.f(16, lambda L, name=name: c4(L[name], pos, L[target]))


def X(p):
    """(x, up, fwd) -> Part order (x, fwd, up)"""
    return (p[0], p[2], p[1])


def door_part(side, x=None):
    """Doors in a fuselage-aligned frame at the C4 hinge.  Two faces per panel (one each way)."""
    p = Part(DBASE); F = []
    def panel(P, out_dir):
        a = [p.v(X(q)) for q in P]; b = [p.v(X(q)) for q in P]
        c = [sum(q[k] for q in P) / len(P) for k in range(3)]
        F.append(p.face(a, DOOR, X([c[k] - 4 * out_dir[k] for k in range(3)])))
        F.append(p.face(b, DOORIN, X([c[k] + 4 * out_dir[k] for k in range(3)])))
    if side in 'LR':
        s = 1 if side == 'R' else -1
        # F35A_9: door top at the belly (world up -14 = -11 below the hinge), it used to stick up into the body
        panel([(0, -11, -6), (0, -11, 10), (0, -17, 8), (0, -17, -4)], (-s, 0, 0))   # inboard door of the main well
    else:
        # F35A_44: the belly is lower at fwd 51..59 (world up -13..-12), so door and strut tops start 3 lower
        panel([(x, -4, -5), (x, -4, 3), (x, -8, 2), (x, -8, -4)], (1 if x > 0 else -1, 0, 0))
    return p, F


def build_leg(side):
    st = Part(BASE)
    if side in 'LR':
        s = 1 if side == 'R' else -1
        # F35A_9: the strut and brace start at the belly (world up -14, part up -11); the hinge stays at -3 so the
        # retraction swing is unchanged, but nothing pokes up through the fuselage side any more
        g_s = prism(st, X((3 * s, -10, 3)), X((3 * s, -15 - DROP, 3)), 1.0, 4, STRUT, rot=math.pi / 4, caps=(True, True))
        g_s += prism(st, X((3 * s, -14 - DROP, 3)), X((5 * s, -14 - DROP, 3)), 0.71, 4, BRACE, rot=math.pi / 4, caps=(False, False))   # axle
        g_s += prism(st, X((3 * s, -13 - DROP, 3)), X((2 * s, -11, -6)), 0.5, 4, BRACE, rot=math.pi / 4)                          # drag brace
        wc = (6 * s, -14 - DROP, 3); tr = tread(st, X(wc), 4, -1, 1)
        wp = wheel_part(WBASE, 4, HUB_MAIN, -1, 1)
        return st, dict(strut=g_s), [(wc, tr)], wp
    g = {}
    g['strut'] = prism(st, X((0, -3, 0)), X((0, -5 - DROP, 0)), 1.0, 4, STRUT, rot=math.pi / 4, caps=(True, True))
    g['strut'] += box(st, (-2, 2), (-1, 1), (-6 - DROP, -4 - DROP), STRUT)                     # fork crown (x, fwd, up)
    for x, k in ((-2, 'legL'), (2, 'legR')):
        g[k] = prism(st, X((x, -5 - DROP, 0)), X((x, -8 - DROP, 0)), 0.5, 4, BRACE, rot=math.pi / 4, caps=(False, True))
    wc = (0, -8 - DROP, 0); tr = tread(st, X(wc), 3, -1, 1)
    wp = wheel_part(WBASE, 3, HUB_NOSE, -1, 1)
    return st, g, [(wc, tr)], wp


def spin_body(Lpos, tbl, pitch_fields, copies):
    src = G.spin_x86(Lpos, tbl, pitch_fields)
    extra = "\n".join(f"mov ax, word ptr [ebx + {a - Lpos}]\n neg ax\n mov word ptr [ebx + {b - Lpos}], ax" for a, b in copies)
    return src.replace("popad", extra + "\n        popad", 1)


def leg_block(side, at, header, tbl, thunk_va, code_va, ks):
    """Returns (bytes, offsets (relative to the block) of absolute dwords needing a reloc)."""
    st, groups, wheels, wp = build_leg(side)
    s = 1 if side == 'R' else -1
    doors = {'D': door_part(side)} if side in 'LR' else {'DL': door_part(side, -3), 'DR': door_part(side, 3)}
    A = Asm(at)
    A.label('F0'); A.f(0, lambda L: b'')          # replaced by the real F0 below
    A.label('S'); A.b(st.bytes())
    T = st.group(wheels[0][1])[0][:-1]
    if side in 'LR':
        NODE(A, 'N1', (16384 * s, 0, 0), (-4 * s, 0, 0), 'REST', 'WHEEL')     # eye on the wheel side: rest, then wheel
        NODE(A, 'REST', (16384 * s, 0, 0), (-1 * s, 0, 0), 'C_D', 'STRUT')    # eye on the strut side: door, then strut
        A.label('STRUT'); A.b(st.group(groups['strut'])[0])
    else:
        NODE(A, 'N1', (0, 16384, 0), (0, 5 + DROP, 0), 'LOW', 'UP')            # eye above up -5 - DROP: low part, then upper
        NODE(A, 'UP', (16384, 0, 0), (-1, 0, 0), 'Q', 'C_DR')                 # eye x>=1: DL, strut, then DR
        NODE(A, 'Q', (16384, 0, 0), (1, 0, 0), 'C_DL', 'STRUT')
        A.label('STRUT'); A.b(st.group(groups['strut'])[0])
        NODE(A, 'LOW', (16384, 0, 0), (-2, 0, 0), 'LOWL', 'LEGR')
        NODE(A, 'LOWL', (16384, 0, 0), (2, 0, 0), 'LEGL', 'WHEEL')
        A.label('LEGL'); A.b(st.group(groups['legL'])[0])
        A.label('LEGR'); A.b(st.group(groups['legR'])[0])
    A.label('WHEEL'); A.b(T); C4(A, 'WC4', wheels[0][0], 'WP'); A.b(b'\x1e')
    for k in doors: A.label('C_' + k); C4(A, 'C4_' + k, (0, 0, 0), 'P_' + k); A.b(b'\x1e')
    A.b(header); A.label('WP'); A.b(wp.bytes() + wp.group(range(len(wp.F)))[0])
    for k, (dp, dF) in doors.items(): A.b(header); A.label('P_' + k); A.b(dp.bytes() + dp.group(dF)[0])
    A.build()

    def f0_bytes(L, sh):
        Lpos = at + 2 + 2 + 5
        body = bytes(ks.asm(spin_body(Lpos, tbl, [L['WC4'] + sh + 10],
                                      [(OLD_C4[side] + ANG[side], L['C4_' + k] + sh + ANG[side]) for k in doors]), 0)[0])
        assert body[2] == 0xE8
        return b'\xf0\x00' + body + b'\x68' + struct.pack('<I', code_va + L['S'] + sh) + b'\x68' + struct.pack('<I', thunk_va) + b'\xc3'
    k = 0
    for _ in range(4):
        k2 = len(f0_bytes(A.lab, k))
        if k2 == k: break
        k = k2
    f0 = f0_bytes(A.lab, k)
    A.items[1] = ('B', f0)
    out = A.build()
    assert out[:len(f0)] == f0
    for n_ in ['WC4'] + ['C4_' + k for k in doors]: assert out[A.lab[n_] - at] == 0xC4
    for n_ in ['WP'] + ['P_' + k for k in doors]: assert out[A.lab[n_] - at] == 0x82
    assert BASE + len(st.V) <= DBASE and all(DBASE + len(dp.V) <= WBASE for dp, _ in doors.values())
    return out, [len(f0) - 10, len(f0) - 5]


HUB_MAIN = HUB_NOSE = None


def setup_textures(pb, c, find_free):
    """Find a free white area for the hubs and draw them (G.draw_textures)."""
    global HUB_MAIN, HUB_NOSE
    (u1, v1), (u2, v2) = find_free
    HUB_MAIN = (u1 + 16, v1 + 16, 14); HUB_NOSE = (u2 + 12, v2 + 12, 10)
    G.HUB_MAIN, G.HUB_NOSE, G.HUB_AREA = HUB_MAIN, HUB_NOSE, (u1, v1, u1 + 31, v1 + 31)
    P = read_pic(pb)
    G.draw_textures(pb, P)
