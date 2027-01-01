#!/usr/bin/env python3
"""B17_21 = B17_20 + draw-order fix between the inner (stock) and the outer (a47_4eng) engine nacelles
(Kuoyi 2026-12-10: "新引擎有穿透問題").

a47_4eng draws the middle part M of each outer nacelle (between the wing surface planes) BEFORE the stock wing
sub-tree, which also holds the inner nacelle.  Seen from outboard the inner nacelle was therefore painted over the
nearer outer one.  Fix, per side and per LOD (main + medium):
  * M is clipped by the vertical wing leading-edge plane into M_front (ahead of the LE) and M_rest (inside / behind
    the wing).  Cut vertices are loaded by a new 82 (free slots 657..).
  * the old "M faces ; 12 call wing ; 1E" sequence becomes
        06 wing leading-edge plane (default; NODE_N/NODE_P env pick another, e.g. x = 48): A = [goto TR], B = [goto TF]
        TR (new block):  82 cut verts, M_rest faces, goto BACK         BACK (in place): 12 call wing, 1E
        TF (new block):  M_front faces, 1E
    eye ahead of the LE: M_rest, wing (with the inner nacelle), M_front;  eye behind: M_front, M_rest, wing.
    (painter-vs-z-buffer error over 36 views: B17_20 25,030 px, x-plane 24,394, LE plane 23,009.)
Usage: python3 b17_nacfix.py B17_20.SH B17_21.SH
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from a47_4eng import parse_face, face_bytes

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
STOCK_F0 = 0x134d
BLOCKS = [0x4196, 0x48d5, 0x7252, 0x74fd]      # outer engine 82 loads: main R/L, medium R/L
LE = ((52, 3), (98, -25))                       # wing leading edge (|x|, f) at the outer nacelles
XSPLIT = 48
# ordering plane (right side; x mirrored on the left), normal (x, up, fwd) and a point on it (x, up, fwd)
NODE_N = tuple(float(v) for v in os.environ.get('NODE_N', '0.6087,0,1').split(','))
NODE_P = tuple(float(v) for v in os.environ.get('NODE_P', '66,0,-5.5').split(','))
SLOT0 = 657
h = lambda c, p: struct.unpack_from('<h', c, p)[0]


def le_side(x, f):
    (x0, f0), (x1, f1) = LE
    return f - (f0 + (abs(x) - x0) * (f1 - f0) / (x1 - x0))


def outer(c, blk):
    n, t = struct.unpack_from('<HH', c, blk + 2); slot = t // 8
    V = {slot + k: struct.unpack_from('<3h', c, blk + 6 + 6 * k) for k in range(n)}
    p = blk + 6 + 6 * n
    while c[p] == 0xF6: p += 7
    if c[p] == 0x6C: p = p + 8 + h(c, p + 6)
    assert c[p] == 0x06, hex(p)
    n1B = p + 18 + h(c, p + 16)
    assert c[n1B] == 0x06, hex(n1B)
    n2A = n1B + 16 + h(c, n1B + 14)
    q = n2A; M = []
    while c[q] == 0xFC: f = parse_face(c, q); M.append(f); q = f['end']
    assert c[q] == 0x12 and c[q + 1] == 0 and c[q + 4] == 0x1E, hex(q)
    return dict(V=V, n2A=n2A, M=M, call=q + 4 + h(c, q + 2), end=q + 5)


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG)
    thunk_va = struct.unpack_from('<I', c, STOCK_F0 + 0x12)[0]
    VA = lambda off: 0x1000 + off
    slot = SLOT0
    blk = bytearray(); in_rel = []; patches = []      # in_rel: offsets of VA dwords inside blk
    gotos = []                                          # (where, 'blk'|'abs', target, is_in_blk)

    def goto(buf_is_blk, at, target_va):
        b = b'\xf0\x00\x68' + struct.pack('<I', target_va) + b'\x68' + b'\0\0\0\0' + b'\xc3'
        return b, (at + 3, at + 8)

    for b0 in BLOCKS:
        r = outer(c, b0); V = r['V']
        sx = 1 if sum(v[0] for v in V.values()) > 0 else -1
        cuts = {}; cut_v = []
        front, rest = [], []
        for f in r['M']:
            P = [(i, V[i], f['uv'][k] if f['uv'] else None) for k, i in enumerate(f['idx'])]
            s = [le_side(p[1][0], p[1][1]) for p in P]
            if all(v >= 0 for v in s): front.append(f); continue
            if all(v <= 0 for v in s): rest.append(f); continue
            out = {True: [], False: []}
            for k in range(len(P)):
                a_, b_ = P[k], P[(k + 1) % len(P)]; sa, sb = s[k], s[(k + 1) % len(P)]
                for side in (True, False):
                    if sa == 0 or (sa > 0) == side: out[side].append((a_[0], a_[2]))
                if (sa > 0 > sb) or (sa < 0 < sb):
                    key = tuple(sorted((a_[0], b_[0])))
                    if key not in cuts:
                        t = sa / (sa - sb)
                        pos = tuple(int(round(a_[1][j] + t * (b_[1][j] - a_[1][j]))) for j in range(3))
                        cuts[key] = slot + len(cut_v); cut_v.append(pos)
                    t = sa / (sa - sb)
                    uv = tuple(a_[2][j] + t * (b_[2][j] - a_[2][j]) for j in range(2)) if a_[2] else None
                    for side in (True, False): out[side].append((cuts[key], uv))
            for side, lst in ((True, front), (False, rest)):
                q = []
                for e in out[side]:
                    if not q or q[-1][0] != e[0]: q.append(e)
                if len(q) > 1 and q[0][0] == q[-1][0]: q.pop()
                if len(set(e[0] for e in q)) >= 3:
                    lst.append(dict(f, idx=[e[0] for e in q], uv=[e[1] for e in q] if f['uv'] else None))
        print(hex(b0), 'side', sx, 'M', len(r['M']), '-> front', len(front), 'rest', len(rest), 'cut verts', len(cut_v),
              'slots', slot, slot + len(cut_v) - 1)
        # TR block
        tr = len(blk)
        blk += b'\x82\x00' + struct.pack('<HH', len(cut_v), slot * 8) + b''.join(struct.pack('<3h', *v) for v in cut_v)
        slot += len(cut_v)
        for f in rest: blk += face_bytes(f)
        # in-place layout at n2A
        p0 = r['n2A']
        lay = bytearray()
        nx, nu, nf = NODE_N; L_ = (nx * nx + nu * nu + nf * nf) ** 0.5
        nn = (int(round(sx * nx / L_ * 32000)), int(round(nu / L_ * 32000)), int(round(nf / L_ * 32000)))
        dd = tuple(int(round(v)) for v in (-sx * NODE_P[0], -NODE_P[1], -NODE_P[2]))
        lay += b'\x06\x00' + b''.join(struct.pack('<hh', nn[j], dd[j]) for j in range(3)) + b'\0\0\0\0'
        lay += b'\x1e'
        A = len(lay); lay += b'\0' * 13
        BACK = len(lay); lay += b'\x12\x00' + struct.pack('<h', r['call'] - (p0 + BACK + 4)) + b'\x1e'
        B = len(lay); lay += b'\0' * 13
        struct.pack_into('<h', lay, 14, A - 16); struct.pack_into('<h', lay, 16, B - 18)
        assert p0 + len(lay) <= r['end'], (len(lay), r['end'] - p0)
        # TR ends with goto BACK
        g = len(blk); blk += b'\xf0\x00\x68' + struct.pack('<I', VA(p0 + BACK)) + b'\x68' + b'\0\0\0\0' + b'\xc3'
        in_rel += [g + 3, g + 8]; gotos.append(g + 8)
        tf = len(blk)
        # TF may run before TR (eye behind the LE): load the cut vertices here too, else its faces read the
        # previous aircraft's slots (several B-17s = long streaks, 2026-12-10)
        blk += b'\x82\x00' + struct.pack('<HH', len(cut_v), (slot - len(cut_v)) * 8) + b''.join(struct.pack('<3h', *v) for v in cut_v)
        for f in front: blk += face_bytes(f)
        blk += b'\x1e'
        patches.append((p0, lay, A, B, tr, tf, r['end']))
    L = len(blk)
    for g in gotos: struct.pack_into('<I', blk, g, thunk_va + L)
    extra_abs = []
    for p0, lay, A, B, tr, tf, end in patches:
        for off, tgt in ((A, tr), (B, tf)):
            lay[off:off + 13] = b'\xf0\x00\x68' + struct.pack('<I', VA(tail + tgt)) + b'\x68' + struct.pack('<I', thunk_va + L) + b'\xc3'
            extra_abs += [p0 + off + 3, p0 + off + 8]
        c[p0:p0 + len(lay)] = lay
        c[p0 + len(lay):end] = b'\x1e' * (end - p0 - len(lay))
    # block VAs inside blk: the goto-BACK targets are before the cut, thunk = thunk_va + L (already final)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if L > room:
        grow = (L - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    o = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=in_rel, extra_abs=extra_abs)
    assert len(o) < 65536, len(o)
    open(dst, 'wb').write(o)
    print('block', L, 'wrote', dst, len(o))


if __name__ == '__main__':
    main()
