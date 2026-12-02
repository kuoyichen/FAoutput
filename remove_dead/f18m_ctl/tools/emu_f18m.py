"""Unicorn check of the F18M control-surface x86: C4 pitch for player / AI states (stabs) and ailerons."""
import os, sys, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
from unicorn import *; from unicorn.x86_const import *
import shreach as S
d, secs, code, c = S.load(sys.argv[1]); c = bytes(c); sig = c.find(S.SIG)
def mk(me, player, stick, roll, g):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(0, 0x20000); mu.mem_write(0x1000, c)
    mu.mem_map(0x400000, 0x190000); mu.mem_map(0x7f00000, 0x10000); mu.mem_map(0x30000000, 0x1000)
    mu.mem_write(0x51ce26, struct.pack('<I', 0x30005)); mu.mem_write(0x580bec, struct.pack('<H', me))
    mu.mem_write(0x553838, struct.pack('<H', 100)); mu.mem_write(0x553848 + me * 4, struct.pack('<I', 0x30000000))
    mu.mem_write(0x520a1c, struct.pack('<H', player)); mu.mem_write(0x5451ec, struct.pack('<i', stick)); mu.mem_write(0x5451e8, struct.pack('<i', roll))
    ob = bytearray(0x1000); ob[0] = 4; struct.pack_into('<i', ob, 0x19b, g); mu.mem_write(0x30000000, bytes(ob))
    return mu
def run(mu, block, bank=None, clock=None):
    if bank is not None: mu.mem_write(0x30000021, struct.pack('<h', bank))
    if clock is not None: mu.mem_write(0x552928, struct.pack('<I', clock))
    sp = 0x7f08000; mu.reg_write(UC_X86_REG_ESP, sp); st = {}
    def hk(uc, a, sz, ud):
        if 0x1000 + sig <= a < 0x20000 or a >= 0x4d0000 and a < 0x4e0000:
            st['c4'] = struct.unpack('<I', uc.mem_read(uc.reg_read(UC_X86_REG_ESP), 4))[0]; st['esp'] = uc.reg_read(UC_X86_REG_ESP); uc.emu_stop()
    h = mu.hook_add(UC_HOOK_CODE, hk)
    mu.emu_start(0x1000 + block + 2, 0, count=5000); mu.hook_del(h)
    pitch = struct.unpack('<h', mu.mem_read(st['c4'] + 10, 2))[0]
    assert c[st['c4'] - 0x1000] == 0xC4, hex(st['c4'])
    return hex(st['c4'] - 0x1000), round(pitch * 360 / 65536, 1), sp - st['esp']
blks = [o for o in range(sig) if c[o:o + 4] == bytes.fromhex('f0009c60') and c[o + 4] in (0xE8, 0xBF)]
ail = [o for o in blks if c[o + 4] == 0xE8][-2:]   # ailerons L, R (F22_33 x86)
stb = [o for o in blks if c[o + 4] == 0xBF]         # stabilator blocks (shared routine), right regions first
nr = int(sys.argv[2]) if len(sys.argv) > 2 else 3  # number of right-side regions
blks = ail + stb
full = blks
names = ['aileron L', 'aileron R'] + [f'stab R{k + 1}' for k in range(nr)] + [f'stab L{k + 1}' for k in range(len(stb) - nr)]
prim = {}
for blk, nm in zip(blks, names):
    is_full = blk in full
    if is_full: prim[nm[:6]] = blk
    for lab, args in (('player neutral', (5, 5, 0, 0, 256)), ('player full pull', (5, 5, 256, 0, 256)), ('player full push', (5, 5, -256, 0, 256)),
                      ('player roll right', (5, 5, 0, 256, 256)), ('player roll left', (5, 5, 0, -256, 256)),
                      ('AI 1G', (7, 5, 0, 0, 256)), ('AI 5G', (7, 5, 0, 0, 5 * 256))):
        mu = mk(*args)
        if not is_full: run(mu, prim[nm[:6]], bank=0, clock=1000)            # the copy block follows its primary
        print(nm, '' if is_full else '(copy)', lab, run(mu, blk, bank=0, clock=1000))
    if nm.startswith('aileron'):   # AI bank rate: bank +45 deg/s (= left roll) over frames of 16/256 s
        mu = mk(7, 5, 0, 0, 256); seq = []
        for k in range(6): seq.append(run(mu, blk, bank=int(k * 45 * 65536 / 360 * 16 / 256), clock=1000 + 16 * k)[1])
        print(nm, 'AI bank increasing 45 deg/s (left roll):', seq)
