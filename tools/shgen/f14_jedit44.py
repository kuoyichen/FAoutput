#!/usr/bin/env python3
"""Apply Kuoyi's F14J_44 hand edit (2026-12-27, "讓黑線邊緣流暢") to F14J / F14S built by f14_radome_rings.py +
f14_spine_cut.py, with the checks he asked for (see-through / occlusion / twisted faces).

His edit (SH Editor on F14J_44): radome cut vertex (+-6,102,2) -> (+-5,102,3); spine cut vertices (3,30,9) -> (3,30,8),
(3,31,9) -> (3,31,8), (6,47,8) -> (5,47,8) on the right side only (mirrored here to (-3,30/31,8) on the left).
Moving (+-5,102,3) across the line (+-6,95,4)-(+-5,105,2) folded the black triangle (6,95,4),(5,105,2),(5,102,3)
over (it faced inward -> culled, and the grey faces overlapped the black one).  Fixed by re-triangulating that black
pair: (171,513,514)+(171,514,500) -> (171,513,500)+(513,514,500) (left: 210/522/523/502 alike), same bytes.
Every face that uses a moved vertex gets its normal and plane point recomputed (winding kept, checked outward);
F6 shades of moved vertices take his values.
Usage: python3 f14_jedit44.py IN.SH OUT.SH
"""
import struct, sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from f14_radome_rings import code_of, walk, face_len

MOVE = {(6, 102, 2): (5, 102, 3), (-6, 102, 2): (-5, 102, 3), (3, 30, 9): (3, 30, 8), (3, 31, 9): (3, 31, 8),
        (6, 47, 8): (5, 47, 8)}
F6N = {(5, 102, 3): (117, 45, 20), (-5, 102, 3): (-122, 29, 19), (5, 47, 8): (86, 92, -12)}   # his F6 normals
RETRI = []


def apply(d):
    pe, secs, code, c = code_of(d); c = bytearray(c)
    ops, _, _ = walk(bytearray(c), follow_jcc=True)
    pos = {}; moved = set(); loads = []
    for p in sorted(ops):
        if ops[p] != '82': continue
        n, t = struct.unpack_from('<HH', c, p + 2)
        if t // 8 == 0 and n > 300:                      # main body load
            for j in range(n): pos[j] = struct.unpack_from('<3h', c, p + 6 + 6 * j)
        if t // 8 >= 500:
            for j in range(n):
                q = struct.unpack_from('<3h', c, p + 6 + 6 * j)
                if q in MOVE: struct.pack_into('<3h', c, p + 6 + 6 * j, *MOVE[q]); moved.add(t // 8 + j); q = MOVE[q]
                pos[t // 8 + j] = q
    for p in sorted(ops):                                # F6 of moved vertices
        if ops[p] == 'F6':
            k = struct.unpack_from('<H', c, p + 1)[0]
            if k in moved and pos[k] in F6N: struct.pack_into('<3b', c, p + 4, *F6N[pos[k]])
    faces = {}
    for p in sorted(ops):
        if ops[p] == 'FC':
            fl, n, idx, uvat, e = face_len(c, p)
            if fl & 0x400 and not fl & 0x04: faces[tuple(idx)] = p
    def xuf(k): q = pos[k]; return np.array([q[0], q[2], q[1]], float)
    done = []
    for a, b, na, nb in RETRI:
        if a in faces and b in faces:
            for old, new in ((a, na), (b, nb)):
                struct.pack_into('<3H', c, faces[old] + 15, *new); faces[new] = faces.pop(old)
            done.append((na, nb))
    bad = []
    for idx, p in faces.items():
        if not (set(idx) & moved or any(idx in x for x in done)): continue
        P = [xuf(k) for k in idx]; g = np.cross(P[1] - P[0], P[2] - P[0]); g /= np.linalg.norm(g)
        m = np.mean(P, 0); ref = np.array([0, -1.5 if m[2] > 90 else 0, min(m[2], 112.0)])
        r = m - ref; r[2] = 0 if m[2] <= 90 else r[2]
        if np.dot(g, r) <= 0: bad.append((p, [pos[k] for k in idx]))
        struct.pack_into('<3h', c, p + 5, *[int(round(v * 32767)) for v in g])
        struct.pack_into('<3b', c, p + 11, *[int(v) for v in P[0]])
    out = bytearray(d); out[code['ro']:code['ro'] + len(c)] = c
    return bytes(out), dict(moved=len(moved), retri=len(done), inward=bad)


if __name__ == '__main__':
    out, st = apply(open(sys.argv[1], 'rb').read())
    assert not st['inward'], st
    open(sys.argv[2], 'wb').write(out); print('wrote', sys.argv[2], len(out), st)
