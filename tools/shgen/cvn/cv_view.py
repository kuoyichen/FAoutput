#!/usr/bin/env python3
"""sh_view.run with C4 parts (position + heading) and generic F0 blocks (follows the `push retVA; push thunk; ret`
resume). Optional HDG = {c4 offset: heading} overrides the heading words (what the F0 would write)."""
STRICT = False
import sys, os, struct, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'invincible'))
import sh_view
HDG = {}

def run(c, eye, start):
    out = []; VT = {}

    def go(o, M, t, eye):
        ex, ey, ez = eye
        while True:
            op = c[o]
            if op == 0x82:
                n, s = struct.unpack_from('<HH', c, o + 2)
                for k in range(n):
                    VT[s // 8 + k] = M @ np.array(struct.unpack_from('<hhh', c, o + 6 + 6 * k), float) + t
                o += 6 + 6 * n; continue
            if op == 0xF6: o += 7; continue
            if op == 0xE2: o += 16; continue
            if op == 0xE4: o += 4 + 4 * struct.unpack_from('<H', c, o + 2)[0]; continue   # UV preset (crew sprites)
            if op == 0xEE: o += 2; continue
            if op == 0xEA: o += 6; continue                  # screen sprite: not a face
            if op == 0xF0:
                p = o + 2
                while p < o + 200 and not (c[p] == 0x68 and c[p + 5] == 0x68 and c[p + 10] == 0xC3): p += 1
                if p >= o + 200: return                      # F0 that computes its target (NIMZ wires): not followed here
                o = struct.unpack_from('<I', c, p + 1)[0] - 0x1000; continue
            if op == 0xC4:
                px, pu, pf, h, pi_, ro = struct.unpack_from('<6h', c, o + 2)
                h = HDG.get(o, h) * 2 * math.pi / 65536
                R = np.array([[math.cos(h), math.sin(h), 0], [-math.sin(h), math.cos(h), 0], [0, 0, 1]])
                tgt = o + 16 + struct.unpack_from('<h', c, o + 14)[0]
                pos = np.array([px, pf, pu], float)
                le = R.T @ (np.array(eye) - pos)
                go(tgt, M @ R, M @ pos + t, le)
                o += 16; continue
            if op == 0x06:
                n1, d1, n2, d2, n3, d3 = struct.unpack_from('<6h', c, o + 2)
                ra, rb = struct.unpack_from('<hh', c, o + 14)
                A = o + 16 + ra; B = o + 18 + rb
                v = n1 * (ex + d1) + n2 * (ez + d2) + n3 * (ey + d3)
                if v >= 0: go(A, M, t, eye); go(B, M, t, eye)
                else: go(B, M, t, eye); go(A, M, t, eye)
                o += 18; continue
            if op in (0x0C, 0x0E, 0x10):
                n1, d1, n2, d2 = struct.unpack_from('<4h', c, o + 2); ra, rb = struct.unpack_from('<hh', c, o + 10)
                A = o + 12 + ra; B = o + 14 + rb
                e = {0x0C: (ez, ey), 0x0E: (ex, ey), 0x10: (ex, ez)}[op]
                if n1 * (e[0] + d1) + n2 * (e[1] + d2) >= 0: go(A, M, t, eye); go(B, M, t, eye)
                else: go(B, M, t, eye); go(A, M, t, eye)
                o += 14; continue
            if op == 0x6C:
                var, val, ra, rb = struct.unpack_from('<hhhh', c, o + 2)
                A = o + 8 + ra; B = o + 10 + rb
                e = {6: ex, 8: ez, 0xA: ey}.get(var, 0)
                if e >= val: go(A, M, t, eye); go(B, M, t, eye)
                else: go(B, M, t, eye); go(A, M, t, eye)
                o += 10; continue
            if op == 0x38: o = o + 3 + struct.unpack_from('<h', c, o + 1)[0]; continue
            if op == 0x12: go(o + 4 + struct.unpack_from('<h', c, o + 2)[0], M, t, eye); o += 4; continue
            if op in (0x00, 0x1E): return
            if op == 0xFC:
                fl, col = struct.unpack_from('<HH', c, o + 1); p = o + 5; nrm = pt = None
                if fl & 0x60:
                    nrm = struct.unpack_from('<hhh', c, p); p += 6
                    pt = struct.unpack_from('<bbb' if fl & 0x200 else '<hhh', c, p); p += 3 if fl & 0x200 else 6
                    nw = M @ np.array([nrm[0], nrm[2], nrm[1]], float)
                    qw = M @ np.array([pt[0], pt[2], pt[1]], float) + t
                    nrm = (nw[0], nw[2], nw[1]); pt = (qw[0], qw[2], qw[1])
                n = c[p]; p += 1
                idx = [struct.unpack_from('<H', c, p + 2 * k)[0] if fl & 0x400 else c[p + k] for k in range(n)]
                p += n * (2 if fl & 0x400 else 1)
                uv = None
                if fl & 4:
                    if fl & 0x100: uv = [(c[p + 2 * k], c[p + 2 * k + 1]) for k in range(n)]; p += 2 * n
                    else: uv = [struct.unpack_from('<HH', c, p + 4 * k) for k in range(n)]; p += 4 * n
                out.append((np.array([VT[i] for i in idx]), col & 0xFF, nrm, pt, fl & ~0x200, uv))
                o = p; continue
            if STRICT: raise RuntimeError(f'op {op:#x} at {o:#x}')
            return                                           # x86-driven blocks (crew sprites): preview skips them
    go(start, np.eye(3), np.zeros(3), np.array(eye, float))
    return out

sh_view.run = run
