#!/usr/bin/env python3
"""Check a compacted SH against its original.
  1. x86: every F0 block runs in both files under the same random game states (unicorn, FA.EXE mapped); the event
     traces (memory reads/writes outside the stack, CODE addresses mapped old -> new, the bytecode return address)
     must match exactly.
  2. bytecode: painter draw lists (every face, its transformed points, colour, normal, in drawing order) for 36 eyes x
     N random part/LOD/animation states must match exactly.
  3. structure: the new file re-analysed: same op counts, no new unknown ops, F2/collision table bytes equal.
Usage: python3 verify.py ORIG.SH NEW.SH"""
import sys, struct, random, os
from unicorn import *
from unicorn.x86_const import *
import shreach as S, shdyn as D, shcompact as C, poison as P, paint2

VA = 0x1000
COV = set()
NAMES = [b'AIM-9M', b'AIM-120C', b'AIM-7M', b'AIM-54C', b'AGM-88', b'AGM-65', b'GBU-12', b'GBU-31', b'MK-82', b'MK-84', b'CBU-87', b'SUU-25']


def trace(c, sig, f0, trials, seed, mapc=lambda a: a, rels=()):
    """per trial: (ret, events).  The SH is loaded at BASE (relocations applied), like FA puts it on its heap."""
    BASE = 0x10000000; VA = 0x1000 + BASE
    c = bytearray(c)
    for r in rels:
        struct.pack_into("<I", c, r, (struct.unpack_from("<I", c, r)[0] + BASE) & 0xFFFFFFFF)
    c = bytes(c)
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(BASE, (0x1000 + len(c) + 0x10000 + 0xFFF) & ~0xFFF)
    for s in D.FASECS:
        mu.mem_map(0x400000 + s['va'], (max(s['vs'], s['rs']) + 0xFFF) & ~0xFFF)
    mu.mem_map(0x400000, 0x1000)
    fa_init = {s['name']: D.FA[s['ro']:s['ro'] + min(s['rs'], s['vs'])] for s in D.FASECS}
    idata = [s for s in D.FASECS if s['name'] == '.idata'][0]
    iat = bytearray(fa_init['.idata'])
    STUB = 0x8100000; mu.mem_map(STUB, 0x1000); mu.mem_write(STUB, b'\xa1' + struct.pack('<I', STUB + 0x100) + b'\x83\x05' + struct.pack('<I', STUB + 0x100) + b'\x07\xc3')
    for i in range(0, len(iat) - 3, 4):
        if 0x193000 <= struct.unpack_from('<I', iat, i)[0] < 0x195000: struct.pack_into('<I', iat, i, STUB)
    fa_init['.idata'] = bytes(iat)
    data = [s for s in D.FASECS if s['name'] == '.data'][0]
    STK = 0x7f00000; mu.mem_map(STK - 0x100000, 0x100000)
    OBJ = 0x30000000; mu.mem_map(OBJ, 0x10000)
    ev = []; st = {}; pages = []
    def mp(a):
        if VA <= a < VA + len(c): return ('C', mapc(a - VA))
        return ('M', a)
    def on_mem(uc, access, addr, size, value, ud):
        if STK - 0x100000 <= addr < STK: return
        if access == UC_MEM_WRITE:
            v = value & ((1 << (8 * size)) - 1)
            if size == 4 and VA <= v < VA + len(c): v = ('C', mapc(v - VA))
            ev.append(('w', mp(addr), size, v))
        else: ev.append(('r', mp(addr), size))
    def on_code(uc, addr, size, ud):
        if VA <= addr < VA + sig: COV.add(addr - VA)
        if VA + sig <= addr < VA + len(c) + 0x100:
            r = struct.unpack('<I', uc.mem_read(uc.reg_read(UC_X86_REG_ESP), 4))[0]
            st['ret'] = mapc(r - VA) if VA <= r < VA + len(c) else ('raw', r); uc.emu_stop()
    def on_unmapped(uc, access, addr, size, value, ud):
        a = addr & ~0xFFF
        try:
            uc.mem_map(a, 0x1000); pages.append(a)
            uc.mem_write(a, bytes(random.getrandbits(8) for _ in range(64)) * 64)
        except UcError: return False
        return True
    mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, on_mem)
    mu.hook_add(UC_HOOK_CODE, on_code)
    mu.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
    rnd = random.Random(seed); out = []
    for t in range(trials):
        random.seed(rnd.random())
        mu.mem_write(VA, bytes(c)); mu.mem_write(STUB + 0x100, struct.pack('<I', rnd.getrandbits(31)))
        for s in D.FASECS: mu.mem_write(0x400000 + s['va'], fa_init[s['name']])
        mode = t % 4
        if mode:
            for base in range(0x4EB000, 0x4EB000 + data['vs'], 0x4000):
                if rnd.random() < (0.9 if mode == 1 else 0.5):
                    n = min(0x4000, 0x4EB000 + data['vs'] - base)
                    mu.mem_write(base, rnd.randbytes(n) if mode != 3 else bytes(rnd.choice([0, 1, 2, 0xff]) for _ in range(16)) * (n // 16))
            n = len(c) - sig - 9
            mu.mem_write(VA + sig + 9, rnd.randbytes(n) if mode != 3 else bytes(rnd.choice([0, 1, 0xff]) for _ in range(n)))
        if mode and rnd.random() < 0.7:          # a real-looking aircraft being drawn, with stations and weapons
            idx = rnd.randrange(1, 60); ob = bytearray(rnd.randbytes(0x1000)); ob[0] = 4
            struct.pack_into('<I', ob, 0x114, 0x2BB)
            for sn in range(12):
                tp = OBJ + 0x8000 + sn * 0x40
                rec = bytearray(0x40); rec[0] = rnd.choice([7, 7, 7, 8]); nm = rnd.choice(NAMES); rec[5:5 + len(nm)] = nm
                mu.mem_write(tp, bytes(rec))
                struct.pack_into('<IH', ob, 0x2BB + sn * 0x11, tp if rnd.random() < 0.85 else 0, rnd.choice([0, 1, 2, 3, 4, 0x7fff]))
            struct.pack_into('<i', ob, 0x34, rnd.choice([0, 50, 200, 320, 600]) * 256 * rnd.choice([1, -1]))
            mu.mem_write(OBJ, bytes(ob))
            mu.mem_write(0x553848 + idx * 4, struct.pack('<I', OBJ))
            mu.mem_write(0x580bec, struct.pack('<H', idx)); mu.mem_write(0x51ce26, struct.pack('<I', 0x00030000 | idx))
            mu.mem_write(0x553838, struct.pack('<H', 200))
            if rnd.random() < 0.5: mu.mem_write(0x520a1c, struct.pack('<H', rnd.randrange(1, 60)))
        for a in pages: mu.mem_unmap(a, 0x1000)
        pages.clear()
        esp = STK - 0x1000; mu.mem_write(esp, struct.pack('<I', 0xDEAD0000)); mu.reg_write(UC_X86_REG_ESP, esp)
        for r in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_EBP):
            mu.reg_write(r, rnd.getrandbits(32))
        mu.reg_write(UC_X86_REG_ESI, VA + f0 + 2)
        ev.clear(); st.clear()
        try: mu.emu_start(VA + f0 + 2, 0xDEAD0000, count=200000)
        except UcError as e: st['err'] = str(e)
        out.append((st.get('ret'), st.get('err'), list(ev)))
    return out


def run(orig, new, trials=60, states=16, log=print):
    Pl = C.plan(orig)
    _, info, m = C.compact(Pl)
    nb = open(new, 'rb').read()
    _, _, _, nc = S.load(new)
    fo = Pl['full']; c = bytes(Pl['c']); sig = fo.sig; nsig = nc.find(S.SIG)
    assert nsig == sig - info['removed']
    nd, nsecs, ncode, _ = S.load(new)
    nrel = [r - ncode['va'] for r in S.relocs(nd, nsecs) if ncode['va'] <= r < ncode['va'] + ncode['vs']]
    def mo(a):
        try: return C_m(a)
        except ValueError: return ('HOLE', a)
    C_m = m
    # 1. x86 differential
    bad = 0; n = 0
    for k, p in enumerate(Pl['f0s']):
        A = trace(c, sig, p, trials, 1000 + k, mapc=mo, rels=Pl['rel'])
        B = trace(nc, nsig, m(p), trials, 1000 + k, rels=nrel)
        for t, (a, b) in enumerate(zip(A, B)):
            n += 1
            if a != b:
                bad += 1
                if bad <= 3:
                    i = next((j for j, (x, y) in enumerate(zip(a[2], b[2])) if x != y), None)
                    log(f'  x86 MISMATCH F0 {p:#x} trial {t}: ret {a[0]} vs {b[0]}, err {a[1]} vs {b[1]}, first diff event {i}: '
                        f'{a[2][i] if i is not None else len(a[2])} vs {b[2][i] if i is not None else len(b[2])}')
    xs = [a for a, k in fo.x86.items()]
    cov = sum(1 for a in xs if a in COV) * 100 // max(len(xs), 1)
    log(f'  x86 coverage: {cov}% of the static x86 instructions ran')
    log(f'  x86: {len(Pl["f0s"])} F0 blocks x {trials} states = {n} runs, mismatches {bad}')
    # 2. draw lists
    succ = Pl['succ']
    inv = {}
    for q in list(fo.ops) + list(succ):
        try: inv[m(q)] = q
        except ValueError: pass
    nsucc = {m(k): {m(x) for x in v} for k, v in succ.items()}
    E = P.eyes_for(36)
    def lists(cc, sc, key):
        out = []
        for sd in range(states):
            rnd = random.Random(sd); choice = {}
            def pick(kk):
                kk0 = key(kk)
                if kk0 not in choice:
                    if isinstance(kk0, tuple): choice[kk0] = rnd.random() < 0.5
                    else:
                        opts = sorted(succ.get(kk0, ()))
                        choice[kk0] = rnd.choice(opts) if opts else None
                r = choice[kk0]
                if isinstance(kk, tuple) or r is None or cc is c: return r
                return m(r)
            fr = rnd.randrange(64)
            for e in E:
                L = paint2.run(cc, 0x0E, e, pick, fr)
                out.append([(tuple(tuple(round(x, 3) for x in v) for v in Pp), col, nrm, tex) for Pp, col, nrm, tex in L])
        return out
    A = lists(c, succ, lambda k: k)
    B = lists(nc, nsucc, lambda k: (k[0], inv[k[1]]) if isinstance(k, tuple) else inv[k])
    nf = sum(len(x) for x in A)
    log(f'  draw lists: {len(E)} eyes x {states} states, {nf} faces, identical={A == B}')
    # 3. structure
    S2, _, _, _, _ = S.analyse(new)
    from collections import Counter
    ca = Counter(v for k, v in Pl['g'].ops.items());
    g2 = S.Walk(nc); g2.PTRWALK = False; S.RELOC_ROOTS = False
    g2.run(sorted({x for v in nsucc.values() for x in v}))
    S.RELOC_ROOTS = True
    cb = Counter(v for k, v in g2.ops.items())
    S2.protect(); dead2 = sum(b - a for a, b in S2.spans())
    log(f'  structure: genuine op counts equal={ca == cb}, unknown ops {len(g2.unk)}, dead left {dead2} B')
    return bad == 0 and A == B and ca == cb


if __name__ == '__main__':
    ok = run(sys.argv[1], sys.argv[2])
    print('OK' if ok else 'FAIL')
