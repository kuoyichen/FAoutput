#!/usr/bin/env python3
"""F101A_7: USAF star-and-bar (1947 style, red stripe in the bars) on both nose sides, ahead of the intake like the real
F-101A (Kuoyi 2026-12-25 23:26 "在機鼻加上美軍軍徽" - his explicit ask, overrides the factory-insignia rule for this plane).
Decal method: the marking is painted at 4 px/unit into a free 57x29 PIC area (FF around it = transparent, colour-0 face);
a 14x7-unit quad on each nose side is drawn right after the nose-side face it sits on (that face's record is replaced by
`12 00` call + `48 00` jump; the called block = the face, an own 82 block, the decal, 1E).  Backface-culled with the side
normal.  Colours = ww2_insignia.us_star(era='1947').
usage: nose_star.py IN.SH faces.json IN.PIC OUT.SH OUT.PIC"""
import os, sys, json, struct, numpy as np
H0 = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H0, '../..'), os.path.join(H0, '../../ww2'), '/home/user/FAoutput/tools/shgen', '/home/user/FAoutput/tools/shgen/ww2']
from sh_subdivide import pe_sections, insert_blocks
from f18m import pic_load, pic_save
from ww2_insignia import us_star
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
SLOT = 820
F0, F1, UP0, UP1 = 49, 63, -4, 3          # decal box: fwd 49..63, up -4..3 (centre fwd 56, up -0.5)
PU, PV, PXU = 137, 220, 4                 # PIC area origin, px per unit -> 57 x 29 px
R = (F1 - F0) / (4 + 0.25) * 0.97         # blue disc radius: bars reach 2r, plus 1/8 r surround
HOOK = {1: [(7, 78, -2), (9, 31, -6), (10, 31, 3)], -1: [(-7, 78, -2), (-10, 31, 3), (-9, 31, -6)]}
FL = 0x064C                               # u16 idx, i8 plane pt, backface, textured, 16-bit UV, colour 0 (FF transparent)
def main():
    sh, fj, pic, osh, opic = sys.argv[1:6]
    faces = json.load(open(fj)); pb, offs, tex = pic_load(pic)
    W, Hh = (F1 - F0) * PXU + 1, (UP1 - UP0) * PXU + 1
    fc, uc = (F0 + F1) / 2, (UP0 + UP1) / 2
    area = tex[PV:PV + Hh, PU:PU + W]
    for v in range(Hh):
        for u in range(W):
            a = (u + 0.5) / PXU + F0 - fc; b = uc - ((v + 0.5) / PXU + UP0) + (UP0 + UP1 - 2 * uc) * 0
            b = (UP1 - (v + 0.5) / PXU) - uc
            col = us_star(a, b, R, '1947')
            area[v, u] = 255 if col is None else col
    d = bytearray(open(sh, 'rb').read()); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']]); tail = bytes(c).find(SIG)
    blk = bytearray()
    for sx, pts in HOOK.items():
        f = [g for g in faces if g['lod'] == 0 and g['buf'] == 0 and [tuple(p) for p in g['P']] == pts]
        assert len(f) == 1, (sx, len(f)); f = f[0]; o, e = f['o'], f['end']; assert e - o >= 8 and c[o] == 0xFC
        P = np.array(pts, float); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n)
        if n[0] * sx < 0: n = -n                                   # outward
        def x_on(fw, up): return (np.dot(n, P[0]) - n[1] * fw - n[2] * up) / n[0]
        corners = [(F0, UP1), (F1, UP1), (F1, UP0), (F0, UP0)]     # (fwd, up)
        V = [(int(np.ceil(x_on(fw, up) * sx + 0.25)) * sx, fw, up) for fw, up in corners]
        uvs = [(PU + (fw - F0) * PXU, PV + (UP1 - up) * PXU) for fw, up in corners]
        Q = np.array(V, float); m = np.zeros(3)
        for k in range(4): m += np.cross(Q[k], Q[(k + 1) % 4])
        order = [0, 1, 2, 3]
        if np.dot(-m, n) < 0: order = order[::-1]                 # sum Pk x Pk+1 points inward
        Nst = (n[0] * 32767, n[2] * 32767, n[1] * 32767)            # stored (x, up, fwd)
        ctr = Q.mean(0)
        at = tail + len(blk)
        blk += bytes(c[o:e])                                        # the nose-side face itself
        blk += struct.pack('<BBHH', 0x82, 0, 4, SLOT * 8) + b''.join(struct.pack('<3h', *v) for v in V)
        blk += b'\xfc' + struct.pack('<HH', FL, 0) + struct.pack('<3h', *(int(round(t)) for t in Nst))
        blk += struct.pack('<3b', int(round(ctr[0])), int(round(ctr[2])), int(round(ctr[1]))) + b'\x04'
        blk += struct.pack('<4H', *(SLOT + i for i in order)) + b''.join(struct.pack('<HH', *uvs[i]) for i in order)
        blk += b'\x1e'
        c[o:o + 4] = b'\x12\x00' + struct.pack('<h', at - (o + 4))
        c[o + 4:o + 8] = b'\x48\x00' + struct.pack('<h', e - (o + 8))
        print('side', sx, 'decal', V)
    room = nxt - code['va'] - len(c); assert len(blk) <= room, (len(blk), room)
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk)); assert len(out) < 65536
    open(osh, 'wb').write(out); pic_save(pb, offs, tex, opic)
    print(f'{osh}: nose star block {len(blk)} B, file {len(out)} B; r = {R:.2f}')
if __name__ == '__main__': main()
