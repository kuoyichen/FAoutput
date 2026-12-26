#!/usr/bin/env python3
"""A-6E Intruder (Kuoyi's hand-edited A6.SH = A6_2): 3D gear with spinning wheels from the ORIGINAL gear pictures
(A-4 / A-7 method, tools/shgen/a7/a7_gear.py) + catapult nose kneel (Kuoyi 2026-12-26: "3D 可動輪胎").

Stock A6 gear (C4s + their F0 continuations are kept, only the parts change; wheel bottoms stay at world up -22/-23):
  * main L C4 0x357d (-9, up -4, fwd -15) -> part 0x3dcd, R C4 0x321e (10, -4, -15) -> part 0x3f2e: front plate
    (u 0..33 v 35..112), wheel side plate x -11 fwd -19..-11 up -22..-14 (wheel picture centre (228.5, 41.5) r 15.5 px,
    clean), strut side plate u 155..175 v 12..56 (tube u 157..165).
  * nose C4 0x2a49 (0, -10, 41) -> part 0x40fa: side view x 0 fwd 37..44 (wheel centre (198, 23) r 8 px; the fork is
    drawn over its upper half -> a6_pic.py mirrors the clean lower half up) + front view (twin wheels).
  * nose door C4 0x248e -> 0x408f is kept.
New parts (part frames = the stock C4s), o = outboard:
  * main: slim diamond strut (half the tube picture per face) at o -1 down to the axle, black axle o 0..1, wheel o 1..3
    (world |x| 10..12 / 11..13), r 4, hub local (2, fwd 0, up -14) = two spinning discs + fixed black tread.
  * nose: one slim diamond strut at x 0 down to the axle, TWIN wheels r 2 (x -2..-1 and 1..2), hub (0, -1, -11);
    strut bottom, treads and wheels rise KNEEL units on the catapult (state 8).
Usage: python3 a6_gear.py IN.SH OUT.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [HERE, SG, os.path.join(SG, 'a4'), os.path.join(SG, 'a7')]
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
import f14_gear as G
from f14_gear import Part, node, spin_x86
from f18_gear import shrink_reloc
from a4_gear import TPart, flat, strip_face, bar, kneel_x86, asm, c4
import a4_gear
from a7_gear import diamond, wheels_part

G.STRIP = None
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
CONT_F0 = 0x358d                   # F0 after the main L C4: push 0x459a ; push do_start_interp ; ret
OLD = {'R': 0x3f2e, 'L': 0x3dcd, 'N': 0x40fa}
HDR_OLD = bytes.fromhex('bd003c00c200')
TEX, FLAT = 0x75C, 0x661
GREY, DARK, TIRE = 149, 151, 158
BASE, WBASE = 580, 640
HUB_M = (228.5, 41.5, 15.5)
HUB_N = (198, 23, 8)
KNEEL = int(os.environ.get('KNEEL', '2'))
a4_gear.KNEEL = KNEEL
STRUT = (157, 165, 56, 14)         # main gear tube (side plate), used for both legs


def main_block(side, at, header):
    sx = 1 if side == 'R' else -1
    X = lambda a, b: tuple(sorted((a * sx, b * sx)))
    st = TPart(BASE)
    S, _, _ = diamond(st, (-sx, 0, 1), (-sx, 0, -14), STRUT)
    A, _, _ = bar(st, X(0, 1), (-1, 1), -13, -15, None, TIRE)
    hub = (2 * sx, 0, -14)
    T = G.tread(st, hub, 4, -1, 1)
    wp = wheels_part(WBASE, 4, [(-1, 1)], HUB_M)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Sg, Ag, Tb = g(S), g(A), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    # N0 (o 0): strut inboard (A) | N1 ;  N1 (o 1): axle (A) | wheel (B)
    N0 = at + len(out); N1 = N0 + 20
    PS = N1 + 20; PA = PS + len(Sg); WG = PA + len(Ag)
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(N0, (16384 * sx, 0, 0), (0, 0, 0), PS, N1)
    out += node(N1, (16384 * sx, 0, 0), (-sx, 0, 0), PA, WG)
    out += Sg + Ag + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC and out[PS - at] == 0xFC
    return bytes(out), [C]


def nose_block(at, header):
    st = TPart(BASE)
    hub = (0, -1, -11)
    U, _, BU = diamond(st, (0, 0, 1), (0, -1, -11), STRUT)
    n0 = len(st.V)
    TL = G.tread(st, hub, 2, -2, -1)
    TR = G.tread(st, hub, 2, 1, 2)
    lo = BU + list(range(n0, len(st.V)))
    wl = wheels_part(WBASE, 2, [(-2, -1)], HUB_N)
    wr = wheels_part(WBASE, 2, [(1, 2)], HUB_N)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Ug, TLb, TRb = g(U), g(TL)[:-1], g(TR)[:-1]
    WL = header + wl.bytes() + wl.group(range(len(wl.F)))[0]
    WR = header + wr.bytes() + wr.group(range(len(wr.F)))[0]
    # N0 (x -1): left wheel (A) | N1 ;  N1 (x 1): strut (A) | right wheel (B)
    N0 = at + len(out); N1 = N0 + 20
    PL = N1 + 20; CL = PL + len(TLb); WLs = CL + 16 + 1 + len(header)
    PU = WLs - len(header) + len(WL)
    PR = PU + len(Ug); CR = PR + len(TRb); WRs = CR + 16 + 1 + len(header)
    out += node(N0, (16384, 0, 0), (1, 0, 0), PL, N1)
    out += node(N1, (16384, 0, 0), (-1, 0, 0), PU, PR)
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
    assert c[CONT_F0:CONT_F0 + 3] == b'\xf0\x00\x68' and c[CONT_F0 + 7] == 0x68 and c[CONT_F0 + 12] == 0xC3
    thunk = struct.unpack_from("<I", c, CONT_F0 + 8)[0]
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
        if side in os.environ.get('SKIP', ''): continue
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
