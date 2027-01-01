#!/usr/bin/env python3
"""Emulates the Tiger's Claw JBD logic (tc_jbd JLOG) with FA.EXE mapped in unicorn:
python3 tc_jbd_emu.py TCLAW.SH [heading] [pitch] [roll] [FA.EXE]"""
import sys, os, struct, re
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_HERE, os.path.join(_HERE, '..', 'invincible')]
import essex_build as E
import tc_geom as G
from unicorn import *
from unicorn.x86_const import *
d = open(sys.argv[1], 'rb').read()
HDG, PIT, ROL = [int(sys.argv[i], 0) if len(sys.argv) > i else 0 for i in (2, 3, 4)]
pe, opt, secs = E.pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE')
c = d[code['ro']:code['ro'] + code['vs']]
X = open(sys.argv[5] if len(sys.argv) > 5 else os.path.join(_HERE, '..', '..', '..', 'FA.EXE'), 'rb').read()
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(0, 0x40000); mu.mem_write(0x1000, c)
mu.mem_map(0x400000, 0x200000); mu.mem_write(0x400000, X[:0x400])
p = struct.unpack_from('<I', X, 0x3c)[0]; n = struct.unpack_from('<H', X, p + 6)[0]; so = p + 24 + struct.unpack_from('<H', X, p + 20)[0]
for k in range(n):
    vs, va, rs, ro = struct.unpack_from('<IIII', X, so + 40 * k + 8)
    if rs and va < 0x200000: mu.mem_write(0x400000 + va, X[ro:ro + min(rs, vs if vs else rs)])
mu.mem_map(0x7f0000, 0x10000)
OBJ = 0x600000; mu.mem_map(OBJ, 0x10000)
def w(a, v, n=4): mu.mem_write(a, int(v & ((1 << 8 * n) - 1)).to_bytes(n, 'little'))
def r32(a): return struct.unpack('<i', mu.mem_read(a, 4))[0]
CAR, AC = OBJ, OBJ + 0x1000
w(0x553838, 2, 2); w(0x553848, CAR); w(0x553848 + 4, AC); w(0x580bec, 0, 2)
w(CAR, 0x0104, 2); w(CAR + 0x11, 1000 << 8); w(CAR + 0x15, 4000 << 8); w(CAR + 0x19, 2000 << 8)
w(CAR + 0x1d, HDG, 2); w(CAR + 0x1f, PIT, 2); w(CAR + 0x21, ROL, 2); w(CAR + 0x34, 0x30000)   # the carrier flies
w(AC, 0x0104, 2)
def call(fn, args):
    esp = 0x7f8000 - 4 * len(args) - 4
    mu.mem_write(esp, struct.pack('<I', 0x7fff00) + b''.join(struct.pack('<i', a) for a in args))
    mu.reg_write(UC_X86_REG_ESP, esp); mu.emu_start(fn, 0x7fff00)
def place(x, y, f, speed=0):
    call(0x411d10, [CAR, x, y, f, 0x7f9000])            # carrier-local (x, up, fwd) -> world
    for i in range(3): w(AC + 0x11 + 4 * i, r32(0x7f9000 + 4 * i))
    w(AC + 0x34, speed)
JF = [m.start() for m in re.finditer(re.escape(b'\xF0\x00\x52\x0F\xBF\x05\xAC\xCD\x51\x00'), c)]   # F0 + eye cull
assert len(JF) == 2, JF
EYE = 0x51cdaa
def eye(x, up): w(EYE, x, 2); w(EYE + 2, up, 2)
eye(0, 100)
o = JF[-1]                                               # [0] = wires (WLOG), [1] = JBD (XTRA)
labels = {}
def run_at(clock):
    w(0x552928, clock); mu.reg_write(UC_X86_REG_ESP, 0x7f8000); hit = {}
    def hook(uc, addr, size, ud):
        if 0x1000 + o < addr < 0x1000 + o + 120 and uc.mem_read(addr, 1) == b'\xc3' and uc.reg_read(UC_X86_REG_ESP) == 0x7f8000 - 8:
            hit['tgt'] = struct.unpack('<I', uc.mem_read(0x7f8000 - 4, 4))[0]; uc.emu_stop()
    hh = mu.hook_add(UC_HOOK_CODE, hook); mu.emu_start(0x1000 + o + 2, 0x1000 + o + 160, count=400000); mu.hook_del(hh)
    return hit.get('tgt')
t = 3000; seen = []
def step(sec, note):
    global t
    out = None
    for i in range(int(sec * 32)): t += 8; out = run_at(t)
    if out not in seen: seen.append(out)
    print(f'{note:30s} pose #{seen.index(out)} ({hex(out - 0x1000) if out else None})')
    return out
x0, f0 = G.CAT; YD = int(G.ZD * 4 + 20)
place(0, 1500, 0); a = step(1, 'nobody (pose #0 = none)')
place(int(x0 * 4), YD, int(f0 * 4) - 20, 0x8000); b = step(1, 'taxiing fast through')
place(int(x0 * 4), YD, int(f0 * 4) - 20, 0)
for q in range(8): step(0.125, f'stopped {(q + 1) * 0.125:.3f} s')
place(int(x0 * 4) + 200, YD, int(f0 * 4) - 20, 0); step(0.25, 'stopped 50 vu off the cat line')
place(int(x0 * 4), YD, int(f0 * 4) + 3000, 0x20000)
for q in range(12): step(0.5, f'launched +{(q + 1) * 0.5:.1f} s')
assert a == b, 'JBD raised by a plane taxiing fast'
eye(200, 15); hid = run_at(t + 8)
eye(200, 400); vis = run_at(t + 16)
eye(0, 4); low = run_at(t + 24)
print('eye cull: beside the rail low ->', hex(hid - 0x1000), '| above the rail ->', hex(vis - 0x1000), '| below deck ->', hex(low - 0x1000))
assert hid == low and hid != vis and vis == seen[0]
print('poses seen', len(seen), '(expect 5: none + 4)')
