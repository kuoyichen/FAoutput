#!/usr/bin/env python3
"""E2C 3D landing gear + rolling wheels (f14_gear / su27_gear method), PIC unchanged (wheel art reused).
Stock gear = C4 parts with crossed billboards: L main C4 0x3297 (-32,-14,-1) pitch=gearPos/2 -> part 0x4868,
R main C4 0x32e4 -> 0x4929, nose C4 0x4114 (0,-14,63) pitch=-gearPos/2 -> 0x49ea.  Retraction F0s kept.
Each old part start becomes a 13-byte F0 trampoline (push spin F0 in the new block + thunk); the spin F0 updates the
wheel C4 pitch fields and continues into the new part.  Main: square strut, single wheel r4 inboard;
nose: strut + axle, twin wheels r3.  Usage: e2c_gear.py in.SH out.SH"""
import math, struct, sys
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from kc135_refuel import reloc_sites
import f14_gear as G
from f14_gear import Part, prism, box, wheel_part, tread, node, c4, SIG, STRUT, BRACE
OLD = {'L': 0x4868, 'R': 0x4929, 'N': 0x49ea}
SPAN_END = {'L': 0x491a, 'R': 0x49db, 'N': 0x4a46}
BASE, WBASE = 520, 580
HUB_MAIN, HUB_NOSE = (180, 71.5, 15), (153, 50, 6.5)   # v4: nose octagon inside the stock picture circle (r7.5)     # stock E2C wheel pictures (bg already 0xFF)
G.TEXCOLS = (STRUT, BRACE)
G.STRIP = (168, 174, 20, 40)                          # stock E2C strut picture
MR, MZ, MY = 4, -10, 2          # main wheel radius, centre up, centre fwd
MB, MW, MZ2 = 7, 10, -10       # v13 Kuoyi "所有起落架再短兩單位" (v10 -12, v8 -14); v8: mains to the ground with the longer nose leg (v7 -8, v6 1/3 shorter, v2 10, 13, -12) main: strut bottom x, wheel centre x, wheel centre up (part coords, C4 at up -12)
NR, NZ, NY, NX = 3, -9, -1, 3   # nose wheels (v13 2 shorter again: -9; v10 -11; v8 Kuoyi "前輪伸長三個單位": -13; v7 -10; v6 -5)

def wheel_oct(base, r, hub, x0, x1):
    """wheel_part but always an octagon (v4: the nose square's corners reached the strut art next to the wheel picture)"""
    p = Part(base); hu, hv, hc = hub
    m, R0, a0 = 8, r / math.cos(math.pi / 8), math.pi / 8
    uvf = lambda P, step: (round(hu + hc * P[1] / r), round(hv - hc * P[2] / r))
    for x in (x0, x1):
        idx = [p.v((x, R0*math.cos(a0 + 2*math.pi*i/m), R0*math.sin(a0 + 2*math.pi*i/m))) for i in range(m)]
        p.face(idx, 0, (0, 0, 0), G.TEX, uvf)
    return p

def build(side):
    st = Part(BASE)
    if side in 'LR':
        # v2 (Kuoyi: "後輪是從機身伸出來的 拿 F18 的來用"): f18_gear main leg - square strut slanting OUT from the fuselage
        # side (C4 at x +-9, up -12), diamond axle, wheel outboard; wheel centre stays at up -24 (ground unchanged)
        o = -1 if side == 'L' else 1
        bx, wx = o * MB, o * MW
        g = prism(st, (0, MY, 0), (bx, MY, MZ2 - 1), 1.42, 4, STRUT, rot=math.pi/4, caps=(False, True))
        g += prism(st, (bx, MY, MZ2), (wx - o, MY, MZ2), 1.0, 4, BRACE, caps=(False, False))
        wheels = [((wx, MZ2, MY), tread(st, (wx, MY, MZ2), MR, -1, 1))]
        wp = wheel_part(WBASE, MR, HUB_MAIN, -1, 1)
        split = ((-16384 * o, 0, 0), (-(wx - 2 * o), 0, 0))
        return st, g, wheels, split, wp
    g = prism(st, (0, NY, 1), (0, NY, NZ - 1), 1.42, 4, STRUT, rot=math.pi/4, caps=(False, True))
    g += prism(st, (-NX + 1, NY, NZ), (NX - 1, NY, NZ), 0.8, 4, BRACE, caps=(True, True))
    g += prism(st, (0, NY, NZ + 3), (0, NY + 7, NZ - 1), 0.7, 4, BRACE, caps=(False, False))     # launch bar
    wheels = [((-NX, NZ, NY), tread(st, (-NX, NY, NZ), NR, -1, 1)), ((NX, NZ, NY), tread(st, (NX, NY, NZ), NR, -1, 1))]
    wp = wheel_oct(WBASE, NR, HUB_NOSE, -1, 1)
    return st, g, wheels, None, wp

def part_block(side, at, header):
    st, g, wheels, split, wp = build(side)
    out = bytearray(st.bytes())
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    S, _ = st.group(g)
    if split:
        n, d = split
        T = st.group(wheels[0][1])[0][:-1]
        N1 = at + len(out); W = N1 + 20; C = W + len(T); s = C + 17; wpos = s + len(S) + 6
        out += node(N1, n, d, W, s) + T + c4(C, wheels[0][0], wpos) + b'\x1e' + S + WB
        assert out[wpos - at] == 0x82 and out[C - at] == 0xC4
        return bytes(out), [C]
    # nose: N1 (x>=0: L then M) ; M (x>=0: S then R)
    TL = st.group(wheels[0][1])[0][:-1]; TR = st.group(wheels[1][1])[0][:-1]
    N1 = at + len(out); M = N1 + 20
    A = M + 20; CL = A + len(TL); s = CL + 17; B = s + len(S); CR = B + len(TR); wpos = CR + 17 + 6
    out += node(N1, (16384, 0, 0), (0, 0, 0), A, M) + node(M, (16384, 0, 0), (0, 0, 0), s, B)
    out += TL + c4(CL, wheels[0][0], wpos) + b'\x1e' + S + TR + c4(CR, wheels[1][0], wpos) + b'\x1e' + WB
    assert out[wpos - at] == 0x82 and out[CL - at] == 0xC4 and out[CR - at] == 0xC4
    return bytes(out), [CL, CR]

def main():
    src, dst = sys.argv[1:3]
    G.HUB_MAIN, G.HUB_NOSE = HUB_MAIN, HUB_NOSE
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    R = reloc_sites(bytes(d), pe, code)
    header = bytes(c[OLD['L'] - 6:OLD['L']])
    assert all(bytes(c[o - 6:o]) == header for o in OLD.values()) and all(c[o] == 0x82 for o in OLD.values())
    assert all(c[e] == 0x1E for e in SPAN_END.values())
    thunk = struct.unpack_from('<I', c, 0x3291 + 1)[0]; assert c[0x3291] == 0x68 and c[0x3296] == 0xC3
    tail = bytes(c).find(SIG)
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    # layout pass 1 (sizes), pass 2 (final)
    def assemble(L_guess):
        blk = bytearray(); spin = {}; starts = {}; c4s = {}; rel = []
        tbl = None
        for side in 'LRN':
            spin[side] = tail + len(blk)
            body_len = len(ks.asm(G.spin_x86(0, 0, [0, 0]), 0)[0])
            # placeholder: spin F0 bytes appended later, reserve
            blk += bytes(2 + body_len + 11 + 24)
            starts[side] = tail + len(blk)
            b, w = part_block(side, tail + len(blk), header); blk += b; c4s[side] = w
        while len(blk) % 4: blk += b'\x00'
        tbl = tail + len(blk); blk += bytes(32 * 8)
        L = len(blk)
        for side in 'LRN':
            s0 = spin[side]; Lpos = s0 + 2 + 2 + 5
            body = bytes(ks.asm(G.spin_x86(Lpos, tbl, [a + 10 for a in c4s[side]]), 0)[0])
            f0 = b'\xf0\x00' + body + b'\x68' + struct.pack('<I', code['va'] + starts[side]) + b'\x68' + struct.pack('<I', thunk + L) + b'\xc3'
            o = s0 - tail; assert len(f0) <= starts[side] - s0
            f0 = f0 + b'\x1e' * (starts[side] - s0 - len(f0))
            blk[o:o + len(f0)] = f0
            pp = s0 + 2 + len(body)
            rel += [pp + 1 - tail, pp + 6 - tail]
        return blk, starts, spin, c4s, rel, L
    blk, starts, spin, c4s, rel, L = assemble(0)
    room = nxt - code['va'] - len(c)
    assert L <= room, (L, room)
    for side, old in OLD.items():
        assert not any(old <= r + j < SPAN_END[side] for r in R for j in range(4)), side
        tr = b'\xf0\x00\x68' + struct.pack('<I', code['va'] + spin[side]) + b'\x68' + struct.pack('<I', thunk + L) + b'\xc3'
        c[old:old + len(tr)] = tr
        rel += [old + 3 - tail, old + 8 - tail]
    out = insert_blocks(bytes(d), pe, secs, code, bytearray(c), tail, bytearray(blk), extra_relocs=rel)
    print(f'{dst}: gear {L} B (room {room}), parts {[hex(v) for v in starts.values()]}, wheel C4 {c4s}, file {len(out)}')
    assert len(out) < 65536
    open(dst, 'wb').write(out)

if __name__ == '__main__': main()
