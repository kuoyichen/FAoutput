#!/usr/bin/env python3
"""F-4J Phantom: 3D gear + spinning wheels from the ORIGINAL gear textures (Kuoyi 2026-12-24: "立體動態機輪 機輪起落架使用
原先的貼圖（像F-8)"), same method as the approved F-15 (f15/f15_gear.py, F14/F18/F8 lineage).

Stock F4J gear (each a C4 whose F0 writes the retract angle; C4s and F0s are kept):
  * main R C4 0x3815 (28, up -8, fwd -14), roll = -gearPos/2 -> part 0x3cb5; main L C4 0x36f3 (-29, -8, -14) -> part 0x3de1:
    side billboard x = +-1 (door + strut picture u23-37 v5-30, strut strip u30-33) + wheel billboard on the inboard side
    (wheel picture centre u84.5 v19, radius ~9 px = 4 units, wheel centre fwd 1 up -8)
  * nose C4 0x3888 (0, -8, 66), pitch = -gearPos/2 -> part 0x3f78: side billboard x = 0 (strut + drag brace picture
    u0-35 v87-145, strut strip u9-13) + twin wheel billboards x +-1 (wheel centre fwd 0 up -10, radius 2)
This script (after f4j_stores.py and f4j_flame.py): each old part's vertex table becomes an F0 trampoline (call the spin
sub, push the new part, do_start_interp).  Main: square strut (strut strip), axle, wheel = two octagon discs of the
stock wheel picture (C4 sub-part, pitch = spin) + black tread, the door plate (stock door picture) outboard of the strut.
Nose: strut, aft drag brace, axle, twin wheels.
Usage: python3 f4j_gear.py IN.SH OUT.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
import f14_gear as G
from f14_gear import Part, node, spin_x86
from f18_gear import shrink_reloc
import keystone

G.STRIP = None
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
GEAR_F0 = 0x36c3                   # a gear F0 (its push do_start_interp)
OLD = {'R': 0x3cb5, 'L': 0x3de1, 'N': 0x3f78}
HDR_OLD = bytes.fromhex('97003c00e400')
TEX, FLAT = 0x75C, 0x661
GREY, DARK, TIRE = 149, 151, 158
BASE, WBASE = 580, 640
HUB_M = (84.5, 19, 9)            # stock wheel picture: centre (u, v), radius (px)
HUB_N = (84.5, 19, 9)
SPIN = int(os.environ.get('SPIN', '10'))  # 輪子 C4 的轉動欄位（C4+10 = 俯仰，軸沿 x）
STRUT_M = (30, 33, 30, 6)         # main strut strip (u0, u1, v top, v bottom)
DOOR_M = (23, 37, 5, 30)          # main door + strut picture (u fwd 6 .. aft -4, v up -10 .. 0)
STRUT_N = (9, 13, 131, 90)        # nose strut strip
BRACE_N = (9, 13, 140, 132)


class TPart(Part):
    """單色面（4 角以上）一律拆成三角形扇：FA 在遠處把頂點捨入到粗的格子，小的四邊形會被扭成凹的，
    平面填色程式 0x4C6ECC 遇到負寬度的掃描線就會寫到別的記憶體 / 當機（F15_3 前輪胎面在 az 0 el 60 撞到過，
    見 tools/sh_crashfix.js）。三角形不會變凹。貼圖面不拆。回傳面編號的串列。"""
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
    u0, u1, va, vb = uv
    idx = [A[i], A[j], B[j], B[i]]
    m = dict(zip(idx, ((u0, va), (u1, va), (u1, vb), (u0, vb))))
    return p.face(idx, 0, mid(p, A + B), TEX, m)


def bar(p, xs, fs, up0, up1, uv=None, col=GREY, caps=True, dfwd=0):
    """直立方管：x xs、前 fs，從 up0 到 up1（底端前後再移 dfwd）；uv 有的話四面貼圖帶"""
    A = [p.v((x, f, up0)) for x, f in ((xs[0], fs[0]), (xs[1], fs[0]), (xs[1], fs[1]), (xs[0], fs[1]))]
    B = [p.v((x, f + dfwd, up1)) for x, f in ((xs[0], fs[0]), (xs[1], fs[0]), (xs[1], fs[1]), (xs[0], fs[1]))]
    inside = mid(p, A + B)
    F = [strip_face(p, A, B, i, (i + 1) % 4, uv) if uv else p.face([A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]], col, inside)
         for i in range(4)]
    if caps:
        F.append(p.face(A, col, inside)); F.append(p.face(B, col, inside))
    return F


def tube(p, P0, P1, corners, uv):
    A = [p.v(tuple(P0[k] + c[k] for k in range(3))) for c in corners]
    B = [p.v(tuple(P1[k] + c[k] for k in range(3))) for c in corners]
    F = [strip_face(p, A, B, i, (i + 1) % len(A), uv) for i in range(len(A))]
    F.append(p.face(B, GREY, mid(p, A)))
    return F


def wheel_part(base, r, x0, x1, hub):
    """輪子子零件：兩側各一片八角形（原輪子貼圖，圓外透明），軸沿 x"""
    p = Part(base); hu, hv, hc = hub
    R0 = r / math.cos(math.pi / 8)
    uvf = lambda P, step: (round(hu - hc * P[1] / r), round(hv + hc * P[2] / r))
    for x in (x0, x1):
        idx = [p.v((x, R0 * math.cos(math.pi / 8 + i * math.pi / 4), R0 * math.sin(math.pi / 8 + i * math.pi / 4))) for i in range(8)]
        p.face(idx, 0, (0, 0, 0), TEX, uvf)
    return p


SPINTEST = int(os.environ.get('SPINTEST', '0'))   # 除錯：輪子 C4 固定轉這個角度、不跑轉輪程式（看轉軸對不對）


def c4(at, pos, target):
    b = bytearray(struct.pack('<BB6h', 0xC4, 0, *pos, 0, 0, 0) + struct.pack('<h', target - (at + 16)))
    if SPINTEST: struct.pack_into('<h', b, SPIN, SPINTEST)
    return bytes(b)


def two_sided(p, pts, uvf):
    """flat textured plate seen from both sides"""
    a = [p.v(q) for q in pts]; b = [p.v(q) for q in pts]
    c = mid(p, a); nx = 1
    return [p.face(a, 0, (c[0] - nx, c[1], c[2]), TEX, dict(zip(a, (uvf(q) for q in pts)))),
            p.face(b, 0, (c[0] + nx, c[1], c[2]), TEX, dict(zip(b, (uvf(q) for q in pts))))]


def main_block(side, at, header):
    """main gear part (part frame = stock C4). R: inboard = -x. Wheel inboard of the strut like the stock picture."""
    sx = 1 if side == 'R' else -1
    X = lambda a, b: tuple(sorted((a * sx, b * sx)))
    st = TPart(BASE)
    S = bar(st, X(0, 2), (0, 2), 0, -9, STRUT_M, caps=False)              # strut up 0 -> -9 (axle -8)
    A = bar(st, X(-1, 0), (0, 2), -7, -9, None, DARK)                      # axle stub to the wheel
    u0, u1, v0, v1 = DOOR_M
    duv = lambda q: (round(u0 + (6 - q[1]) * (u1 - u0) / 10), round(v0 + (q[2] + 10) * (v1 - v0) / 10))
    D = two_sided(st, [(3 * sx, 3, 0), (3 * sx, 6, -10), (3 * sx, 2, -10), (3 * sx, 2, 0)], duv)   # door (stock picture fwd 6..2)
    hub = (-2 * sx, 1, -8)                                                  # wheel centre (x, fwd, up), radius 4 -> ground -12
    T = G.tread(st, hub, 4, -1, 1)
    wp = wheel_part(WBASE, 4, -1, 1, HUB_M)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Sg, Ag, Dg, Tb = g(S), g(A), g(D), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    # N0 (x 0): eye outboard -> inboard group (N1) first, then outboard (N2)
    # N1 (x -1): eye outboard of it -> wheel first, then axle;  N2 (x 3): eye outboard -> strut first, then door
    N0 = at + len(out); N1 = N0 + 20; N2 = N1 + 20
    PS = N2 + 20; PA = PS + len(Sg); PD = PA + len(Ag); WG = PD + len(Dg)
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(N0, (16384 * sx, 0, 0), (0, 0, 0), N1, N2)
    out += node(N1, (16384 * sx, 0, 0), (sx, 0, 0), WG, PA)
    out += node(N2, (16384 * sx, 0, 0), (-3 * sx, 0, 0), PS, PD)
    out += Sg + Ag + Dg + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC and out[PS - at] == 0xFC
    return bytes(out), [C]


TOPN = -3                           # nose strut / brace top (part frame)


def nose_block(at, header):
    """nose gear part (part frame = stock C4 (0, -8, 66)): strut, aft drag brace, axle, twin wheels (radius 2)."""
    st = TPart(BASE)
    # Kuoyi 2026-12-24 "前輪支柱在側面時會插入機身": the belly under the C4 (fwd 61..66) is at up -10.5 (part -2.5),
    # so the strut / brace tops stop at part up -3 instead of 0 (they were drawn over the fuselage side)
    S = bar(st, (-1, 1), (-1, 1), TOPN, -11, STRUT_N, caps=False)          # strut up -3 -> -11 (axle -10)
    Br = tube(st, (0, 0, -6), (0, -4, TOPN), [(-1, 0, 0), (1, 0, 0), (1, 0, 1), (-1, 0, 1)], BRACE_N)   # drag brace aft-up
    A = bar(st, (-2, 2), (-1, 1), -9, -11, None, DARK)                     # axle
    hubR, hubL = (2, 0, -10), (-2, 0, -10)
    TR = G.tread(st, hubR, 2, 0, 1); TL = G.tread(st, hubL, 2, -1, 0)
    wR = wheel_part(WBASE, 2, 0, 1, HUB_N); wL = wheel_part(WBASE, 2, -1, 0, HUB_N)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Sg, Bg, Ag, TRb, TLb = g(S), g(Br), g(A), g(TR)[:-1], g(TL)[:-1]
    WR = header + wR.bytes() + wR.group(range(len(wR.F)))[0]
    WL = header + wL.bytes() + wL.group(range(len(wL.F)))[0]
    # N1 (x 1): eye right of it -> N2 first, then right wheel;  N2 (x -1): eye right of it -> left wheel first, then centre
    # NC (fwd -1): eye ahead -> brace (aft) first, then strut + axle
    N1 = at + len(out); N2 = N1 + 20; NC = N2 + 20
    PS = NC + 20; PB = PS + len(Sg) - 1 + len(Ag); PA = PB + len(Bg)
    GR = PA; CR = GR + len(TRb); WRs = CR + 16 + 1
    GL = WRs + len(WR); CL = GL + len(TLb); WLs = CL + 16 + 1
    out += node(N1, (16384, 0, 0), (-1, 0, 0), N2, GR)
    out += node(N2, (16384, 0, 0), (1, 0, 0), GL, NC)
    out += node(NC, (0, 0, 16384), (0, 0, 1), PB, PS)
    out += Sg[:-1] + Ag + Bg                                                # strut + axle one branch (PS), brace (PB)
    assert len(out) == GR - at, (len(out), GR - at)
    out += TRb + c4(CR, (hubR[0], hubR[2], hubR[1]), WRs + len(header)) + b'\x1e' + WR
    out += TLb + c4(CL, (hubL[0], hubL[2], hubL[1]), WLs + len(header)) + b'\x1e' + WL
    assert out[CR - at] == 0xC4 and out[CL - at] == 0xC4 and out[WRs + len(header) - at] == 0x82 and out[WLs + len(header) - at] == 0x82
    return bytes(out), [CR, CL]


def asm(src):
    return bytes(keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32).asm(src, 0)[0])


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
    thunk = struct.unpack_from('<I', c, GEAR_F0 + 0x2b)[0]
    assert c[GEAR_F0 + 0x2a] == 0x68 and c[GEAR_F0 + 0x2f] == 0xC3
    # 舊零件第一個面之前都是頂點表：跳板只能蓋在那裡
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
        b, w = nose_block(tail + len(blk), HDR_OLD); blk += b; c4s['N'] = w
        while len(blk) % 4: blk += b'\x00'
        spin_tbl = tail + len(blk); blk += bytes(32 * 8)
        subs = {}
        for side in 'RLN':
            S0 = tail + len(blk)
            body = asm(spin_x86(S0 + 7, spin_tbl, [a + SPIN for a in c4s[side]] if not SPINTEST else []) + '\nret')
            assert body[2] == 0xE8
            subs[side] = S0; blk += body
        if len(blk) == L: break
        L = len(blk)
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    relocs = []
    for side, old in OLD.items():
        if side not in os.environ.get('GEAR_SIDES', 'RLN'): continue
        tr = bytearray(b'\xf0\x00')
        o = old + 2
        tr += b'\xe8' + struct.pack('<i', subs[side] - (o + 5)); o += 5
        tr += b'\x68' + struct.pack('<I', VA(starts[side])) + b'\x68' + struct.pack('<I', thunk_new) + b'\xc3'
        assert old + len(tr) <= span[side], side
        c[old:old + len(tr)] = tr
        relocs += [o + 1 - tail, o + 6 - tail]
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    out = shrink_reloc(out)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: gear block {len(blk)} B (room {room}), file {len(out)} B; parts {[hex(v) for v in starts.values()]}')


if __name__ == '__main__':
    main()
