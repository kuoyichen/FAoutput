# Emulates the NIMZ_16 elevator brain with FA.EXE mapped: python3 nimz_elev_emu.py NIMZ.SH <carrier heading> <elevator 0..3>
import sys, struct, re
sys.path.insert(0, '/home/user/FAoutput/tools/shgen/invincible')
import essex_build as E
from unicorn import *
from unicorn.x86_const import *
d = open(sys.argv[1], 'rb').read()
pe, opt, secs = E.pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE')
c = d[code['ro']:code['ro'] + code['vs']]
X = open('/home/user/FAoutput/FA.EXE', 'rb').read()
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(0, 0x20000); mu.mem_write(0x1000, c)
mu.mem_map(0x400000, 0x200000); mu.mem_write(0x400000, X[:0x400])
p = struct.unpack_from('<I', X, 0x3c)[0]; n = struct.unpack_from('<H', X, p + 6)[0]; so = p + 24 + struct.unpack_from('<H', X, p + 20)[0]
for k in range(n):
    vs, va, rs, ro = struct.unpack_from('<IIII', X, so + 40 * k + 8)
    mu.mem_write(0x400000 + va, X[ro:ro + min(rs, vs if vs else rs)])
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
k = int(sys.argv[3]); o = F0[k]
import importlib; sys.argv = ['x']; sys.path.insert(0, '/home/user/FAoutput/tools/shgen/cvn')
import nimz_build as N
e = N.EL[k]; cx, cf = int(e['cx'] * 4), int(e['cf'] * 4)
t = 1000; log = []
def run(sec, note):
    global t
    tg = None
    for i in range(int(sec * 32)):
        t += 8; tg = frame(o, t)
    st = mu.mem_read(0, 1)
    print(f'{note:38s} t={t/256:6.1f}s target={tg:#x}')
place(0, 400, 0); run(5, 'nobody: stays up')
place(cx, 200 + 20, cf, 0x2000); run(5, 'plane rolling on platform: stays')
place(cx, 200 + 20, cf, 0); run(2, 'stopped 2 s: not yet')
run(1.5, 'stopped 3.5 s: should start down')
for s in range(4): place(cx, 200 + 20 - 26 * s, cf); run(2.6, f'riding down {s}')
run(3, 'at bottom with plane (wait empty)')
place(0, 96 + 20, cf, 0x1000); run(3, 'plane drove into hangar: bottom empty')
place(cx, 96 + 20, cf, 0); run(3.5, 'plane back on platform stopped: going up')
for s in range(4): run(2.6, f'riding up {s}')
place(0, 400, 0); run(3, 'top, plane gone')
place(e['s'] * 45 * 4, 96 + 20, cf, 0); run(3.5, 'plane waiting in hangar by door: comes down')
run(11, 'should be at bottom')
place(0, 400, 0); run(62, 'empty at bottom 60 s: returns up')
run(11, 'top')
