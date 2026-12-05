#!/usr/bin/env python3
"""B-17 rounded nose (Kuoyi 2026-12-06: "more faces on the nose so it shows a curved bulge").

The A47-derived nose was the fwd-40 ring (8 points) -> a 4-point diamond at fwd 60 -> tip 63 (16 faces).
New nose: the fwd-40 ring section (symmetrised) scaled down along a superellipse profile
s(t) = (1 - t^P)^(1/P) through rings at t = TS, closing on a tip point; 8 points per ring.
Faces: quads (split into triangles when integer rounding makes them non-planar), flat colours:
olive top / grey bottom like the body, the front bands glazed (B-17G Plexiglas nose) except the chin.
Placement: each old nose face is replaced by `38` to a block that loads the new vertices it needs (slots
SLOT..), draws the new faces nearest to it (keeps the BSP order) and jumps back after the old face.
Usage: python3 b17_nose.py in.SH out.SH
"""
import math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks, parse_face
from f18g_growler import grow_vas
from f14_nose import face_bytes
from b17_morph import walk

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
RING40 = [153, 17, 10, 6, 135, 169, 170, 152]      # fwd-40 ring, top then clockwise seen from the front (+x first)
F0, F_TIP, U_TIP = 40, 64, 0
# B17_11 (Kuoyi 2026-12-06: "the arc is wrong, overlay the drawing, the glazing line is the arc, more faces"):
# side profile measured on his B-17 nose drawing (outer line of the Plexiglas cone, chin turret ignored),
# scaled by the main wheel (fwd 4) and the cabin roof / keel (u 18 / -13): 9.26 px per unit in the 4x image.
PROF_T = [(40, 11.6), (44.0, 11.0), (49.4, 9.7), (53.9, 8.4), (56.1, 7.7), (58.2, 6.7), (60.4, 5.4), (62.1, 3.9), (63.0, 2.6), (64, 0.5)]
PROF_B = [(40, -13), (44.0, -11.2), (48.0, -10.0), (52.6, -8.7), (54.3, -7.4), (56.1, -6.3), (57.8, -5.2), (59.5, -3.9), (61.2, -2.8), (62.1, -1.8), (63.0, -0.5), (64, 0.5)]
F_RINGS = [44, 48, 52, 55, 58, 60.5, 62.3]
U_TIP = 0.5
SLOT = 600
OLIVE, GREY, GLASS = 0x69, 0x97, 0x8A
GLASS_T = 2.0                    # no glazing (Kuoyi 2026-12-06: body colours); 0.5 = glazed front bands except the chin
FL = 0x461


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    n = struct.unpack_from('<H', c, 0x82)[0]
    V = {i: struct.unpack_from('<3h', c, 0x86 + 6 * i) for i in range(n)}
    R0 = [V[i] for i in RING40]
    assert all(v[1] == F0 for v in R0), R0
    uc0 = -1.0
    # symmetrised section (|x|, u - centre) per ring point
    sec = []
    for j in range(8):
        jm = (8 - j) % 8
        a, b = R0[j], R0[jm]
        sec.append((math.copysign((abs(a[0]) + abs(b[0])) / 2, a[0]) if a[0] else 0.0, (a[2] + b[2]) / 2 - uc0))
    # old nose faces: every main-LOD face whose vertices are all on/ahead of the fwd-40 ring
    rec = walk(c, [0x80]); old = []
    for p, r in sorted(rec.items()):
        if r[0] != 'FC': continue
        f = parse_face(c, p)
        if all(i < n and V[i][1] >= F0 for i in f['idx']) and any(V[i][1] > F0 for i in f['idx']):
            old.append(f)
    print('old nose faces', len(old))
    # new vertices
    NV = []                       # (x, f, u) ints
    rings = [[('old', i) for i in RING40]]
    hh0 = (max(v[1] for v in sec) - min(v[1] for v in sec)) / 2
    for fk in F_RINGS:
        T, B = float(np.interp(fk, *zip(*PROF_T))), float(np.interp(fk, *zip(*PROF_B)))
        s = (T - B) / 2 / hh0; uc = (T + B) / 2 - (max(v[1] for v in sec) + min(v[1] for v in sec)) / 2 * s
        ring = []
        for (sx, su) in sec:
            NV.append((int(round(sx * s)), int(round(fk)), int(round(uc + su * s)))); ring.append(('new', len(NV) - 1))
        rings.append(ring)
    NV.append((0, F_TIP, int(round(U_TIP)))); tip = ('new', len(NV) - 1)
    assert len(set(NV)) == len(NV), NV
    pos = lambda v: V[v[1]] if v[0] == 'old' else NV[v[1]]
    slot = lambda v: v[1] if v[0] == 'old' else SLOT + v[1]
    faces = []                     # (verts, colour, t band start, j)
    for k in range(len(rings) - 1):
        for j in range(8):
            q = [rings[k][j], rings[k][(j + 1) % 8], rings[k + 1][(j + 1) % 8], rings[k + 1][j]]
            faces.append((q, k, j))
    for j in range(8):
        faces.append(([rings[-1][j], rings[-1][(j + 1) % 8], tip], len(rings) - 1, j))
    tband = [0.0] + [(f - F0) / (F_TIP - F0) for f in F_RINGS]
    out_faces = []
    for q, k, j in faces:
        P = np.array([pos(v) for v in q], float)
        polys = [q]
        if len(q) == 4:
            nrm = np.cross(P[2] - P[0], P[3] - P[1]); nrm /= np.linalg.norm(nrm)
            if np.abs((P - P.mean(0)) @ nrm).max() > 0.25: polys = [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        for poly in polys:
            PP = [pos(v) for v in poly]
            if len({tuple(p) for p in PP}) < len(PP): continue
            cen = np.mean(PP, 0)
            low = j in (3, 4)                      # the two bottom panels (chin)
            if tband[k] >= GLASS_T and not low: col = GLASS
            else: col = OLIVE if cen[2] >= uc0 else GREY
            fb = face_bytes(FL, col, [slot(v) for v in poly], PP)
            nx, nu, nf = struct.unpack_from('<3h', fb, 5)
            out_dir = np.array([cen[0], cen[2] - uc0, (cen[1] - F0) * 0.6 + 1])     # (x, up, fwd) outward-ish
            if nx * out_dir[0] + nu * out_dir[1] + nf * out_dir[2] < 0:
                fb = face_bytes(FL, col, [slot(v) for v in poly[::-1]], PP[::-1])
            out_faces.append(dict(b=bytes(fb), cen=cen, new={v[1] for v in poly if v[0] == 'new'}))
    print('new verts', len(NV), 'new faces', len(out_faces))
    # assign new faces to old faces by nearest centroid (side and position)
    oc = [np.mean([V[i] for i in f['idx']], 0) for f in old]
    groups = {k: [] for k in range(len(old))}
    for nf in out_faces:
        k = min(range(len(old)), key=lambda k: np.sum((oc[k] - nf['cen']) ** 2))
        groups[k].append(nf)
    blk = bytearray()
    for k, f in enumerate(old):
        at, back = f['o'], f['end']
        base = tail + len(blk)
        b = bytearray()
        need = sorted(set().union(*[g['new'] for g in groups[k]])) if groups[k] else []
        # one 82 per contiguous run of needed slots
        runs = []
        for i in need:
            if runs and runs[-1][-1] == i - 1: runs[-1].append(i)
            else: runs.append([i])
        for r in runs:
            b += b'\x82\x00' + struct.pack('<HH', len(r), (SLOT + r[0]) * 8) + b''.join(struct.pack('<3h', *NV[i]) for i in r)
        for g in groups[k]: b += g['b']
        b += b'\x38' + struct.pack('<h', back - (base + len(b) + 3))
        blk += b
        dist = base - (at + 3); assert -32768 <= dist <= 32767, (hex(at), dist)
        c[at] = 0x38; struct.pack_into('<h', c, at + 1, dist)
        assert -32768 <= back - (base + len(b)) <= 32767
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk))
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out); print('nose block', len(blk), 'wrote', dst, len(out))


if __name__ == '__main__':
    main()
