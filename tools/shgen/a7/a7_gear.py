#!/usr/bin/env python3
"""A-7 Corsair II: 3D gear with spinning wheels from the ORIGINAL gear pictures (A-4 / F-8 method, tools/shgen/a4/a4_gear.py)
+ catapult nose kneel (Kuoyi 2026-12-26: "3D 機輪"; carrier-aircraft rule: the nose leg shortens on the catapult).

Stock A7 gear (C4s + their retract F0s are kept, only the parts change; leg length unchanged, wheel bottoms stay at up -25):
  * main R C4 0x33d1 (11, up -11, fwd -2) -> part 0x3bf5, L C4 0x341e (-11, -11, -2) -> part 0x3d76: front-view plate
    (u 60..108 v 239..314), wheel side plate x 11 fwd -5..1 up -19..-25 (wheel picture u 186..217 v 27..59, centre
    (201, 43) r 15.5 px), strut strip u 240..252 v 38..100.
  * nose C4 0x346b (-2, -12, 46) -> part 0x3f86: side view x 0, fwd 43..48 (wheel centre (11, 31) r 8 px, clean; strut
    u 7..11 v 40..76) + front view at fwd 46 (twin wheels).
New parts (part frames = the stock C4s):
  * main: one slim diamond strut slanting out of the fuselage side (top world x 6 inside the belly, bottom x 8 at the
    axle), a short black axle, the wheel (x 10..12 world, r 3, hub world (11, fwd -2, up -22)) = two spinning discs with
    the stock wheel picture (sub-part C4, pitch = spin) + a fixed black tread.
  * nose: one slim diamond strut (half the strut picture per face, gear-texture rule) at x 0 down to the axle, TWIN
    wheels r 2 (x -2..-1 and 1..2 world, hub (0, 46, -23)), each its own spinning sub-part; strut bottom, treads and
    wheels rise KNEEL units on the catapult (state 8), back down within 1 s after the launch.
The stock wheel pictures are clean (no strut drawn over the wheel circle, hubs symmetric): _A7.PIC is not changed.
Usage: python3 a7_gear.py IN.SH OUT.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [HERE, SG, os.path.join(SG, 'a4')]
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
import f14_gear as G
from f14_gear import Part, node, spin_x86
from f18_gear import shrink_reloc
from a4_gear import TPart, flat, mid, strip_face, bar, kneel_x86, asm, c4
import a4_gear
import keystone

G.STRIP = None
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
GEAR_F0 = 0x33a1                   # main R retract F0: ... push 0x43d1 (C4) ; push do_start_interp ; ret
OLD = {'R': 0x3bf5, 'L': 0x3d76, 'N': 0x3f86}
HDR_OLD = bytes.fromhex('87005200c900')
TEX, FLAT = 0x75C, 0x661
GREY, DARK, TIRE = 149, 151, 158
BASE, WBASE = 580, 640
HUB_M = (201, 43, 15)              # stock main wheel picture centre (u, v from the bottom), radius px
HUB_N = (11, 31, 8)
KNEEL = int(os.environ.get('KNEEL', '2'))
a4_gear.KNEEL = KNEEL
STRUT_M = (240, 252, 100, 38)      # main strut strip (u0, u1, v top, v bottom)
STRUT_N = (7, 11, 76, 40)          # nose strut in the side view


def diamond(p, c0, c1, uv):
    """slim strut between two diamonds (+-1 in x and fwd) centred c0 = (x, fwd, up) (top) and c1 (bottom); each face
    carries half the strut picture, continuous at the edges (a4_gear.diamond, Kuoyi 17:53)"""
    D = ((1, 0), (0, 1), (-1, 0), (0, -1))
    A = [p.v((c0[0] + x, c0[1] + f, c0[2])) for x, f in D]; B = [p.v((c1[0] + x, c1[1] + f, c1[2])) for x, f in D]
    u0, u1, va, vb = uv; um = (u0 + u1) // 2
    us = ((u0, um), (um, u1), (u1, um), (um, u0))
    return [strip_face(p, A, B, i, (i + 1) % 4, (us[i][0], us[i][1], va, vb)) for i in range(4)], A, B


def wheels_part(base, r, spans, hub):
    """spinning discs: spans = [(x0, x1)] wheel faces relative to the hub (one wheel per span)"""
    p = Part(base); hu, hv, hc = hub
    R0 = r / math.cos(math.pi / 8)
    uvf = lambda P, step: (round(hu - hc * P[1] / r), round(hv + hc * P[2] / r))
    for x0, x1 in spans:
        for x in (x0, x1):
            idx = [p.v((x, R0 * math.cos(math.pi / 8 + i * math.pi / 4), R0 * math.sin(math.pi / 8 + i * math.pi / 4))) for i in range(8)]
            p.face(idx, 0, ((x0 + x1) / 2, 0, 0), TEX, uvf)
    return p


def main_block(side, at, header):
    """part frame = stock C4 (+-11, -11, -2): wheel at local x -1..1 (hub (0, 0, -11), r 3 -> bottom world -25)"""
    sx = 1 if side == 'R' else -1
    X = lambda a, b: tuple(sorted((a * sx, b * sx)))
    st = TPart(BASE)
    S, _, _ = diamond(st, (-5 * sx, 0, 1), (-3 * sx, 0, -11), STRUT_M)
    A, _, _ = bar(st, X(-2, -1), (-1, 1), -10, -12, None, TIRE)
    hub = (0, 0, -11)
    T = G.tread(st, hub, 3, -1, 1)
    wp = wheels_part(WBASE, 3, [(-1, 1)], HUB_M)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Sg, Ag, Tb = g(S), g(A), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    # N0 (x -2): strut inboard (A) | N1 ;  N1 (x -1): axle (A) | wheel (B)
    N0 = at + len(out); N1 = N0 + 20
    PS = N1 + 20; PA = PS + len(Sg); WG = PA + len(Ag)
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(N0, (16384 * sx, 0, 0), (2 * sx, 0, 0), PS, N1)
    out += node(N1, (16384 * sx, 0, 0), (sx, 0, 0), PA, WG)
    out += Sg + Ag + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC and out[PS - at] == 0xFC
    return bytes(out), [C]


def nose_block(at, header):
    """part frame = stock C4 (-2, -12, 46): strut at local x 2 (world 0), twin wheels local x 0..1 and 3..4, hub (2, 0, -11)"""
    st = TPart(BASE)
    hub = (2, 0, -11)
    U, _, BU = diamond(st, (2, 0, 1), (2, 0, -11), STRUT_N)
    n0 = len(st.V)
    TL = G.tread(st, hub, 2, -2, -1)
    TR = G.tread(st, hub, 2, 1, 2)
    lo = BU + list(range(n0, len(st.V)))                            # strut bottom + both treads = the kneeling part
    wl = wheels_part(WBASE, 2, [(-2, -1)], HUB_N)
    wr = wheels_part(WBASE, 2, [(1, 2)], HUB_N)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Ug, TLb, TRb = g(U), g(TL)[:-1], g(TR)[:-1]
    WL = header + wl.bytes() + wl.group(range(len(wl.F)))[0]
    WR = header + wr.bytes() + wr.group(range(len(wr.F)))[0]
    # N0 (x 1): left wheel (A) | N1 ;  N1 (x 3): strut (A) | right wheel (B)
    N0 = at + len(out); N1 = N0 + 20
    PL = N1 + 20; CL = PL + len(TLb); WLs = CL + 16 + 1 + len(header)
    PU = WLs - len(header) + len(WL)
    PR = PU + len(Ug); CR = PR + len(TRb); WRs = CR + 16 + 1 + len(header)
    out += node(N0, (16384, 0, 0), (-1, 0, 0), PL, N1)
    out += node(N1, (16384, 0, 0), (-3, 0, 0), PU, PR)
    out += TLb + c4(CL, (hub[0], hub[2], hub[1]), WLs) + b'\x1e' + WL
    out += Ug
    out += TRb + c4(CR, (hub[0], hub[2], hub[1]), WRs) + b'\x1e' + WR
    for a_, op in ((CL, 0xC4), (CR, 0xC4), (WLs, 0x82), (WRs, 0x82), (PL, 0xFC), (PU, 0xFC), (PR, 0xFC)):
        assert out[a_ - at] == op, (hex(a_), op)
    kf = {at + 6 + 6 * i + 4: st.V[i][2] for i in lo}
    kf[CL + 4] = hub[2]; kf[CR + 4] = hub[2]
    return bytes(out), [CL, CR], kf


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
    assert c[GEAR_F0:GEAR_F0 + 2] == b'\xf0\x00'
    i = bytes(c[GEAR_F0:GEAR_F0 + 80]).find(b'\x68\xd1\x43\x00\x00\x68')
    assert i > 0
    thunk = struct.unpack_from("<I", c, GEAR_F0 + i + 6)[0]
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
