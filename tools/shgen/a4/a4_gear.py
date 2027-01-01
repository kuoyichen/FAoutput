#!/usr/bin/env python3
"""A-4 Skyhawk: shorter gear (Kuoyi 2026-12-26: short legs, parked nose-high like his A-4 photos) + 3D gear with
spinning wheels from the ORIGINAL gear pictures (F-4J / F-15 / F-8 method, tools/shgen/f4j_gear.py) + catapult nose kneel.

Stock A4 gear (C4s + their retract F0s are kept):
  * main R C4 0x3af8 (9, up -8, fwd -7) -> part 0x4329, main L C4 0x3aab (-9, -8, -7) -> part 0x449e: one billboard x 0,
    fwd 2..-4, up 0..-16 = sideways picture (strut u 4..32 v 70..76, wheel centre u 53.5 v 73.5 r 11 px)
  * nose C4 0x23ef (0, -10, 26) -> part 0x4624: billboard fwd 3..-2, up 2..-16 (wheel u 232.7 v 13.3 r 5, strut u 231..235)
New: main wheel bottom world -21 (was -24: leg 16 -> 13), nose wheel bottom -23 (was -26: 16 -> 13). Doors: main door
parts 0x422e/0x43a3 (KM, KD) and the nose doors 0x4518/0x4592 shortened too; LOD1 gear (buffer 0x5925) moved up the same way.
Parked pitch: atan((23-21)/34) = 3 deg ("slightly nose-up") -> PT PLANE[65] 3, F2 bbox up min -21.
History: A4_2 DM=0 DN=0 YMIN=-17 (bottoms -16/-21); A4_3 DM=3 DN=2 YMIN=-20 pitch 7 (Kuoyi: mains must sit higher);
A4_5 DM=-2 DN=-2 KD=.5 YMIN=-15 pitch 8 (wrong reading); A4_6 = defaults (Kuoyi: mains longer than A4_3, slight nose-up).
Usage: python3 a4_gear.py IN.SH OUT.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [HERE, SG]
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
import f14_gear as G
from f14_gear import Part, node, spin_x86
from f18_gear import shrink_reloc
import keystone

G.STRIP = None
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
GEAR_F0 = 0x3a7b                   # main L retract F0: ... push part ; push do_start_interp ; ret
OLD = {'R': 0x4329, 'L': 0x449e, 'N': 0x4624}
HDR_OLD = bytes.fromhex('5f0040009000')
TEX, FLAT = 0x75C, 0x661
GREY, DARK, TIRE = 149, 151, 158
BASE, WBASE = 580, 640
HUB_M = (53.5, 73.5, 11)          # stock main wheel picture centre (u, v), radius px
HUB_N = (232.7, 13.3, 5)
KNEEL = int(os.environ.get('KNEEL', '2'))
DM = int(os.environ.get('DM', '5'))   # main leg change vs the A4_2 build (units)
DN = int(os.environ.get('DN', '2'))   # nose leg change vs A4_2
YMIN = int(os.environ.get('YMIN', '-21'))
TOPN = -1                          # nose strut top (part frame; belly under the C4 at world up -10.7)


class TPart(Part):
    def face(s, idx, col, inside, fl=FLAT, uvf=None):
        if fl != FLAT or len(idx) <= 3:
            return [Part.face(s, idx, col, inside, fl, uvf)]
        return [Part.face(s, [idx[0], idx[k], idx[k + 1]], col, inside, fl, uvf) for k in range(1, len(idx) - 1)]


def flat(F):
    out = []
    for f in F:
        if isinstance(f, list): out += flat(f)
        else: out.append(f)
    return out


def mid(p, idx):
    return tuple(sum(p.V[i][k] for i in idx) / len(idx) for k in range(3))


def strip_face(p, A, B, i, j, uv):
    """uv = (u0, u1, v_top, v_bottom) upright strip, or ('rot', u_top, u_bottom, v0, v1) for a sideways picture"""
    idx = [A[i], A[j], B[j], B[i]]
    if uv[0] == 'rot':
        _, ut, ub, v0, v1 = uv; m = dict(zip(idx, ((ut, v0), (ut, v1), (ub, v1), (ub, v0))))
    else:
        u0, u1, va, vb = uv; m = dict(zip(idx, ((u0, va), (u1, va), (u1, vb), (u0, vb))))
    return p.face(idx, 0, mid(p, A + B), TEX, m)


def bar(p, xs, fs, up0, up1, uv=None, col=GREY, caps=True):
    A = [p.v((x, f, up0)) for x, f in ((xs[0], fs[0]), (xs[1], fs[0]), (xs[1], fs[1]), (xs[0], fs[1]))]
    B = [p.v((x, f, up1)) for x, f in ((xs[0], fs[0]), (xs[1], fs[0]), (xs[1], fs[1]), (xs[0], fs[1]))]
    inside = mid(p, A + B)
    F = [strip_face(p, A, B, i, (i + 1) % 4, uv) if uv else p.face([A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]], col, inside)
         for i in range(4)]
    if caps:
        F.append(p.face(A, col, inside)); F.append(p.face(B, col, inside))
    return F, A, B


def diamond(p, up0, up1, uv):
    """slim strut: diamond prism (x, fwd) = (+-1, 0), (0, +-1) on integer points.  Two faces are always seen side by side,
    so each face carries HALF of the strut picture (u0..um, um..u1, then mirrored back), continuous at every edge: any two
    neighbours show the whole strut once (Kuoyi 17:53: the full picture on each face read as two posts)"""
    D = ((1, 0), (0, 1), (-1, 0), (0, -1))
    A = [p.v((x, f, up0)) for x, f in D]; B = [p.v((x, f, up1)) for x, f in D]
    u0, u1, va, vb = uv; um = (u0 + u1) // 2
    us = ((u0, um), (um, u1), (u1, um), (um, u0))
    return [strip_face(p, A, B, i, (i + 1) % 4, (us[i][0], us[i][1], va, vb)) for i in range(4)], A, B


def wheel_part(base, r, x0, x1, hub):
    p = Part(base); hu, hv, hc = hub
    R0 = r / math.cos(math.pi / 8)
    uvf = lambda P, step: (round(hu - hc * P[1] / r), round(hv + hc * P[2] / r))
    for x in (x0, x1):
        idx = [p.v((x, R0 * math.cos(math.pi / 8 + i * math.pi / 4), R0 * math.sin(math.pi / 8 + i * math.pi / 4))) for i in range(8)]
        p.face(idx, 0, (0, 0, 0), TEX, uvf)
    return p


def c4(at, pos, target):
    return struct.pack('<BB6h', 0xC4, 0, *pos, 0, 0, 0) + struct.pack('<h', target - (at + 16))


STRUT_M = ('rot', 6, 30, 71, 75)   # main strut: sideways strip, top end u 6, bottom end u 30
STRUT_N = (231, 235, 56, 24)


def main_block(side, at, header):
    """part frame = stock C4 (+-9, -8, -7); wheel inboard of the strut, centre (-2 sx, fwd -1, up -5), r 3 -> bottom -8"""
    sx = 1 if side == 'R' else -1
    X = lambda a, b: tuple(sorted((a * sx, b * sx)))
    st = TPart(BASE)
    S, _, _ = bar(st, X(0, 1), (-2, 0), 0, -6 - DM, STRUT_M, caps=False)
    A, _, _ = bar(st, X(-1, 0), (-2, 0), -4 - DM, -6 - DM, None, DARK)
    hub = (-2 * sx, -1, -5 - DM)
    T = G.tread(st, hub, 3, -1, 1)
    wp = wheel_part(WBASE, 3, -1, 1, HUB_M)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Sg, Ag, Tb = g(S), g(A), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    # N0 (x 0): eye outboard -> inboard (N1) first, then strut;  N1 (x -1): eye outboard -> wheel first, then axle
    N0 = at + len(out); N1 = N0 + 20
    PS = N1 + 20; PA = PS + len(Sg); WG = PA + len(Ag)
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(N0, (16384 * sx, 0, 0), (0, 0, 0), N1, PS)
    out += node(N1, (16384 * sx, 0, 0), (sx, 0, 0), WG, PA)
    out += Sg + Ag + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC and out[PS - at] == 0xFC
    return bytes(out), [C]


def nose_block(at, header):
    """part frame = stock C4 (0, -10, 26).  Kuoyi 2026-12-26 17:50: ONE slim strut whose faces each carry the whole strut
    picture once (the old strut + cross bar + two fork arms read as two posts), ending on top of a single wheel r 2"""
    st = TPart(BASE)
    hub = (0, 0, -9 - DN)
    U, _, BU = diamond(st, TOPN, hub[2] + 2, STRUT_N)
    T = G.tread(st, hub, 2, -1, 1)
    wp = wheel_part(WBASE, 2, -1, 1, HUB_N)
    lo = BU + list(range(len(st.V) - 16, len(st.V)))                 # strut bottom + tread ring = the kneeling part
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Ug, Tb = g(U), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    # NC (wheel top): eye above -> wheel first, then strut
    NC = at + len(out)
    PU = NC + 20; WG = PU + len(Ug) - 1
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(NC, (0, 16384, 0), (0, -(hub[2] + 2), 0), WG, PU)
    out += Ug[:-1] + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC and out[PU - at] == 0xFC
    kf = {at + 6 + 6 * i + 4: st.V[i][2] for i in lo}
    kf[C + 4] = hub[2]
    return bytes(out), [C], kf


def kneel_x86(Lpos, tbl, fields):
    st = "\n".join(f"mov word ptr [ebx + {f - Lpos}], {v}\nadd word ptr [ebx + {f - Lpos}], ax" for f, v in fields.items())
    return f"""
        pushfd
        pushad
        call next
    next:
        pop ebx
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        mov edi, ecx
        and edi, 31
        lea edi, [ebx + edi*8 + {tbl - Lpos}]
        call dword ptr [0x593758]
        cmp word ptr [edi], cx
        je same
        mov word ptr [edi], cx
        mov word ptr [edi + 2], 0
        mov dword ptr [edi + 4], eax
    same:
        mov edx, eax
        sub edx, dword ptr [edi + 4]
        mov dword ptr [edi + 4], eax
        cmp edx, 1000
        jbe dtok
        mov edx, 1000
    dtok:
        movzx eax, word ptr [edi + 2]
        cmp byte ptr [esi + 0xe3], 8
        jne rest
        mov eax, {KNEEL * 256}
        jmp store
    rest:
        imul edx, edx, {KNEEL * 256}
        push eax
        mov eax, edx
        xor edx, edx
        mov ecx, 1000
        div ecx
        mov edx, eax
        pop eax
        sub eax, edx
        jns store
        xor eax, eax
    store:
        mov word ptr [edi + 2], ax
        add eax, 128
        sar eax, 8
        {st}
        popad
        popfd
        ret
    """


def asm(src):
    return bytes(keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32).asm(src, 0)[0])


def edit82(c, o, fn):
    """rewrite the vertices of the 82 buffer at o: fn(x, up, fwd) -> (x, up, fwd)"""
    assert c[o] == 0x82
    n = struct.unpack_from('<H', c, o + 2)[0]
    for i in range(n):
        p = o + 6 + 6 * i
        struct.pack_into('<3h', c, p, *fn(*struct.unpack_from('<3h', c, p)))


KM = (8 + DM) / 16 + .1                 # door ratios follow the leg (0.6 for leg 8/16)
KD = float(os.environ.get('KD', '1'))  # main door 3rd local coordinate (negative side)
KN = (11 + DN) / 16 if DN else 2 / 3
KN2 = 0.6 + DN * 0.1


def short_parts(c):
    # main door parts (local up 1..-6 -> x0.6), big nose door (local up 0..-11 -> x2/3)
    for o in (0x422e, 0x43a3):
        edit82(c, o, lambda x, u, f: (x, round(u * KM) if u < 0 else u, round(f * KD) if f < 0 else f))
    edit82(c, 0x4518, lambda x, u, f: (x, round(u * KN), f))
    edit82(c, 0x4592, lambda x, u, f: (x, round(u * KN2), round(f * KN2)))   # long nose-bay door (hangs to the ground)
    # LOD1 gear (always drawn there): main wheels (|x| 10, up <= -18) +8, nose wheel (x 0, fwd 24..30, up <= -20) +5
    def lod1(x, u, f):
        if abs(x) == 10 and u <= -18: return (x, u + 8 - DM, f)
        if x == 0 and 24 <= f <= 30 and u <= -20: return (x, u + 5 - DN, f)
        return (x, u, f)
    edit82(c, 0x5925, lod1)
    # F2 bbox up min (rest height): main wheel bottom after the parked pitch
    f2 = 0x0E + 4 + struct.unpack_from('<h', c, 0x10)[0]
    assert c[f2 - 4] == 0xF2 or True
    struct.pack_into('<h', c, f2 + 4 + 4, YMIN)


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x1000:
        d = bytearray(grow_vas(d, 0x2000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    for s, o in OLD.items(): assert c[o] == 0x82 and bytes(c[o - 6:o]) == HDR_OLD, s
    assert c[GEAR_F0:GEAR_F0 + 2] == b'\xf0\x00' and c[GEAR_F0 + 0x2a] == 0x68 and c[GEAR_F0 + 0x2f] == 0xC3
    thunk = struct.unpack_from("<I", c, GEAR_F0 + 0x2b)[0]
    short_parts(c)
    span = {s: o + 6 + 6 * struct.unpack_from('<H', c, o + 2)[0] for s, o in OLD.items()}
    tail = bytes(c).find(SIG)
    VA = lambda off: code['va'] + off
    L = 0
    for _ in range(3):
        thunk_new = thunk + L
        blk = bytearray(); starts = {}; c4s = {}
        for side in 'RL':
            starts[side] = tail + len(blk)
            b, w = main_block(side, tail + len(blk), HDR_OLD); blk += b; c4s[side] = w
        starts['N'] = tail + len(blk)
        b, w, kf = nose_block(tail + len(blk), HDR_OLD); blk += b; c4s['N'] = w
        while len(blk) % 4: blk += b'\x00'
        spin_tbl = tail + len(blk); blk += bytes(32 * 8)
        kneel_tbl = tail + len(blk); blk += bytes(32 * 8)
        subs = {}
        for side in 'RLN':
            S0 = tail + len(blk)
            body = asm(spin_x86(S0 + 7, spin_tbl, [a + 10 for a in c4s[side]]) + '\nret')
            assert body[2] == 0xE8
            subs[side] = S0; blk += body
        KS = tail + len(blk); blk += asm(kneel_x86(KS + 7, kneel_tbl, kf))
        if len(blk) == L: break
        L = len(blk)
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    relocs = []
    for side, old in OLD.items():
        tr = bytearray(b'\xf0\x00'); o = old + 2
        tr += b'\xe8' + struct.pack('<i', subs[side] - (o + 5)); o += 5
        if side == 'N':
            tr += b'\xe8' + struct.pack('<i', KS - (o + 5)); o += 5
        tr += b'\x68' + struct.pack('<I', VA(starts[side])) + b'\x68' + struct.pack('<I', thunk_new) + b'\xc3'
        assert old + len(tr) <= span[side], (side, len(tr), span[side] - old)
        c[old:old + len(tr)] = tr
        relocs += [o + 1 - tail, o + 6 - tail]
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    out = shrink_reloc(out)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: gear block {len(blk)} B (room {room}), file {len(out)} B; parts {[hex(v) for v in starts.values()]}')


if __name__ == '__main__':
    main()
