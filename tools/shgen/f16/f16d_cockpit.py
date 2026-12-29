#!/usr/bin/env python3
"""F-16D two-seat cockpit = the F/A-18 two-seat cockpit of SH/F18.SH copied in (Kuoyi 2026-12-29: "不要只是拉長座艙，
直接複製F18.SH 的雙座駕駛艙來用").

What is copied: F18.SH's 38 LOD 0 cockpit faces (windscreen, canopy glass + frames, rear glass taper, instrument deck,
glare-shield profile, two-seat tub, rear deck, two-pilot side picture) with their own flags, and the parts of _F18.PIC
they use (8 blocks, put into new rows at the top of _F16.PIC: every old v is unchanged, so one _F16.PIC still serves
every F-16 SH).  Each F18 cockpit point gets an F-16D position (F18PT below): the canopy line follows Kuoyi's F-16D
side picture (8.05 px per unit, nose x 40, up 0 at y 490): windscreen base fwd 62, windscreen bow 52, canopy top 13 at
fwd 30, glass end 20, rear taper down onto the spine at fwd 7; sill on the F-16 body sill (4,52,7) .. (3,30,9) .. (3,20,9).
The F18 two-pilot picture is split into the front and the rear seat, each placed on its own (helmets at fwd 44 and 25
as in the picture), one affine (fwd, up) -> (u, v) per seat (no stretching), bottom edge on the sill line.
The mid-canopy glass picture is remapped so its frame bow lies between the seats (fwd 36).

Removed (skipped with `38`): the F-16's own cockpit (tub, decks, pilot / seat billboards, 17 glass faces) and the 4
spine-top faces now inside the longer canopy (0x2f38 0x2f70 0x32ff 0x3317 in F16_29; matched by their points).
Drawn: one `6E 00 rel32` call at the old pilot billboard (the F-16 cockpit's place in the draw order) to a block at
the CODE tail: 82 table at slot 600 + far-side (inward) glass, decks / tub, billboards, outward glass, `1E`.
usage: f16d_cockpit.py IN.SH IN.PIC OUT.SH OUT.PIC   (IN = F16_29 with f16d_moves applied)"""
import json, os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [SG, os.path.join(SG, 'f15'), HERE]
import numpy as np
from sh_subdivide import pe_sections, insert_blocks
from f15_ctl import parse_face, plane_of
from f18_gear import shrink_reloc
from f18g_growler import grow_vas
from f16_twoseat import read_pic, write_pic
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
XSLOT = 600

# ---- F18.SH cockpit faces (LOD 0, offsets in SH/F18.SH md5 a7d1b9615e20b618fc2da89a934143d2)
F18_FACES = [0x119a, 0x127f, 0x1342, 0x1372, 0x139f, 0x13cc, 0x13f9, 0x1426, 0x1499, 0x14c3, 0x1562, 0x157a,
             0x1592, 0x15ad, 0x15c5, 0x15e0, 0x15fb, 0x1613, 0x162c, 0x1649, 0x1663, 0x167f, 0x169c, 0x16b9, 0x16d6,
             0x16f0, 0x170a, 0x1724, 0x173e, 0x1758, 0x17a4, 0x1b92, 0x2915, 0x2ba1, 0x2c40, 0x2c65]
F18_PILOTS = (0x151c, 0x153f)            # the two-pilot billboard pair (replaced by one pair per seat)
MID_GLASS = (0x17a4, 0x1b92, 0x2915, 0x2ba1, 0x2c40, 0x2c65)

# F18 point (x, fwd, up) -> F-16D point.  Rings: F18 76 -> 62 (windscreen base), 63 -> 52 (bow), 34 -> 30 (rear
# frame, canopy top), 26 -> 20 (end of the glass), tip 19 -> 7 (on the spine)
F18PT = {
    (-2, 76, 7): (-2, 62, 6), (0, 76, 7): (0, 62, 6), (2, 76, 7): (2, 62, 6),
    (-4, 63, 7): (-4, 52, 7), (4, 63, 7): (4, 52, 7), (0, 63, 7): (0, 52, 7),
    (-4, 63, 9): (-4, 52, 8), (4, 63, 9): (4, 52, 8),
    (-2, 63, 11): (-2, 52, 10), (2, 63, 11): (2, 52, 10),
    (0, 63, 12): (0, 52, 11), (0, 63, 13): (0, 52, 11),
    (-4, 34, 10): (-3, 30, 9), (4, 34, 10): (3, 30, 9), (0, 34, 10): (0, 30, 9),
    (-4, 34, 15): (-3, 30, 11), (4, 34, 15): (3, 30, 11),
    (-2, 34, 17): (-2, 30, 12), (2, 34, 17): (2, 30, 12), (0, 34, 17): (0, 30, 13),
    (-3, 26, 10): (-3, 20, 9), (3, 26, 10): (3, 20, 9),
    (-2, 26, 12): (-3, 20, 10), (3, 26, 12): (3, 20, 10),
    (-1, 26, 14): (-2, 20, 11), (2, 26, 14): (2, 20, 11),
    (0, 26, 15): (0, 20, 12),
    (0, 19, 11): (0, 7, 9),
}

# F-16 faces to skip: matched by their point sets (robust to offsets)
F16_SKIP_COCKPIT = 'col 0 faces with all points in |x|<=4, fwd 28..62, up>=6 (the one-seat cockpit)'
F16_SKIP_SPINE = [{(3, 28, 9), (3, 20, 9), (0, 20, 9), (0, 28, 10)}, {(-3, 20, 9), (-3, 28, 9), (0, 28, 10), (0, 20, 9)},
                  {(3, 28, 9), (0, 28, 10), (4, 42, 8)}, {(0, 28, 10), (-3, 28, 9), (-4, 42, 8)}]

# ---- seats: (F18 picture u range, helmet u, helmet top v, F-16D helmet fwd, helmet top up)
H_U, H_V = 0.85 / 3.83, 0.85 / 5.17      # units per texel (F18 picture scale 3.83 x 5.17 texels per unit, x 0.85)
SEATS = [(116, 175, 126, 366, 44.0, 10.6), (176, 220, 190, 369, 25.0, 11.4)]


def sill_up(f):      # F-16D sill line (x = 0 projection): 62:6 52:7 30:9 20:9 (behind: spine 9)
    return float(np.interp(f, [7, 20, 30, 52, 62], [9, 9, 9, 7, 6]))


def top_up(f):       # canopy top line at x 0
    return float(np.interp(f, [7, 20, 30, 52, 62], [9, 12, 13, 11, 6]))


# ---- PIC blocks (F18 u0, u1, v0, v1) -> placed in the new rows
BLOCKS = [(110, 221, 344, 382), (0, 108, 340, 379), (218, 248, 36, 66),          # row band 1 (pilots, mid glass, deck)
          (0, 50, 115, 151), (41, 83, 51, 81), (0, 39, 38, 68), (199, 238, 68, 106),   # band 2 (rear glass, windscreen ...)
          (39, 150, 243, 273)]                                                     # band 3 (tub)
PAD = 2


def pack(img16, img18):
    H0, W = img16.shape
    place = {}; bands = []; cur = []; x = 0
    for b in BLOCKS:
        w = b[1] - b[0] + 1
        if x + w > W: bands.append(cur); cur = []; x = 0
        cur.append((b, x)); x += w + PAD
    bands.append(cur)
    rows = []; v = H0 + PAD
    for band in bands:
        h = max(b[3] - b[2] + 1 for b, _ in band)
        for b, x in band: place[b] = (x - b[0], v - b[2])          # du, dv
        v += h + PAD
    new = np.full((v - H0, W), 255, np.uint8)
    for b, (du, dv) in place.items():
        new[b[2] + dv - H0:b[3] + dv - H0 + 1, b[0] + du:b[1] + du + 1] = img18[b[2]:b[3] + 1, b[0]:b[1] + 1]
    return np.vstack([img16, new]), place


# canopy glare (Kuoyi 2026-12-29 F16D_2: "到 F14.SH 拿座艙罩的反光（細細的白條）貼上"): _F14.PIC's thin white stripe on the
# F-14 canopy side glass (rows v 95-97, u 31-115: greys 144-146 + white 175 specks) resampled along the middle of the
# F18 canopy shoulder faces (0x2ba1 / 0x2c65: v 361 -> 369 at u 0, 368 -> 376 at u 108) over u GLARE_U (fwd 50 .. 32 on
# the F-16D); only transparent (FF) texels are painted, so the frames / bow stay.
GLARE = os.environ.get('GLARE', '1') == '1'
GLARE_U = (6, 70)
# stripe centre v at u 0 (fwd 52) and u 75.6 (fwd 30).  F16D_2: mid shoulder (365 / 372 = up 9 / 11.5); F16D_3 (Kuoyi
# "反光往上移一單位，目的是從側面能看出座艙罩的輪廓"): 1 unit up = on the shoulder / top-face edge (up 10 / 12.5), the
# canopy's side outline
GLARE_V = tuple(float(x) for x in os.environ.get('GLARE_V', '369,377.5').split(','))


def glare(img, place, p14=os.path.join(REPO, 'PIC', '_F14.PIC')):
    f14 = read_pic(open(p14, 'rb').read())
    du, dv = place[(0, 108, 340, 379)]
    a, b = GLARE_U; n = 0
    for u in range(a, b + 1):
        su = round(31 + (u - a) * (115 - 31) / (b - a))
        vc = round(GLARE_V[0] + (GLARE_V[1] - GLARE_V[0]) * u / 75.6)
        for k, sv in ((-1, 95), (0, 96), (1, 97)):
            t = f14[sv, su]
            if t == 255 or img[vc + k + dv, u + du] != 255: continue
            img[vc + k + dv, u + du] = t; n += 1
    print('canopy glare: %d texels from _F14.PIC' % n)


def block_of(uvs):
    for b in BLOCKS:
        if all(b[0] <= u <= b[1] and b[2] <= v <= b[3] for u, v in uvs): return b
    raise ValueError(uvs)


def fexp(sh):
    tj = tempfile.mktemp(suffix='.json')
    subprocess.run(['node', os.path.join(SG, 'f15', 'fexp.cjs'), sh, tj], check=True)
    J = json.load(open(tj)); os.unlink(tj); return J


def code_of(path):
    d = bytearray(open(path, 'rb').read()); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return d, pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def main(src, psrc, dst, pdst, f18=os.path.join(REPO, 'SH', 'F18.SH'), p18=os.path.join(REPO, 'PIC', '_F18.PIC')):
    # ---- picture
    img16 = read_pic(open(psrc, 'rb').read()); img18 = read_pic(open(p18, 'rb').read())
    img, place = pack(img16, img18)
    if GLARE: glare(img, place)

    # ---- F18 faces
    J18 = {f['o']: f for f in fexp(f18)}
    _, _, _, _, c18 = code_of(f18)
    pts = []                                  # new vertex table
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

    for o in F18_FACES:
        f = J18[o]; f0 = parse_face(c18, o)
        P = [F18PT[tuple(p)] for p in f['P']]
        uv = f0['uv']
        if f0['fl'] & 4:
            b = block_of(uv); du, dv = place[b]
            if o in MID_GLASS:                # frame bow (u 55) between the seats: u 0 at fwd 52 .. u 55 at fwd 36
                uv = [((52 - p[1]) * 55 / (52 - 36), v) for (u, v), p in zip(uv, P)]
            uv = [(u + du, v + dv) for u, v in uv]
        n18 = struct.unpack_from('<3h', c18, f0['pl'][0])          # (x, up, fwd)
        if f['col'] == 0 and f0['fl'] & 4 and o not in (0x1562, 0x157a):   # glass / frames: inward or outward
            cen = np.mean(P, axis=0); C = centre(cen[1])
            out = np.array([cen[0] - C[0], cen[2] - C[2], 0.0])            # (x, up, fwd) away from the canopy axis
            if cen[1] < 21: out[2] = -1.0                                   # rear taper: aft
            if cen[1] > 51.5: out[2] = 1.0                                  # windscreen: forward
            grp = 'out' if np.dot(out, n18) > 0 else 'in'
        elif o in (0x1562, 0x157a): grp = 'bb'
        else: grp = 'floor'
        emit(f0['fl'], f['col'], P, uv, n18, grp)

    # seats: one billboard pair per seat from the F18 two-pilot picture
    fb = parse_face(c18, F18_PILOTS[0]); du, dv = place[block_of(fb['uv'])]
    for u0, u1, hu, hv, hf, hup in SEATS:
        fwd = lambda u: hf - (u - hu) * H_U                      # u grows aft
        f_front, f_rear = fwd(u0), fwd(u1)
        upv = lambda v: hup + (v - hv) * H_V
        vof = lambda up: hv + (up - hup) / H_V
        import math
        f_front, f_rear = math.floor(f_front), math.ceil(f_rear)         # stay inside the seat's u range
        bot = [math.ceil(sill_up(f_front) + 0.2), math.ceil(sill_up(f_rear) + 0.2)]
        top = [math.floor(upv(382))] * 2                                 # picture top row (transparent above the helmets)
        Q = [(0, f_front, top[0]), (0, f_front, bot[0]), (0, f_rear, bot[1]), (0, f_rear, top[1])]
        UV = [(hu + (hf - f) / H_U + du, vof(u) + dv) for _, f, u in Q]
        assert all(u0 + du <= u <= u1 + du and 344 + dv <= v <= 382 + dv for u, v in UV), UV
        for s in (1, -1):
            QQ = Q if s > 0 else Q[::-1]; UU = UV if s > 0 else UV[::-1]
            emit(fb['fl'], 0, QQ, UU, (32767 * s, 0, 0), 'bb')
        print('seat u%d-%d: fwd %.1f..%.1f, %s' % (u0, u1, f_front, f_rear, Q))

    blk = bytearray(struct.pack('<BBHH', 0x82, 0, len(pts), XSLOT * 8))
    for p in pts: blk += struct.pack('<3h', *p)
    for g in ('in', 'floor', 'bb', 'out'):
        for b in groups[g]: blk += b
    blk += b'\x1e'
    print('faces: ' + ', '.join('%s %d' % (g, len(groups[g])) for g in groups), '| points', len(pts), '| block', len(blk), 'B')

    # ---- F-16: skip the old cockpit + spine top faces, call the block
    J16 = fexp(src)
    d, pe, secs, code, c = code_of(src)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < len(blk) + 64:
        d = bytearray(grow_vas(d, 0x1000)); pe, secs, code, c = code_of_bytes(d)
        nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    skip = []
    for f in J16:
        if f['lod'] != 0 or not f['P'] or f['buf'] != 0: continue
        P = [tuple(p) for p in f['P']]
        if f['col'] == 0 and all(abs(p[0]) <= 4 and 28 <= p[1] <= 62 and p[2] >= 6 for p in P): skip.append(f['o'])
        elif set(P) in F16_SKIP_SPINE: skip.append(f['o'])
    skip = sorted(set(skip))
    assert len(skip) == 4 + 25, (len(skip), [hex(o) for o in skip])
    call = next(f['o'] for f in J16 if f['o'] in skip and f['fl'] == 0x74c)     # first pilot billboard
    tail = bytes(c).find(SIG)
    for o in skip:
        f = parse_face(c, o)
        if o == call:
            assert f['end'] - o >= 9
            c[o:o + 9] = b'\x6e\x00' + struct.pack('<i', tail - (o + 6)) + b'\x38' + struct.pack('<h', f['end'] - (o + 9))
        else:
            c[o:o + 3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3))
    room = nxt - code['va'] - len(c); assert len(blk) <= room, (len(blk), room)
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk))
    out = shrink_reloc(out)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    open(pdst, 'wb').write(write_pic(open(psrc, 'rb').read(), img))
    print(f'{dst}: {len(skip)} F-16 faces skipped (call at {call:#x}), file {len(out)} B | PIC rows {img.shape[0]}')


def code_of_bytes(d):
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


if __name__ == '__main__':
    main(*sys.argv[1:5])
