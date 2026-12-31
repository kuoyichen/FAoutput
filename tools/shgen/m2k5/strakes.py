#!/usr/bin/env python3
"""Mirage 2000 fixed intake strakes (Kuoyi 2026-12-31 "加上兩片進氣道的固定小翼"): one small swept plate on the upper
outer side of each intake, ahead of the wing root. Static faces (no F0, no C4): each strake is a new BSP unit inserted
like f16_canard.py does it (parent node rewritten as `6E call` of a copy whose branch gets a new 06 node with the
strake on its + side), the unit = `82` (4 vertices, model coordinates) + outer/inner faces + `1E`.
usage: python3 strakes.py IN.SH OUT.SH"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
for p in (SG, os.path.join(SG, 'f16'), os.path.join(SG, 'f8'), os.path.join(SG, 'f15')): sys.path.insert(0, p)
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
from f14_nose import face_bytes
from f16_canard import place, best_plane, pts, wind, SIG

COL = int(os.environ.get('STRAKE_COL', '146'))
FL = 0x261
XSLOT = int(os.environ.get('STRAKE_SLOT', '400'))
# right strake (x, fwd, up): root on the intake's upper outer side, swept, flat
STRAKE = [(9.5, 33, 3), (9.5, 24, 3), (13, 25, 3), (13, 27, 3)]   # root LE, root TE, tip TE, tip LE


def strake(side):
    return [(side * x, f, u) for x, f, u in STRAKE]


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x400:
        d = bytearray(grow_vas(d, 0x1000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG); assert tail > 0
    units = []
    for k, side in enumerate((1, -1)):
        P = strake(side)
        Pi = [tuple(int(round(v)) for v in p) for p in P]
        up = (0, 1, 0); dn = (0, -1, 0)                 # normals (x, up, fwd)
        faces = [[Pi.index(q) for q in wind(Pi, up)], [Pi.index(q) for q in wind(Pi, dn)]]
        units.append((Pi, faces, XSLOT + 4 * k))
    blk = bytearray(); starts = []
    for Pi, faces, slot in units:
        starts.append(len(blk))
        g = bytearray(struct.pack('<BBHH', 0x82, 0, len(Pi), slot * 8))
        for p in Pi: g += struct.pack('<3h', *p)
        for f in faces: g += face_bytes(FL, COL, [slot + i for i in f], [Pi[i] for i in f])
        g += b'\x1e\x00'; blk += g
    cc = bytearray(c); plans = []
    for (Pi, faces, slot), hs in zip(units, starts):
        (p, op, side), items = place(c, Pi)
        bad, name, nn, dd = best_plane(Pi, pts(items))
        plans.append((p, op, side, nn, dd, hs, name, bad, len(pts(items))))
    assert len({q[0] for q in plans}) == len(plans), 'both strakes under the same node'
    nb = bytearray()
    for p, op, side, nn, dd, hs, name, bad, ng in plans:
        NL, fA, fB = {0x06: (18, 14, 16), 0x6C: (10, 6, 8)}.get(op, (14, 10, 12))
        tA = p + fA + 2 + struct.unpack_from('<h', c, p + fA)[0]
        tB = p + fB + 2 + struct.unpack_from('<h', c, p + fB)[0]
        base = len(blk) + len(nb)
        Pc = base; NN = Pc + NL + 1; TR1 = NN + 18 + 1; TR2 = TR1 + 7
        cp = bytearray(c[p:p + NL])
        old = tB if side == 'A' else tA
        branch = tA if side == 'A' else tB
        if side == 'A':
            struct.pack_into('<h', cp, fA, NN - (Pc + fA + 2)); struct.pack_into('<h', cp, fB, TR2 - (Pc + fB + 2))
        else:
            struct.pack_into('<h', cp, fA, TR2 - (Pc + fA + 2)); struct.pack_into('<h', cp, fB, NN - (Pc + fB + 2))
        nb += cp + b'\x1e'
        nb += struct.pack('<BB6h', 0x06, 0, nn[0], dd[0], nn[1], dd[1], nn[2], dd[2])
        nb += struct.pack('<hh', TR1 - (NN + 16), hs - (NN + 18)) + b'\x1e'
        nb += b'\x6e\x00' + struct.pack('<i', branch - (tail + TR1 + 6)) + b'\x1e'
        nb += b'\x6e\x00' + struct.pack('<i', old - (tail + TR2 + 6)) + b'\x1e'
        pat = b'\x6e\x00' + struct.pack('<i', (tail + Pc) - (p + 6)) + b'\x38' + struct.pack('<h', (p + NL) - (p + 9))
        cc[p:p + NL] = pat + b'\x00' * (NL - len(pat))
        print(f'  strake: parent {hex(p)} op {op:#x} side {side}, plane {name} ({bad} of {ng} branch points on its side)')
    blk2 = blk + nb
    room = nxt - code['va'] - len(c)
    assert len(blk2) <= room, (len(blk2), room)
    out = insert_blocks(d, pe, secs, code, cc, tail, bytes(blk2), extra_relocs=[])
    out = shrink_reloc(out)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: strake block {len(blk2)} B, file {len(out)} B')


if __name__ == '__main__':
    main()
