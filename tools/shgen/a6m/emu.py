"""Run an SH like FA does: bytecode interpreter in Python, F0 x86 blocks in Unicorn with a fake aircraft object.
draw(path, eye(mesh x,fwd,up), state) -> list of polygons in draw order (world mesh coords), back faces culled."""
import struct, math, sys
import numpy as np
sys.path.insert(0, '/home/user/FAoutput/tools/shgen'); sys.path.insert(0, '/home/user/FAoutput/tools/shgen/shuttle')
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EIP
from sh_subdivide import pe_sections
from sh_inspect import load as sload, thunks

OBJ, IDX, PLAYER = 0x600000, 5, 9


def rotm(hdg, pitch, roll):
    """SHCore rotateDeg as a matrix on (x, up, fwd)"""
    r, p, h = math.radians(roll), math.radians(-pitch), math.radians(hdg)
    R = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
    P = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    Hm = np.array([[math.cos(h), 0, math.sin(h)], [0, 1, 0], [-math.sin(h), 0, math.cos(h)]])   # F6F_4 fold direction confirmed in game
    return Hm @ P @ R


class SH:
    def __init__(s, path):
        d = open(path, 'rb').read(); pe, opt, secs = pe_sections(d)
        s.secs = secs; code = next(x for x in secs if x['name'] == 'CODE'); s.code = code
        mu = Uc(UC_ARCH_X86, UC_MODE_32); s.mu = mu
        top = max(x['va'] + max(x['vs'], x['rs']) for x in secs)
        mu.mem_map(0, (top + 0xFFFF) & ~0xFFFF)
        for x in secs: mu.mem_write(x['va'], d[x['ro']:x['ro'] + x['rs']])
        mu.mem_map(0x500000, 0x200000)
        mu.mem_map(0x7F0000, 0x10000)          # stack
        d0, _, secs0, code0, c0 = sload(path)
        th = thunks(d0, secs0, code0, c0); s.var = {v: k + 0x1000 for k, v in th.items()}
        s.thunk = s.var['do_start_interp']
        s.va = lambda off: off + 0x1000

    def w(s, a, fmt, v): s.mu.mem_write(a, struct.pack(fmt, v))
    def r(s, a, fmt): return struct.unpack(fmt, s.mu.mem_read(a, struct.calcsize(fmt)))[0]

    def setup(s, st):
        w = s.w
        for k, v in st.get('vars', {}).items(): w(s.var[k], '<h', v)
        w(0x51ce26, '<I', (st.get('handle', 0x30000) | IDX) if st.get('obj', True) else 0)
        w(0x580bec, '<H', IDX); w(0x553838, '<H', 50); w(0x553848 + IDX * 4, '<I', OBJ)
        w(0x520a1c, '<H', IDX if st.get('player') else PLAYER)
        w(0x5451e8, '<i', st.get('roll', 0)); w(0x5451ec, '<i', st.get('pitch', 0))
        w(0x552928, '<I', st.get('clock', 1000))
        w(0x593758, '<I', 0x5F0000); s.mu.mem_write(0x5F0000, bytes.fromhex('a128295500') + bytes.fromhex('c1e002') + b'\xc3')   # timeGetTime = clock*4
        w(OBJ, '<B', 4); w(OBJ + 0x0E, '<h', st.get('hp', 100))
        w(OBJ + 0x15, '<i', st.get('alt', 17 << 8)); w(OBJ + 0x2F, '<i', 0)
        w(OBJ + 0x34, '<i', st.get('speed', 0) << 8)
        w(OBJ + 0x1EE, '<i', st.get('thrust', 0) << 8)
        w(OBJ + 0x19B, '<i', st.get('g', 256)); w(OBJ + 0x21, '<h', st.get('bank', 0))
        w(OBJ + 0x114, '<I', 0x400)
        types = {'TANK': 0x601000, 'MK-82': 0x601100, 'MK-83': 0x601200, 'LAU-10': 0x601300}
        w(0x601000, '<B', 8)
        for nm, a in list(types.items())[1:]:
            w(a, '<B', 7); w(a + 5, '<I', a + 0x40); s.mu.mem_write(a + 0x40, nm.encode() + b'\0')
        for i in range(8):
            w(OBJ + 0x400 + i * 0x11, '<I', 0); w(OBJ + 0x404 + i * 0x11, '<H', 0)
        for stn, (t, n) in st.get('stations', {}).items():
            w(OBJ + 0x400 + stn * 0x11, '<I', types[t]); w(OBJ + 0x404 + stn * 0x11, '<H', n)

    def x86(s, off):
        mu = s.mu; mu.reg_write(UC_X86_REG_ESP, 0x7FF000)
        mu.emu_start(s.va(off), s.thunk, count=200000)
        assert mu.reg_read(UC_X86_REG_EIP) == s.thunk, hex(mu.reg_read(UC_X86_REG_EIP))
        return s.r(mu.reg_read(UC_X86_REG_ESP), '<I') - 0x1000

    def run(s, eye, st, frame=0, runs=1):
        s.setup(st)
        for _ in range(runs - 1):           # let timers settle (fold, prop)
            s.polys = []; s._go(eye, frame); s.w(0x552928, '<I', s.r(0x552928, '<I') + 64)
        s.polys = []; s._go(eye, frame)
        return s.polys

    def _go(s, eye, frame):
        s.eye = np.array([eye[0], eye[2], eye[1]], float)     # (x, up, fwd)
        s.slots = {}; s.frame = frame
        for k_, v_ in enumerate(s.eye): s.w(0x51cdaa + 2 * k_, '<h', int(max(-32768, min(32767, round(v_)))))
        c = lambda: None
        s.exec(0x48, (np.zeros(3), np.eye(3)))

    def b(s, off): return s.mu.mem_read(0x1000 + off, 1)[0]
    def h(s, off): return struct.unpack('<h', s.mu.mem_read(0x1000 + off, 2))[0]
    def H(s, off): return struct.unpack('<H', s.mu.mem_read(0x1000 + off, 2))[0]

    def exec(s, p, T, depth=0):
        assert depth < 300; SH.maxd = max(getattr(SH, 'maxd', 0), depth)
        pos, R = T
        eye_l = R.T @ (s.eye - pos)
        for _ in range(100000):
            op = s.b(p)
            if op == 0x1E: return
            if op == 0x00 and s.b(p + 1) == 0: return
            if op == 0x38: p = p + 3 + s.h(p + 1); continue
            if op == 0x48: p = p + 4 + s.h(p + 2); continue
            if op == 0xE2: p += 16; continue
            if op == 0xE0: s.e0 = s.b(p + 2); p += 4; continue
            if op == 0xF6: p += 7; continue
            if op == 0x82:
                n, t = s.H(p + 2), s.H(p + 4) // 8
                for i in range(n):
                    x, y, z = struct.unpack('<3h', s.mu.mem_read(0x1000 + p + 6 + 6 * i, 6))
                    s.slots[t + i] = pos + R @ np.array([x, z, y], float)
                p += 6 + 6 * n; continue
            if op == 0xFC:
                fl = s.H(p + 1); col = s.H(p + 3); q = p + 5
                if fl & 0x60: q += 6 + (3 if fl & 0x200 else 6)
                k = s.b(q); q += 1
                idx = list(struct.unpack('<%dH' % k, s.mu.mem_read(0x1000 + q, 2 * k))) if fl & 0x400 else list(s.mu.mem_read(0x1000 + q, k))
                q += 2 * k if fl & 0x400 else k
                uv = None
                if fl & 4:
                    if fl & 0x100: raw = list(s.mu.mem_read(0x1000 + q, 2 * k)); uv = [(raw[2 * i], raw[2 * i + 1]) for i in range(k)]; q += 2 * k
                    else: uv = [struct.unpack('<HH', s.mu.mem_read(0x1000 + q + 4 * i, 4)) for i in range(k)]; q += 4 * k
                P = [s.slots[i] for i in idx]
                Pm = np.array(P)
                n = np.zeros(3)
                for a in range(k): n += np.cross(Pm[a], Pm[(a + 1) % k])
                # (x, up, fwd) is left-handed vs mesh; FA culls by screen winding: visible if eye on the outward side
                nm = -np.array([n[0], n[1], n[2]])
                xyz = Pm[:, [0, 2, 1]]
                nn = np.zeros(3)
                for a in range(k): nn += np.cross(xyz[a], xyz[(a + 1) % k])
                out = -nn
                e = s.eye[[0, 2, 1]]
                vis = np.dot(e - xyz.mean(0), out) > 0
                if vis:
                    s.polys.append(dict(P=xyz.tolist(), uv=uv, col=col, fl=fl, o=p))
                p = q; continue
            if op == 0x06:
                n1, d1, n2, d2, n3, d3 = (s.h(p + 2 + 2 * i) for i in range(6))
                val = n1 * (eye_l[0] + d1) + n2 * (eye_l[1] + d2) + n3 * (eye_l[2] + d3)
                A, Bt = p + 16 + s.h(p + 14), p + 18 + s.h(p + 16)
                for t in ((A, Bt) if val >= 0 else (Bt, A)): s.exec(t, T, depth + 1)
                p += 18; continue
            if op in (0x0C, 0x0E, 0x10):
                n1, d1, n2, d2 = (s.h(p + 2 + 2 * i) for i in range(4))
                ax = {0x0C: (1, 2), 0x0E: (0, 2), 0x10: (0, 1)}[op]   # (up,fwd) (x,fwd) (x,up)
                val = n1 * (eye_l[ax[0]] + d1) + n2 * (eye_l[ax[1]] + d2)
                A, Bt = p + 12 + s.h(p + 10), p + 14 + s.h(p + 12)
                for t in ((A, Bt) if val >= 0 else (Bt, A)): s.exec(t, T, depth + 1)
                p += 14; continue
            if op == 0x6C:
                var, val = s.H(p + 2), s.h(p + 4)
                e = {8: eye_l[0], 0xA: eye_l[1], 0xC: eye_l[2]}.get(var, 0)
                A, Bt = p + 8 + s.h(p + 6), p + 10 + s.h(p + 8)
                for t in ((A, Bt) if e >= val else (Bt, A)): s.exec(t, T, depth + 1)
                p += 10; continue
            if op == 0x12: s.exec(p + 4 + s.h(p + 2), T, depth + 1); p += 4; continue
            if op == 0x40:
                n = s.H(p + 2); f = min(s.frame, n - 1)
                p = p + 4 + 2 * f + s.h(p + 4 + 2 * f); continue
            if op == 0xC4:
                x, u, f, hd, pt, rl = struct.unpack('<6h', s.mu.mem_read(0x1000 + p + 2, 12))
                tgt = p + 16 + s.h(p + 14)
                Rc = rotm(hd * 360 / 65536, pt * 360 / 65536, rl * 360 / 65536)
                s.exec(tgt, (pos + R @ np.array([x, u, f], float), R @ Rc), depth + 1)
                p += 16; continue
            if op == 0xF0:
                p = s.x86(p + 2); continue
            raise Exception('op %02x at %x' % (op, p))
