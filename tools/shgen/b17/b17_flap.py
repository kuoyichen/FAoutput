#!/usr/bin/env python3
"""B-17 split flaps (Kuoyi 2026-12-10): "B17 的 Flap 在較為內側，flap 放下時不改變主翼，只是放下一塊長條型板子";
the outer surface is the aileron and must not droop with the flaps.

Stock A47 flap logic (main LOD, per side): F0 at FSEL (_PLxxxFlap == 0 -> neutral outer surface = b17_ctl aileron
frames, else skip it) and F0 at LSEL (_PLxxxFlap == -1 -> `12` call of the stock LOWERED outer surface buffer LBUF).
  * FSEL: the `jne` is NOPed -> the aileron frames are always drawn (they keep following the roll).
  * LBUF (only reached through that call while the flaps are down): its first 13 bytes become an F0 long goto to a
    new block = 82 (own slots) + the split-flap plates + 1E (returns from the call).  So the stock lowered outer
    panel is gone and the plates sit where FA drew the lowered flap in the draw order.
Plate: inner wing x FX0..FX1 under the lower skin (ray cast on the wing faces), hinge CHORD ahead of the trailing
edge, dropped DEG; two-sided (one face each way), flat grey; split spanwise at the nacelles' x so it follows the skin.
Usage: python3 b17_flap.py in.SH out.SH
"""
import math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f14_nose import face_bytes
from b17_morph import walk

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
STOCK_F0 = 0x134d
SIDES = [  # (FSEL, LSEL, sign)
    (0x134d, 0x169d, +1), (0x242b, 0x2a5d, -1)]
TE = ((10, -48), (98, -37))          # inner-wing trailing edge (|x|, f)
FX = [11, 25, 37, 66, 95]            # plate span stations (|x|)
CHORD = 8.4
DEG = float(os.environ.get('FLAP_DEG', 45))
GREY = 0x97
FL = 0x261
SLOTS = (681, 886)                    # free vertex slots: right 681..690, left 886..895 (700.. = deck)


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG)
    thunk_va = struct.unpack_from('<I', c, STOCK_F0 + 0x12)[0]
    # wing lower skin by ray cast (main LOD faces)
    tris = []
    for p, r in walk(bytes(c), [0x80]).items():
        if r[0] != 'FC' or None in r[2] or len(r[2]) < 3: continue
        P = [np.array(struct.unpack_from('<3h', c, a + 6 + 6 * k), float) for a, k in r[2]]
        if max(abs(q[0]) for q in P) > 110 or min(abs(q[0]) for q in P) < 6: continue
        if min(q[1] for q in P) < -70 or max(q[1] for q in P) > 15: continue
        for k in range(1, len(P) - 1): tris.append((P[0], P[k], P[k + 1]))

    def low(x, fw):
        best = None
        for A, B, C in tris:
            M = np.array([[B[0] - A[0], C[0] - A[0]], [B[1] - A[1], C[1] - A[1]]])
            if abs(np.linalg.det(M)) < 1e-9: continue
            l1, l2 = np.linalg.solve(M, [x - A[0], fw - A[1]])
            if l1 < -1e-6 or l2 < -1e-6 or l1 + l2 > 1 + 1e-6: continue
            u = A[2] + l1 * (B[2] - A[2]) + l2 * (C[2] - A[2])
            best = u if best is None else min(best, u)
        return best

    def te_f(ax):
        (x0, f0), (x1, f1) = TE
        return f0 + (ax - x0) * (f1 - f0) / (x1 - x0)
    a = math.radians(DEG)
    blk = bytearray(); patches = []
    for (fsel, lsel, sx), slot in zip(SIDES, SLOTS):
        assert c[fsel + 10:fsel + 12] == b'\x75\x11', c[fsel:fsel + 24].hex()
        c[fsel + 10:fsel + 12] = b'\x90\x90'                     # always the neutral (aileron) branch
        at = lsel + 0x17; assert c[at:at + 2] == b'\x12\x00'
        lbuf = at + 4 + struct.unpack_from('<h', c, at + 2)[0]; assert c[lbuf] == 0x82
        H, T = [], []
        for ax in FX:
            fh = te_f(ax) + CHORD
            u = low(sx * ax, fh); assert u is not None, (ax, fh)
            u = math.floor(u)                                     # just under the skin
            H.append((sx * ax, round(fh), u))
            T.append((sx * ax, round(fh - CHORD * math.cos(a)), round(u - CHORD * math.sin(a))))
        V = H + T; n = len(FX)
        print('side', sx, 'hinge', H, 'te', T)
        b = bytearray(b'\x82\x00' + struct.pack('<HH', len(V), slot * 8) + b''.join(struct.pack('<3h', *v) for v in V))
        for k in range(n - 1):
            q = [k, k + 1, n + k + 1, n + k]
            Q = [np.array(V[i], float) for i in q]
            for qq in (q, q[::-1]):
                b += face_bytes(FL, GREY, [slot + i for i in qq], [V[i] for i in qq])
        b += b'\x1e'
        patches.append((lbuf, len(blk))); blk += b
    L = len(blk); extra_abs = []
    for lbuf, off in patches:
        c[lbuf:lbuf + 13] = b'\xf0\x00\x68' + struct.pack('<I', 0x1000 + tail + off) + b'\x68' + struct.pack('<I', thunk_va + L) + b'\xc3'
        extra_abs += [lbuf + 3, lbuf + 8]
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if L > room:
        grow = (L - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    o = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_abs=extra_abs)
    assert len(o) < 65536, len(o)
    open(dst, 'wb').write(o)
    print('flap block', L, 'wrote', dst, len(o))


if __name__ == '__main__':
    main()
