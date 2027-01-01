#!/usr/bin/env python3
"""Mirage 2000-5DI (ROCAF two-seater) = the single-seat M2K5 build with the F/A-18 two-seat cockpit of SH/F18.SH copied in
(Kuoyi 2027-01-02: "製作台灣幻象2000雙座型，雙座座艙由 F18.SH 取得"), the F-16D method (f16/f16d_cockpit.py).

F18.SH = src/F18_a7d1.SH (the file f16d_cockpit.py's face offsets belong to; SH/F18.SH has changed since).  Its 36 LOD 0
cockpit faces (windscreen, canopy glass + frames, rear glass, taper, decks, tub) and two-pilot picture (split into one
billboard pair per seat) are re-placed on the Mirage by F18PT below; the _F18.PIC blocks they use go into new rows
under the M2K5 picture (old v unchanged: the same _M2K5.PIC still serves M2K5.SH).
Mirage canopy line: windscreen base (fwd 67, up 3), bow (fwd 56, top 8), main glass to the frame at fwd 32 (top 10),
rear glass to fwd 26 (top 9), taper down onto the spine at (0, 18, 8).  Sill on the body's shoulder edge
(3,54,4) .. (4,44,5) .. (2,11,7).  Seats: helmets at fwd 47 (front) and 35 (rear, 1 higher).
Removed (skipped with `38`): the single-seat cockpit (36 glass / pilot faces + deck), the spine-top faces from the old
canopy frame (fwd 43) back to fwd 11, the two shoulder slivers above the new sill and the black rear bulkhead.
New spine patch behind the taper (fwd 26 -> 11), textured with the skin UVs of the stock spine faces it replaces.
Drawn (M2K5D_2): the block hangs around the LOD 0 root (rootwrap.py) under a plane through the sill leaning back over
the fin tip: eye above -> model + stores first, then the cockpit (stores no longer show through it); rear taper light blue.
usage: m2k_twoseat.py IN.SH IN.PIC OUT.SH OUT.PIC"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [SG, os.path.join(SG, 'f15'), os.path.join(SG, 'f16'), HERE]
import numpy as np
from sh_subdivide import insert_blocks
from f15_ctl import parse_face, plane_of
from f18_gear import shrink_reloc
from f18g_growler import grow_vas
from f16_twoseat import read_pic, write_pic
import f16d_cockpit as C
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
XSLOT = int(os.environ.get('M2KD_SLOT', '620'))
F18 = os.path.join(HERE, 'src', 'F18_a7d1.SH')

F18PT = {
    (-2, 76, 7): (-1, 67, 3), (0, 76, 7): (0, 67, 3), (2, 76, 7): (1, 67, 3),                 # windscreen base
    (-4, 63, 7): (-3, 54, 4), (4, 63, 7): (3, 54, 4), (0, 63, 7): (0, 54, 4),                 # bow: sill
    (-4, 63, 9): (-3, 55, 6), (4, 63, 9): (3, 55, 6),
    (-2, 63, 11): (-2, 56, 7), (2, 63, 11): (2, 56, 7),
    (0, 63, 12): (0, 56, 8), (0, 63, 13): (0, 56, 8),
    (-4, 34, 10): (-4, 32, 6), (4, 34, 10): (4, 32, 6), (0, 34, 10): (0, 32, 6),              # frame between the glasses
    (-4, 34, 15): (-4, 32, 8), (4, 34, 15): (4, 32, 8),
    (-2, 34, 17): (-2, 32, 10), (2, 34, 17): (2, 32, 10), (0, 34, 17): (0, 32, 10),
    (-3, 26, 10): (-3, 26, 6), (3, 26, 10): (3, 26, 6),                                       # end of the glass
    (-2, 26, 12): (-3, 26, 7), (3, 26, 12): (3, 26, 7),
    (-1, 26, 14): (-2, 26, 8), (2, 26, 14): (2, 26, 8),
    (0, 26, 15): (0, 26, 9),
    (0, 19, 11): (0, 18, 8),                                                                  # taper tip on the spine
}
SEATS = [(116, 175, 126, 366, 47.0, 8.0), (176, 220, 190, 369, 35.0, 9.0)]
TAPER_COL = int(os.environ.get('M2KD_TAPER', '78'))   # camo light blue texel (pale blue-grey of the ROCAF skin)
BOW = (56, 41)                      # mid glass picture: u 0 at fwd 56 .. frame bow (u 55) at fwd 41, between the seats


def sill_up(f): return float(np.interp(f, [18, 26, 32, 54, 67], [8, 6, 6, 4, 3]))
def top_up(f): return float(np.interp(f, [18, 26, 32, 56, 67], [8, 9, 10, 8, 3]))


# ---- Mirage faces to skip (point sets; LOD 0 main table)
def skip_face(f):
    P = [tuple(p) for p in f['P']]
    if f['col'] == 0 and f['fl'] in (0x76c, 0x74c) and all(abs(p[0]) <= 4 and 42 <= p[1] <= 67 and p[2] >= 3 for p in P):
        return 'cockpit'
    if f['col'] == 159 and len(P) == 6 and all(42 <= p[1] <= 67 and p[2] >= 3 for p in P): return 'deck'
    if f['col'] == 160 and all(p[1] in (42, 43, 44) and abs(p[0]) <= 4 for p in P): return 'bulkhead'
    if f['col'] == 148 and all(abs(p[0]) <= 4 and 11 <= p[1] <= 44 and p[2] >= 5 for p in P):
        lo = [p for p in P if p[1] <= 20]; hi = [p for p in P if p[1] >= 42]
        if lo and hi and not any(p == (4 * s, 44, 4) for s in (1, -1) for p in P):
            return 'spine'
    return None


def patch_faces():
    """spine behind the taper: (3,26,6) / tip (0,18,8) -> fwd 11 ring (2,11,7) (1,11,7) (0,11,7), both sides"""
    F = []
    for s in (1, -1):
        m = lambda p: (s * p[0], p[1], p[2])
        tri = [[(3, 26, 6), (0, 18, 8), (2, 11, 7)], [(0, 18, 8), (1, 11, 7), (2, 11, 7)],
               [(0, 18, 8), (0, 11, 7), (1, 11, 7)]]
        for t in tri:
            P = [m(p) for p in t]
            F.append(P if s > 0 else P[::-1])
    return F


def uv_from(stock, p):
    """skin UV of point p (x, fwd) from the stock spine face whose top projection holds it (affine, 3 points)"""
    best = None
    for P, UV in stock:
        A = np.array([[q[0], q[1], 1.0] for q in P[:3]])
        if abs(np.linalg.det(A)) < 1e-6: continue
        w = np.linalg.solve(A.T, np.array([p[0], p[1], 1.0]))
        # barycentric in the first triangle; score = how far outside
        out = -min(w.min(), 0)
        if best is None or out < best[0]: best = (out, w, UV)
    _, w, UV = best
    return tuple(float(sum(w[k] * UV[k][j] for k in range(3))) for j in range(2))


def main(src, psrc, dst, pdst):
    img0 = read_pic(open(psrc, 'rb').read()); img18 = read_pic(open(os.path.join(C.REPO, 'PIC', '_F18.PIC'), 'rb').read())
    img, place = C.pack(img0, img18)
    if C.GLARE: C.glare(img, place)
    # M2K5D_2 (Kuoyi: "座艙罩後面三角灰色立體形狀 塗成淺藍色"): the rear taper faces get one solid camo light-blue block
    H0 = img0.shape[0]; bu = bv = None
    for v in range(H0 + 2, img.shape[0] - 8):
        for u in range(0, img.shape[1] - 8):
            if (img[v:v + 8, u:u + 8] == 255).all(): bu, bv = u, v; break
        if bu is not None: break
    assert bu is not None, 'no free 8x8 block for the taper colour'
    img[bv:bv + 8, bu:bu + 8] = TAPER_COL
    taper_uv = [(bu + 2, bv + 2), (bu + 5, bv + 2), (bu + 5, bv + 5), (bu + 2, bv + 5)]
    assert img.shape[0] <= 1024, img.shape

    J18 = {f['o']: f for f in C.fexp(F18)}
    _, _, _, _, c18 = C.code_of(F18)
    pts = []
    def slot(p):
        p = tuple(int(round(v)) for v in p)
        if p not in pts: pts.append(p)
        return XSLOT + pts.index(p)
    centre = lambda f: (0.0, f, (sill_up(f) + top_up(f)) / 2 - 1)
    groups = {'in': [], 'floor': [], 'bb': [], 'out': []}

    def emit(fl, col, P, uv, ref_n, group):
        fl = (fl | 0x400 | 0x200) & ~0x100
        nrm, pt = plane_of(P, ref_n, True)
        b = bytearray(struct.pack('<BHH', 0xFC, fl, col))
        b += struct.pack('<3h', *[round(v) for v in nrm]) + struct.pack('<3b', *[round(v) for v in pt])
        b += bytes([len(P)]) + b''.join(struct.pack('<H', slot(p)) for p in P)
        if fl & 4: b += b''.join(struct.pack('<HH', round(u), round(v)) for u, v in uv)
        groups[group].append(bytes(b))

    for o in C.F18_FACES:
        f = J18[o]; f0 = parse_face(c18, o)
        P = [F18PT[tuple(p)] for p in f['P']]
        uv = f0['uv']
        if f0['fl'] & 4:
            b = C.block_of(uv); du, dv = place[b]
            if o in C.MID_GLASS:
                uv = [((BOW[0] - p[1]) * 55 / (BOW[0] - BOW[1]), v) for (u, v), p in zip(uv, P)]
            uv = [(u + du, v + dv) for u, v in uv]
            if f['col'] == 0 and all(p[1] <= 26 for p in P) and any(p[1] == 18 for p in P):   # rear taper
                uv = [taper_uv[k % 4] for k in range(len(P))]
        n18 = struct.unpack_from('<3h', c18, f0['pl'][0])
        if f['col'] == 0 and f0['fl'] & 4 and o not in (0x1562, 0x157a):
            cen = np.mean(P, axis=0); Cc = centre(cen[1])
            out = np.array([cen[0] - Cc[0], cen[2] - Cc[2], 0.0])
            if cen[1] < 25: out[2] = -1.0
            if cen[1] > 57: out[2] = 1.0
            grp = 'out' if np.dot(out, n18) > 0 else 'in'
        elif o in (0x1562, 0x157a): grp = 'bb'
        else: grp = 'floor'
        emit(f0['fl'], f['col'], P, uv, n18, grp)

    fb = parse_face(c18, C.F18_PILOTS[0]); du, dv = place[C.block_of(fb['uv'])]
    for u0, u1, hu, hv, hf, hup in SEATS:
        fwd = lambda u: hf - (u - hu) * C.H_U
        upv = lambda v: hup + (v - hv) * C.H_V
        vof = lambda up: hv + (up - hup) / C.H_V
        f_front, f_rear = math.floor(fwd(u0)), math.ceil(fwd(u1))
        bot = [math.ceil(sill_up(f_front) + 0.2), math.ceil(sill_up(f_rear) + 0.2)]
        top = [math.floor(upv(382))] * 2
        Q = [(0, f_front, top[0]), (0, f_front, bot[0]), (0, f_rear, bot[1]), (0, f_rear, top[1])]
        UV = [(hu + (hf - f) / C.H_U + du, vof(u) + dv) for _, f, u in Q]
        assert all(u0 + du <= u <= u1 + du and 344 + dv <= v <= 382 + dv for u, v in UV), UV
        for s in (1, -1):
            QQ = Q if s > 0 else Q[::-1]; UU = UV if s > 0 else UV[::-1]
            emit(fb['fl'], 0, QQ, UU, (32767 * s, 0, 0), 'bb')
        print('seat u%d-%d: %s' % (u0, u1, Q))

    # ---- Mirage: skip faces, stock spine UVs for the patch
    J = C.fexp(src)
    d, pe, secs, code, c = C.code_of(src)
    skip = {}; stock = []
    for f in J:
        if f['lod'] != 0 or not f['P'] or f['buf'] != 0: continue
        k = skip_face(f)
        if k: skip[f['o']] = k
        if k == 'spine' and f['fl'] & 4: stock.append(([tuple(p) for p in f['P']], f['uv']))
    kinds = {k: sum(1 for v in skip.values() if v == k) for k in set(skip.values())}
    print('skipped', kinds)
    assert kinds.get('cockpit') == 36 and kinds.get('deck') == 1 and kinds.get('bulkhead') == 1 and kinds.get('spine') == 11, kinds
    sp = next(f for f in J if skip.get(f['o']) == 'spine' and f['fl'] & 4)
    from f15_ctl import newell
    for P in patch_faces():
        if newell(P)[1] < 0: P = P[::-1]                      # FA fills by winding: wind so the normal points up
        uv = [uv_from(stock, p) for p in P]
        emit(sp['fl'], sp['col'], P, uv, newell(P), 'floor')

    blk = bytearray(struct.pack('<BBHH', 0x82, 0, len(pts), XSLOT * 8))
    for p in pts: blk += struct.pack('<3h', *p)
    for g in ('floor', 'in', 'bb', 'out'):
        for b in groups[g]: blk += b
    blk += b'\x1e'
    print('faces: ' + ', '.join('%s %d' % (g, len(groups[g])) for g in groups), '| points', len(pts), '| block', len(blk), 'B')

    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - len(c) < len(blk) + 64:
        d = bytearray(grow_vas(d, 0x1000)); pe, secs, code, c = C.code_of_bytes(d)
        nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    tail = bytes(c).find(SIG)
    for o in sorted(skip):
        f = parse_face(c, o)
        c[o:o + 3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3))
    # M2K5D_2 (Kuoyi: "從上方看 飛彈會穿過整個座艙"): the cockpit block hangs around the LOD 0 root (rootwrap) under a
    # plane through the sill (0, 6, 40) leaning back over the fin tip (0, 36, -45): eye above it -> the whole model
    # (stores included) first, then the cockpit; eye below -> cockpit first.
    from rootwrap import wrap, plane
    n, dd = plane((0, 85, 30), (0, 6, 40))
    c, wb = wrap(c, tail, [(bytes(blk), n, dd)])
    call = tail
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(wb))
    out = bytearray(shrink_reloc(out))
    tex = os.environ.get('M2KD_TEX', '_m2k5d.PIC').encode()      # own picture (the extra cockpit rows)
    i = out.find(b'\xe2\x00_m2k5.PIC'); nt = 0
    while i >= 0: out[i + 2:i + 16] = tex.ljust(14, b'\0'); nt += 1; i = out.find(b'\xe2\x00_m2k5.PIC', i + 1)
    assert nt, 'no _m2k5.PIC E2'
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    open(pdst, 'wb').write(write_pic(open(psrc, 'rb').read(), img))
    print(f'{dst}: {len(skip)} faces skipped (call at {call:#x}), file {len(out)} B | PIC rows {img.shape[0]}')


if __name__ == '__main__':
    main(*sys.argv[1:5])
