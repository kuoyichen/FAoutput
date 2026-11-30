import struct, math
from sh_paint import rot
def run(c, start, eye, pick, frame):
    """Returns a list of (points (x,up,fwd), colour index, normal (x,up,fwd), textured)."""
    h = lambda p: struct.unpack_from('<h', c, p)[0]
    vt = {}; out = []

    def exe(p, tf, eye, depth=0):
        if depth > 60: return
        for _ in range(20000):
            op = c[p]
            if op == 0x00: return
            if op == 0xBC: p += 2; continue
            if op == 0x72: p += 4; continue
            if op == 0x1E: return
            if op == 0x82 and c[p+1] == 0:
                n, t = struct.unpack_from('<HH', c, p+2)
                for i in range(n):
                    x, f, u = struct.unpack_from('<hhh', c, p+6+6*i); vt[t//8 + i] = tf((x, u, f))
                p += 6 + 6*n
            elif op == 0xFC:
                fl, col = struct.unpack_from('<HH', c, p+1); q = p+5; nrm = None
                if fl & 0x60:
                    nrm = struct.unpack_from('<hhh', c, q); q += 6
                    pt = struct.unpack_from('<bbb' if fl & 0x200 else '<hhh', c, q); q += 3 if fl & 0x200 else 6
                k = c[q]; q += 1
                idx = [struct.unpack_from('<H', c, q+2*i)[0] for i in range(k)] if fl & 0x400 else list(c[q:q+k])
                q += 2*k if fl & 0x400 else k
                if fl & 4: q += k * (2 if fl & 0x100 else 4)
                P = [vt.get(i) for i in idx]
                if None not in P:
                    vis = True
                    if nrm and fl & 0x40:
                        e = eye(); vis = sum(nrm[j] * (e[j] - pt[j]) for j in range(3)) >= 0
                    if vis: out.append((P, col & 0xFF, nrm, bool(fl & 4)))
                p = q
            elif op == 0xF6: p += 7
            elif op == 0x06 and c[p+1] == 0:
                n = [h(p+2), h(p+6), h(p+10)]; d = [h(p+4), h(p+8), h(p+12)]; e = eye()
                a, b = p+16+h(p+14), p+18+h(p+16)
                if sum(n[j] * (e[j] + d[j]) for j in range(3)) < 0: a, b = b, a
                exe(a, tf, eye, depth+1); exe(b, tf, eye, depth+1); p += 18
            elif op in (0x0C, 0x0E, 0x10) and c[p+1] == 0:
                ax = {0x0C: (1, 2), 0x0E: (0, 2), 0x10: (0, 1)}[op]; e = eye()
                v = h(p+2) * (e[ax[0]] + h(p+4)) + h(p+6) * (e[ax[1]] + h(p+8))
                a, b = p+12+h(p+10), p+14+h(p+12)
                if v < 0: a, b = b, a
                exe(a, tf, eye, depth+1); exe(b, tf, eye, depth+1); p += 14
            elif op == 0x6C and c[p+1] == 0:
                off, val = struct.unpack_from('<Hh', c, p+2); e = eye()
                ev = {6: e[0], 8: e[1], 10: e[2]}.get(off, 0)
                a, b = p+8+h(p+6), p+10+h(p+8)
                if ev < val: a, b = b, a
                exe(a, tf, eye, depth+1); exe(b, tf, eye, depth+1); p += 10
            elif op == 0x12 and c[p+1] == 0:
                exe(p+4+h(p+2), tf, eye, depth+1); p += 4
            elif op == 0x40 and c[p+1] == 0:
                N = struct.unpack_from('<H', c, p+2)[0]; k = frame % max(N, 1); f = p+4+2*k; p = f + h(f)
            elif op == 0x38: p = p+3+h(p+1)
            elif op == 0xC8 and c[p+1] == 0: p = (p+8+h(p+6)) if pick(('C8', p)) else p+8
            elif op == 0xA6 and c[p+1] == 0: p = (p+6+h(p+2)) if pick(('A6', p)) else p+6
            elif op == 0xE2 and c[p+1] == 0: p += 16
            elif op in (0xD0, 0xE0, 0xF2) and c[p+1] == 0: p += 4
            elif op == 0x78 and c[p+1] == 0: p += 12
            elif op == 0x7A and c[p+1] == 0: p += 10
            elif op == 0x96 and c[p+1] == 0: p += 6
            elif op == 0xCE and c[p+1] == 0: p += 0x28
            elif op == 0x42 and c[p+1] == 0:
                p += 2
                while c[p]: p += 1
                p += 1
            elif op == 0x48 and c[p+1] == 0: p = p+4+h(p+2)
            elif op == 0xC4 and c[p+1] == 0:
                pos = struct.unpack_from('<3h', c, p+2); ang = struct.unpack_from('<3h', c, p+8)
                tgt = p+16+h(p+14)
                ptf = (lambda pos, ang, tf: lambda v: tf(tuple(pos[j] + r for j, r in enumerate(rot(v, *ang)))))(pos, ang, tf)
                peye = (lambda pos, eye: lambda: tuple(eye()[j] - pos[j] for j in range(3)))(pos, eye)
                exe(tgt, ptf, peye, depth+1); p += 16
            elif op == 0xF0 and c[p+1] == 0:
                r = pick(p)
                if r is None: return
                p = r
            else:
                return

    exe(start, lambda v: v, lambda: eye)
    return out
