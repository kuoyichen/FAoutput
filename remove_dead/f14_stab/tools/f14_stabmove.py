#!/usr/bin/env python3
"""F-14 all-moving horizontal tails (Kuoyi 2026-12-01), the F-22 method (f22_stabmove F22_28) on F14.SH.

Main LOD stabilators: right = 6-gon pair (verts 317 179 318 319 320 321, up -1), left = 6-gon pair
(343 344 221 345 346 347).  Each side becomes a C4 part about a spanwise axis (x 0, up PIVOT_UP, fwd PIVOT_FWD):
the first face is hooked (F0 -> x86 writes the C4 pitch -> C4 -> jump back), the second is skipped (38).
Player: pitch stick dword 0x5451EC (+256 pull = 25 deg TE up) + differential roll stick 0x5451E8 (+ = right,
the side rolled to goes TE up, half travel); AI: from the G (obj+0x19B).  LODs 2/3 keep fixed tails.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'shgen'))
import f22_cs
f22_cs.HEADER = bytes.fromhex('e60047 00fb00'.replace(' ', ''))   # F14's C4 range header (stock gear parts)
import f22_stabmove_x86 as X
import f14_smoke_x86 as SX
import f14_ai_x86 as AI

PIVOT_UP, PIVOT_FWD = -1, -48
SLOT = 700
N = 371
R_SET, L_SET = {317, 179, 318, 319, 320, 321}, {343, 344, 221, 345, 346, 347}


def stabmove(d, log=print, smoke=False, ai=False, nosmoke=False):
    P = f22_cs.Patch(d); c, va = P.c, P.va
    assert c[0x80] == 0x82 and struct.unpack_from('<H', c, 0x82)[0] == N
    V = {i: struct.unpack_from('<hhh', c, 0x86 + 6 * i) for i in range(N)}
    lo = 0x86 + 6 * N
    hi = P.tail                    # whole CODE: liveries (F14B) moved the stab faces out of the main LOD behind 38 detours
    to_local = lambda p: (p[0], p[1] - PIVOT_FWD, p[2] - PIVOT_UP)
    if ai:                                         # RS3: per-object bank-rate state (f14_ai_x86)
        tb = P.data(4 * AI.TABLE)
    for side, S in (('R', R_SET), ('L', L_SET)):
        regs = f22_cs.regions(c, va, lo, hi, lambda f, S=S: set(f['idx']) == S)
        nf = sum(k == 'face' for r in regs for k, _ in r[1])
        assert nf == 2 and len(regs) == 2, (side, nf, [hex(r[0]) for r in regs])
        main = regs[0]
        items = main[1] + [it for r in regs[1:] for it in r[1]]
        part, top = f22_cs.part_bytes(c, V, items, SLOT, to_local, lambda n: n)
        if ai:
            fn = (lambda ks, a, c4, tk: AI.x86_right(ks, a, c4, tk, va, va + tb, with_smoke=not nosmoke)) if side == 'R' else AI.x86_left
        else:
            fn = (lambda ks, a, c4, tk: SX.x86(ks, a, c4, tk, va)) if smoke and side == 'R' else (lambda ks, a, c4, tk, side=side: X.x86(ks, a, c4, tk, side))
        at, _ = P.block(fn, (0, PIVOT_UP, PIVOT_FWD), (0, 0, 0), main[2], part=part)
        P.hook(main, at)
        for r in regs[1:]: P.skip(r)
        log(f'stabmove {side}: regions {[hex(r[0]) for r in regs]} (hook {hex(main[0])}), slots {SLOT}..{top - 1}')
    return P.build()


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    out = stabmove(open(src, 'rb').read(), smoke='--smoke' in sys.argv, ai='--ai' in sys.argv, nosmoke='--nosmoke' in sys.argv)
    assert len(out) < 65536 or '--big' in sys.argv, len(out)   # --big: an oversize intermediate, compacted again afterwards
    open(dst, 'wb').write(out); print('wrote', dst, len(out))
