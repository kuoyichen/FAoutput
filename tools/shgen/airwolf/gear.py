"""AW-19 gear: longer struts (wheel bottoms reach the F2 ymin -14 so they hang clear of the body),
F/A-18 hub picture on both tyre sides as a spinning sub-part (C4 pitch written by x86 per draw, like f14/f18_gear)."""
import struct, math, numpy as np
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
from reasm import VARS
PART_HDR = bytes.fromhex('ffff00006a00080089003300b500')
HUB_SLOT = 780
HUB_UV = (231, 450, 14)                    # hub art centre (u, v) and radius in _AIRWOLF.PIC
F18_HUB = (102, 64, 14)                    # source in repo PIC/_F18.PIC (f18_gear main wheel hub)
VMAX, REV_PER_S = 304, 2
RING = [(2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2), (2, -1)]   # (fwd, up) around the wheel centre, FA cap order
uid = [0x300000]
def nid(): uid[0] += 1; return uid[0]
def op(kind, raw, rels=(), abs_=(), at=None): return dict(at=at or nid(), kind=kind, raw=bytearray(raw), rels=list(rels), abs=list(abs_), extra=None)

def spin_code(pitch_rel, tbl_rel):
    return f"""
    pushfd
    pushad
    call next
next:
    pop ebx
    movzx ecx, word ptr [0x580bec]
    mov esi, dword ptr [ecx*4 + 0x553848]
    mov ebp, dword ptr [esi + 0x34]
    sar ebp, 8
    jns pos
    neg ebp
pos:
    cmp ebp, {VMAX}
    jbe slow
    xor ebp, ebp
slow:
    mov edi, ecx
    and edi, 31
    lea edi, [ebx + edi*8 + {tbl_rel}]
    call dword ptr [0x593758]
    cmp word ptr [edi], cx
    je same
    mov word ptr [edi], cx
    mov dword ptr [edi + 4], eax
same:
    mov edx, eax
    sub edx, dword ptr [edi + 4]
    mov dword ptr [edi + 4], eax
    cmp edx, 200
    jbe dtok
    xor edx, edx
dtok:
    imul edx, ebp
    imul edx, edx, {round(65536 * REV_PER_S / VMAX / 1000 * 1024)}
    shr edx, 10
    mov ax, word ptr [edi + 2]
    sub ax, dx
    mov word ptr [edi + 2], ax
    mov word ptr [ebx + {pitch_rel}], ax
    popad
    popfd
    push 0x11111111
    push 0x22222222
    ret
"""

def spin_op(hub_c4_at, old_delta):
    ks = Ks(KS_ARCH_X86, KS_MODE_32); pr, tr = 0x1000, 0x1000
    for _ in range(6):
        code = bytes(ks.asm(spin_code(pr, tr), 0)[0])
        nxt = 5 + 2 + 2                          # pushfd(1) pushad(1) call(5) -> 'next' at code offset 7
        nxt = 7
        L = 2 + len(code) + 256                  # F0 00 + code + table
        pr2 = L + 10 - (2 + nxt)                 # hub C4 follows the F0 op; pitch word at C4+10
        tr2 = 2 + len(code) - (2 + nxt)
        if (pr2, tr2) == (pr, tr): break
        pr, tr = pr2, tr2
    raw = bytearray(b'\xF0\x00' + code + bytes(256))
    a = raw.find(struct.pack('<I', 0x11111111)); b = raw.find(struct.pack('<I', 0x22222222))
    struct.pack_into('<I', raw, a, hub_c4_at + 0x1000)
    struct.pack_into('<I', raw, b, VARS['RESUME'] + old_delta + 0x1000)
    return op('f0', raw, abs_=[(a, 'code'), (b, 'var')])

def hub_part():
    hu, hv, hr = HUB_UV; R = math.hypot(2, 1)
    V = [(x, f, u) for x in (-1, 1) for f, u in RING]          # pbuf vertex order (x, fwd, up)
    buf = struct.pack('<HHH', 0x82, len(V), HUB_SLOT * 8) + b''.join(struct.pack('<3h', *p) for p in V)
    faces = []
    for side, idx in ((-1, list(range(8))), (1, list(range(15, 7, -1)))):
        fl = 0x64C
        raw = struct.pack('<BHH3h3b', 0xFC, fl, 0, side * 32767, 0, 0, side, 0, 0) + bytes([8])
        raw += struct.pack('<8H', *[HUB_SLOT + i for i in idx])
        for i in idx:
            x, f, u = V[i]; raw += struct.pack('<HH', round(hu + hr * f / R), round(hv - hr * u / R))
        faces.append(op('face', raw))
    return [op('parthdr', PART_HDR), op('pbuf', buf)] + faces + [op('ret', b'\x00\x00')]

def apply(ops, old_delta):
    # gear parts in order: nose (C4 up -6), right main, left main (C4 up -5); wheel bottom (local up -4) -> -14
    parts = [i for i, o in enumerate(ops) if o['kind'] == 'parthdr']
    assert len(parts) == 3, parts
    c4s = [o for o in ops if o['kind'] == 'c4']
    tgt = {o['rels'][0][1]: struct.unpack_from('<3h', o['raw'], 2) for o in c4s}
    out = list(ops); inserts = []
    for pi in parts:
        pb = ops[pi + 1]; pos = tgt[pb['at']]; L = 0   # Kuoyi: keep the original tyre position, no longer struts
        r = pb['raw']; n = struct.unpack_from('<H', r, 2)[0]
        for k in range(n):
            x, f, u = struct.unpack_from('<3h', r, 6 + 6 * k)
            if u <= -1: struct.pack_into('<3h', r, 6 + 6 * k, x, f, u - L)
        j = pi + 2; slot = struct.unpack_from('<H', r, 4)[0] // 8
        P = {slot + k: struct.unpack_from('<3h', r, 6 + 6 * k) for k in range(n)}
        while ops[j]['kind'] != 'ret':
            o = ops[j]
            if o['kind'] == 'face':
                fl = struct.unpack_from('<H', o['raw'], 1)[0]; cp = 14 if fl & 0x200 else 17; k = o['raw'][cp]
                ids = struct.unpack_from('<%dH' % k, o['raw'], cp + 1)
                C = np.mean([P[i] for i in ids], 0)                 # (x, fwd, up) centre -> plane point
                if fl & 0x200: struct.pack_into('<3b', o['raw'], 11, int(round(C[0])), int(round(C[2])), int(round(C[1])))
            j += 1
        # spinning hub: F0 spin, C4 hub sub-part, then the part's own ret
        hp = hub_part(); c4at = nid()
        c4 = op('c4', struct.pack('<BB6h', 0xC4, 0, 0, -2 - L, 0, 0, 0, 0) + b'\x00\x00', rels=[(14, hp[1]['at'], 16)], at=c4at)
        inserts.append((j, [spin_op(c4at, old_delta), c4], j + 1, hp))
        print('part', hex(pb['at']), 'C4', pos, 'strut +%d' % L)
    for j, before_ret, after_ret, hp in sorted(inserts, key=lambda t: -t[0]):
        out[j:j + 1] = before_ret + [ops[j]] + hp
    return out

def hub_pic(pic_path, f18_pic):
    import sys; sys.path.insert(0, '/tmp/aw'); from tview import load_pic
    S, _ = load_pic(f18_pic); su, sv, sr = F18_HUB; hu, hv, hr = HUB_UV
    p = bytearray(open(pic_path, 'rb').read()); w, h = struct.unpack_from('<II', p, 2); rt_ = struct.unpack_from('<I', p, 0x22)[0]
    rows = [struct.unpack_from('<I', p, rt_ + 4 * r)[0] for r in range(h)]
    for dy in range(-hr - 1, hr + 2):
        for dx in range(-hr - 1, hr + 2):
            k = S[sv + dy, su + dx] if dx * dx + dy * dy <= (sr + 0.5) ** 2 else 255
            p[rows[h - 1 - (hv + dy)] + hu + dx] = k
    open(pic_path, 'wb').write(p)
