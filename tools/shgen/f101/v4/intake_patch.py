#!/usr/bin/env python3
"""F101A_4: close the hole under each intake mouth and make the mouth one solid black block (Kuoyi 2026-12-25 20:56
"進氣口下方有破洞，用面補上，進氣口的黑色貼圖要延伸到進氣口下方，變成一整塊黑色，旁邊還是有灰色邊緣").
At fwd 31 the front face of each intake (col 158 hexagon, x 10..18) left an open pentagon down to the nose section
(x 9 / z -6 .. x 10 / z 3) after the intake top was lowered.  Each hexagon record is replaced by `12 00 rel` (call) +
`48 00 rel` (jump past the old record); the called block at the signature draws the hexagon + 2-3 triangles filling the
hole, all with the hexagon's flags/normal and UVs on the black swatch -> one black block; the grey lip faces stay.
usage: intake_patch.py IN.SH faces.json OUT.SH [swatch_u swatch_v]"""
import os, sys, json, struct
H0 = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H0, '../..'), '/home/user/FAoutput/tools/shgen']
from sh_subdivide import pe_sections, insert_blocks
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
# pentagon (x, up) at fwd 31, right side; split into 3 triangles with the hexagon's winding sense
# right side has an extra lip point x 13; left side goes straight to x 14 (quad)
HOLE = {1: ([(9, -6), (13, -4), (14, -4), (10, -2), (10, 3)], [(0, 1, 3), (1, 2, 3), (0, 3, 4)]),
        -1: ([(9, -6), (14, -4), (10, -2), (10, 3)], [(0, 1, 2), (0, 2, 3)])}
def area(pts): return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
def main():
    src, fj, dst = sys.argv[1:4]
    su, sv = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (132, 0)
    faces = json.load(open(fj))
    d = bytearray(open(src, 'rb').read()); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']]); tail = bytes(c).find(SIG)
    vid = {}
    for f in faces:
        if f['lod'] == 0 and f['buf'] == 0:
            for p, i in zip(f['P'], f['vids']): vid.setdefault(tuple(p), i)
    hexes = [f for f in faces if f['lod'] == 0 and f['col'] == 158 and len(f['P']) == 6 and all(p[1] == 31 for p in f['P'])]
    assert len(hexes) == 2, hexes
    blk = bytearray()
    for f in hexes:
        o, e = f['o'], f['end']; rec = bytes(c[o:e]); fl = struct.unpack_from('<H', rec, 1)[0]
        assert rec[0] == 0xFC and fl & 0x104 == 0x104 and fl & 0x200 and not fl & 0x400 and fl & 0x60
        hdr = bytearray(rec[:11])                                # FC fl col normal(3h)
        sx = 1 if f['P'][0][0] > 0 else -1
        hx = [(p[0], p[2]) for p in f['P']]; sgn = area(hx) > 0
        def face(pts):
            if (area(pts) > 0) != sgn: pts = pts[::-1]
            ids = [vid[(x, 31, z)] for x, z in pts]
            cx = round(sum(x for x, z in pts) / len(pts)); cz = round(sum(z for x, z in pts) / len(pts))
            r = hdr + struct.pack('<3b', cx, cz, 31) + bytes([len(pts)]) + bytes(ids)
            for k in range(len(pts)): r += bytes([su + 1 + (k in (1, 2)), sv + 1 + (k >= 2)])
            return r
        at = tail + len(blk)
        blk += face(hx)                                          # the mouth itself, now plain black
        PENT, TRIS = HOLE[sx]
        for t in TRIS: blk += face([(sx * PENT[i][0], PENT[i][1]) for i in t])
        blk += b'\x1e'
        c[o:o + 4] = b'\x12\x00' + struct.pack('<h', at - (o + 4))
        c[o + 4:o + 8] = b'\x48\x00' + struct.pack('<h', e - (o + 8))
        assert e - o >= 8
    room = nxt - code['va'] - len(c); assert len(blk) <= room, (len(blk), room)
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk)); assert len(out) < 65536
    open(dst, 'wb').write(out); print(f'{dst}: intake patch block {len(blk)} B, file {len(out)} B')
if __name__ == '__main__': main()
