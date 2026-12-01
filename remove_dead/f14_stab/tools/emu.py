import os
import sys, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
from unicorn import *; from unicorn.x86_const import *
import shreach as S
d, secs, code, c = S.load(sys.argv[1]); c = bytes(c)
def run(block, me, player, stick, roll, g):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(0, 0x20000); mu.mem_write(0x1000, c)
    mu.mem_map(0x400000, 0x190000)
    for f, stub in ((0x4d5e58, b'\xc2\x10\x00'), (0x4d64d8, b'\xc2\x08\x00'), (0x443e80, b'\x31\xc0\xc2\x1c\x00')):   # F14_RS2 smoke calls: no-op stubs
        mu.mem_write(f, stub)
    mu.mem_map(0x7f00000, 0x10000); mu.mem_map(0x30000000, 0x1000)
    mu.mem_write(0x51ce26, struct.pack('<I', 0x30005)); mu.mem_write(0x580bec, struct.pack('<H', me))
    mu.mem_write(0x553838, struct.pack('<H', 100)); mu.mem_write(0x553848 + me * 4, struct.pack('<I', 0x30000000))
    mu.mem_write(0x520a1c, struct.pack('<H', player)); mu.mem_write(0x5451ec, struct.pack('<i', stick)); mu.mem_write(0x5451e8, struct.pack('<i', roll))
    ob = bytearray(0x1000); ob[0] = 4; struct.pack_into('<i', ob, 0x19b, g); mu.mem_write(0x30000000, bytes(ob))
    sp = 0x7f08000; mu.reg_write(UC_X86_REG_ESP, sp)
    tk = struct.unpack_from('<I', c, block + 2 + len(c) and 0)[0] if False else None
    st = {}
    def hk(uc, a, sz, ud):
        if 0x1000 + c.find(S.SIG) <= a < 0x20000:
            st['c4'] = struct.unpack('<I', uc.mem_read(uc.reg_read(UC_X86_REG_ESP), 4))[0]; st['esp'] = uc.reg_read(UC_X86_REG_ESP); uc.emu_stop()
    mu.hook_add(UC_HOOK_CODE, hk)
    mu.emu_start(0x1000 + block + 2, 0, count=5000)
    c4 = st['c4'] - 0x1000
    pitch = struct.unpack('<h', mu.mem_read(st['c4'] + 10, 2))[0]
    return hex(c4), pitch, round(pitch * 360 / 65536, 1), sp - st['esp']
blks = [o for o in range(len(c) - 8) if c[o:o + 8] == bytes.fromhex('f0009c60e8000000')]
blks = blks[-2:]                       # the two stab blocks are appended last, before the signature
for blk, side in zip(blks, 'RL'):
    for name, args in (('player neutral', (5, 5, 0, 0, 256)), ('player full pull', (5, 5, 256, 0, 256)), ('player full push', (5, 5, -256, 0, 256)),
                       ('player roll right', (5, 5, 0, 256, 256)), ('player roll left', (5, 5, 0, -256, 256)), ('player pull+roll right', (5, 5, 256, 256, 256)),
                       ('AI 1G', (7, 5, 0, 0, 256)), ('AI 5G', (7, 5, 0, 0, 5 * 256)), ('AI -1G', (7, 5, 0, 0, -256))):
        print(side, name, run(blk, *args))
