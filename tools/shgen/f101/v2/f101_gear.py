#!/usr/bin/env python3
"""F101A 3D landing gear + spinning wheels (f15_gear.py method) on the BUC-derived SH.
Old billboard gear parts R 0x2624 / L 0x26e1 / nose 0x279e (C4 0x25ce / 0x1313 / 0xe25, retract F0s untouched:
mains roll = gearPos/2 (R negated), nose pitch).  Old part vertex tables -> F0 trampolines (spin sub + new part).
Kuoyi 2026-12-25: gear 1/3 shorter (ground at up -18 instead of -24), mains straight down from mid-wing.
usage: f101_gear.py IN.SH OUT.SH   (C4 positions are set before this by c4set.py)"""
import math, os, struct, sys
SG = '/home/user/FAoutput/tools/shgen'
sys.path[:0] = [SG, SG + '/f15']
import f15_gear as B
from f15_gear import TPart, bar, flat, mid, wheel_part, c4, asm, SIG
from f14_gear import node, spin_x86
import f14_gear as G
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
OLD = {'R': 0x2624, 'L': 0x26e1, 'N': 0x279e}
HDR_OLD = bytes.fromhex('8a003e00df00')
GREY, DARK = 149, 151
HUB_M = (56, 35.5, 11)
HUB_N = (155, 14.5, 11.5)
SPIN = 10
def ftube(p, P0, P1, corners, col=GREY):
    A = [p.v(tuple(P0[k] + c[k] for k in range(3))) for c in corners]
    Bv = [p.v(tuple(P1[k] + c[k] for k in range(3))) for c in corners]
    inside = mid(p, A + Bv)
    return [p.face([A[i], A[(i + 1) % 4], Bv[(i + 1) % 4], Bv[i]], col, inside) for i in range(4)]
def main_block(side, at, header):
    """part coords = C4 (±30, up -2, fwd -6) under the wing; hub (0,0,-12) r4 -> wheel bottom up -18 (ground)"""
    sx = 1 if side == 'R' else -1
    X = lambda a, b: tuple(sorted((a * sx, b * sx)))
    st = TPart(B.BASE)
    S = bar(st, X(-1, 1), (-1, 1), 0, -6, None, GREY, caps=False)
    Y = bar(st, X(-3, 1), (-1, 1), -6, -7, None, DARK)
    K = bar(st, X(-3, -2), (-1, 1), -7, -12, None, GREY, caps=False) + bar(st, X(-2, -1), (-1, 1), -11, -13, None, GREY)
    Br = ftube(st, (0, 1, -3), (0, 4, 0), [(-sx, 0, 0), (sx, 0, 0), (sx, 0, 1), (-sx, 0, 1)])
    hub = (0, 0, -12)
    T = G.tread(st, hub, 4, -1, 1)
    wp = wheel_part(B.WBASE, 4, -1, 1, HUB_M)
    out = bytearray(st.bytes()); g = lambda F: st.group(flat(F))[0]
    Sg, Yg, Kg, Bg, Tb = g(S), g(Y), g(K), g(Br), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    T0 = at + len(out); LOW = T0 + 20; HIGH = LOW + 20; STR = HIGH + 20
    PK = STR + 20; PY = PK + len(Kg); PS = PY + len(Yg); PB = PS + len(Sg); WG = PB + len(Bg)
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(T0, (0, 16384, 0), (0, 7, 0), LOW, HIGH)
    out += node(LOW, (16384 * sx, 0, 0), (sx, 0, 0), PK, WG)
    out += node(HIGH, (0, 16384, 0), (0, 6, 0), PY, STR)
    out += node(STR, (0, 0, 16384), (0, 0, -1), PS, PB)
    out += Kg + Yg + Sg + Bg + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC and out[PK - at] == 0xFC
    return bytes(out), [C]
def nose_block(at, header):
    """part coords = C4 (0, up -8, fwd 58); hub (0,0,-7) r3 -> wheel bottom up -18"""
    st = TPart(B.BASE)
    S = bar(st, (-1, 1), (-1, 1), 0, -3, None, GREY, caps=False)
    Y = bar(st, (-1, 3), (-1, 1), -3, -4, None, DARK)
    K = bar(st, (2, 3), (-1, 1), -4, -7, None, GREY, caps=False) + bar(st, (1, 2), (-1, 1), -6, -8, None, GREY)
    Br = ftube(st, (0, -1, -2), (0, -5, 0), [(-1, 0, 0), (1, 0, 0), (1, 0, 1), (-1, 0, 1)])   # drag brace aft
    hub = (0, 0, -7)
    T = G.tread(st, hub, 3, -1, 1)
    wp = wheel_part(B.WBASE, 3, -1, 1, HUB_N)
    out = bytearray(st.bytes()); g = lambda F: st.group(flat(F))[0]
    Sg, Yg, Kg, Bg, Tb = g(S), g(Y), g(K), g(Br), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    T0 = at + len(out); LOW = T0 + 20; LOW2 = LOW + 20; STR = LOW2 + 20
    PK = STR + 20; PY = PK + len(Kg); PS = PY + len(Yg); PB = PS + len(Sg); WG = PB + len(Bg)
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(T0, (0, 16384, 0), (0, 3, 0), LOW, STR)
    out += node(LOW, (0, 16384, 0), (0, 4, 0), LOW2, PY)
    out += node(LOW2, (16384, 0, 0), (-1, 0, 0), WG, PK)
    out += node(STR, (0, 0, 16384), (0, 0, 1), PB, PS)
    out += Kg + Yg + Sg + Bg + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC
    return bytes(out), [C]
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
    i = bytes(c).find(b'\x68\xda\x5c\x00\x00\xc3'); thunk = struct.unpack_from('<I', c, i + 1)[0]
    span = {s: o + 6 + 6 * struct.unpack_from('<H', c, o + 2)[0] for s, o in OLD.items()}
    tail = bytes(c).find(SIG); VA = lambda off: code['va'] + off
    L = 0
    for _ in range(3):
        thunk_new = thunk + L
        blk = bytearray(); starts = {}; c4s = {}
        for side in 'RL':
            starts[side] = tail + len(blk); b, w = main_block(side, tail + len(blk), HDR_OLD); blk += b; c4s[side] = w
        starts['N'] = tail + len(blk); b, w = nose_block(tail + len(blk), HDR_OLD); blk += b; c4s['N'] = w
        while len(blk) % 4: blk += b'\x00'
        spin_tbl = tail + len(blk); blk += bytes(32 * 8)
        subs = {}
        for side in 'RLN':
            S0 = tail + len(blk)
            body = asm(spin_x86(S0 + 7, spin_tbl, [a + SPIN for a in c4s[side]]) + '\nret')
            assert body[2] == 0xE8; subs[side] = S0; blk += body
        if len(blk) == L: break
        L = len(blk)
    room = nxt - code['va'] - len(c); assert len(blk) <= room, (len(blk), room)
    relocs = []
    for side, old in OLD.items():
        tr = bytearray(b'\xf0\x00'); o = old + 2
        tr += b'\xe8' + struct.pack('<i', subs[side] - (o + 5)); o += 5
        tr += b'\x68' + struct.pack('<I', VA(starts[side])) + b'\x68' + struct.pack('<I', thunk_new) + b'\xc3'
        assert old + len(tr) <= span[side], side
        c[old:old + len(tr)] = tr; relocs += [o + 1 - tail, o + 6 - tail]
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    out = shrink_reloc(out); assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out); print(f'{dst}: gear block {len(blk)} B, file {len(out)} B')
if __name__ == '__main__': main()
