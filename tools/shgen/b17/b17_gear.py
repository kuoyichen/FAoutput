#!/usr/bin/env python3
"""B-17 landing gear (Kuoyi 2026-12-05): single main wheels under the inner nacelles + tail wheel, no nose gear,
3D tyres with a textured hub that turns with the ground roll.  Stock C4 gear parts are reused (A47 crashed with
NEW C4 parts): only their position and target change.

Main LOD
  * C4 0x1680 / 0x2a40 (mains) and 0xf45 (old nose, now the tail wheel) get new pivots and new parts:
    fork (two square struts), tyre = 12-gon prism (black tread) whose two side caps carry the hub texture.
    Draw order inside the part by an x plane node (far strut, tyre, near strut).
  * The hubs turn by baked frames: the tyre group ends with `38` to one of NFR frames (hub caps with the UVs
    turned by k x 72/NFR deg; the hub art has 5 holes).  The gear selector F0s (stock 0xf12 / 0x1650 / 0x2a10)
    are replaced by new F0s that do the stock work (gear down?  C4 pitch = +-gearPos/2) and also keep a rolled
    distance per object (ground speed obj+0x34 x clock 0x552928, only while on the ground, capped at VIS_FPS so
    the hub does not strobe) and write that jump's rel16.
Medium LOD: the flat gear buffer is moved in place (mains to the nacelles, nose -> tail wheel).
PT: parked pitch PLANE[65] = PITCH (done by b17_pt step, see run.sh) so the tail wheel and mains touch together.
Usage: python3 b17_gear.py in.SH out.SH in.PIC out.PIC
"""
import math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks, parse_face
from f18g_growler import grow_vas
from f14_nose import face_bytes
from f18m import pic_load, pic_save
from b17_ctl import ks_asm

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
PITCH = 6                      # parked pitch (deg), PLANE[65] (B17_10: 9 -> 6 with the shorter mains)
GROUND_U = -26                 # main wheel bottom (B17_10: strut 2/3 of the stock A47 length, wheel bottom -32 -> -26)
MAIN = dict(x=31, f=4, r=7.0, w=2, strut_dx=3.5, pivot_u=-8, nside=12, a0=0)
TAIL = dict(x=0, f=-100, r=3.0, w=1, strut_dx=2.5, pivot_u=-8, nside=8, a0=22.5)
NFR = 8                        # frames over 72 deg (5 holes)
VIS_FPS = 30                   # hub turning capped at 30 ft/s of roll (~18 kt): smooth at ~1 frame per draw
REST_AGL = -GROUND_U
TAIL_SINK = 2.0                # B17_13: Kuoyi saw the tail wheel off the ground at pitch 6 -> 2 units lower (sinks a bit at the exact pitch)
SLOT = 253                     # part vertex slots 253.. (stock gear parts used 253..276; 295.. = aileron buffers)
TYRE, STRUT = 0x9E, 0x96
HOLE, HUB, RIM, CAP = 0x9C, 0x95, 0x9B, 0x99
FL_FLAT = 0x461
FL_TEX = 0x5ED
SELECTORS = {0xf12: 'T', 0x1650: 'MA', 0x2a10: 'MB'}     # stock gear F0 -> gear (MA = C4 0x1680, MB = C4 0x2a40)
HUBART = {'M': (147, 18, 15), 'T': (147, 47, 10)}         # (cx, cy, radius px) in the PIC: old main-gear billboard art
MED_GEAR = 0x3a6e
ROOT = 0x9bc                   # main LOD BSP root (6C eye x) followed by 38
WRAP_U = -9                    # eye up >= this: gear drawn before the aircraft


def tail_axle_u():
    t = math.tan(math.radians(PITCH))
    ground = GROUND_U + (MAIN['f'] - TAIL['f']) * t          # ground line in body axes at the tail wheel
    return ground + TAIL['r'] - TAIL_SINK


def hub_uv(art, k, p, axle_u):
    """UV of ring vertex p (x, f, u) for frame k: its own angle around the axle + k x 72/NFR deg"""
    cx, cy, R = art
    a = math.atan2(p[2] - axle_u, p[1]) + math.radians(72 * k / NFR)
    return (int(round(cx + (R - 0.5) * math.cos(a))), int(round(cy + (R - 0.5) * math.sin(a))))


def draw_hub(tex, art):
    cx, cy, R = art
    yy, xx = np.mgrid[cy - R - 1:cy + R + 2, cx - R - 1:cx + R + 2]
    r = np.hypot(xx - cx, yy - cy); a = np.degrees(np.arctan2(yy - cy, xx - cx))
    out = np.full(r.shape, TYRE, np.uint8)
    out[r < 0.72 * R] = RIM
    out[r < 0.64 * R] = HUB
    for h in range(5):
        hx = cx + 0.40 * R * math.cos(math.radians(72 * h)); hy = cy + 0.40 * R * math.sin(math.radians(72 * h))
        out[np.hypot(xx - hx, yy - hy) < 0.13 * R + 0.6] = HOLE
    out[r < 0.17 * R + 0.5] = CAP
    tex[cy - R - 1:cy + R + 2, cx - R - 1:cx + R + 2] = out


def part(g, axle_u, art, tagp):
    """gear part (local axes = pivot): returns list of pieces + number of vertices"""
    r, w, sdx, NSIDE = g['r'], g['w'], g['strut_dx'], g['nside']
    V = []
    def add(p): V.append(tuple(int(round(t)) if abs(t - round(t)) < 1e-6 else t for t in p)); return len(V) - 1
    ring = {}
    for side in (-1, 1):
        ring[side] = [add((side * w, r * math.sin(math.radians(g['a0'] + 360 * j / NSIDE)),
                           axle_u + r * math.cos(math.radians(g['a0'] + 360 * j / NSIDE)))) for j in range(NSIDE)]
    struts = {}
    for side in (-1, 1):
        xs = (side * sdx - 0.5, side * sdx + 0.5)
        top = [add((x, f, 0)) for x in xs for f in (-1, 1)]
        bot = [add((x, f, axle_u)) for x in xs for f in (-1, 1)]
        struts[side] = (top, bot)
    Vi = [tuple(int(round(t)) for t in v) for v in V]
    assert len(set(Vi)) == len(Vi), 'duplicate vertices'
    S = lambda i: SLOT + i
    def flat(col, idx, outward):
        P = [Vi[i] for i in idx]
        fb = face_bytes(FL_FLAT, col, [S(i) for i in idx], P)
        nrm = struct.unpack_from('<3h', fb, 5)          # (x, up, fwd)
        if nrm[0] * outward[0] + nrm[1] * outward[2] + nrm[2] * outward[1] < 0:
            fb = face_bytes(FL_FLAT, col, [S(i) for i in idx[::-1]], P[::-1])
        return bytes(fb)
    pieces = {}
    # struts: 4 sides each (x, f, u outward)
    for side in (-1, 1):
        (t0, t1, t2, t3), (b0, b1, b2, b3) = struts[side]       # t0 (x-, f-) t1 (x-, f+) t2 (x+, f-) t3 (x+, f+)
        b = b''
        b += flat(STRUT, [t0, t1, b1, b0], (-1, 0, 0))
        b += flat(STRUT, [t2, t3, b3, b2], (1, 0, 0))
        b += flat(STRUT, [t0, t2, b2, b0], (0, -1, 0))
        b += flat(STRUT, [t1, t3, b3, b1], (0, 1, 0))
        pieces['strut%d' % side] = b + b'\x1e'
    tread = b''
    for j in range(NSIDE):
        k = (j + 1) % NSIDE
        a = math.radians(g['a0'] + 360 * (j + 0.5) / NSIDE)
        tread += flat(TYRE, [ring[-1][j], ring[-1][k], ring[1][k], ring[1][j]], (0, math.sin(a), math.cos(a)))
    pieces['tread'] = tread
    frames = []
    for kf in range(NFR):
        fr = b''
        for side in (-1, 1):
            idx = list(ring[side]); uv = [hub_uv(art, kf if side > 0 else -kf, Vi[i], axle_u) for i in idx]
            if side < 0: uv = [(2 * art[0] - u, v) for u, v in uv]          # mirror the art for the other cap
            P = [Vi[i] for i in idx]
            fb = face_bytes(FL_TEX, 0x9E, [S(i) for i in idx], P, uv)
            if struct.unpack_from('<h', fb, 5)[0] * side < 0:
                fb = face_bytes(FL_TEX, 0x9E, [S(i) for i in idx[::-1]], P[::-1], uv[::-1])
            fr += fb
        frames.append(fr + b'\x1e')
    assert len({len(f) for f in frames}) == 1
    load = b'\x82\x00' + struct.pack('<HH', len(Vi), SLOT * 8) + b''.join(struct.pack('<3h', *v) for v in Vi)
    return load, pieces, frames


def main():
    src, dst, pic_in, pic_out = sys.argv[1:5]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    cs = Cs(CS_ARCH_X86, CS_MODE_32); cs.detail = False
    # ---- stock selectors
    sel = {}
    for at, g in SELECTORS.items():
        assert c[at:at + 2] == b'\xf0\x00', hex(at)
        ins = list(cs.disasm(bytes(c[at + 2:at + 80]), at + 2))
        info = dict(neg=False)
        for i, x in enumerate(ins):
            if x.mnemonic == 'cmp' and 'info' not in info.get('_', ''):
                info['gdown'] = int(x.op_str.split('[')[1].split(']')[0], 16); info['_'] = 'info'
            if x.mnemonic == 'jne': info['else'] = int(x.op_str, 16)
            if x.mnemonic == 'mov' and x.op_str.startswith('ax, word ptr ['): info['gpos'] = int(x.op_str.split('[')[1].split(']')[0], 16)
            if x.mnemonic == 'neg': info['neg'] = True
            if x.mnemonic == 'push' and 'c4' not in info: info['c4'] = int(x.op_str, 16) - 0x1000
            if x.mnemonic == 'ret': break
        # else path: the bytes at the jne target are `push imm32` (inside the next F0)
        e = info['else']
        assert c[e] == 0x68, hex(e)
        info['else_va'] = struct.unpack_from('<I', c, e + 1)[0]
        assert c[info['c4']] == 0xC4, (hex(at), info)
        assert info['gdown'] - 0x1000 > tail and info['gpos'] - 0x1000 > tail
        sel[g] = info
        print('selector', hex(at), g, {k: hex(v) if isinstance(v, int) else v for k, v in info.items() if k != '_'})
    rel = next(x for x in secs if x['name'] == '.reloc')
    rva, rsz = struct.unpack_from('<II', d, pe + 24 + 96 + 8 * 5); p = rel['ro'] + rva - rel['va']; RL = set()
    while p < rel['ro'] + rva - rel['va'] + rsz:
        pg, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e_ = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e_ >> 12: RL.add(pg + (e_ & 0xFFF) - 0x1000)
        p += sz
    thunk_va = struct.unpack_from('<I', c, 0x134d + 0x12)[0]
    assert c[thunk_va - 0x1000:thunk_va - 0x1000 + 2] == b'\xff\x25'
    # ---- main buffer: nacelle bottom check
    n = struct.unpack_from('<H', c, 0x82)[0]
    V = np.array([struct.unpack_from('<3h', c, 0x86 + 6 * i) for i in range(n)], float)
    # ---- PIC
    pb, offs, tex = pic_load(pic_in)
    for art in HUBART.values(): draw_hub(tex, art)
    pic_save(pb, offs, tex, pic_out)
    # ---- parts
    t_axle = tail_axle_u()
    gears = {}
    for g, gd, sx in (('MA', MAIN, -1), ('MB', MAIN, 1), ('T', TAIL, 0)):
        c4 = sel[g]['c4']
        piv = (sx * gd['x'], gd['pivot_u'], gd['f'])                  # C4 pos order (x, up, fwd)
        axle = (GROUND_U + gd['r'] if g != 'T' else t_axle) - gd['pivot_u']
        old_t = c4 + 16 + struct.unpack_from('<h', c, c4 + 14)[0]
        hdr = bytes(c[old_t - 6:old_t])
        load, pieces, frames = part(gd, axle, HUBART['M' if g != 'T' else 'T'], g)
        gears[g] = dict(c4=c4, piv=piv, hdr=hdr, load=load, pieces=pieces, frames=frames)
        print('gear', g, 'pivot', piv, 'axle u', round(gd['pivot_u'] + axle, 1), 'C4', hex(c4))
    # ---- block layout
    P = []
    for g in gears: P.append(('lab', g + '_SEL')); P.append(('x86', g))      # first: in reach of the trampolines
    for g in gears: P.append(('lab', g + '_C4C')); P.append(('c4', g))       # private C4 copies (+ 1E)
    P.append(('lab', 'EMPTY')); P.append(('bc', b'\x1e'))
    for g, G in gears.items():
        pc = G['pieces']
        P.append(('bc', G['hdr'])); P.append(('lab', g + '_PART')); P.append(('bc', G['load']))
        # 06 x-plane node at x = 0: eye x >= 0 -> A then B ; A = [strut-, tyre] ordered by a second node, B = strut+
        P.append(('node', g + '_A', g + '_SP'))
        P.append(('bc', b'\x1e'))
        P.append(('lab', g + '_A')); P.append(('node', g + '_SM', g + '_TY')); P.append(('bc', b'\x1e'))
        P.append(('lab', g + '_SM')); P.append(('bc', pc['strut-1']))
        P.append(('lab', g + '_SP')); P.append(('bc', pc['strut1']))
        P.append(('lab', g + '_TY')); P.append(('bc', pc['tread'])); P.append(('lab', g + '_J')); P.append(('jmpl', g + '_F0'))
        for k, fr in enumerate(G['frames']): P.append(('lab', '%s_F%d' % (g, k))); P.append(('bc', fr))
    P.append(('align',)); P.append(('lab', 'TBL')); P.append(('bc', bytes(128 * 16)))
    P.append(('lab', 'ROLL')); P.append(('roll',))

    base_va = 0x1000 + tail
    L = {}
    for it in range(8):
        out = bytearray(); relocs = []; newL = {}
        g_ = lambda l: base_va + L.get(l, 0)
        for pc in P:
            va = base_va + len(out)
            if pc[0] == 'lab': newL[pc[1]] = len(out)
            elif pc[0] == 'bc': out += pc[1]
            elif pc[0] == 'align':
                while len(out) % 4: out.append(0)
            elif pc[0] == 'node':
                a, b = pc[1:]
                p0 = len(out)
                out += b'\x06\x00' + struct.pack('<6h', 32767, 0, 0, 0, 0, 0)
                out += struct.pack('<h', L.get(a, 0) - (p0 + 16)) + struct.pack('<h', L.get(b, 0) - (p0 + 18))
            elif pc[0] == 'c4':
                g = pc[1]; p0 = len(out)
                out += struct.pack('<BB6h', 0xC4, 0, *[int(round(t)) for t in gears[g]['piv']], 0, 0, 0)
                out += struct.pack('<h', L.get(g + '_PART', 0) - (p0 + 16)) + b'\x1e'
            elif pc[0] == 'jmpl':
                p0 = len(out); out += b'\x38' + struct.pack('<h', L.get(pc[1], 0) - (p0 + 3))
            elif pc[0] == 'x86':
                g = pc[1]; s = sel[g]; G = gears[g]
                K = round(5 * NFR * 256 / (2 * math.pi * (MAIN if g != 'T' else TAIL)['r']))
                stride = L.get(g + '_F1', 1) - L.get(g + '_F0', 0)
                j_va = g_(g + '_J'); f0_va = g_(g + '_F0')
                src1 = f"""
                    pushfd
                    pushad
                    call {g_('ROLL'):#x}
                    test eax, eax
                    js nofr
                    mov ecx, {K}
                    mul ecx
                    shrd eax, edx, 16
                    and eax, {NFR - 1}
                    imul eax, eax, {stride}
                    add eax, {f0_va - (j_va + 3)}
                    mov word ptr [{j_va + 1:#x}], ax
                nofr:
                    popad
                    popfd
                    cmp word ptr [{s['gdown']:#x}], 1
                    je DOWN
                """
                l1 = len(ks_asm(src1.replace('DOWN', hex(va + 0x20)), va + 2))
                down = va + 2 + l1 + 11
                enc1 = ks_asm(src1.replace('DOWN', hex(down)), va + 2); assert len(enc1) == l1
                src2 = f"""
                    push eax
                    mov ax, word ptr [{s['gpos']:#x}]
                    sar ax, 1
                    {'neg ax' if s['neg'] else ''}
                    mov word ptr [{g_(g + '_C4C') + 10:#x}], ax
                    pop eax
                """
                enc2 = ks_asm(src2, down)
                b = bytearray(b'\xf0\x00' + enc1)
                for v, kind in ((j_va + 1, ''), (s['gdown'], 'imp')):
                    k = b.find(struct.pack('<I', v)); assert k > 0 or not L, hex(v)
                    if k > 0: relocs.append((len(out) + k, kind))
                b += b'\x68'; relocs.append((len(out) + len(b), '')); b += struct.pack('<I', g_('EMPTY'))
                b += b'\x68'; relocs.append((len(out) + len(b), 'T')); b += b'TTTT' + b'\xc3'
                assert base_va + len(out) + len(b) == down or not L
                k0 = len(b); b += enc2
                for v, kind in ((s['gpos'], 'imp'), (g_(g + '_C4C') + 10, '')):
                    k = b.find(struct.pack('<I', v), k0); assert k > 0 or not L, hex(v)
                    relocs.append((len(out) + k, kind))
                b += b'\x68'; relocs.append((len(out) + len(b), '')); b += struct.pack('<I', g_(g + '_C4C'))
                b += b'\x68'; relocs.append((len(out) + len(b), 'T')); b += b'TTTT' + b'\xc3'
                out += b
            elif pc[0] == 'roll':
                p0 = len(out); out += ks_asm(roll_src(g_('TBL')), va)
                k = out.find(struct.pack('<I', g_('TBL')), p0)
                if L: assert k > 0
                while k > 0:
                    relocs.append((k, '')); k = out.find(struct.pack('<I', g_('TBL')), k + 4)
        if newL == L: break
        L = newL
    else:
        sys.exit('layout did not settle')
    blk = out
    thunk_new = thunk_va + len(blk)
    for r, kind in relocs:
        v = struct.unpack_from('<I', blk, r)[0]
        if kind == 'T': assert blk[r:r + 4] == b'TTTT'; struct.pack_into('<I', blk, r, thunk_new)
        elif kind == 'imp': struct.pack_into('<I', blk, r, v + len(blk))     # imports sit after the insert point
    relocs = sorted({r for r, k in relocs})
    for r in relocs:
        v = struct.unpack_from('<I', blk, r)[0]
        assert 0x1000 <= v < 0x1000 + len(c) + len(blk), hex(v)
    # ---- patch stock: C4 pos + target, selectors -> new F0
    # the new block is out of rel16 reach from the low stock code: the old (now unused) gear parts become
    # trampolines.  C4 target stays (its range header too); at the old part: `38 -> new part`, then `38 -> new F0`
    s_else = lambda g: sel[g]['else_va'] - 0x1000
    for at, g in SELECTORS.items():
        G = gears[g]; c4 = G['c4']
        struct.pack_into('<3h', c, c4 + 2, *[int(round(t)) for t in G['piv']])
        old_t = c4 + 16 + struct.unpack_from('<h', c, c4 + 14)[0]
        assert c[old_t] == 0x82 and not any(old_t - 3 <= r < old_t + 6 for r in RL), hex(old_t)
        def jmp(p, to):
            dist = to - (p + 3); assert -32768 <= dist <= 32767, (hex(p), hex(to)); c[p] = 0x38; struct.pack_into('<h', c, p + 1, dist)
        assert not any(old_t <= r < old_t + 0xB0 for r in RL)
        jmp(at, s_else(g))                    # in the BSP the gear is skipped (stock gear-up path) ...
    # ... and drawn around the whole main LOD instead (B17_7 in game: wheels showed through the wing from above).
    # Root 6C at ROOT -> `12 -> W` + `38 -> ROOT+10`; W lives in the dead old nose-gear part (rel16 reach):
    # W = 6C(eye up >= WRAP_U: A = gear, B = root copy) - from above the gear is drawn first, from below last;
    # gear = 6C(eye x >= 0: A = [tail, left main], B = [right main]) so the far main goes first.
    R0 = ROOT; assert c[R0] == 0x6C and c[R0 + 10] == 0x38
    rA = R0 + 8 + struct.unpack_from('<h', c, R0 + 6)[0]; rB = R0 + 10 + struct.unpack_from('<h', c, R0 + 8)[0]
    w0 = gears['T']['c4'] + 16 + struct.unpack_from('<h', c, gears['T']['c4'] + 14)[0]
    W, RC, GR, GA, GB = w0, w0 + 11, w0 + 22, w0 + 33, w0 + 45
    def n6c(at, var, val, a, b): return struct.pack('<BBHh', 0x6C, 0, var & 0xFFFF, val) + struct.pack('<hh', a - (at + 8), b - (at + 10))
    def call(at, to):
        dist = to - (at + 4); assert -32768 <= dist <= 32767; return b'\x12\x00' + struct.pack('<h', dist)
    wb = n6c(W, 8, WRAP_U, GR, RC) + b'\x1e'                                   # W .. W+10
    rc = bytearray(c[R0:R0 + 10]); struct.pack_into('<hh', rc, 6, rA - (RC + 8), rB - (RC + 10))
    wb += bytes(rc) + b'\x1e'                                                  # RC .. RC+10
    wb += n6c(GR, 6, 0, GA, GB) + b'\x1e'                                     # GR .. GR+10
    wb += call(GA, tail + L['T_SEL']) + call(GA + 4, tail + L['MA_SEL']) + b'\x1e' + b'\x1e' * 3   # GA .. GA+11
    assert w0 + len(wb) == GB
    wb += call(GB, tail + L['MB_SEL']) + b'\x1e'
    assert len(wb) <= 0xB0
    c[w0:w0 + len(wb)] = wb
    c[R0:R0 + 4] = call(R0, W); jmp(R0 + 4, R0 + 10)
    # ---- F2 bounding box: ymin = wheel bottom (FA rests the model at ground - ymin)
    f2 = 0x12 + struct.unpack_from('<h', c, 0x10)[0]
    print('F2 ymin', struct.unpack_from('<h', c, f2 + 8)[0], '->', GROUND_U); struct.pack_into('<h', c, f2 + 8, GROUND_U)
    # ---- medium LOD gear buffer (flat polygons): mains to the nacelles, nose -> tail wheel
    assert c[MED_GEAR] == 0x82 and struct.unpack_from('<H', c, MED_GEAR + 2)[0] == 23
    MV = [list(struct.unpack_from('<3h', c, MED_GEAR + 6 + 6 * i)) for i in range(23)]
    for i, v in enumerate(MV):
        x, f, u = v
        if abs(x) > 20:                       # main: x +-35 -> +-31, f -> around the new axle
            v[0] = int(math.copysign(MAIN['x'], x)); v[1] = int(round(f + 15 + MAIN['f'] + 1))
            v[2] = int(round(MAIN['pivot_u'] + (u + 7) * (GROUND_U - MAIN['pivot_u']) / (-33 + 7)))
        else:                                 # nose -> tail wheel
            v[1] = int(round(TAIL['f'] + (f - 45.5) * 0.36))
            v[2] = int(round(TAIL['pivot_u'] + (u + 13) * (t_axle - TAIL['r'] - TAIL['pivot_u']) / (-33 + 13)))
        struct.pack_into('<3h', c, MED_GEAR + 6 + 6 * i, *v)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out); print('gear block', len(blk), 'relocs', len(relocs), 'wrote', dst, len(out))


def roll_src(tbl):
    """eax = rolled distance (ft x 256) of the object being drawn, -1 if none.  Table 128 x 16 B:
    +0 owner index word, +4 last clock, +8 distance."""
    vis = VIS_FPS * 256
    agl = (REST_AGL + 8) << 8
    return f"""
        mov eax, -1
        cmp dword ptr [0x51ce26], 0
        jle done
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        je done
        cmp cx, word ptr [0x553838]
        ja done
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        je done
        cmp byte ptr [esi], 4
        jne done
        mov edi, ecx
        and edi, 127
        shl edi, 4
        add edi, {tbl:#x}
        mov eax, dword ptr [0x552928]
        cmp word ptr [edi], cx
        jne init
        mov ebp, eax
        sub ebp, dword ptr [edi + 4]
        mov dword ptr [edi + 4], eax
        cmp ebp, 64
        jbe dtok
        mov ebp, 64
    dtok:
        mov eax, dword ptr [esi + 0x15]
        sub eax, dword ptr [esi + 0x2f]
        cmp eax, {agl}
        jg same
        mov eax, dword ptr [esi + 0x34]
        test eax, eax
        jns vpos
        neg eax
    vpos:
        cmp eax, {vis}
        jbe vok
        mov eax, {vis}
    vok:
        imul eax, ebp
        shr eax, 8
        add dword ptr [edi + 8], eax
    same:
        mov eax, dword ptr [edi + 8]
        and eax, 0x7fffffff
        jmp done
    init:
        mov word ptr [edi], cx
        mov dword ptr [edi + 4], eax
        mov dword ptr [edi + 8], 0
        xor eax, eax
    done:
        ret
    """


if __name__ == '__main__':
    main()
