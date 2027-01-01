"""Static scan of every reachable FC face of an SH (all branches of 06/0C/0E/10/6C, 12, 6E, 40, 38/48, C4 parts at rest,
F0 blocks: every push imm32 target).  Each face: off, fl, col, idx, uvo (UV bytes), P (world points x,up,fwd), via (path
marks: C = inside a C4 part, Fxxxx = through the F0 block at xxxx).  Used by f16xle.py."""
import struct, sys, math
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, main_lod
from sh_paint import rot

def load(path):
    d = open(path, 'rb').read()
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    return d, code, d[code['ro']:code['ro'] + code['vs']]

def scan(c, starts):
    h = lambda p: struct.unpack_from('<h', c, p)[0]
    faces = {}; seen = set(); ops = {}
    def exe(p, tf, vt, depth=0, via=''):
        if depth > 80: return
        for _ in range(40000):
            key = (p, id(tf), via[:1])
            if key in seen: return
            seen.add(key)
            if p < 0 or p >= len(c) - 1: return
            op = c[p]
            if op == 0x00 and c[p+1] == 0: return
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
                    q += 3 if fl & 0x200 else 6
                k = c[q]; q += 1
                idx = [struct.unpack_from('<H', c, q+2*i)[0] for i in range(k)] if fl & 0x400 else list(c[q:q+k])
                q += 2*k if fl & 0x400 else k
                uvo = q if fl & 4 else None
                if fl & 4: q += k * (2 if fl & 0x100 else 4)
                P = [vt.get(i) for i in idx]
                if p not in faces: faces[p] = dict(off=p, fl=fl, col=col, idx=idx, uvo=uvo, P=P, end=q, via=via)
                p = q
            elif op == 0xF6: p += 7
            elif op in (0xD0, 0xE0) and c[p+1] == 0: p += 4
            elif op == 0xE2 and c[p+1] == 0: p += 16
            elif op == 0x06 and c[p+1] == 0:
                exe(p+16+h(p+14), tf, vt, depth+1, via); exe(p+18+h(p+16), tf, vt, depth+1, via); return
            elif op in (0x0C, 0x0E, 0x10) and c[p+1] == 0:
                exe(p+12+h(p+10), tf, vt, depth+1, via); exe(p+14+h(p+12), tf, vt, depth+1, via); return
            elif op == 0x6C and c[p+1] == 0:
                exe(p+8+h(p+6), tf, vt, depth+1, via); exe(p+10+h(p+8), tf, vt, depth+1, via); return
            elif op == 0x12 and c[p+1] == 0:
                exe(p+4+h(p+2), tf, vt, depth+1, via); p += 4
            elif op == 0x6E and c[p+1] == 0:
                exe(p+6+struct.unpack_from('<i', c, p+2)[0], tf, vt, depth+1, via); p += 6
            elif op == 0x40 and c[p+1] == 0:
                exe(p+4+h(p+4), tf, vt, depth+1, via); return
            elif op == 0x38: p = p+3+h(p+1)
            elif op == 0x48 and c[p+1] == 0: p = p+4+h(p+2)
            elif op == 0xC4 and c[p+1] == 0:
                pos = struct.unpack_from('<3h', c, p+2); ang = struct.unpack_from('<3h', c, p+8)
                ptf = (lambda pos, ang, tf: lambda v: tf(tuple(pos[j] + r for j, r in enumerate(rot(v, *ang)))))(pos, ang, tf)
                exe(p+16+h(p+14), ptf, dict(vt), depth+1, via+'C'); p += 16
            elif op == 0xF0 and c[p+1] == 0:
                for q in range(p+2, min(p+400, len(c)-5)):
                    if c[q] == 0x68:
                        v = struct.unpack_from('<I', c, q+1)[0] - 0x1000
                        if 0 < v < len(c) - 1 and v != p: exe(v, tf, dict(vt), depth+1, via+'F%x'%p)
                return
            else:
                ops[op] = ops.get(op, 0) + 1; return
    for s in starts: exe(s, lambda v: v, {})
    return faces, ops
