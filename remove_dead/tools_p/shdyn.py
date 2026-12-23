#!/usr/bin/env python3
"""Dynamic check of shreach: run every live F0 x86 block in unicorn (FA.EXE image mapped at 0x400000, SH CODE at
VA 0x1000) under many random game states.  Records every CODE byte executed / read / written and every bytecode
address the block returns to (EIP reaches a thunk after the signature, [esp] = return VA).
Returns (touched offsets, successors)."""
import struct, random, sys, os
from unicorn import *
from unicorn.x86_const import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'shgen'))
from sh_subdivide import pe_sections

FA = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'FA.EXE'), 'rb').read()
_pe, _opt, FASECS = pe_sections(FA)
VA = 0x1000
PAGE = 0x1000
LASTERR = []


def run_blocks(c, sig, f0s, trials=200, seed=1, extra_entries=()):
    return _run(c, sig, list(f0s) + list(extra_entries), trials, seed)


def _run(c, sig, f0s, trials, seed):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    top = (VA + len(c) + 0x10000 + PAGE - 1) & ~(PAGE - 1)
    mu.mem_map(0, top)
    for s in FASECS:
        a = 0x400000 + s['va']; n = (max(s['vs'], s['rs']) + PAGE - 1) & ~(PAGE - 1)
        mu.mem_map(a, n)
    mu.mem_map(0x400000, 0x1000)
    data = [s for s in FASECS if s['name'] == '.data'][0]
    fa_init = {}
    for s in FASECS:
        fa_init[s['name']] = FA[s['ro']:s['ro'] + min(s['rs'], s['vs'])]
    STK = 0x7f00000; mu.mem_map(STK - 0x100000, 0x100000)
    STUB = 0x8100000; mu.mem_map(STUB, PAGE)
    mu.mem_write(STUB, b'\x0f\x31\xc3')                       # rdtsc; ret  (timeGetTime & co: a changing eax)
    idata = [s for s in FASECS if s['name'] == '.idata'][0]
    iat_init = bytearray(FA[idata['ro']:idata['ro'] + idata['vs']])
    for i in range(0, len(iat_init) - 3, 4):
        v = struct.unpack_from('<I', iat_init, i)[0]
        if 0x193000 <= v < 0x195000: struct.pack_into('<I', iat_init, i, STUB)
    fa_init_idata = bytes(iat_init)
    touched = set(); succ = {}; errs = {}; dyn_pages = []
    state = {}
    lo, hi = VA, VA + sig

    def on_mem(uc, access, addr, size, value, ud):
        if lo <= addr < hi:
            for i in range(size): touched.add(addr - VA + i)

    def on_code(uc, addr, size, ud):
        if lo <= addr < hi:
            for i in range(size): touched.add(addr - VA + i)
        elif VA + sig <= addr < VA + len(c) + 0x100:             # a thunk: do_start_interp (or an import)
            esp = uc.reg_read(UC_X86_REG_ESP)
            r = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            state['ret'] = r; uc.emu_stop()

    def on_unmapped(uc, access, addr, size, value, ud):
        a = addr & ~(PAGE - 1)
        try:
            uc.mem_map(a, PAGE); dyn_pages.append(a)
            uc.mem_write(a, bytes(random.getrandbits(8) for _ in range(64)) * (PAGE // 64))
        except UcError:
            return False
        return True

    mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, on_mem)
    mu.hook_add(UC_HOOK_CODE, on_code)
    mu.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
    rnd = random.Random(seed)
    for f0 in f0s:
        for t in range(trials):
            random.seed(rnd.random())
            # fresh memory: SH code as loaded, variable area random, FA image from file then random globals
            mu.mem_write(VA, bytes(c[:sig]))
            mu.mem_write(VA + sig, bytes(c[sig:]))
            for s in FASECS:
                mu.mem_write(0x400000 + s['va'], fa_init[s['name']] if s['name'] != '.idata' else fa_init_idata)
            mode = t % 4
            if mode:            # random FA globals around the variables the SH code reads (0x50xxxx..0x59xxxx)
                for base in range(0x4EB000, 0x4EB000 + data['vs'], 0x4000):
                    if rnd.random() < (0.9 if mode == 1 else 0.5):
                        n = min(0x4000, 0x4EB000 + data['vs'] - base)
                        mu.mem_write(base, rnd.randbytes(n) if mode != 3 else bytes(rnd.choice([0, 1, 2, 0xff]) for _ in range(16)) * (n // 16))
                # variables after the signature (gear, flaps, ...)
                mu.mem_write(VA + sig + 9, rnd.randbytes(len(c) - sig - 9) if mode != 3 else bytes(rnd.choice([0, 1, 0xff]) for _ in range(len(c) - sig - 9)))
            for a in dyn_pages: mu.mem_unmap(a, PAGE)
            dyn_pages.clear()
            esp = STK - 0x1000
            mu.mem_write(esp, struct.pack('<I', 0xDEAD0000))
            mu.reg_write(UC_X86_REG_ESP, esp)
            for r in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_EBP):
                mu.reg_write(r, rnd.getrandbits(32))
            mu.reg_write(UC_X86_REG_ESI, VA + f0 + 2)            # FA: esi = after F0 00, then push esi; ret
            state.clear()
            try:
                mu.emu_start(VA + f0 + 2, 0xDEAD0000, count=200000)
            except UcError as e:
                errs[f0] = errs.get(f0, 0) + 1; state.setdefault("err", str(e)); LASTERR.append((f0, str(e), hex(mu.reg_read(UC_X86_REG_EIP))))
            if 'ret' in state:
                r = state['ret']
                succ.setdefault(f0, set()).add(r - VA)
    return touched, succ, errs
