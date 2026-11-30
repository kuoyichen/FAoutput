#!/usr/bin/env python3
"""F-22 3D landing gear with spinning wheels (F22_2), method of f14_gear / f18_gear / f35_gear
(skill/SH_edit_note.MD section 16), adapted to FA's F22.SH:

  * old gear = one textured billboard part per leg (2 faces, ~92 bytes):
      R main C4 0x2E90 (14,-10,-17) -> 0x30AC, L main C4 0x2E40 (-11,-7,-22) -> 0x3117, nose C4 0x2F7A (0,-9,59) -> 0x31DF
    retraction stays as it was (F0 writes gearPos into C4+0xA for the mains, +8 for the nose).
    The big flat main-gear doors (C4 0x2289 / 0x2C89) and their F0s are untouched.
  * each old part start becomes a 13-byte F0 trampoline (push new part; push do_start_interp; ret); the new part
    starts with an F0 that runs the spin x86 (f14_gear.spin_x86, one shared 32x8 angle table) and jumps on.
  * geometry is designed in world coordinates (x, up, fwd) and moved into each C4 frame:
      main: strut (12,-6,-4) -> (12,-19,3) r1, drag brace, axle to the wheel, wheel r4 x 14..16 centre (15,-19,3)
      nose: single wheel r3 x -1..1 centre (0,-20,63), strut + fork crown + two fork legs at x +-2
    ground = up -23 (F2 bbox ymin); ATF_11: legs halved, ground GROUND = -16.
  * wheel hubs: double-sided round textured faces in a child C4 (pitch = spin angle), hub art drawn into a free
    white area of the PIC (searched automatically).
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import f14_gear as G
from f14_gear import Part, prism, box, tread, wheel_part, read_pic
from sh_subdivide import pe_sections, parse_face, insert_blocks

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
G.STRIP = None
G.TEX = 0x65C                       # u16 UV
STRUT, BRACE = 147, 150
BASE, WBASE = 594, 668
OLD_C4 = {'R': 0x2E90, 'L': 0x2E40, 'N': 0x2F7A}
OLD = {'R': 0x30AC, 'L': 0x3117, 'N': 0x31DF}
F0_THUNK = 0x2F8A                   # existing F0: push ret; push do_start_interp; ret


class Asm:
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


def c4(at, pos, target):
    return struct.pack('<BB6h', 0xC4, 0, *pos, 0, 0, 0) + struct.pack('<h', target - (at + 16))


def NODE(A, name, n, d, a, b):
    A.label(name); A.f(18, lambda L, name=name: node(L[name], n, d, L[a], L[b])); A.b(b'\x00\x00')


def C4(A, name, pos, target):
    A.label(name); A.f(16, lambda L, name=name: c4(L[name], pos, L[target]))


def c4pos(c, side):
    return struct.unpack_from('<3h', c, OLD_C4[side] + 2)


def build_leg(side, origin):
    """origin = C4 position (x, up, fwd); geometry given in world (x, up, fwd), stored in part (x, fwd, up)."""
    ox, ou, of = origin
    W = lambda p: (p[0] - ox, p[2] - of, p[1] - ou)                 # world (x, up, fwd) -> part (x, fwd, up)
    WL = lambda p: (p[0] - ox, p[1] - ou, p[2] - of)                # world -> part (x, up, fwd) (C4 / node frame)
    st = Part(BASE); g = {}
    if side in 'LR':
        s = 1 if side == 'R' else -1
        # strut splayed a little outward (Kuoyi, ATF_1): top x 11 -> bottom x 13; side view almost upright,
        # leaning ~2 deg (Kuoyi, ATF_4; was fwd -4 -> 3, 27 deg)
        # ATF_11 (Kuoyi): every leg half as tall (belly -9 to ground: 14 -> 7, ground -23 -> GROUND -16)
        g['strut'] = prism(st, W((11 * s, -6, 2.5)), W((13 * s, -13, 3)), 1.0, 4, STRUT, rot=math.pi / 4)
        g['strut'] += prism(st, W((13 * s, -12, 3)), W((15 * s, -12, 3)), 0.71, 4, BRACE, rot=math.pi / 4, caps=(False, False))
        g['strut'] += prism(st, W((12 * s, -9.5, 2.8)), W((11 * s, -6, -6)), 0.6, 4, BRACE, rot=math.pi / 4)
        wc = (16 * s, GROUND + 4, 3)
        tr = tread(st, W(wc), 4, -1, 1)
        wp = wheel_part(WBASE, 4, HUB_MAIN, -1, 1)
        return st, g, wc, tr, wp, dict(kind='main', s=s, split_x=(14 if s > 0 else -14) - ox, W=W, WL=WL)
    # very thin nose leg (Kuoyi, ATF_1); ATF_11: half as tall, leaning a little forward (wheel ahead of the strut
    # top, ~12 deg, Kuoyi's photo): strut + crown sit just under the belly (-9), fork legs slant down to the axle
    wc = (0, GROUND + 3, 64)
    g['strut'] = prism(st, W((0.5, -7, 62.6)), W((0.5, -9.4, 63.0)), 0.6, 4, STRUT, rot=math.pi / 4)
    g['strut'] += box(st, (-2 - ox, 3 - ox), (62.5 - of, 63.5 - of), (-10 - ou, -9.3 - ou), STRUT)  # fork crown
    g['legL'] = prism(st, W((-1.5, -9.7, 63.0)), W((-1.5, wc[1], wc[2])), 0.5, 4, BRACE, rot=math.pi / 4)
    g['legR'] = prism(st, W((2.5, -9.7, 63.0)), W((2.5, wc[1], wc[2])), 0.5, 4, BRACE, rot=math.pi / 4)
    tr = tread(st, W(wc), 3, -1, 1)
    wp = wheel_part(WBASE, 3, HUB_NOSE, -1, 1)
    return st, g, wc, tr, wp, dict(kind='nose', W=W, WL=WL)


def leg_block(side, at, header, tbl, thunk_va, code_va, ks, origin):
    st, g, wc, tr, wp, info = build_leg(side, origin)
    WL = info['WL']
    A = Asm(at)
    A.label('F0'); A.f(0, lambda L: b'')
    A.label('S'); A.b(st.bytes())
    T = st.group(tr)[0][:-1]
    if info['kind'] == 'main':
        s = info['s']
        # eye on the wheel side of x = 13 (world): strut first, then the wheel; else wheel, then strut
        NODE(A, 'N1', (16384 * s, 0, 0), (-info['split_x'], 0, 0), 'STRUT', 'WHEEL')
        A.label('STRUT'); A.b(st.group(g['strut'])[0])
    else:
        ox, ou, of = origin
        # far fork leg, wheel + strut, near fork leg; wheel vs strut by the height plane up -17 (world)
        NODE(A, 'N1', (16384, 0, 0), (-(2 - ox), 0, 0), 'Q', 'LEGR')       # eye x >= 2: rest, then right leg
        NODE(A, 'Q', (16384, 0, 0), (-(-1 - ox), 0, 0), 'LEGL', 'MID')    # eye x >= -1: left leg, then middle
        NODE(A, 'MID', (0, 16384, 0), (0, -(-10 - ou), 0), 'WHEEL', 'STRUT')  # eye above -10: wheel, then strut
        A.label('STRUT'); A.b(st.group(g['strut'])[0])
        A.label('LEGL'); A.b(st.group(g['legL'])[0])
        A.label('LEGR'); A.b(st.group(g['legR'])[0])
    A.label('WHEEL'); A.b(T); C4(A, 'WC4', WL(wc), 'WP'); A.b(b'\x1e')
    A.b(header); A.label('WP'); A.b(wp.bytes() + wp.group(range(len(wp.F)))[0])
    A.build()

    def f0_bytes(L, sh):
        Lpos = at + 2 + 2 + 5
        body = bytes(ks.asm(G.spin_x86(Lpos, tbl, [L['WC4'] + sh + 10]), 0)[0])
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
    assert out[:len(f0)] == f0 and out[A.lab['WC4'] - at] == 0xC4 and out[A.lab['WP'] - at] == 0x82
    assert BASE + len(st.V) <= WBASE, len(st.V)
    return out, [len(f0) - 10, len(f0) - 5]


HUB_MAIN = HUB_NOSE = None


def free_areas(c, pb, sizes):
    """White (255) PIC areas (w, h) that no face's UV box touches."""
    import numpy as np
    w, h = struct.unpack_from('<II', pb, 2); rt = struct.unpack_from('<I', pb, 0x22)[0]
    rows = [struct.unpack_from('<I', pb, rt + 4 * r)[0] for r in range(h)]
    T = np.array([np.frombuffer(bytes(pb[rows[h - 1 - v]:rows[h - 1 - v] + w]), np.uint8) for v in range(h)])
    used = np.zeros((h, w), bool)
    for p in range(len(c) - 6):
        if c[p] != 0xFC: continue
        F = parse_face(c, p)
        if F and F['uv']:
            us = [u for u, v in F['uv']]; vs = [v for u, v in F['uv']]
            if max(us) < w and max(vs) < h: used[min(vs):max(vs) + 1, min(us):max(us) + 1] = True
    free = (T == 255) & ~used
    got = []
    for sw, sh in sizes:
        for v in range(0, h - sh, 2):
            ok = None
            for u in range(0, w - sw, 2):
                if free[v:v + sh, u:u + sw].all(): ok = (u, v); break
            if ok:
                got.append(ok); free[ok[1]:ok[1] + sh, ok[0]:ok[0] + sw] = False; break
        else: raise RuntimeError(f'no free {sw}x{sh} PIC area')
    return got


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


GROUND = -16                         # ATF_11: F2 bbox ymin (resting height); was -23
DOORS = (0x2FF6, 0x3051)            # big flat main-gear doors (4 verts each, hinge at the part origin)
DOOR_K = 0.55                        # Kuoyi (ATF_1): the doors were far too big


def shrink_doors(c):
    for o in DOORS:
        assert c[o] == 0x82 and struct.unpack_from('<H', c, o + 2)[0] == 4
        for i in range(4):
            p = o + 6 + 6 * i
            struct.pack_into('<3h', c, p, *(round(v * DOOR_K) for v in struct.unpack_from('<3h', c, p)))


def add_gear(d, pb):
    global HUB_MAIN, HUB_NOSE
    import keystone
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    shrink_doors(c)
    f2 = 0x0E + 4 + struct.unpack_from('<h', c, 0x10)[0]
    assert struct.unpack_from('<h', c, f2 + 8)[0] == -23
    struct.pack_into('<h', c, f2 + 8, GROUND)
    (u1, v1), (u2, v2) = free_areas(c, pb, ((32, 32), (24, 24)))
    HUB_MAIN = (u1 + 16, v1 + 16, 14); HUB_NOSE = (u2 + 12, v2 + 12, 10)
    G.HUB_MAIN, G.HUB_NOSE, G.HUB_AREA = HUB_MAIN, HUB_NOSE, (u1, v1, u1 + 31, v1 + 31)
    G.draw_textures(pb, read_pic(pb))
    print('hubs', HUB_MAIN, HUB_NOSE)
    header = bytes(c[OLD['R'] - 6:OLD['R']])
    for side, o in OLD.items():
        assert c[o] == 0x82 and bytes(c[o - 6:o]) == header, side
        C = OLD_C4[side]; assert c[C] == 0xC4 and C + 16 + struct.unpack_from('<h', c, C + 14)[0] == o
    f0 = F0_THUNK
    assert c[f0:f0 + 3] == b'\xf0\x00\x68' and c[f0 + 7] == 0x68 and c[f0 + 12] == 0xC3
    thunk = struct.unpack_from('<I', c, f0 + 8)[0]
    tail = c.find(SIG)
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    blk = bytearray(); relocs = []; starts = {}
    tbl = tail; blk += bytes(32 * 8)
    for side in 'RLN':
        at = tail + len(blk); starts[side] = at
        b, r = leg_block(side, at, header, tbl, thunk, code['va'], ks, c4pos(c, side))
        relocs += [at - tail + x for x in r]; blk += b
    for side, o in OLD.items():
        tr = b'\xf0\x00\x68' + struct.pack('<I', code['va'] + starts[side]) + b'\x68' + struct.pack('<I', thunk) + b'\xc3'
        c[o:o + len(tr)] = tr
        relocs += [o + 3 - tail, o + 8 - tail]
    L = len(blk)
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    pe2, secs2, code2, c2 = code_of(out)
    for r in relocs:
        p = tail + r; v = struct.unpack_from('<I', c2, p)[0]
        if v == thunk: struct.pack_into('<I', c2, p, thunk + L)
    out = bytearray(out); out[code2['ro']:code2['ro'] + code2['vs']] = c2
    print(f'gear: {L} bytes')
    return out


# --- main-gear (and gear-door) draw order (ATF_5, doors ATF_8) ---------------------------------------------------
# Stock chain: F0 0x2E10 (gearDown? pitch L -> C4 0x2E40) -> C4 L -> F0 0x2E5D (pitch R -> C4 0x2E90) -> C4 R ->
# 0x2EAD.  L is always drawn before R, so from the left the right gear showed through the left one (Kuoyi, ATF_4).
# The big main-gear doors are drawn the same way from the wing branches (F0 0x2256 -> C4 0x2289 R door,
# F0 0x2C59 -> C4 0x2C89 L door) and showed through the fuselage (Kuoyi, ATF_7).
# New, in the dead bytes of old part 0x3117 after its trampoline:
#   C4 copies (+1E) of L gear, R gear, L door, R door; the gear F0s write their pitch into the gear copies; the door
#   F0s just continue (doors no longer drawn there).  The R gear F0 continues at DOORF0 (x86: door pitch = the same
#   side's gear pitch, both are +-gearPos/2), which continues at STUB:
#     06 x = 0:  A = LSUB, B = RSUB ; 38 -> 0x2EAD
#     LSUB: 06 x = -14: A = L door, B = L gear ; 1E      RSUB: 06 x = 15: A = R gear, B = R door ; 1E
#   i.e. far to near along x from either side.
ORDER_AT, ORDER_END, ORDER_CONT = 0x3124, 0x31D8, 0x2EAD
GEAR_F0 = {'L': (0x2E10, 0x2E40, 0x2E5D), 'R': (0x2E5D, 0x2E90, None)}   # F0, its C4, new push (None = DOORF0)
DOOR_F0 = {'L': (0x2C59, 0x2C89, 0x2CA6), 'R': (0x2256, 0x2289, 0x22A6)}  # F0, its C4, continue address


def gear_order(d):
    import keystone
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    va = code['va']
    assert c[OLD['L']:OLD['L'] + 3] == b'\xf0\x00\x68' and c[OLD['L'] + 12] == 0xC3
    at = {}; p = ORDER_AT
    for k in ('GL', 'GR', 'DL', 'DR'): at[k] = p; p += 17
    at['STUB'] = p; p += 21
    at['LSUB'] = p; p += 19
    at['RSUB'] = p; p += 19
    at['DOORF0'] = p

    def copy_c4(src, dst):
        tgt = src + 16 + struct.unpack_from('<h', c, src + 14)[0]
        c[dst:dst + 16] = c[src:src + 14] + struct.pack('<h', tgt - (dst + 16)); c[dst + 16] = 0x1E

    def f0_parts(f0, c4at):
        k = bytes(c[f0:c4at]).find(b'\x5b\x81\xc3'); assert k > 0
        q = bytes(c[f0:c4at]).find(b'\x68' + struct.pack('<I', va + c4at)); assert q > 0
        return f0 + k, f0 + q + 1                       # pop ebx address (= call return), push imm field
    for side, (f0, c4at, nxt) in GEAR_F0.items():
        assert c[c4at] == 0xC4 and c[f0] == 0xF0
        g = at['G' + side]; copy_c4(c4at, g)
        pop, imm = f0_parts(f0, c4at)
        assert struct.unpack_from('<i', c, pop + 3)[0] == c4at + 2 - pop
        struct.pack_into('<i', c, pop + 3, g + 2 - pop)
        struct.pack_into('<I', c, imm, va + (nxt if nxt is not None else at['DOORF0']))
        if side == 'R': thunk_imm = imm + 5             # the F0's `push thunk` imm32 (has a reloc)
    assert c[thunk_imm - 1] == 0x68
    for side, (f0, c4at, cont) in DOOR_F0.items():
        assert c[c4at] == 0xC4 and c[f0] == 0xF0
        copy_c4(c4at, at['D' + side])
        pop, imm = f0_parts(f0, c4at)
        struct.pack_into('<I', c, imm, va + cont)       # door no longer drawn here
    nd = lambda o, x, A, B: node(o, (16384, 0, 0), (-x, 0, 0), A, B)
    o = at['STUB']; c[o:o + 21] = nd(o, 0, at['LSUB'], at['RSUB']) + b'\x38' + struct.pack('<h', ORDER_CONT - (o + 21))
    o = at['LSUB']; c[o:o + 19] = nd(o, -14, at['DL'], at['GL']) + b'\x1e'
    o = at['RSUB']; c[o:o + 19] = nd(o, 15, at['GR'], at['DR']) + b'\x1e'
    o = at['DOORF0']
    def src(nxt):
        r = lambda k: f'{k} - {nxt}'
        return f"""
            call nx
        nx:
            pop ebx
            mov ax, word ptr [ebx + {at['GL'] + 12 - nxt}]
            mov word ptr [ebx + {at['DL'] + 12 - nxt}], ax
            mov ax, word ptr [ebx + {at['GR'] + 12 - nxt}]
            mov word ptr [ebx + {at['DR'] + 12 - nxt}], ax
            lea eax, [ebx + {at['STUB'] - nxt}]
            push eax
            push dword ptr [ebx + {thunk_imm - nxt}]
            ret
        """
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    nxt = o + 2 + 5
    b = b'\xf0\x00' + bytes(ks.asm(src(nxt), va + o + 2)[0])
    assert b[2] == 0xE8 and o + len(b) <= ORDER_END
    c[o:o + len(b)] = b
    out = bytearray(d); out[code['ro']:code['ro'] + code['vs']] = c
    return bytes(out)
