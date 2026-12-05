#!/usr/bin/env python3
"""B-17 bomb bay (Kuoyi 2026-12-05, "加上彈艙 參考 B52"): belly doors that open on FA's _PLbayOpen, like B52.SH.

B52.SH: F0 `cmp word [_PLbayOpen], 1` -> draws two flat door plates hanging under the belly.  Here:
  * the main-LOD belly is two long quads (keel (0,-13) .. chine (+-9,-9), fwd -42..22), stock faces 0xedc (R) /
    0x1f1a (L).  Each one becomes a 13-byte F0 goto (the new block is out of rel16 reach) to a selector:
    closed = the stock face; open = the belly skin in front of and behind the bay (same texture) + the bay
    cavity (dark roof at the chine level, front and rear bulkheads).  Both end with an F0 goto back.
  * the doors (the belly panels hinged at the chines, hanging straight down, textured outside / grey inside)
    are drawn around the whole main LOD, ordered by the belly planes: viewer outside the left belly plane ->
    aircraft then left door, else left door first (same for the right side, nested inside).  The main-LOD root
    `12 -> W` (b17_gear wrap) is re-pointed at a 13-byte F0 goto in the dead old nose-gear part after W.
  * _PLbayOpen is added to the main.dll imports (f35_imports.add_imports); nothing else changes.
No C4 (A47-based models crash with new C4 parts), vertex slots BAY_SLOT.. (free: ctl 860..875).
Run after b17_gear.py.  Usage: python3 b17_bay.py in.SH out.SH
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'f35'))
from sh_subdivide import pe_sections, insert_blocks, parse_face
from f18g_growler import grow_vas
from f14_nose import face_bytes
from f35_imports import add_imports
from b17_ctl import ks_asm

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
FACES = {'R': 0xedc, 'L': 0x1f1a}          # stock belly quads (keel .. chine)
ROOT = 0x9bc                               # main LOD root: `12 -> W` (b17_gear)
STOCK_F0 = 0x134d                          # stock right-flap selector: push do_start_interp thunk at +0x12
B0, B1 = -36, -6                           # bay fwd range (3 m)
KEEL_U, CHINE_X, CHINE_U = -13, 9, -9
DOOR_X, DOOR_U = 10, -18                   # door bottom edge (hangs from the chine, slightly outward)
BAY_SLOT = 880
ROOF, BULK, DOOR_IN = 0x9D, 0x9C, 0x9B
FL_FLAT = 0x461


def uv_of(x, f):
    """belly texture: u = 147 at fwd 22 .. 243 at fwd -42, v = 121 at the keel .. 129 at the chine"""
    return (int(round(147 + 1.5 * (22 - f))), int(round(121 + 8 * min(abs(x), CHINE_X) / CHINE_X)))


def face(fl, col, idx, P, uv, want):
    """face with its normal (x, up, fwd) on the side of want; P in 82 order (x, fwd, up)"""
    fb = face_bytes(fl, col, idx, P, uv)
    n = struct.unpack_from('<3h', fb, 5)
    if sum(n[j] * want[j] for j in range(3)) < 0:
        fb = face_bytes(fl, col, idx[::-1], P[::-1], uv[::-1] if uv else None)
    return bytes(fb)


def load(slot, pts):
    return b'\x82\x00' + struct.pack('<HH', len(pts), slot * 8) + b''.join(struct.pack('<3h', *p) for p in pts)


def main():
    src, dst = sys.argv[1:3]
    d0 = open(src, 'rb').read()
    d, th = add_imports(d0, ['_PLbayOpen'])
    d = bytearray(d)
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    assert th['_PLbayOpen'] > tail
    bay_va = 0x1000 + th['_PLbayOpen']
    assert c[STOCK_F0:STOCK_F0 + 2] == b'\xf0\x00' and c[STOCK_F0 + 0x11] == 0x68
    thunk_va = struct.unpack_from('<I', c, STOCK_F0 + 0x12)[0]
    assert c[thunk_va - 0x1000:thunk_va - 0x1000 + 2] == b'\xff\x25' and thunk_va - 0x1000 > tail
    # relocations (stock bytes we overwrite must hold none)
    rel = next(s for s in secs if s['name'] == '.reloc')
    rva, rsz = struct.unpack_from('<II', d, pe + 24 + 96 + 8 * 5); p = rel['ro'] + rva - rel['va']; RL = set()
    while p < rel['ro'] + rva - rel['va'] + rsz:
        pg, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e >> 12: RL.add(pg + (e & 0xFFF) - 0x1000)
        p += sz
    def clean(a, n): assert not any(r - 3 <= a + q < r + 4 for r in RL for q in range(n)), hex(a)

    # ---- stock faces
    F = {}
    for side, at in FACES.items():
        f = parse_face(c, at); assert len(f['idx']) == 4 and f['end'] - at >= 13, hex(at)
        clean(at, 13); F[side] = f
    nmain = struct.unpack_from('<H', c, 0x82)[0]
    V = {i: struct.unpack_from('<3h', c, 0x86 + 6 * i) for i in range(nmain)}
    for side, f in F.items():
        s = 1 if side == 'R' else -1
        Q = [V[i] for i in f['idx']]
        assert {(abs(v[0]), v[2]) for v in Q} == {(0, KEEL_U), (CHINE_X, CHINE_U)} and all(v[0] * s >= 0 for v in Q), Q
    # ---- root wrap target: dead bytes after b17_gear's W block (W .. W+50 used)
    assert c[ROOT] == 0x12 and c[ROOT + 4] == 0x38
    W = ROOT + 4 + struct.unpack_from('<h', c, ROOT + 2)[0]
    assert c[W] == 0x6C and struct.unpack_from('<H', c, W + 2)[0] == 8
    TR0 = W + 50
    assert c[TR0 - 1] == 0x1E; clean(TR0, 13)

    # ---- block pieces
    P = []; slot = BAY_SLOT
    def goto(lab): P.append(('goto', lab))
    for side in ('R', 'L'):
        s = 1 if side == 'R' else -1; f = F[side]
        K = [(0, B0, KEEL_U), (0, B1, KEEL_U)]
        C = [(s * CHINE_X, B0, CHINE_U), (s * CHINE_X, B1, CHINE_U)]
        M = [(0, B0, CHINE_U), (0, B1, CHINE_U)]
        D = [(s * DOOR_X, B0, DOOR_U), (s * DOOR_X, B1, DOOR_U)]
        # selector
        P.append(('lab', 'SEL' + side)); P.append(('sel', 'OPEN' + side, 'CLOSED' + side))
        # closed: the stock face, back
        P.append(('lab', 'CLOSED' + side)); P.append(('bc', bytes(c[f['o']:f['end']]))); goto(f['end'])
        # open: cavity + skin pieces
        pts = K + C + M
        ids = {k: slot + i for i, k in enumerate(['K0', 'K1', 'C0', 'C1', 'M0', 'M1'])}
        pos = dict(zip(['K0', 'K1', 'C0', 'C1', 'M0', 'M1'], pts))
        b = load(slot, pts)
        def fc(fl, col, names, want, uvs=None):
            idx = [ids[n] if isinstance(n, str) else n for n in names]
            P_ = [pos[n] if isinstance(n, str) else V[n] for n in names]
            return face(fl, col, idx, P_, uvs, want)
        b += fc(FL_FLAT, ROOF, ['M0', 'C0', 'C1', 'M1'], (0, -1, 0))
        b += fc(FL_FLAT, BULK, ['K1', 'C1', 'M1'], (0, 0, -1))
        b += fc(FL_FLAT, BULK, ['K0', 'C0', 'M0'], (0, 0, 1))
        # skin: stock corners by fwd (front 22 / rear -42) and |x| (keel / chine)
        sv = {}
        for i in f['idx']:
            x, fw, u = V[i]; sv[('F' if fw > 0 else 'A') + ('C' if x else 'K')] = i
        out = (s * 4, -9, 0)
        def suv(n):
            v = V[n] if not isinstance(n, str) else pos[n]
            return uv_of(v[0], v[1])
        for names in ([sv['FK'], sv['FC'], 'C1', 'K1'], ['K0', 'C0', sv['AC'], sv['AK']]):
            b += fc(f['fl'], f['col'], names, out, [suv(n) for n in names])
        P.append(('lab', 'OPEN' + side)); P.append(('bc', b)); goto(f['end'])
        # door (drawn from the root wrap)
        dp = C + D
        b = load(slot, dp)
        ids = {k: slot + i for i, k in enumerate(['C0', 'C1', 'D0', 'D1'])}; pos = dict(zip(['C0', 'C1', 'D0', 'D1'], dp))
        uvd = {'C0': uv_of(CHINE_X, B0), 'C1': uv_of(CHINE_X, B1), 'D0': uv_of(0, B0), 'D1': uv_of(0, B1)}
        names = ['C0', 'C1', 'D1', 'D0']
        b += fc(f['fl'], f['col'], names, (s, 0, 0), [uvd[n] for n in names])
        b += fc(FL_FLAT, DOOR_IN, names, (-s, 0, 0))
        P.append(('lab', 'DOOR' + side)); P.append(('bc', b + b'\x1e'))
        P.append(('lab', 'DSEL' + side)); P.append(('sel', 'DOOR' + side, 'EMPTY'))
        slot += 0                           # each group loads its own vertices at BAY_SLOT
    P.append(('lab', 'EMPTY')); P.append(('bc', b'\x1e'))
    # wrap: 06 left belly plane (outside -> aircraft then left door) { 06 right belly plane { W , right door } }
    import math
    def plane(s):
        n = (s * 4, -9, 0); L = math.sqrt(sum(k * k for k in n)); n = tuple(int(round(k * 32000 / L)) for k in n)
        return n, (0, -KEEL_U, 0)
    P.append(('lab', 'WRAP')); P.append(('node', plane(-1), 'X', 'DSELL')); P.append(('bc', b'\x1e'))
    P.append(('lab', 'X')); P.append(('node', plane(1), 'GW', 'DSELR')); P.append(('bc', b'\x1e'))
    P.append(('lab', 'GW')); goto(W)

    base_va = 0x1000 + tail
    L = {}
    for it in range(8):
        out = bytearray(); relocs = []; newL = {}
        def va_of(x): return base_va + L.get(x, 0) if isinstance(x, str) else 0x1000 + x
        for pc in P:
            va = base_va + len(out)
            if pc[0] == 'lab': newL[pc[1]] = len(out)
            elif pc[0] == 'bc': out += pc[1]
            elif pc[0] == 'goto':
                out += b'\xf0\x00\x68'; relocs.append((len(out), 'b')); out += struct.pack('<I', va_of(pc[1]))
                out += b'\x68'; relocs.append((len(out), 'i')); out += struct.pack('<I', thunk_va) + b'\xc3'
            elif pc[0] == 'sel':
                a, b_ = va_of(pc[1]), va_of(pc[2])
                enc = bytearray(ks_asm(f"""
                    cmp word ptr [{bay_va:#x}], 1
                    jne lclosed
                    push {a:#x}
                    push {thunk_va:#x}
                    ret
                lclosed:
                    push {b_:#x}
                    push {thunk_va:#x}
                    ret
                """, va + 2))
                o = len(out) + 2; cur = 0
                for v, kind in ((bay_va, 'i'), (a, 'b'), (thunk_va, 'i'), (b_, 'b'), (thunk_va, 'i')):
                    k = enc.find(struct.pack('<I', v), cur)
                    assert k >= 0, hex(v); relocs.append((o + k, kind)); cur = k + 4
                out += b'\xf0\x00' + enc
            elif pc[0] == 'node':
                (n, dd), a, b_ = pc[1:]
                p0 = len(out)
                out += struct.pack('<BB6h', 0x06, 0, n[0], dd[0], n[1], dd[1], n[2], dd[2])
                out += struct.pack('<hh', L.get(a, 0) - (p0 + 16), L.get(b_, 0) - (p0 + 18))
        if newL == L: break
        L = newL
    else:
        sys.exit('layout did not settle')
    blk = bytearray(out)
    for r, kind in relocs:
        if kind == 'i': struct.pack_into('<I', blk, r, struct.unpack_from('<I', blk, r)[0] + len(blk))
    relocs = sorted({r for r, k in relocs})
    for r in relocs:
        v = struct.unpack_from('<I', blk, r)[0]
        assert 0x1000 <= v < 0x1000 + len(c) + len(blk), hex(v)
    # ---- stock patches: F0 gotos (13 bytes) with their two relocations
    extra_abs = []
    def f0_goto(at, va):
        c[at:at + 13] = b'\xf0\x00\x68' + struct.pack('<I', va) + b'\x68' + struct.pack('<I', thunk_va + len(blk)) + b'\xc3'
        extra_abs.extend([at + 3, at + 8])
    for side, at in FACES.items(): f0_goto(at, base_va + L['SEL' + side])
    f0_goto(TR0, base_va + L['WRAP'])
    dist = TR0 - (ROOT + 4); struct.pack_into('<h', c, ROOT + 2, dist)
    # ---- insert
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs, extra_abs=extra_abs)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print('bay block', len(blk), 'relocs', len(relocs) + len(extra_abs), '_PLbayOpen thunk', hex(bay_va + len(blk)),
          'wrote', dst, len(out))


if __name__ == '__main__':
    main()
