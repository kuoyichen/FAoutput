"""AW-25: main and tail rotors stop when the engine is off and turn faster with the throttle (rotor rule, AH1/ww2auto).
Each rotor's two disc frame groups (top/bottom or left/right side) get one gate F0 in front:
  target speed = 0 when HP 0 or (on the ground and thrust < 3 %), else WIDLE + thrust% * (WMAX - WIDLE) / 100;
  speed moves to the target (8 s up, 15 s down); angle += speed * dt * K (K = 5 for the tail rotor).
  speed < SHOW -> real two-blade C4 part turned to the angle (drawn in the disc's place), else the old blur disc.
Per-object state table (32 x 16 B) lives in the F0 op; clock = FA game clock 0x552928 (1/256 s)."""
import struct, os
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
from reasm import VARS
PART_HDR = bytes.fromhex('ffff00006a00080089003300b500')
uid = [0x600000]
def nid(): uid[0] += 16; return uid[0]
def op(kind, raw, rels=(), abs_=(), extra=None, at=None):
    return dict(at=at or nid(), kind=kind, raw=bytearray(raw), rels=list(rels), abs=list(abs_), extra=extra)
REV = lambda r: int(round(r * 65536))
WMAX, WIDLE, SHOW = REV(5.5), REV(1.0), REV(float(os.environ.get('SHOW', 2.5)))
ACC, DEC = round(WMAX / (8 * 256)), round(WMAX / (15 * 256))
AGL = (10 + 8) << 8                     # resting height 10 ft (F2 ymin -10) + 8 ft = airborne
BLADE_FL, BLADE_COL = int(os.environ.get('BFL', '0x0671'), 16), int(os.environ.get('BCOL', '68'))   # flat black like the body's black faces (0x7DC crashed in fa_render)
ks = Ks(KS_ARCH_X86, KS_MODE_32)
PH_BL, PH_PB, PH_R = 0x11111111, 0x22222222, 0x33333333

def func_code(fld, tbl, K, sign):
    """far function: entered by jmp from the trampoline F0 with flags+regs pushed, ebx = trampoline 'next'."""
    return f"""
    call fb
fb:
    pop edi
    movzx ecx, word ptr [0x580bec]
    test ecx, ecx
    jz disc
    cmp cx, word ptr [0x553838]
    jae disc
    mov esi, dword ptr [ecx*4 + 0x553848]
    test esi, esi
    jz disc
    xor edx, edx
    cmp word ptr [esi + 0xe], 0
    je tgt
    movzx eax, byte ptr [esi + 0x1ef]
    cmp eax, 100
    jbe thok
    mov eax, 100
thok:
    mov ebp, dword ptr [esi + 0x15]
    sub ebp, dword ptr [esi + 0x2f]
    cmp ebp, {AGL}
    jg run
    cmp eax, 3
    jb tgt
run:
    imul eax, eax, {(WMAX - WIDLE) // 100}
    add eax, {WIDLE}
    mov edx, eax
tgt:
    mov eax, ecx
    and eax, 31
    shl eax, 4
    lea edi, [edi + eax + {tbl}]
    mov eax, dword ptr [0x552928]
    cmp word ptr [edi], cx
    jne init
    mov ebp, eax
    sub ebp, dword ptr [edi + 4]
    cmp ebp, 256
    ja init
    mov dword ptr [edi + 4], eax
    mov eax, dword ptr [edi + 12]
    cmp eax, edx
    jg down
    mov esi, ebp
    imul esi, esi, {ACC}
    add eax, esi
    cmp eax, edx
    jle spd
    mov eax, edx
    jmp spd
down:
    mov esi, ebp
    imul esi, esi, {DEC}
    sub eax, esi
    cmp eax, edx
    jge spd
    mov eax, edx
spd:
    mov dword ptr [edi + 12], eax
    imul eax, ebp
    sar eax, 8
    imul eax, eax, {K * sign}
    add dword ptr [edi + 8], eax
    jmp out
init:
    mov word ptr [edi], cx
    mov dword ptr [edi + 4], eax
    mov dword ptr [edi + 8], 0x2000
    mov dword ptr [edi + 12], edx
out:
    mov eax, dword ptr [edi + 8]
    mov word ptr [ebx + {fld}], ax
    cmp dword ptr [edi + 12], {SHOW}
    jge disc
    popad
    popfd
    push {PH_BL}
    push {PH_R}
    ret
disc:
    popad
    popfd
    push {PH_PB}
    push {PH_R}
    ret
"""

PH_F = 0x44444444
TRAMP = f"""
    pushfd
    pushad
    call next
next:
    pop ebx
    mov eax, {PH_F}
    jmp eax
"""

def fix(raw, items):
    ab = []
    for ph, val, kind in items:
        i = 0
        while (a := raw.find(struct.pack('<I', ph), i)) >= 0:
            struct.pack_into('<I', raw, a, val + 0x1000); ab.append((a, kind)); i = a + 4
    return ab

def gate_ops(c4_at, pb_at, fld_off, K, sign, od):
    """trampoline F0 (the blade C4 op must follow it directly; its angle word is C4 + fld_off) + far function data op."""
    tc = bytes(ks.asm(TRAMP, 0)[0]); L = 2 + len(tc)
    fld = L - (2 + 7) + fld_off
    t = 0x1000
    for _ in range(8):
        code = bytes(ks.asm(func_code(fld, t, K, sign), 0)[0])
        t2 = len(code) - 5
        if t2 == t: break
        t = t2
    else: raise SystemExit('func size did not settle')
    fn = op('data', b'')
    fraw = bytearray(code + bytes(512))
    fn['abs'] = fix(fraw, ((PH_BL, c4_at, 'code'), (PH_PB, pb_at, 'code'), (PH_R, VARS['RESUME'] + od, 'var')))
    fn['raw'] = fraw
    traw = bytearray(b'\xF0\x00' + tc)
    tr = op('f0', traw, abs_=fix(traw, ((PH_F, fn['at'], 'code'),)))
    return tr, fn

def face(n, p, ids, col=None):
    return op('face', struct.pack('<BHH3h3b', 0xFC, BLADE_FL, BLADE_COL if col is None else col, *n, *p) + bytes([len(ids)]) + struct.pack('<%dH' % len(ids), *ids))

WHITE, RED = 146, 161                  # untextured white (F-16 canard) / red (f16_stores)

def blade_part(slot, axis, R, r0, ch, band):
    """two blades along +-axis in the rotor plane, two-sided, white with a red tip band. axis 'f' (main: plane
    x/fwd, normal up) or 'u' (tail: plane fwd/up, normal x). pbuf order (x, fwd, up); face normal/point (x, up, fwd)."""
    V = []
    rb = R - band
    for s in (1, -1):
        for r, w0 in ((r0, -ch / 2), (r0, ch / 2), (rb, ch / 2), (rb, -ch / 2), (R, ch / 2), (R, -ch / 2)):
            w = -s * w0
            V.append((round(w), round(s * r), 0) if axis == 'f' else (0, round(w), round(s * r)))
    buf = struct.pack('<HHH', 0x82, len(V), slot * 8) + b''.join(struct.pack('<3h', *p) for p in V)
    fs = []
    nrm = (0, 32767, 0) if axis == 'f' else (32767, 0, 0)
    neg = tuple(-x for x in nrm)
    for b in (0, 6):
        for q, col in (([b, b + 1, b + 2, b + 3], WHITE), ([b + 3, b + 2, b + 4, b + 5], RED)):
            P = [V[i] for i in q]
            c = tuple(round(sum(p[k] for p in P) / 4) for k in range(3))
            pt = (c[0], c[2], c[1]); ids = [slot + i for i in q]
            fs.append(face(nrm, pt, ids, col)); fs.append(face(neg, pt, ids[::-1], col))
    return [op('parthdr', PART_HDR), op('pbuf', buf)] + fs + [op('ret', b'\x00\x00')]

ROTORS = [
    dict(name='main', nrm='up', pos=(0, 22, 0), fld=8, K=1, sign=1, slot=820, axis='f', R=57, r0=2, ch=4, band=5, inline=False),
    dict(name='tail', nrm='x', pos=(-8, 10, -82), fld=10, K=5, sign=1, slot=840, axis='u', R=12, r0=1, ch=2, band=2, inline=True),
]

def apply(ops, od):
    idx = lambda at: next(i for i, o in enumerate(ops) if o['at'] == at)
    groups = []
    for i, o in enumerate(ops):
        if o['kind'] == 'frames' and ops[i - 1]['kind'] == 'pbuf' and struct.unpack_from('<H', ops[i - 1]['raw'], 4)[0] == 740 * 8:
            j = i + 1
            while ops[j]['kind'] != 'jmp48': j += 1
            n = struct.unpack_from('<3h', ops[i + 1]['raw'], 5)
            groups.append(dict(pb=ops[i - 1]['at'], pbi=i - 1, end=ops[j]['rels'][0][1], n=n))
    assert len(groups) == 4, groups
    parts = []; funcs = []
    ph_at = next(o['at'] for o in ops if o['kind'] == 'parthdr')
    for R in ROTORS:
        k_ = 1 if R['nrm'] == 'up' else 0
        g = sorted([x for x in groups if abs(x['n'][k_]) == 32767], key=lambda x: x['pbi'])
        assert len(g) == 2, (R['name'], g)
        g1, g2 = g
        assert g2['pb'] == g1['end'], 'groups not consecutive'
        pb = ops[idx(g1['pb'])]
        hp = blade_part(R['slot'], R['axis'], R['R'], R['r0'], R['ch'], R['band'])
        x, u, f = R['pos']
        c4 = op('c4', struct.pack('<BB6h', 0xC4, 0, x, u, f, 0, 0, 0) + b'\x00\x00', rels=[(14, hp[1]['at'], 16)])
        old = pb['at']; pb['at'] = nid()
        gt, fn = gate_ops(c4['at'], pb['at'], R['fld'], R['K'], R['sign'], od); gt['at'] = old   # takes over the label
        funcs.append(fn)
        jmp = op('jmp', b'\x38\0\0', rels=[(1, g2['end'], 3)])
        k = idx(pb['at'])
        ops[k:k] = [gt, c4, jmp] + (hp if R['inline'] else [])
        parts += [] if R['inline'] else hp
        print('rotor', R['name'], 'gate', hex(old), 'end', hex(g2['end']), 'normal', g1['n'], g2['n'])
    ph = idx(ph_at)
    return ops[:ph] + parts + funcs + ops[ph:]
