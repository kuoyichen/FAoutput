"""AW-21 afterburner: two animated flames (3-frame op 40 flipbook, F-14 flame art) from the exhaust nozzles,
drawn only while the aircraft's AB flag (obj+0x16F bit 0x20) is set. Painter order: a node on plane x = 0 draws
the far flame, then the body, then the near flame."""
import struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
from reasm import VARS
sys.path.insert(0, '/home/user/FAoutput/tools/shgen')
import ab_flame_tex
N0, T, UP0, X0, W = -12, -48, -2, 9, 2          # AW-22: Kuoyi's rear-view marks = lower body sides (x +-9, up -2); front end buried in the body
SLOT = 800
FR = [(210, 470), (210, 532), (210, 594)]       # 41x61 frames in _AIRWOLF.PIC (u0, v0); row 0 = tail
uid = [0x400000]
def nid(): uid[0] += 16; return uid[0]
def op(kind, raw, rels=(), abs_=(), at=None, extra=None): return dict(at=at or nid(), kind=kind, raw=bytearray(raw), rels=list(rels), abs=list(abs_), extra=extra)
def node(nx, a, b):
    return op('node', struct.pack('<BB6h', 6, 0, nx, 0, 0, 0, 0, 0) + b'\0\0\0\0', rels=[(14, a, 16), (16, b, 18)])
def jmp(t): return op('jmp', b'\x38\0\0', rels=[(1, t, 3)])

def face(ids, nrm, pt, uv):
    raw = struct.pack('<BHH3h3b', 0xFC, 0x64C, 0, *nrm, *pt) + bytes([len(ids)]) + struct.pack('<%dH' % len(ids), *ids)
    raw += b''.join(struct.pack('<HH', *p) for p in uv)
    return op('face', raw)

def flame_ops(s):
    x0 = s * X0
    V = [(x0, N0, UP0 + W), (x0, T, UP0 + W), (x0, T, UP0 - W), (x0, N0, UP0 - W),      # vertical plane, CCW in (fwd, up) -> normal -x
         (x0 + W, N0, UP0), (x0 + W, T, UP0), (x0 - W, T, UP0), (x0 - W, N0, UP0)]      # horizontal plane -> normal up
    buf = op('pbuf', struct.pack('<HHH', 0x82, len(V), SLOT * 8) + b''.join(struct.pack('<3h', *p) for p in V))
    def uvs(k, idx, across):
        u0, v0 = FR[k]; out = []
        for i in idx:
            x, f, u = V[i]; a = (UP0 + W - u) if across == 'up' else (x - (x0 - W))
            out.append((u0 + round(a / (2 * W) * 40), v0 + round((f - T) / (N0 - T) * 60)))
        return out
    mid = (N0 + T) // 2
    planes = [([0, 1, 2, 3], (-32767, 0, 0), 'up'), ([3, 2, 1, 0], (32767, 0, 0), 'up'),
              ([4, 5, 6, 7], (0, 32767, 0), 'x'), ([7, 6, 5, 4], (0, -32767, 0), 'x')]
    seq = [buf]; end_ret = op('ret', b'\0\0')
    groups = []
    for idx, nrm, across in planes:
        fs = [face([SLOT + i for i in idx], nrm, (x0, UP0, mid), uvs(k, idx, across)) for k in range(3)]
        groups.append(fs)
    for gi, fs in enumerate(groups):
        nxt = groups[gi + 1][0] if gi + 1 < len(groups) else None
        fr = op('frames', struct.pack('<HH3h', 0x40, 3, 0, 0, 0), rels=[(4 + 2 * k, fs[k]['at'], 4 + 2 * k) for k in range(3)])
        seq.append(fr)
        ends = []
        for k in range(3):
            seq.append(fs[k]); j = op('jmp48', b'\x48\0\0\0'); ends.append(j); seq.append(j)
        groups[gi] = (fr, ends)
    seq.append(end_ret)
    # jmp48 targets: the next group's frames op, or the final ret
    frs = [g[0] for g in groups]
    for gi, (fr, ends) in enumerate(groups):
        t = frs[gi + 1]['at'] if gi + 1 < len(frs) else end_ret['at']
        for j in ends: j['rels'] = [(2, t, 4)]
    return seq

def ab_check(on_at, off_at, old_delta):
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    code = bytes(ks.asm("""
        push ecx
        movzx ecx, word ptr [0x580bec]
        mov ecx, dword ptr [ecx*4 + 0x553848]
        test byte ptr [ecx + 0x16f], 0x20
        pop ecx
        jz off
        push 0x11111111
        push 0x22222222
        ret
    off:
        push 0x33333333
        push 0x22222222
        ret
    """, 0)[0])
    raw = bytearray(b'\xF0\x00' + code); ab = []
    for tag, val, kind in ((0x11111111, on_at + 0x1000, 'code'), (0x33333333, off_at + 0x1000, 'code')):
        a = raw.find(struct.pack('<I', tag)); struct.pack_into('<I', raw, a, val); ab.append((a, kind))
    i = 0
    while True:
        a = raw.find(struct.pack('<I', 0x22222222), i)
        if a < 0: break
        struct.pack_into('<I', raw, a, VARS['RESUME'] + old_delta + 0x1000); ab.append((a, 'var')); i = a + 4
    return op('f0', raw, abs_=ab)

def apply(ops, old_delta):
    i_ret1e = next(i for i, o in enumerate(ops) if o['kind'] == 'ret1e')
    entry = ops[i_ret1e - 2]; assert entry['kind'] == 'jmp'
    root = entry['rels'][0][1]
    ret_end = op('ret', b'\0\0')
    def seq_for(s):
        fl = flame_ops(s); off = op('ret', b'\0\0')
        return [ab_check(fl[0]['at'], off['at'], old_delta), off] + fl
    FL, FRs = seq_for(-1), seq_for(1)
    # far flame before near flame (x = 0); both before the body when the eye is above the flame plane (up -2),
    # after it when below (the flames hang under the body sides and boom)
    def nd(n, d, a, b):
        return op('node', struct.pack('<BB6h', 6, 0, n[0], d[0], n[1], d[1], n[2], d[2]) + b'\0\0\0\0', rels=[(14, a, 16), (16, b, 18)])
    nx = nd((32767, 0, 0), (0, 0, 0), FL[0]['at'], FRs[0]['at'])
    # AW-23: tilted plane through the nozzle line (up -2, fwd -18) facing up+forward: eye above/in front -> flames
    # first (body hides their front); eye behind or below -> body first, flames over it (Kuoyi: rear views)
    n1 = nd((0, 23170, 23170), (0, -UP0, 18), nx['at'], root)
    new = [n1, jmp(ret_end['at']), nx, jmp(ret_end['at']), ret_end] + FL + FRs
    entry['rels'] = [(1, n1['at'], 3)]
    return ops[:i_ret1e + 1] + new + ops[i_ret1e + 1:]

def flame_pic(path):
    p = bytearray(open(path, 'rb').read()); w, h = struct.unpack_from('<II', p, 2); rt_ = struct.unpack_from('<I', p, 0x22)[0]
    rows = [struct.unpack_from('<I', p, rt_ + 4 * r)[0] for r in range(h)]
    for k, (u0, v0) in enumerate(FR):
        F = ab_flame_tex.frame(k)
        for r in range(61):
            for a in range(41): p[rows[h - 1 - (v0 + r)] + u0 + a] = F[r][a]
    open(path, 'wb').write(p)
