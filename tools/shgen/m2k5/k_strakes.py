#!/usr/bin/env python3
"""Mirage 2000 fixed intake strakes on Kuoyi's hand-tuned base (2026-12-31 "進氣口旁加上固定小翼"): one flat swept
plate per side on the upper outer intake (x 8, up 3), ahead of the wing root LE (7, 31, -3).  Each plate = own unit
(82 + two faces, flat colour, two-sided) hung around the BSP root under a slanted plane through the strake root edge
and the spine top: eye outside/above -> body first, then strake; else strake first (spine / intake cover it).
usage: python3 k_strakes.py IN.SH OUT.SH"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
for p in (HERE, SG, os.path.join(SG, 'f16')): sys.path.insert(0, p)
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
from f14_nose import face_bytes
from f16_canard import wind, SIG
from rootwrap import wrap, plane

COL = int(os.environ.get('STRAKE_COL', '146')); FL = 0x261
SLOT = int(os.environ.get('STRAKE_SLOT', '460'))
STRAKE = [(8, 35, 3), (8, 26, 3), (12, 27, 3), (12, 29, 3)]      # (x, fwd, up) root LE, root TE, tip TE, tip LE (M2K5_3)
if os.environ.get('STRAKE_K8', '1') == '1':                        # Kuoyi M2K5_8 (src/M2K5_kuoyi8.SH): tip x 10, tip LE 32
    STRAKE = [(8, 35, 3), (8, 26, 3), (10, 27, 3), (10, 32, 3)]


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x300:
        d = bytearray(grow_vas(d, 0x1000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG); assert tail > 0
    units = []
    for k, sd in enumerate((1, -1)):
        P = [(sd * x, f, u) for x, f, u in STRAKE]; slot = SLOT + 4 * k
        g = bytearray(struct.pack('<BBHH', 0x82, 0, 4, slot * 8))
        for q in P: g += struct.pack('<3h', *q)
        for out in ((0, 1, 0), (0, -1, 0)):
            W = wind(P, out); g += face_bytes(FL, COL, [slot + P.index(q) for q in W], W)
        g += b'\x1e\x00'
        n, dd = plane((sd * 6, 8, 0), (sd * 8, 3, 0))
        units.append((bytes(g), n, dd))
    cc, blk = wrap(c, tail, units)
    assert len(blk) <= nxt - code['va'] - len(c)
    out = shrink_reloc(insert_blocks(d, pe, secs, code, cc, tail, bytes(blk), extra_relocs=[]))
    assert len(out) < 65536
    open(dst, 'wb').write(out); print(f'{dst}: strakes slots {SLOT}..{SLOT + 7}, block {len(blk)} B, file {len(out)} B')


if __name__ == '__main__':
    main()
