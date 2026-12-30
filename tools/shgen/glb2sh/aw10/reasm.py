"""Disassemble the AIRWOLF high-LOD block (CODE 0x5A .. end of gear parts) into ops, re-emit it with Asm.
Grammar = what airwolf.py emits. Dead bytes after deletion jumps (38 not right after a 06) are dropped."""
import struct, sys
sys.path.insert(0, '/home/user/aw/tools/shgen/glb2sh'); sys.path.insert(0, '/home/user/aw/tools/shgen')
from sh_subdivide import pe_sections
R0, R1 = 0x5A, 0x478E
VARS = {'GEARDOWN': 0x6350, 'GEARPOS': 0x6356, 'RESUME': 0x635C}

def code_of(d):
    pe, opt, secs = pe_sections(bytes(d)); co = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, co, bytes(d[co['ro']:co['ro'] + co['vs']])

def face_len(c, p):
    fl = struct.unpack_from('<H', c, p + 1)[0]
    cp = p + 14 if fl & 0x200 else p + 17
    k = c[cp]; n = cp + 1 + (2 * k if fl & 0x400 else k)
    if fl & 0x04: n += (2 * k if fl & 0x100 else 4 * k)
    return n - p

def disasm(c, hok_tail):
    """returns ops list: dicts {at, kind, raw(bytearray), rels:[(field_off, target, base_kind)], abs:[(off, target_kind, val)]}"""
    end = c.find(hok_tail, R0)
    assert end > 0
    ops = []; p = R0
    def add(kind, n, rels=(), abs_=(), extra=None):
        nonlocal p
        ops.append(dict(at=p, kind=kind, raw=bytearray(c[p:p + n]), rels=list(rels), abs=list(abs_), extra=extra)); p += n
    # 82 + verts
    n = struct.unpack_from('<H', c, p + 2)[0]; add('buf', 6 + 6 * n)
    while c[p] == 0xF6: add('f6', 7)
    assert c[p] == 0x38; t = p + 3 + struct.unpack_from('<h', c, p + 1)[0]
    add('jmp', 3, [(1, t, 3)])
    add('trailer', 18, extra='TRAILER'); add('ret1e', 2, extra='RET1E')
    prev = None; in_part = False
    while p < end:
        o = c[p]
        if o == 0x06:
            add('node', 18, [(14, p + 16 + struct.unpack_from('<h', c, p + 14)[0], 16),
                             (16, p + 18 + struct.unpack_from('<h', c, p + 16)[0], 18)])
        elif o == 0x38:
            t = p + 3 + struct.unpack_from('<h', c, p + 1)[0]
            if prev == 'node': add('jmp', 3, [(1, t, 3)])
            else:                                   # deletion / shortened-face skip: drop jump + dead bytes
                assert 0 < t - p < 64, hex(p); p = t; prev = 'skip'; continue
        elif o == 0xFC: add('face', face_len(c, p))
        elif o == 0x00 and c[p + 1] == 0: add('ret', 2)
        elif o == 0x40 and c[p + 1] == 0:
            k = struct.unpack_from('<H', c, p + 2)[0]
            rels = [(4 + 2 * i, p + 4 + 2 * i + struct.unpack_from('<h', c, p + 4 + 2 * i)[0], 4 + 2 * i) for i in range(k)]
            add('frames', 4 + 2 * k, rels)
        elif o == 0x48 and c[p + 1] == 0: add('jmp48', 4, [(2, p + 4 + struct.unpack_from('<h', c, p + 2)[0], 4)])
        elif o == 0xC4: add('c4', 16, [(14, p + 16 + struct.unpack_from('<h', c, p + 14)[0], 16)])
        elif o == 0xF0:
            q = p + 2
            if c[q:q + 3] == b'\x66\x83\x3D':           # cond: cmp word[var],1 ; jne rel32 ; push ret ; push resume ; ret
                n = 2 + 3 + 4 + 1 + 6 + 5 + 5 + 1
                jt = p + 16 + struct.unpack_from('<i', c, p + 12)[0]
                add('f0', n, [(12, jt, 16, 'r32')], [(5, 'var'), (17, 'code'), (22, 'var')])
            elif c[q:q + 5] == b'\xE8\x00\x00\x00\x00':   # patch_c4
                r = q + 5 + 3 + 4 + 2 + 4               # after mov ax,[var]
                s = c.find(b'\x66\x89\x43', r, r + 16); n = s + 4 + 11 - p
                add('f0', n, [], [(q + 5 + 3 + 4 + 2 - p, 'var'), (s + 5 - p, 'code'), (s + 10 - p, 'var')], extra='patch')
            elif c[q] == 0x68:                          # else-resume: push L_end ; push resume ; ret
                add('f0', 2 + 11, [], [(3, 'code'), (8, 'var')], extra='else')
            else: raise Exception('F0 at %x' % p)
        elif c[p:p + 14] == bytes.fromhex('ffff00006a00080089003300b500'): add('parthdr', 14)
        elif o == 0x82:
            n = struct.unpack_from('<H', c, p + 2)[0]; add('pbuf', 6 + 6 * n)
            while c[p] == 0xF6: add('f6', 7)
        else: raise Exception('op %02x at %x' % (o, p))
        prev = ops[-1]['kind']
    assert p == end, (hex(p), hex(end))
    return ops, end

def emit(ops, old_delta, new_delta_fn):
    """re-emit; returns (blob, relocs, labels, newpos map)"""
    from shasm import Asm
    def build(delta):
        a = Asm(R0); pos = {}; fix = []
        for op in ops:
            pos[op['at']] = a.here()
            if op['extra'] == 'else': pos[op['at'] + 2] = a.here() + 2      # cond's jne lands after the F0 00
            if op['extra'] in ('TRAILER', 'RET1E'): a.label(op['extra'])
            op['new'] = a.here(); a.emit(bytes(op['raw']))
        # fix relative fields
        b = a.b
        for op in ops:
            for r in op['rels']:
                fo, t, base = r[:3]
                if t not in pos: raise Exception('target %x not an op start (from %x)' % (t, op['at']))
                nt = pos[t]
                if len(r) == 4: struct.pack_into('<i', b, op['new'] - R0 + fo, nt - (op['new'] + base))
                else:
                    v = nt - (op['new'] + base); assert -32768 <= v < 32768; struct.pack_into('<h', b, op['new'] - R0 + fo, v)
        relocs = []
        for op in ops:
            for fo, kind in op['abs']:
                o = op['new'] - R0 + fo; val = struct.unpack_from('<I', op['raw'], fo)[0] - 0x1000
                if kind == 'var':
                    names = [k for k, v in VARS.items() if v + old_delta == val]; assert names, hex(val)
                    nv = VARS[names[0]] + delta
                else:
                    assert val in pos, hex(val); nv = pos[val]
                struct.pack_into('<I', b, o, nv + 0x1000); relocs.append(op['new'] + fo)
        # patch_c4 imm32 (c4_at - pop_at) stays valid: block contiguous
        labs = dict(a.labels); return bytes(b), relocs, labs, pos
    blob, _, _, _ = build(0)
    delta = len(blob) - (R1 - R0)
    blob, relocs, labs, pos = build(delta)
    return blob, relocs, labs, pos, delta
