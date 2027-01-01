#!/usr/bin/env python3
"""Mirage 2000 (M2K5, Kuoyi's MR5 base) 3D landing gear = f16_gear.py adapted to the stock MR5 gear parts.
Stock MR5: crossed billboard legs, parts R 0x3863 (C4 0x2a3b at (19, up -3, fwd -2)), L 0x3942 (C4 0x2652), nose 0x3a21
(C4 0x328c at (0,-5,50)); 13 / 11 units tall.  Main: diamond strut (0,-3,0) -> wheel inner face, hub (+-2, -3, -10) r 3;
nose: strut (0,0,0)->(0,0,-7), trailing link to hub (0,-3,-9) r 2 (stock side picture: wheel behind the leg).
The E2 texture name becomes _m2k5.PIC; OUT.PIC = IN.PIC with the nose wheel disc cleaned.
usage: m2k_gear.py IN.SH IN.PIC OUT.SH OUT.PIC
--- original F-16 notes ---
F-16 3D landing gear with spinning wheels from the stock gear pictures (Kuoyi 2026-12-28, stage 1; method of f15_gear.py).
Stock F16 (F16_8 offsets): billboard legs = parts at 0x49f4 (left main, C4 0x47ab (-6, up -8, fwd -9)), 0x4bf4 (right main,
C4 0x475e (6,-8,-9)), 0x4e5c (nose, C4 0x47fb (0,-8,33)); their F0 retract code and C4s are kept. Each old part's vertex table
becomes an F0 trampoline: call the wheel-spin x86 -> push the new part -> do_start_interp.
  main (part frame = old C4): slim diamond strut (half of the stock strut picture per face, Kuoyi's gear rule) from (0, fwd 3,
     up 0) down/outboard to the wheel's inner face; wheel hub (+-6, 3, -10) r 3 (= stock picture: bottom at up -13 = ground),
     tyre 2 wide (black tread, not spinning) + two octagon discs with the stock wheel picture in a spinning C4 sub-part.
  nose: diamond strut (0,0,0)->(0,0,-9), small cross bar + fork on +x, wheel hub (0,0,-11) r 2.
  Draw order inside each part by 06 planes (strut/wheel side, up).
  PIC: the strut covers the top of both stock wheel discs -> the clean bottom half is mirrored over the top (gear rule).
usage (F-16 original): f16_gear.py IN.SH IN.PIC OUT.SH OUT.PIC"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path.insert(0, SG); sys.path.insert(0, os.path.join(SG, 'f15'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
import f14_gear as G
from f14_gear import node, spin_x86, read_pic
from f18_gear import shrink_reloc
import f15_gear as F15
from f15_gear import TPart, flat, mid, bar, wheel_part, c4, asm, TEX, GREY, DARK

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
TEX16 = TEX                     # MR5 gear pictures are at v < 256: u8 UVs
OLD = {'L': 0x3942, 'R': 0x3863, 'N': 0x3a21}
GADGET = 0x23bc            # any stock F0 switch: its `push thunk` gives do_start_interp
BASE, WBASE = int(os.environ.get('GEAR_BASE', '640')), int(os.environ.get('GEAR_WBASE', '700'))
SPIN = 10
HUB_M = (182, 104, 14.5)        # main wheel picture centre (u, v from bottom) and radius (px): the 2nd (clean) disc
HUB_N = (223.5, 110.5, 8.5)
STRUT_M = (139, 151, 161, 118)  # u0, u1, v top, v bottom
STRUT_N = (205, 213, 157, 118)


# where the gear pictures are now: the re-texture (m2k_paint_k.py) moves the stock u8 art as whole rectangles, so the
# constants above (stock _MR5.PIC) are shifted by the move of the stock gear face that shows them
ART = {'HUB_M': (0x3912, (166, 89)), 'STRUT_M': (0x38f2, (130, 92)), 'HUB_N': (0x3a64, (202, 101)), 'STRUT_N': (0x3a64, (202, 101))}


def follow_art(c):
    import f15_ctl
    g = globals()
    for name, (fo, (u0, v0)) in ART.items():
        uv = f15_ctl.parse_face(c, fo)['uv']
        du, dv = min(u for u, v in uv) - u0, min(v for u, v in uv) - v0
        val = list(g[name])
        if name.startswith('HUB'): val[0] += du; val[1] += dv
        else: val[0] += du; val[1] += du; val[2] += dv; val[3] += dv
        g[name] = tuple(val)
        if du or dv: print(f'  {name} moved by ({du}, {dv}) -> {g[name]}')


def diamond(p, P0, P1, uv, r=1):
    """slim 4-sided strut P0 (top) -> P1; each face gets half the strut picture, continuous round the prism"""
    u0, u1, vt, vb = uv; um = (u0 + u1) // 2
    cs = [(r, 0, 0), (0, r, 0), (-r, 0, 0), (0, -r, 0)]
    A = [p.v(tuple(P0[k] + c[k] for k in range(3))) for c in cs]
    B = [p.v(tuple(P1[k] + c[k] for k in range(3))) for c in cs]
    us = [(u0, um), (um, u1), (u1, um), (um, u0)]
    inside = mid(p, A + B); F = []
    for i in range(4):
        j = (i + 1) % 4; a, b = us[i]
        m = {A[i]: (a, vt), A[j]: (b, vt), B[j]: (b, vb), B[i]: (a, vb)}
        F.append(p.face([A[i], A[j], B[j], B[i]], 0, inside, TEX16, m))
    return F


SHORT = int(os.environ.get('GEAR_SHORT', '0'))


def main_block(side, at, header):
    sx = 1 if side == 'R' else -1
    st = TPart(BASE)
    hub = (2 * sx, -3, -10 + SHORT)
    S = diamond(st, (0, -3, 0), (1 * sx, -3, -10 + SHORT), STRUT_M)
    T = G.tread(st, hub, 3, -1, 1)
    wp = wheel_part(WBASE, 3, -1, 1, HUB_M)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Sg, Tb = g(S), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    T0 = at + len(out); PS = T0 + 20; WG = PS + len(Sg); C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    # plane x = 1*sx between strut and wheel: eye outboard -> strut (far) first, then wheel
    out += node(T0, (16384 * sx, 0, 0), (-1 * sx, 0, 0), PS, WG)
    out += Sg + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC and out[PS - at] == 0xFC
    return bytes(out), [C]


def nose_block(at, header):
    st = TPart(BASE)
    k = SHORT
    hub = (0, -4, -9 + k)
    S = diamond(st, (0, 0, 0), (0, -2, -7 + k), STRUT_N)                 # raked leg like the stock picture
    Y = bar(st, (0, 2), (-3, -1), -7 + k, -8 + k, None, DARK)             # cross bar at the strut foot
    K = bar(st, (1, 2), (-4, -2), -8 + k, -9 + k, None, GREY)                     # trailing arm back to the axle (+x side)
    T = G.tread(st, hub, 2, -1, 1)
    wp = wheel_part(WBASE, 2, -1, 1, HUB_N)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Sg, Fg, Tb = g(S), g(Y + K), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    # T0 up -9: eye above -> LOW (wheel / fork) first, then strut; LOW x = 1: eye on +x -> wheel first, then fork
    T0 = at + len(out); LOW = T0 + 20; PS = LOW + 20; PF = PS + len(Sg); WG = PF + len(Fg)
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(T0, (0, 16384, 0), (0, 7 - k, 0), LOW, PS)
    out += node(LOW, (16384, 0, 0), (-1, 0, 0), WG, PF)
    out += Sg + Fg + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC
    return bytes(out), [C]


def fix_pic(pb):
    """mirror the clean bottom half of each stock wheel disc over the top half (the strut is drawn over the top)"""
    w, h, rows = read_pic(pb)
    for hu, hv, r in (HUB_N,):      # the main disc used (u 182) is clean already
        R = int(r) + 1
        for v in range(int(math.ceil(hv)) + 1, int(hv) + R + 1):
            vs = int(round(2 * hv - v))
            for u in range(int(hu - R), int(hu + R) + 2):
                if math.hypot(u - hu, v - hv) <= r + 1:
                    pb[rows[h - 1 - v] + u] = pb[rows[h - 1 - vs] + u]
    return pb


def main():
    src, pic, dst, dpic = sys.argv[1:5]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x1000:
        d = bytearray(grow_vas(d, 0x2000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    for s, o in OLD.items(): assert c[o] == 0x82 and c[o + 1] == 0, s
    follow_art(c)
    hdr = bytes(c[OLD['L'] - 6:OLD['L']])
    assert c[GADGET:GADGET + 5] == b'\xf0\x00\x66\x83\x3d' and c[GADGET + 17] == 0x68
    thunk = struct.unpack_from('<I', c, GADGET + 18)[0]
    span = {s: o + 6 + 6 * struct.unpack_from('<H', c, o + 2)[0] for s, o in OLD.items()}
    tail = bytes(c).find(SIG)
    VA = lambda off: code['va'] + off
    L = 0
    for _ in range(3):
        thunk_new = thunk + L
        blk = bytearray(); starts = {}; c4s = {}
        for side in 'RL':
            starts[side] = tail + len(blk)
            b, w = main_block(side, tail + len(blk), hdr); blk += b; c4s[side] = w
        starts['N'] = tail + len(blk)
        b, w = nose_block(tail + len(blk), hdr); blk += b; c4s['N'] = w
        while len(blk) % 4: blk += b'\x00'
        spin_tbl = tail + len(blk); blk += bytes(32 * 8)
        subs = {}
        for side in 'RLN':
            S0 = tail + len(blk)
            body = asm(spin_x86(S0 + 7, spin_tbl, [a + SPIN for a in c4s[side]]) + '\nret')
            assert body[2] == 0xE8
            subs[side] = S0; blk += body
        if len(blk) == L: break
        L = len(blk)
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    relocs = []
    for side, old in OLD.items():
        tr = bytearray(b'\xf0\x00'); o = old + 2
        tr += b'\xe8' + struct.pack('<i', subs[side] - (o + 5)); o += 5
        tr += b'\x68' + struct.pack('<I', VA(starts[side])) + b'\x68' + struct.pack('<I', thunk_new) + b'\xc3'
        assert old + len(tr) <= span[side], side
        c[old:old + len(tr)] = tr
        relocs += [o + 1 - tail, o + 6 - tail]
    # F2 bbox ymin = resting height: wheel bottoms come up with the shorter gear (stock -21)
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    out = bytearray(shrink_reloc(out))
    # own texture name: _mr5.PIC -> _m2k5.PIC (same 14-byte E2 field), so the stock Mirage 5 keeps its picture
    i = out.find(b'\xe2\x00_mr5.PIC')
    while i >= 0:
        out[i + 2:i + 16] = b'_m2k5.PIC'.ljust(14, b'\0'); i = out.find(b'\xe2\x00_mr5.PIC', i + 1)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    open(dpic, 'wb').write(fix_pic(bytearray(open(pic, 'rb').read())))
    print(f'{dst}: gear block {len(blk)} B (room {room}), file {len(out)} B')


if __name__ == '__main__':
    main()
