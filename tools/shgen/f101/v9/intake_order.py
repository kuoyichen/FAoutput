#!/usr/bin/env python3
"""F101A_9: intake black drawn through the fuselage (Kuoyi 2026-12-25 23:41 "進氣道黑色面穿越機身").
The intake mouth blocks of v4/v5 (grey hexagon + hole patch + inset black 5-gon, called from the old hexagon records)
sit in a BSP leaf drawn after the forward fuselage, so from above/right the FAR intake's black painted over the spine.
Now each intake block is its own leaf hung on the main root chain (as flame_order.py): node L, plane x = -9:
eye x <= -9 (eye on that intake's side) -> rest first, then the intake; else the intake first and the body over it.
Node R likewise (x = +9).  The old call sites become a no-op jump.
usage: intake_order.py IN.SH OUT.SH   (IN = F101A_7 = output of v7/build7.sh, root already hooked by flame_order)"""
import os, sys, struct
H0 = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H0, '../..')]
from sh_subdivide import pe_sections, insert_blocks, main_lod
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
SLOT = 800
def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read()); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']]); tail = bytes(c).find(SIG)
    # intake call sites: `12 00 rel` + `48 00 rel`, target block holds an 82 block at slot 800 before its 1E
    sites = {}
    for o in range(tail):
        if c[o] == 0x12 and c[o + 1] == 0 and c[o + 4] == 0x48 and c[o + 5] == 0:
            t = o + 4 + struct.unpack_from('<h', c, o + 2)[0]
            if not 0 <= t < len(c): continue
            k = bytes(c).find(b'\x82\x00\x05\x00' + struct.pack('<H', SLOT * 8), t, t + 200)
            if k < 0: continue
            x = struct.unpack_from('<h', c, k + 6)[0]; side = 'R' if x > 0 else 'L'
            assert side not in sites; sites[side] = (o, t)
    assert set(sites) == {'L', 'R'}, sites
    L0, n0, _, e = main_lod(c)[0]; ROOT = e
    while c[ROOT] == 0xF6: ROOT += 7
    assert c[ROOT:ROOT + 2] == b'\x12\x00' and c[ROOT + 4] == 0x38           # root hooked by flame_order
    N1 = ROOT + 4 + struct.unpack_from('<h', c, ROOT + 2)[0]; assert c[N1] == 0x06
    PLANE = {'L': ((-16384, 0, 0), (9, 0, 0)), 'R': ((16384, 0, 0), (-9, 0, 0))}
    blk = bytearray(); at = {'I1': tail, 'I2': tail + 20}
    def node(o, nrm, dd, a, b):
        return struct.pack('<BB6h', 0x06, 0, nrm[0], dd[0], nrm[1], dd[1], nrm[2], dd[2]) + struct.pack('<hh', a - (o + 16), b - (o + 18)) + b'\x00\x00'
    blk += node(at['I1'], *PLANE['L'], at['I2'], sites['L'][1])
    blk += node(at['I2'], *PLANE['R'], N1, sites['R'][1])
    room = nxt - code['va'] - len(c); assert len(blk) <= room, (len(blk), room)
    struct.pack_into('<h', c, ROOT + 2, at['I1'] - (ROOT + 4))
    for o, t in sites.values(): c[o:o + 4] = b'\x48\x00\x00\x00'            # old call -> jump to next op
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk)); assert len(out) < 65536
    open(dst, 'wb').write(out); print(f'{dst}: intake order nodes {len(blk)} B, file {len(out)} B')
if __name__ == '__main__': main()
