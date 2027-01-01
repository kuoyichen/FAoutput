#!/usr/bin/env python3
"""F14J / F14S / F14W: squadron badge only on the OUTER side of the fins (Kuoyi 2026-12-20).

Each fin is two 5-corner faces (one per side) that sample the same PIC rect (u179-239, v189-245), so the badge showed
on both sides.  The two INNER faces (normal toward the centreline) get their UVs moved by (+13, -128) to a free part
of the PIC (u192-252, v61-117, no face uses it) where a badge-free copy is painted:
  F14J / F14S: transparent (= the face colour, black 159) + the fin-tip cap (yellow 164 / gold 187), no skull / bolt
  F14W       : the factory F-14 fin (grey panel lines, from repo _F14.PIC) with F14W's own red tip cap
Same-length byte edits only (5 UV pairs per inner face); PIC size unchanged.
usage: python3 f14_fin_inner.py J|S|W SH_IN PIC_IN SH_OUT PIC_OUT
"""
import sys, struct, os
import numpy as np
from PIL import Image, ImageDraw
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
UV = [[226, 189], [212, 189], [179, 191], [220, 245], [239, 245]]
DU, DV = 13, -128
CODE_RO = 0x200
H, W = 467, 256


def pic_rows(b):
    ro, rs = struct.unpack('<II', b[0x22:0x2a]); offs = struct.unpack('<%dI' % H, b[ro:ro + rs]); return offs


def tex(b):                           # texture array t[v][u]; PIC rows are stored bottom-up (file row = 466 - v)
    offs = pic_rows(b)
    return np.array([list(b[offs[H - 1 - v]:offs[H - 1 - v] + W]) for v in range(H)], np.uint8)


def put(b, t):
    b = bytearray(b); offs = pic_rows(b)
    for v in range(H): b[offs[H - 1 - v]:offs[H - 1 - v] + W] = bytes(t[v])
    return bytes(b)


def inner_faces(sh):
    """5-corner faces whose 5 u8 UV pairs equal the fin rect (either winding) and whose corners all have x of the
    sign opposite to the normal -> found from the bytes: the UV run is unique per face."""
    pats = [bytes(sum(UV, [])), bytes(sum([[226, 189], [212, 189], [179, 191], [219, 244], [239, 245]], [])),
            bytes(sum([[239, 245], [219, 244], [179, 191], [212, 189], [226, 189]], [])),
            bytes(sum([[239, 245], [220, 245], [179, 191], [212, 189], [226, 189]], []))]
    at = [sh.find(p) for p in pats]
    assert all(a > 0 and sh.count(p) == 1 for a, p in zip(at, pats)), at
    # order in all three files: R-inner (n -x, x +14), L-outer, L-inner (n +x, x -14), R-outer  -> inner = 1st and 3rd
    return [at[0], at[2]]


def main():
    kind, shi, pici, sho, pico = sys.argv[1:6]
    sh = bytearray(open(shi, 'rb').read()); pic = open(pici, 'rb').read()
    for a in inner_faces(bytes(sh)):
        for k in range(5):
            sh[a + 2 * k] += DU; sh[a + 2 * k + 1] += DV
    t = tex(pic)
    # paint target region = fin polygon (moved) dilated by 1 texel
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([(u + DU, v + DV) for u, v in UV], fill=255, outline=255)
    M = np.array(m) > 0; Md = M.copy(); Md[1:] |= M[:-1]; Md[:-1] |= M[1:]; Md[:, 1:] |= M[:, :-1]; Md[:, :-1] |= M[:, 1:]
    src = np.roll(np.roll(t, DV, 0), DU, 1)           # src[v][u] = t[v - DV][u - DU]
    if kind in 'JS':
        cap = np.zeros_like(M); cap[241 + DV:246 + DV] = True
        capc = {'J': 164, 'S': 187}[kind]
        jt = tex(open(os.path.join(REPO, 'PIC', '_F14J.PIC'), 'rb').read())
        jsrc = np.roll(np.roll(jt, DV, 0), DU, 1)
        new = np.where(cap & (jsrc == 164), capc, 255).astype(np.uint8)
    else:
        ft = tex(open(os.path.join(REPO, 'PIC', '_F14.PIC'), 'rb').read())
        fsrc = np.roll(np.roll(ft, DV, 0), DU, 1)
        capm = np.zeros_like(M); capm[239 + DV:246 + DV] = True
        capm &= src == 161
        fred = np.zeros_like(M); fred[239 + DV:246 + DV] = True; fred &= fsrc != 255   # factory red tip -> W cap rule
        new = np.where(capm, 161, np.where(fred, 255, fsrc)).astype(np.uint8)
    t2 = t.copy(); t2[Md] = new[Md]
    open(sho, 'wb').write(sh); open(pico, 'wb').write(put(pic, t2))
    print('wrote', sho, pico)


if __name__ == '__main__':
    main()
