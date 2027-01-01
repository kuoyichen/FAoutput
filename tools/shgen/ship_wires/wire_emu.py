# Emulates the ship_wires F0 (caught wire V + recovery) with FA.EXE mapped in Unicorn.
# usage: python3 wire_emu.py SHIP.SH FA_EXE [carrier_hdg]
import sys, struct, re, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections
from unicorn import *
from unicorn.x86_const import *
d = open(sys.argv[1], 'rb').read()
pe, opt, secs = pe_sections(d)
code = secs[0]; c = d[code['ro']:code['ro'] + code['vs']]
X = open(sys.argv[2], 'rb').read()
hdg = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(0, 0x20000); mu.mem_write(0x1000, c)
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
w(0x553848, CAR); w(0x553848 + 4, AC); w(0x580bec, 0, 2); w(0x520a1c, 1, 2)
w(CAR + 0x11, 1000 << 8); w(CAR + 0x15, 0); w(CAR + 0x19, 2000 << 8); w(CAR + 0x1d, hdg, 2)
w(0x51cdaa + 2, 200, 2)                      # eye above the deck
def place(x, y, f):
    """plane at carrier-local (x, up, fwd) F2 units via FA's own local->world 0x411d10"""
    esp = 0x7f8000 - 24
    mu.mem_write(esp, struct.pack('<I', 0x7fff00) + struct.pack('<5i', CAR, x, y, f, 0x7f9000))
    mu.reg_write(UC_X86_REG_ESP, esp); mu.emu_start(0x411d10, 0x7fff00)
    for i in range(3): w(AC + 0x11 + 4 * i, r32(0x7f9000 + 4 * i))
    w(AC + 0x1d, hdg, 2)
WF = [m.start() for m in re.finditer(re.escape(b'\xF0\x00\xB8'), c) if c[m.start() + 7:m.start() + 11] == b'\xFF\xD0\x50\x68']
assert len(WF) == 1, WF
def frame(clock):
    w(0x552928, clock); mu.reg_write(UC_X86_REG_ESP, 0x7f8000); hit = {}
    def hook(uc, addr, size, ud):
        if addr < 0x20000 and uc.mem_read(addr, 1) == b'\xc3' and uc.reg_read(UC_X86_REG_ESP) == 0x7f8000 - 8:
            hit['tgt'] = struct.unpack('<I', uc.mem_read(0x7f8000 - 4, 4))[0]; uc.emu_stop()
    hh = mu.hook_add(UC_HOOK_CODE, hook); mu.emu_start(0x1000 + WF[0] + 2, 0x1000 + WF[0] + 100, count=100000); mu.hook_del(hh)
    return hit.get('tgt')
H1 = [m.start() for m in re.finditer(re.escape(b'\x82\x00\x01\x00'), c)
      if c[m.start() + 4:m.start() + 6] != struct.pack('<H', 899 * 8)]   # not the deck crew sprites (ship_crew.py, slot 899)
def hook_pt(): return struct.unpack('<3h', bytes(mu.mem_read(0x1000 + H1[-1] + 6, 6)))
nz = len(X) > 1321000
print('EXE has .nz:', nz)
print('no trap      -> target', hex(frame(500)))
w(0x51cdaa + 2, 10, 2); print('eye below deck -> target', hex(frame(500))); w(0x51cdaa + 2, 200, 2)
if nz:
    place(8, 172, -200 * 4 + 300)            # hook ~ 65 vu past wire 0x14
    w(0x5C5800, 1, 1); w(0x5C5801, 0x14, 1); w(0x5C5808, 1000); w(0x5C580C, 1, 2); w(0x5C5810, 0)
    t = frame(1100); print('caught 0x14  -> target', hex(t), 'hook (x,f,z) vu', hook_pt())
    place(8, 172, 9000)                       # plane far away (another carrier's trap)
    print('far plane    -> target', hex(frame(1100)))
    place(8, 172, -200 * 4 + 300); frame(1100)
    w(0x5C5800, 0, 1); w(0x5C5810, 768)
    for tt in (10, 512, 1000, 1100):
        t = frame(1000 + 768 + tt); print('recover t', tt, '-> target', hex(t), 'hook', hook_pt())
