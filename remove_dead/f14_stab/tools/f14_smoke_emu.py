#!/usr/bin/env python3
"""Unicorn check of the F14_RS2 right-stab block (stab pitch + wing-root smoke):
python3 f14_smoke_emu.py F14_RS2.SH G*256 [eye x,up,fwd] [proj scale] -> FA calls, puff args/velocity, C4 pitch, CODE+2."""
import sys, struct, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'shgen'))
from sh_subdivide import pe_sections
from unicorn import *
from unicorn.x86_const import *
d = open(sys.argv[1], 'rb').read(); G = int(sys.argv[2], 0)
EYE = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '0,100,-300').split(',')]
PROJ = [int(x, 0) for x in (sys.argv[4] if len(sys.argv) > 4 else '0x10000').split(',')]
pe, opt, secs = pe_sections(bytearray(d)); code = next(s for s in secs if s['name'] == 'CODE')
c = d[code['ro']:code['ro'] + code['vs']]; va = code['va']
blks = [o for o in range(len(c) - 8) if c[o:o + 8] == bytes.fromhex('f0009c60e8000000')][-2:]
R = blks[0]
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(0, 0x20000); mu.mem_write(va, c)
mu.mem_map(0x400000, 0x200000)
OBJ = 0x5f0000
mu.mem_write(0x51cdaa, struct.pack('<3h', *EYE)); mu.mem_write(0x51ce26, struct.pack('<i', 5)); mu.mem_write(0x580bec, struct.pack('<H', 3))
mu.mem_write(0x553838, struct.pack('<H', 50)); mu.mem_write(0x520a1c, struct.pack('<H', 9))   # an AI F-14 (player = 9)
mu.mem_write(0x553848 + 12, struct.pack('<I', OBJ))
obj = bytearray(0x200); obj[0] = 4
struct.pack_into('<3i', obj, 0x11, 1000 << 8, 2000 << 8, 3000 << 8); struct.pack_into('<3h', obj, 0x1d, 0x100, 0x200, 0x300)
struct.pack_into('<i', obj, 0x19b, G); struct.pack_into('<i', obj, 0x34, 800 << 8); mu.mem_write(OBJ, bytes(obj))
mu.mem_map(0x7f0000, 0x10000); sp = 0x7ff000; mu.reg_write(UC_X86_REG_ESP, sp)
PUFF = 0x5e0000; mu.mem_write(PUFF + 0x40, struct.pack('<i', 5000))
calls = []; st = {}
def hook(uc, addr, size, ud):
    esp = uc.reg_read(UC_X86_REG_ESP)
    a = lambda i: struct.unpack('<i', uc.mem_read(esp + 4 * i, 4))[0]
    def ret(n, eax):
        r = a(0); uc.reg_write(UC_X86_REG_ESP, esp + 4 + 4 * n); uc.reg_write(UC_X86_REG_EIP, r); uc.reg_write(UC_X86_REG_EAX, eax)
        for reg in (UC_X86_REG_ECX, UC_X86_REG_EDX): uc.reg_write(reg, 0xdeadbeef)
    if addr == 0x4d5e58:
        calls.append(('mat', a(2), a(3), a(4))); uc.mem_write(a(1) & 0xffffffff, b'\x11' * 18); ret(4, 0)
    elif addr == 0x4d64d8:
        v = struct.unpack('<3i', uc.mem_read(a(1) & 0xffffffff, 12)); calls.append(('rot', [x / 256 for x in v])); ret(2, 0)
    elif addr == 0x443e80:
        pos = struct.unpack('<3i', uc.mem_read(a(3) & 0xffffffff, 12))
        calls.append(('puff', a(1), a(2), [x / 256 for x in pos], a(4), a(5), a(6), a(7))); ret(7, PUFF)
        st['vel_after'] = True
    elif addr >= va + c.find(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])):
        st['ret'] = (hex(a(0) - va), sp - esp - 4); uc.emu_stop()
mu.hook_add(UC_HOOK_CODE, hook)
for f in (0x4d5e58, 0x4d64d8, 0x443e80): mu.mem_write(f, b'\x90')
for p in PROJ:
    mu.mem_write(0x518308, struct.pack('<i', p)); calls.clear(); mu.reg_write(UC_X86_REG_ESP, sp)
    mu.mem_write(va + 2, b'\x00\x00')
    mu.emu_start(va + R + 2, 0, count=20000)
    for x in calls: print(x)
    print('return to C4', st['ret'][0], 'stack delta', st['ret'][1], '| pitch', struct.unpack('<h', mu.mem_read(va + int(st['ret'][0], 16) + 10, 2))[0],
          '| last puff vel', [x / 256 for x in struct.unpack('<3i', mu.mem_read(PUFF + 0x22, 12))], 'end', struct.unpack('<i', mu.mem_read(PUFF + 0x44, 4))[0],
          '| proj', hex(p), 'CODE+2 =', struct.unpack('<h', mu.mem_read(va + 2, 2))[0])
