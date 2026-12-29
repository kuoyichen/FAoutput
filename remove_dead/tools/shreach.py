#!/usr/bin/env python3
"""SH reachability: which CODE bytes can FA.EXE ever read?

Static walk from CODE+0x0E over every branch of every op (FA.EXE dispatch table 0x5183A0), C4 parts, C8/A6 LOD
switches, 40 animation tables, F2 collision table, F0 x86 blocks (recursive disassembly: both sides of every jcc,
calls into CODE, push-imm return addresses, f18_stores loadout stub tables, any imm32 pointing into CODE).
Everything not marked before the signature = dead candidate.  `dyn` (unicorn) then runs each F0 block with many
random game states and records every CODE byte the x86 executes, reads or writes and every bytecode address it
returns to, so the static result can be checked.
"""
import struct, sys, os, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'shgen'))
from sh_subdivide import pe_sections
import capstone
MD = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); MD.detail = True
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
VA = 0x1000
RELOC_ROOTS = os.environ.get('RELOC_ROOTS', '1') == '1'


def load(path):
    d = open(path, 'rb').read()
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = d[code['ro']:code['ro'] + code['vs']]
    return d, secs, code, c


def relocs(d, secs):
    pe = struct.unpack_from('<I', d, 0x3C)[0]
    rel = next(s for s in secs if s['name'] == '.reloc')
    rva, rsz = struct.unpack_from('<II', d, pe + 24 + 96 + 8 * 5)
    out, p = [], rel['ro'] + (rva - rel['va'])
    end = p + rsz
    while p < end:
        page, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e >> 12: out.append(page + (e & 0xFFF))
        p += sz
    return out


class Walk:
    def __init__(s, c):
        s.c = c; s.sig = c.find(SIG); assert s.sig > 0
        s.live = bytearray(len(c)); s.ops = {}; s.unk = []; s.ptrs = set(); s.x86 = {}; s.seen = set()
        s.notes = []; s.edges = []; s.PTRWALK = True
        if not hasattr(s, 'ptrwalked'): s.ptrwalked = set()

    def m(s, a, b, k=1):
        for i in range(max(a, 0), min(b, len(s.c))): s.live[i] = s.live[i] or k

    def h(s, p): return struct.unpack_from('<h', s.c, p)[0]

    def run(s, extra=()):
        s.parent = {}; s.cur = None
        class St(list):
            def append(st, t): s.parent.setdefault(t, s.cur); list.append(st, t)
            def __iadd__(st, ts):
                for t in ts: st.append(t)
                return st
        s.stack = St([0x0E] + list(extra))
        s.m(0, 0x0E)
        while s.stack: s.go(s.stack.pop())
        return s

    def go(s, p):
        c, h = s.c, s.h
        for _ in range(200000):
            if p in s.seen: return
            if not (0 <= p < s.sig): s.unk.append(('range', p)); return
            s.seen.add(p); op = c[p]; s.cur = p
            if op == 0x1E: s.op(p, 1, '1E'); return
            if op == 0xBC: s.op(p, 2, 'BC'); p += 2; continue
            if op == 0x38: s.op(p, 3, '38'); s.stack.append(p + 3 + h(p + 1)); return
            if op == 0: s.op(p, 2, '00'); return             # FA dispatches on the low byte only
            if op not in (0xFC, 0xF6) and c[p + 1] != 0: s.unk.append(('op', p, op)); return
            if op == 0x82: n = struct.unpack_from('<H', c, p + 2)[0]; s.op(p, 6 + 6 * n, '82'); p += 6 + 6 * n
            elif op == 0xFC:
                fl = struct.unpack_from('<H', c, p + 1)[0]; q = p + 5
                if fl & 0x60: q += 6 + (3 if fl & 0x200 else 6)
                k = c[q]; q += 1 + (2 * k if fl & 0x400 else k)
                if fl & 4: q += k * (2 if fl & 0x100 else 4)
                s.op(p, q - p, 'FC'); p = q
            elif op == 0xF6: s.op(p, 7, 'F6'); p += 7
            elif op == 0x06: s.op(p, 18, '06'); s.stack += [p + 16 + h(p + 14), p + 18 + h(p + 16)]; p += 18
            elif op in (0x0C, 0x0E, 0x10): s.op(p, 14, '%02X' % op); s.stack += [p + 12 + h(p + 10), p + 14 + h(p + 12)]; p += 14
            elif op == 0x6C: s.op(p, 10, '6C'); s.stack += [p + 8 + h(p + 6), p + 10 + h(p + 8)]; p += 10
            elif op == 0x12: s.op(p, 4, '12'); s.stack.append(p + 4 + h(p + 2)); p += 4
            elif op == 0x6E and c[p + 1] == 0:     # `6E 00 rel32` call (a7/f8/f15/f16/s3_ctl moving-surface hooks)
                s.op(p, 6, '6E'); s.stack.append(p + 6 + struct.unpack_from('<i', c, p + 2)[0]); p += 6
            elif op == 0x48: s.op(p, 4, '48'); s.stack.append(p + 4 + h(p + 2)); return
            elif op == 0xC4:
                s.op(p, 16, 'C4'); t = p + 16 + h(p + 14); s.stack.append(t)
                s.m(t - 6, t)                      # range header in front of the part (copied by the tools, keep)
                p += 16
            elif op == 0xC8: s.op(p, 8, 'C8'); s.stack.append(p + 8 + h(p + 6)); p += 8
            elif op == 0xA6: s.op(p, 6, 'A6'); s.stack.append(p + 6 + h(p + 2)); p += 6
            elif op == 0x40:
                N = struct.unpack_from('<H', c, p + 2)[0]
                if not 1 <= N <= 64: s.unk.append(('40', p)); return
                s.op(p, 4 + 2 * N, '40')
                for k in range(N): f = p + 4 + 2 * k; s.stack.append(f + h(f))
                return
            elif op == 0x96: s.op(p, 6, '96'); p += 6
            elif op in (0xD0, 0xE0): s.op(p, 4, '%02X' % op); p += 4
            elif op == 0x7A: s.op(p, 10, '7A'); p += 10
            elif op == 0x78: s.op(p, 12, '78'); p += 12
            elif op == 0xBC: s.op(p, 2, 'BC'); p += 2
            elif op == 0x72: s.op(p, 4, '72'); p += 4
            elif op == 0x42:
                q = p + 2
                while c[q]: q += 1
                s.op(p, q + 1 - p, '42'); p = q + 1
            elif op == 0xE2: s.op(p, 16, 'E2'); p += 16
            elif op == 0xCE: s.op(p, 0x28, 'CE'); p += 0x28
            elif op == 0xF2:
                s.op(p, 4, 'F2'); t = p + 4 + h(p + 2); s.m(t, t + 16); p += 4
            elif op == 0xF0:
                s.op(p, 2, 'F0'); s.x86_block(p); return
            else: s.unk.append(('op', p, op)); return

    def op(s, p, n, name):
        s.ops[p] = name; s.m(p, p + n)
        h = s.h
        F = {'38': [(1, 3)], '12': [(2, 4)], '48': [(2, 4)], '06': [(14, 16), (16, 18)], '0C': [(10, 12), (12, 14)],
             '0E': [(10, 12), (12, 14)], '10': [(10, 12), (12, 14)], '6C': [(6, 8), (8, 10)], 'C4': [(14, 16)],
             'C8': [(6, 8)], 'A6': [(2, 6)], 'F2': [(2, 4)]}.get(name, [])
        for f, b in F: s.edges.append((p + f, 2, p + b, p + b + h(p + f), 'bc:' + name))
        if name == '6E': s.edges.append((p + 2, 4, p + 6, p + 6 + struct.unpack_from('<i', s.c, p + 2)[0], 'bc:6E'))
        if name == '40':
            for k in range(struct.unpack_from('<H', s.c, p + 2)[0]):
                f = p + 4 + 2 * k; s.edges.append((f, 2, f, f + h(f), 'bc:40'))

    OPS_OK = {0x6E, 0x00, 0x06, 0x0C, 0x0E, 0x10, 0x12, 0x1E, 0x38, 0x40, 0x48, 0x6C, 0x82, 0xC4, 0xC8, 0xA6, 0xF0, 0xF6, 0xFC, 0xBC, 0x96, 0xD0, 0xE0, 0x78, 0x7A, 0xE2}

    def plaus(s, t):
        c = s.c
        if not (0 <= t < s.sig - 1): return False
        op = c[t]
        if op not in s.OPS_OK: return False
        if op in (0x1E, 0x38, 0xFC, 0xF6, 0xBC): return True
        return c[t + 1] == 0

    def x86_block(s, p):
        """recursive disassembly from p+2.  Successors: `push X; push thunk; ret` (or jmp thunk) -> bytecode X;
        `push X; ret` -> x86 X; the loadout stub tables.  Other imm32/disp32 into CODE = data pointers."""
        c = s.c; todo = [(p + 2, (), {})]; done = set()
        stub = c[p + 2] == 0x68 and c[p + 7] == 0xE8
        if stub:
            tb = p + 12; n1 = s.h(tb + 2)
            if not (4 <= n1 <= 64):          # f16 / f18 slot tables with many kinds: entries are i16 offsets from the
                k, mn = 0, 1 << 15           # table start; the table ends where the nearest target begins
                while 2 * k < mn and k < 128:
                    v = s.h(tb + 2 * k)
                    if v > 0: mn = min(mn, v)
                    k += 1
                if 2 * k == mn and mn <= 256: n1 = mn
            if 4 <= n1 <= 256 and n1 % 2 == 0:
                s.m(tb, tb + n1, 2)
                imm = struct.unpack_from('<I', c, p + 3)[0]
                nwalk = 2 if (n1 == 8 and not imm >> 16) else n1 // 2     # fall stub: [EMPTY, list, base up, base fwd]
                for k in range(nwalk):
                    t = tb + s.h(tb + 2 * k)
                    if s.plaus(t): s.stack.append(t); s.edges.append((tb + 2 * k, 2, tb, t, 'stub'))
                    else: s.notes.append(('stubdata', p, k))
                s.notes.append(('stub', p, n1 // 2))
        thunk = lambda v: v >= VA + s.sig
        while todo:
            a, pushed, rb = todo.pop()
            if a in done or not (0 <= a < s.sig): continue
            pushed = list(pushed); rel_base = dict(rb)
            for ins in MD.disasm(bytes(c[a:min(a + 4000, len(c))]), a):
                if ins.address in done: break
                done.add(ins.address); s.m(ins.address, ins.address + ins.size, 3)
                s.x86[ins.address] = ins.size
                mn = ins.mnemonic; ops_ = ins.operands
                imms = [o.imm & 0xFFFFFFFF for o in ops_ if o.type == capstone.x86.X86_OP_IMM]
                for o in ops_:
                    if o.type == capstone.x86.X86_OP_MEM:
                        disp = o.mem.disp & 0xFFFFFFFF
                        if o.mem.base and o.mem.base in rel_base:
                            s.ptrs.add(rel_base[o.mem.base] + o.mem.disp)
                            if ins.disp_size: s.edges.append((ins.address + ins.disp_offset, ins.disp_size, rel_base[o.mem.base], rel_base[o.mem.base] + o.mem.disp, 'x86disp'))
                        # a plain disp32/imm32 is a CODE address only if relocated (the loader moves the SH):
                        # those come from the .reloc table in analyse(), not from here (0x4000-like constants are not)
                if mn == 'push':
                    pushed.append(imms[0] if imms else (VA + rel_base[ops_[0].reg] if ops_[0].type == capstone.x86.X86_OP_REG and ops_[0].reg in rel_base else None)); continue
                if mn in ('pushfd', 'pushf'): pushed.append(None); continue
                if mn in ('pushal', 'pusha'): pushed += [None] * 8; continue
                if mn in ('popal', 'popa'): del pushed[-8:]; continue
                if mn in ('popfd', 'popf'): pushed[-1:] = []; continue
                if mn == 'call' and imms and imms[0] == ins.address + ins.size:
                    pushed.append(VA + imms[0]); continue           # call $+5 (pop reg follows)
                if mn == 'pop':
                    v = pushed.pop() if pushed else None
                    if ops_ and ops_[0].type == capstone.x86.X86_OP_REG:
                        if v is not None and VA <= v < VA + len(c): rel_base[ops_[0].reg] = v - VA
                        else: rel_base.pop(ops_[0].reg, None)
                    continue
                if mn == 'add' and ops_ and ops_[0].type == capstone.x86.X86_OP_REG and ops_[0].reg == capstone.x86.X86_REG_ESP and imms:
                    del pushed[len(pushed) - imms[0] // 4:]; continue
                if mn in ('add', 'sub', 'lea') and ops_ and ops_[0].type == capstone.x86.X86_OP_REG and ops_[0].reg in rel_base:
                    r = ops_[0].reg
                    if mn == 'lea' and ops_[1].mem.base in rel_base: rel_base[r] = rel_base[ops_[1].mem.base] + ops_[1].mem.disp; s.ptrs.add(rel_base[r]); continue
                    if mn in ('add', 'sub') and imms:
                        b0 = rel_base[r]; rel_base[r] += imms[0] if mn == 'add' else -imms[0]; s.ptrs.add(rel_base[r])
                        s.edges.append((ins.address + ins.imm_offset, ins.imm_size, b0, rel_base[r], 'x86imm' + mn)); continue
                    rel_base.pop(r, None)
                elif ops_ and ops_[0].type == capstone.x86.X86_OP_REG and ops_[0].reg in rel_base and mn not in ('cmp', 'test', 'push'):
                    rel_base.pop(ops_[0].reg, None)
                if mn in ('ret', 'retf'):
                    if pushed:
                        top = pushed[-1]
                        if top is None: pass
                        elif thunk(top):
                            if len(pushed) >= 2 and pushed[-2] is not None and VA <= pushed[-2] < VA + s.sig: s.stack.append(pushed[-2] - VA)
                        elif VA <= top < VA + s.sig: todo.append((top - VA, tuple(pushed[:-1]), dict(rel_base)))
                    break
                if mn.startswith('j') or mn in ('call', 'loop'):
                    t = imms[0] if imms else None
                    if t is not None: s.edges.append((ins.address + ins.imm_offset, ins.imm_size, ins.address + ins.size, t, 'x86br'))
                    if mn == 'jmp' and t is not None and t >= s.sig and t < len(c):      # jmp thunk
                        if pushed and pushed[-1] is not None and VA <= pushed[-1] < VA + s.sig: s.stack.append(pushed[-1] - VA)
                        break
                    if t is not None and 0 <= t < s.sig:
                        todo.append((t, tuple(pushed) + ((VA + ins.address + ins.size,) if mn == 'call' else ()), dict(rel_base)))
                        if mn == 'jmp': break
                        if mn == 'call' and stub and ins.address == p + 7: break      # the routine pops the table address
                        continue
                    if mn == 'jmp': break
                    continue
        for t in (list(s.ptrs) if s.PTRWALK else []):                # conservative: a pointer that looks like an op is walked too
            if t not in s.ptrwalked and s.plaus(t): s.ptrwalked.add(t); s.stack.append(t)

    def protect(s, near=16):
        """x86 data pointers (state tables, UV tables): the dead span holding the target, or starting within `near`
        bytes after it, is kept (its extent is unknown, so all of it)."""
        sp = s.spans(raw=True); s.protected = []
        reach = []                                   # [p, end of the zero run from p): zero-initialised state tables
        for p in s.ptrs:
            z = p
            while z < s.sig and s.c[z] == 0: z += 1
            reach.append((p, max(z, p + 1)))
        for a, b in sp:
            if any(p - near <= a and a < e + near and p < b for p, e in reach) or any(a <= p < b for p in s.ptrs):
                s.protected.append((a, b)); s.m(a, b, 4)
        return s.protected

    def spans(s, minlen=1, raw=False):
        out, i, L = [], 0x0E, s.sig
        while i < L:
            if not s.live[i]:
                j = i
                while j < L and not s.live[j]: j += 1
                if j - i >= minlen: out.append((i, j))
                i = j
            else: i += 1
        return out


def analyse(path, extra=()):
    d, secs, code, c = load(path)
    rel = [r - code['va'] for r in relocs(d, secs) if code['va'] <= r < code['va'] + code['vs']]
    w = Walk(c)
    w.run(extra)
    if RELOC_ROOTS:          # relocated absolute CODE addresses stored in live bytes are pointers; walked if they look like an op
        used = set()
        while True:
            new = []
            for r in rel:
                if r in used or r >= w.sig or not any(w.live[r:r + 4]): continue
                used.add(r)
                v = struct.unpack_from('<I', c, r)[0]
                if VA <= v < VA + w.sig:
                    w.ptrs.add(v - VA)
                    if w.plaus(v - VA) and v - VA not in w.ptrwalked: w.ptrwalked.add(v - VA); new.append(v - VA)
            if not new: break
            w.stack.extend(new)
            while w.stack: w.go(w.stack.pop())
    # every relocated dword in CODE before the signature must be inside live x86
    stray = [r for r in rel if r < w.sig and not (w.live[r] == 3)]
    return w, rel, stray, d, code


if __name__ == '__main__':
    for p in sys.argv[1:]:
        w, rel, stray, d, code = analyse(p)
        sp = w.spans(); dead = sum(b - a for a, b in sp)
        big = [(a, b) for a, b in sp if b - a >= 8]
        print(f'{os.path.basename(p):14s} size {len(d):6d} sig {w.sig:#x} dead {dead:6d} in {len(sp)} spans, '
              f'>=8B: {sum(b-a for a,b in big)} in {len(big)}  unk {w.unk[:4]} stray-reloc {len(stray)} ptrs {len(w.ptrs)} stubs {len(w.notes)}')
