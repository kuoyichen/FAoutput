#!/usr/bin/env python3
"""F15E_1 look: Kuoyi's F-15 (F15.SH pipeline, s2 stage = after renorm, before stores) -> F-15E two-seater, E paint.

Both SHs come from the same factory mesh; the stock F15E.SH body colour is face colour 157 (the PIC is mostly 0xFF with
panel lines), the F-15 uses 151 / 149.  So the E paint here is:
  1. every face colour 151 / 149 -> 157 (all LODs)
  2. panel-line texels 156 -> 160 (the E's line colour) inside the UV polygons of the body faces only
Two-seat cockpit, in place (no new faces, UVs only; the F-15's rear avionics bay sits where the E's back seat is):
  3. rear bay floor 0x296d -> the front cockpit tub texture (0x2890's map shifted 16 back)
  4. rear bay profile billboards 0x2aa5 / 0x2ac0 -> the front pilot picture (0x2a5f's map shifted 16 back); these faces
     have u8 UVs, so the picture's rows 233..258 are squeezed into 233..255
  5. bay roof 0x2b56 / 0x2b70 / 0x2b8e / 0x2ba8 -> an empty (0xFF, unused) PIC spot = clear rear canopy
usage: f15e_look.py IN.SH IN.PIC OUT.SH OUT.PIC   (IN = build.sh s2.SH, _F15.PIC)
"""
import json, os, struct, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

H = os.path.dirname(os.path.abspath(__file__))
CODE = 0x400
FLOOR_R, FLOOR_F = 0x296d, 0x2890
BAY = (0x2aa5, 0x2ac0)
PILOT = 0x2a5f
ROOF = (0x2b56, 0x2b70, 0x2b8e, 0x2ba8)
SHIFT = 16                       # rear seat = front seat 16 units back
CLEAR = (130, 2)                 # 0xFF texels no face uses (checked below)
BODY_COLS = {151: int(os.environ.get('F15E_BODY', '157')), 149: int(os.environ.get('F15E_BODY', '157'))}   # F15E_BODY: F-15EX lighter grey
LINE_OLD, LINE_NEW = 156, 160


def faces(sh):
    t = tempfile.mktemp(suffix='.json')
    subprocess.run(['node', os.path.join(H, '..', 'f15', 'fexp.cjs'), sh, t], check=True)
    F = json.load(open(t)); os.unlink(t)
    return {f['o']: f for f in F}, F


def read_pic(b):
    w, h = struct.unpack_from('<II', b, 2); rt = struct.unpack_from('<I', b, 0x22)[0]
    return w, h, [struct.unpack_from('<I', b, rt + 4*r)[0] for r in range(h)]


def affine(src_pts, src_uv):
    """least squares (fwd, up) -> (u, v)"""
    A = np.array([[p[1], p[2], 1] for p in src_pts], float)
    return np.linalg.lstsq(A, np.array(src_uv, float), rcond=None)[0]


def main(src, psrc, dst, pdst):
    d = bytearray(open(src, 'rb').read())
    pb = bytearray(open(psrc, 'rb').read()); W, Hh, rows = read_pic(pb)
    M, F = faces(src)

    def set_uv(o, uvs):
        f = M[o]; assert f['fl'] & 0x100, hex(o)       # u8 UVs
        for k, (u, v) in enumerate(uvs):
            u, v = int(round(u)), int(round(v)); assert 0 <= u < 256 and 0 <= v < 256, (hex(o), u, v)
            d[CODE + f['uvAt'] + 2*k:CODE + f['uvAt'] + 2*k + 2] = bytes((u, v))

    # 3. rear floor
    # (x, fwd) -> uv: the floor is flat, so (fwd, up) was degenerate across x and smeared one texel row that is
    # mostly 0xFF = see-through floor behind the back seat (Kuoyi 2026-12-24, F15E_7)
    A = np.array([[p[0], p[1], 1] for p in M[FLOOR_F]['P']], float)
    T = np.linalg.lstsq(A, np.array(M[FLOOR_F]['uv'], float), rcond=None)[0]
    set_uv(FLOOR_R, [np.array([p[0], p[1] + SHIFT, 1]) @ T for p in M[FLOOR_R]['P']])
    # 4. back-seat pilot
    T = affine(M[PILOT]['P'], M[PILOT]['uv'])
    v0, v1 = min(v for u, v in M[PILOT]['uv']), max(v for u, v in M[PILOT]['uv'])
    for o in BAY:
        uv = [np.array([p[1] + SHIFT, p[2], 1]) @ T for p in M[o]['P']]
        vm = max(v1, max(v for u, v in uv))
        set_uv(o, [(u, v0 + (v - v0) * (255 - v0) / (vm - v0)) for u, v in uv])
    # 5. clear roof: check the spot is 0xFF and outside every face's UV polygon
    used = Image.new('L', (W, Hh), 0); dr = ImageDraw.Draw(used)
    for f in F:
        if f['uv'] and f['o'] not in ROOF: dr.polygon([tuple(p) for p in f['uv']], fill=255, outline=255)
    used = np.array(used) > 0
    cu, cv = CLEAR
    for u in range(cu - 2, cu + 5):
        for v in range(cv - 2, cv + 5):
            assert pb[rows[Hh-1-v] + u] == 0xFF and not used[v, u], (u, v)
    for o in ROOF:
        set_uv(o, [(cu + (k % 2) * 2, cv + (k // 2) * 2) for k in range(M[o]['n'] if 'n' in M[o] else len(M[o]['uv']))])
    # 1. colours
    n = 0
    for f in F:
        if f['col'] in BODY_COLS:
            assert d[CODE + f['o']] == 0xFC
            d[CODE + f['o'] + 3] = BODY_COLS[f['col']]; n += 1
    # 1b. Gouraud faces take their colour from the F6 vertex records after each 82 block (F6, u16 vertex, colour, 3 x i8 normal)
    t = tempfile.mktemp(suffix='.json')
    subprocess.run(['node', os.path.join(H, '..', 'f15', 'vexp.cjs'), src, t], check=True)
    bufs = json.load(open(t))['bufs']; os.unlink(t)
    n6 = 0
    for b in {(b['o'], b['n']) for b in bufs}:
        q = CODE + b[0] + 6 + 6 * b[1]
        assert d[CODE + b[0]] == 0x82
        while d[q] == 0xF6:
            if d[q + 3] in BODY_COLS: d[q + 3] = BODY_COLS[d[q + 3]]; n6 += 1
            q += 7
    # 2. panel lines inside body-face UV polygons (not inside any other face's polygon)
    body = Image.new('L', (W, Hh), 0); other = Image.new('L', (W, Hh), 0)
    for f in F:
        if not f['uv']: continue
        (ImageDraw.Draw(body) if f['col'] in (151, 149, 157) else ImageDraw.Draw(other)).polygon(
            [tuple(p) for p in f['uv']], fill=255, outline=255)
    body, other = np.array(body) > 0, np.array(other) > 0
    nl = 0
    for v in range(Hh):
        r = rows[Hh-1-v]
        for u in range(W):
            if body[v, u] and not other[v, u] and pb[r + u] == LINE_OLD:
                pb[r + u] = LINE_NEW; nl += 1
    open(dst, 'wb').write(d); open(pdst, 'wb').write(pb)
    print(f'{dst}: {n} faces + {n6} F6 vertex colours 151/149 -> 157, back seat (floor, pilot, clear roof); {pdst}: {nl} line texels {LINE_OLD} -> {LINE_NEW}')


if __name__ == '__main__':
    main(*sys.argv[1:5])
