#!/usr/bin/env python3
"""S-3 weapons bay (Kuoyi 2026-12-28 "還要有彈艙可開"), the B-17 method (tools/shgen/b17/b17_bay.py):
two bays side by side (the real S-3 split bay with the keel beam between), in the belly between fwd B0..B1, each
the sloped belly panel from the keel strip (x +-2, up -16) to x +-6 (up -14).  No C4: two static poses picked by
FA's _PLbayOpen (static-at-rest rule):
  * the stock panels 0x1927 (R) / 0x23b0 (L) (fwd 6..42) become 13-byte F0 gotos to a selector:
    closed = the stock face; open = the panel skin in front of / behind the bay + the cavity (roof at up -10,
    inner wall x +-2, outer wall x +-6, front/rear bulkheads) + the bay station's store (s3_stores slot L3 / R4,
    drawn by its f18_stores leaf: only what the station holds).
  * the doors (hinged at the outer edge x +-6 up -14, hanging straight down to up -18, skin outside / grey inside)
    are drawn around the body call (s3_body.json body12) ordered by the belly panel planes: eye below/outside the
    panel plane -> aircraft then door, else door first.
_PLbayOpen is added to the main.dll imports.  Vertex slots BAY_SLOT.. (free: model 0..761, store parts 770..841).
usage: s3_bay.py IN.SH OUT.SH   (needs s3_body.json, s3_stores.json next to IN.SH)"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [HERE, SG, os.path.join(SG, 'f35'), os.path.join(SG, 'b17')]
from sh_subdivide import pe_sections, insert_blocks, parse_face
from f18g_growler import grow_vas
from f14_nose import face_bytes
from f35_imports import add_imports
from b17_ctl import ks_asm
import f18_stores as S

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
FACES = {'R': 0x1927, 'L': 0x23b0}         # belly panels keel (x +-2, up -16) .. (x +-6, up -14), fwd 6 .. 42
B0, B1 = 10, 36                            # bay fwd range
KX, KU, OX, OU = 2, -16, 6, -14            # keel edge / outer (hinge) edge
ROOF_U = -10
DOOR_X, DOOR_U = 7, -18                    # door bottom edge
BAY_SLOT = 850
ROOF, BULK, DOOR_IN = 0x9D, 0x9C, 0x9B
FL_FLAT = 0x461
STORE = {'R': 'R3', 'L': 'L3'}   # v11: both bay stores on station 3 (Kuoyi's PT)
DRAW_STORES = False              # v12 Kuoyi: "在彈艙中的魚雷不用畫出來 只要開彈倉就好" (doors + bay only)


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
    wd = os.path.dirname(os.path.abspath(src))
    b12 = json.load(open(os.path.join(wd, 's3_body.json')))['body12']
    leaf = json.load(open(os.path.join(wd, 's3_stores.json')))
    d0 = open(src, 'rb').read()
    d, th = add_imports(d0, ['_PLbayOpen'])
    d = bytearray(d)
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    assert th['_PLbayOpen'] > tail
    bay_va = 0x1000 + th['_PLbayOpen']
    thunk = S.find_thunk(c, tail); thunk_va = 0x1000 + thunk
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

    F = {}
    for side, at in FACES.items():
        f = parse_face(c, at); assert len(f['idx']) == 4 and f['end'] - at >= 13, hex(at)
        clean(at, 13); F[side] = f
    assert c[b12] == 0x12
    BT = b12 + 4 + struct.unpack_from('<h', c, b12 + 2)[0]

    P = []; slot = BAY_SLOT
    def goto(lab): P.append(('goto', lab))
    for side in ('R', 'L'):
        s = 1 if side == 'R' else -1; f = F[side]
        K = [(s * KX, B0, KU), (s * KX, B1, KU)]
        O = [(s * OX, B0, OU), (s * OX, B1, OU)]
        RK = [(s * KX, B0, ROOF_U), (s * KX, B1, ROOF_U)]
        RO = [(s * OX, B0, ROOF_U), (s * OX, B1, ROOF_U)]
        D = [(s * DOOR_X, B0, DOOR_U), (s * DOOR_X, B1, DOOR_U)]
        P.append(('lab', 'SEL' + side)); P.append(('sel', 'OPEN' + side, 'CLOSED' + side))
        P.append(('lab', 'CLOSED' + side)); P.append(('bc', bytes(c[f['o']:f['end']]))); goto(f['end'])
        names = ['K0', 'K1', 'O0', 'O1', 'RK0', 'RK1', 'RO0', 'RO1']
        pts = K + O + RK + RO
        ids = {k: slot + i for i, k in enumerate(names)}; pos = dict(zip(names, pts))
        # stock corners: front (fwd 42) / rear (fwd 6), keel / outer
        nmain = None
        sv = {}
        for i, q in zip(f['idx'], f.get('pts') or []): pass
        b = load(slot, pts)
        def fc(fl, col, nm, want, uvs=None):
            return face(fl, col, [ids[n] for n in nm], [pos[n] for n in nm], uvs, want)
        b += fc(FL_FLAT, ROOF, ['RK0', 'RO0', 'RO1', 'RK1'], (0, -1, 0))
        b += fc(FL_FLAT, BULK, ['K0', 'RK0', 'RK1', 'K1'], (s, 0, 0))          # keel-side wall faces outward
        b += fc(FL_FLAT, BULK, ['O0', 'O1', 'RO1', 'RO0'], (-s, 0, 0))         # outer wall faces inward
        b += fc(FL_FLAT, BULK, ['K1', 'O1', 'RO1', 'RK1'], (0, 0, -1))         # front bulkhead faces aft
        b += fc(FL_FLAT, BULK, ['K0', 'O0', 'RO0', 'RK0'], (0, 0, 1))          # rear bulkhead faces forward
        # skin strips fwd B1..42 and 6..B0 (stock flags / colour, untextured flat copy of the panel colour)
        sk = [(s * KX, 42, KU), (s * OX, 42, OU), (s * KX, 6, KU), (s * OX, 6, OU)]
        sn = ['SK42', 'SO42', 'SK6', 'SO6']
        b2 = load(slot + 8, sk); ids.update({k: slot + 8 + i for i, k in enumerate(sn)}); pos.update(dict(zip(sn, sk)))
        out = (s * 1, -2, 0)
        b += b2
        b += fc(FL_FLAT, f['col'], ['SK42', 'SO42', 'O1', 'K1'], out)
        b += fc(FL_FLAT, f['col'], ['K0', 'O0', 'SO6', 'SK6'], out)
        P.append(('lab', 'OPEN' + side)); P.append(('bc', b))
        if DRAW_STORES: P.append(('call', leaf[STORE[side]]))
        goto(f['end'])
        dp = O + D
        dn = ['O0', 'O1', 'D0', 'D1']
        b = load(slot, dp); ids = {k: slot + i for i, k in enumerate(dn)}; pos = dict(zip(dn, dp))
        nm = ['O0', 'O1', 'D1', 'D0']
        b += fc(FL_FLAT, f['col'], nm, (s, 0, 0))
        b += fc(FL_FLAT, DOOR_IN, nm, (-s, 0, 0))
        P.append(('lab', 'DOOR' + side)); P.append(('bc', b + b'\x1e'))
        P.append(('lab', 'DSEL' + side)); P.append(('sel', 'DOOR' + side, 'EMPTY'))
    P.append(('lab', 'EMPTY')); P.append(('bc', b'\x1e'))
    def plane(s):                          # belly panel plane, normal outward (down / outboard)
        n = (s * (KU - OU) * -1, -(OX - KX), 0)          # perpendicular to (OX-KX, OU-KU) = (4, 2) -> (2, -4)
        n = (s * 2, -4, 0)
        L = math.sqrt(sum(k * k for k in n)); n = tuple(int(round(k * 32000 / L)) for k in n)
        return n, (-s * KX, -KU, 0)
    P.append(('lab', 'WRAP')); P.append(('node', plane(-1), 'X', 'DSELL')); P.append(('bc', b'\x1e'))
    P.append(('lab', 'X')); P.append(('node', plane(1), 'GW', 'DSELR')); P.append(('bc', b'\x1e'))
    P.append(('lab', 'GW')); P.append(('jmp', BT))

    base_va = 0x1000 + tail
    L = {}
    for it in range(8):
        out = bytearray(); relocs = []; newL = {}
        def va_of(x): return base_va + L.get(x, 0) if isinstance(x, str) else 0x1000 + x
        for pc in P:
            va = base_va + len(out)
            if pc[0] == 'lab': newL[pc[1]] = len(out)
            elif pc[0] == 'bc': out += pc[1]
            elif pc[0] == 'call':
                o = tail + len(out); out += b'\x12\x00' + struct.pack('<h', pc[1] - (o + 4))
            elif pc[0] == 'jmp':
                o = tail + len(out); out += b'\x38' + struct.pack('<h', pc[1] - (o + 3))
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
            if len(out) % 2 and pc[0] in ('bc',) and False: out += b'\x00'
        if newL == L: break
        L = newL
    else:
        sys.exit('layout did not settle')
    blk = bytearray(out)
    for r, kind in relocs:
        if kind == 'i': struct.pack_into('<I', blk, r, struct.unpack_from('<I', blk, r)[0] + len(blk))
    relocs = sorted({r for r, k in relocs})
    extra_abs = []
    def f0_goto(at, va):
        c[at:at + 13] = b'\xf0\x00\x68' + struct.pack('<I', va) + b'\x68' + struct.pack('<I', thunk_va + len(blk)) + b'\xc3'
        extra_abs.extend([at + 3, at + 8])
    for side, at in FACES.items(): f0_goto(at, base_va + L['SEL' + side])
    struct.pack_into('<h', c, b12 + 2, tail + L['WRAP'] - (b12 + 4))
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs, extra_abs=extra_abs)
    assert len(out) <= 65024, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: bay block {len(blk)} B, relocs {len(relocs) + len(extra_abs)}, {len(out)} B')


if __name__ == '__main__':
    main()
