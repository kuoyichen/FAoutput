#!/usr/bin/env python3
"""Unicorn check of the RS3 AI differential tail: an AI F-14 (1 G) rolling at RATE deg/s (+ = bank angle increasing =
LEFT roll in FA), drawn every DT/256 s; prints the right / left stab pitch per frame (C4 units, 4551 = 25 deg).
python3 f14_ai_emu.py F14_RS3.SH [rate deg/s] [frames]"""
import sys, struct, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'shgen'))
from sh_subdivide import pe_sections
from unicorn import *
from unicorn.x86_const import *
d = open(sys.argv[1], 'rb').read(); RATE = float(sys.argv[2]) if len(sys.argv) > 2 else 45; NF = int(sys.argv[3]) if len(sys.argv) > 3 else 6
pe, opt, secs = pe_sections(bytearray(d)); code = next(s for s in secs if s['name'] == 'CODE')
c = d[code['ro']:code['ro'] + code['vs']]; va = code['va']
R, L = [o for o in range(len(c) - 8) if c[o:o + 8] == bytes.fromhex('f0009c60e8000000')][-2:]
sig = c.find(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1]))
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(0, 0x20000); mu.mem_write(va, c); mu.mem_map(0x400000, 0x200000)
for f, stub in ((0x4d5e58, b'\xc2\x10\x00'), (0x4d64d8, b'\xc2\x08\x00'), (0x443e80, b'\x31\xc0\xc2\x1c\x00')): mu.mem_write(f, stub)
OBJ = 0x5f0000
mu.mem_write(0x51ce26, struct.pack('<i', 5)); mu.mem_write(0x580bec, struct.pack('<H', 3)); mu.mem_write(0x553838, struct.pack('<H', 50))
mu.mem_write(0x520a1c, struct.pack('<H', 9)); mu.mem_write(0x553848 + 12, struct.pack('<I', OBJ))
obj = bytearray(0x200); obj[0] = 4; struct.pack_into('<i', obj, 0x19b, 256); mu.mem_write(OBJ, bytes(obj))
mu.mem_map(0x7f0000, 0x10000); sp = 0x7ff000
st = {}
def hook(uc, addr, size, ud):
    if va + sig <= addr < 0x20000:
        esp = uc.reg_read(UC_X86_REG_ESP); st['c4'] = struct.unpack('<I', uc.mem_read(esp, 4))[0]; st['d'] = sp - esp; uc.emu_stop()
mu.hook_add(UC_HOOK_CODE, hook)
def run(blk):
    mu.reg_write(UC_X86_REG_ESP, sp); mu.emu_start(va + blk + 2, 0, count=5000)
    assert st['d'] == 4, st
    return struct.unpack('<h', mu.mem_read(st['c4'] + 10, 2))[0]
DT = 8; bank = 0.0; clock = 1000
for fr in range(NF):
    mu.mem_write(0x552928, struct.pack('<I', clock)); mu.mem_write(OBJ + 0x21, struct.pack('<h', int(round(bank)) & 0xFFFF and int(round(bank)) - (65536 if int(round(bank)) > 32767 else 0)))
    r = run(R); l = run(L); r2 = run(R)      # second draw in the same tick must reuse
    print(f'frame {fr}: bank {bank * 360 / 65536:7.2f} deg  R {r:6d} ({r * 360 / 65536:6.1f} deg)  L {l:6d} ({l * 360 / 65536:6.1f} deg)  R again {r2}')
    bank = (bank + RATE * 65536 / 360 * DT / 256 + 32768) % 65536 - 32768; clock += DT
