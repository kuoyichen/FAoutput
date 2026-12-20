# Emulates the NIMZ FLOLS ball choice: python3 nimz_flols_emu.py NIMZ.SH <hdg> 0
import sys, struct, re
sys.path.insert(0, '/home/user/FAoutput/tools/shgen/invincible')
import essex_build as E
from unicorn import *
from unicorn.x86_const import *
d = open(sys.argv[1], 'rb').read()
pe, opt, secs = E.pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE')
c = d[code['ro']:code['ro'] + code['vs']]
X = open(sys.argv[4] if len(sys.argv) > 4 else '/home/user/FAoutput/FA.EXE', 'rb').read()
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(0, 0x20000); mu.mem_write(0x1000, c)
mu.mem_map(0x400000, 0x200000); mu.mem_write(0x400000, X[:0x400])
p = struct.unpack_from('<I', X, 0x3c)[0]; n = struct.unpack_from('<H', X, p + 6)[0]; so = p + 24 + struct.unpack_from('<H', X, p + 20)[0]
for k in range(n):
    vs, va, rs, ro = struct.unpack_from('<IIII', X, so + 40 * k + 8)
    mu.mem_write(0x400000 + va, X[ro:ro + min(rs, vs if vs else rs)]) if rs else None
mu.mem_map(0x7f0000, 0x10000)
OBJ = 0x600000; mu.mem_map(OBJ, 0x10000)
def w(a, v, n=4): mu.mem_write(a, int(v & ((1 << 8 * n) - 1)).to_bytes(n, 'little'))
def r32(a): return struct.unpack('<i', mu.mem_read(a, 4))[0]
CAR, AC = OBJ, OBJ + 0x1000
w(0x553838, 2, 2); w(0x553848, CAR); w(0x553848 + 4, AC); w(0x580bec, 0, 2)
w(CAR, 0x0101, 2); w(CAR + 0x11, 1000 << 8); w(CAR + 0x15, 0); w(CAR + 0x19, 2000 << 8); w(CAR + 0x1d, int(sys.argv[2], 0), 2)
w(AC, 0x0104, 2)
def call(fn, args):
    esp = 0x7f8000 - 4 * len(args) - 4
    mu.mem_write(esp, struct.pack('<I', 0x7fff00) + b''.join(struct.pack('<i', a) for a in args))
    mu.reg_write(UC_X86_REG_ESP, esp); mu.emu_start(fn, 0x7fff00)
def place(x, y, f, speed=0):
    call(0x411d10, [CAR, x, y, f, 0x7f9000])
    for i in range(3): w(AC + 0x11 + 4 * i, r32(0x7f9000 + 4 * i))
    w(AC + 0x34, speed)
F0 = [m.start() for m in re.finditer(re.escape(b'\xF0\x00\xB9'), c) if c[m.start() + 7] == 0xB8 and c[m.start() + 12:m.start() + 14] == b'\xFF\xD0']
print('F0s', [hex(o) for o in F0])
def frame(o, clock):
    w(0x552928, clock)
    mu.reg_write(UC_X86_REG_ESP, 0x7f8000)
    hit = {}
    def hook(uc, addr, size, ud):
        if addr < 0x20000 and uc.mem_read(addr, 1) == b'\xc3':
            esp = uc.reg_read(UC_X86_REG_ESP)
            if esp == 0x7f8000 - 8:
                hit['tgt'] = struct.unpack('<I', uc.mem_read(esp + 4, 4))[0]; uc.emu_stop()
    hh = mu.hook_add(UC_HOOK_CODE, hook)
    mu.emu_start(0x1000 + o + 2, 0x1000 + o + 600, count=200000)
    mu.hook_del(hh)
    return hit.get('tgt')
WF = [m.start() for m in re.finditer(re.escape(b'\xF0\x00\xB8'), c) if c[m.start() + 7:m.start() + 11] == b'\xFF\xD0\x50\x68']
logs = sorted(set(struct.unpack_from('<I', c, o + 3)[0] for o in WF)); print('F0 blocks', len(WF), 'logs', [hex(x) for x in logs])
def run_at(o, clock=2000):
    w(0x552928, clock); mu.reg_write(UC_X86_REG_ESP, 0x7f8000); hit = {}
    def hook(uc, addr, size, ud):
        if addr < 0x20000 and uc.mem_read(addr, 1) == b'\xc3' and uc.reg_read(UC_X86_REG_ESP) == 0x7f8000 - 8:
            hit['tgt'] = struct.unpack('<I', uc.mem_read(0x7f8000 - 4, 4))[0]; uc.emu_stop()
    hh = mu.hook_add(UC_HOOK_CODE, hook); mu.emu_start(0x1000 + o + 2, 0x1000 + o + 100, count=100000); mu.hook_del(hh)
    return hit.get('tgt')
import sys as S; S.argv=['x']; S.path.insert(0,'/home/user/FAoutput/tools/shgen/cvn'); import nimz_build as N
fl = [o for o in WF if struct.unpack_from('<I', c, o + 3)[0] == logs[-1]]
# variant addresses: FLTAB
tab_names = {}
w(0x520a1c, 1, 2)
import math
TD = N.FL_TD * 4
for dist_m, ang in [(800, 6.0), (800, 5.4), (800, 5.5), (800, 6.6), (800, 7.1), (800, 4.5), (4000, 6.0), (4000, 5.6), (300, 6.0)]:
    d = dist_m * 10
    place(int(N.G.lc(N.FL_TD) * 4), int(N.DT + N.FL_DY + d * math.tan(math.radians(ang))), int(TD - d))
    print(f'{dist_m:5d} m {ang:4.1f} deg ->', [hex(run_at(o)) for o in fl])
place(0, 3000, 5000); print('ahead of ship ->', [hex(run_at(o)) for o in fl])
