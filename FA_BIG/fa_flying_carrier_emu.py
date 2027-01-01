"""Unicorn test of FC1 (fa_flying_carrier.py) on the patched FA.EXE: python3 fa_flying_carrier_emu.py FA_FC1.EXE
1. the handler getter 0x463F30 returns M0/M2 for a PT with flag 0x8000 (and the plane handler for any other PT);
2. M2(1) / move / M2(0): a rider on the deck keeps its carrier-local position and turns with the carrier;
3. a new rider gets deck-relative speed (and the TR4b V0 / roll-out time if its trap began this frame); leaving adds it back."""
import sys, struct, math
from unicorn import *
from unicorn.x86_const import *
X = open(sys.argv[1], 'rb').read()
mu = Uc(UC_ARCH_X86, UC_MODE_32)
p = struct.unpack_from('<I', X, 0x3c)[0]; n = struct.unpack_from('<H', X, p + 6)[0]; so = p + 24 + struct.unpack_from('<H', X, p + 20)[0]
img = struct.unpack_from('<I', X, p + 24 + 56)[0]
mu.mem_map(0x400000, (img + 0xFFFF) & ~0xFFFF); mu.mem_write(0x400000, X[:0x400])
for k in range(n):
    vs, va, rs, ro = struct.unpack_from('<IIII', X, so + 40 * k + 8)
    if rs: mu.mem_write(0x400000 + va, X[ro:ro + min(rs, max(vs, rs))])
mu.mem_map(0x600000, 0x100000); mu.mem_map(0x7f0000, 0x10000)
def w(a, v, n=4): mu.mem_write(a, int(v & ((1 << 8 * n) - 1)).to_bytes(n, 'little'))
def r(a, n=4, s=True): return int.from_bytes(mu.mem_read(a, n), 'little', signed=s)
RET = 0x7fff00
def call(fn, args=(), ecx=0):
    esp = 0x7f8000 - 4 * len(args) - 4
    mu.mem_write(esp, struct.pack('<I', RET) + b''.join(struct.pack('<i', a) for a in args))
    mu.reg_write(UC_X86_REG_ESP, esp); mu.reg_write(UC_X86_REG_ECX, ecx)
    mu.emu_start(fn, RET, count=2_000_000)
    return mu.reg_read(UC_X86_REG_EAX)
# typedefs: TC (PT, flag 0x8000), plain PT; utilProc stubs return PH (plane handler: counts calls)
TC_T, PL_T, UP, PH, CNT = 0x610000, 0x611000, 0x612000, 0x612100, 0x612200
mu.mem_write(UP, bytes.fromhex('b8') + struct.pack('<I', PH) + b'\xc3')           # mov eax, PH ; ret
mu.mem_write(PH, bytes.fromhex('ff05') + struct.pack('<I', CNT) + b'\xc3')       # inc dword [CNT] ; ret
for t, fl in ((TC_T, 0xcabf3), (PL_T, 0x2bf3)):
    w(t, 5, 1); w(t + 9, fl); w(t + 0x7D, UP)
CUR, COPY = 0x4F6FBC, 0x50CE80
OBJ = lambda i: 0x620000 + i * 0x400
def mkobj(i, t, x, y, z, hdg=0, pitch=0, roll=0, spd=0):
    o = OBJ(i); w(0x553848 + 4 * i, o)
    w(o, 4, 1); w(o + 1, 0x5); w(o + 5, t); w(o + 0x10, 0, 1)
    w(o + 0x11, x); w(o + 0x15, y); w(o + 0x19, z); w(o + 0x1d, hdg, 2); w(o + 0x1f, pitch, 2); w(o + 0x21, roll, 2)
    w(o + 0x34, spd); return o
def to_copy(i): mu.mem_write(COPY, bytes(mu.mem_read(OBJ(i), 0x3E8))); w(CUR, i, 2)
def from_copy(i): mu.mem_write(OBJ(i), bytes(mu.mem_read(COPY, 0x3E8)))
ok = True
def check(c, msg):
    global ok; ok &= bool(c); print(('PASS ' if c else 'FAIL ') + msg)
# 1. getter
mkobj(3, PL_T, 0, 0, 0); to_copy(3)
check(call(0x463F30, [COPY, 2]) == PH, 'plain PT keeps its own message-2 handler')
C = 5; cs = 0x3C000                                   # carrier speed (<<8)
mkobj(C, TC_T, 100000 << 8, 3000 << 8, 50000 << 8, hdg=0x1000, pitch=0x200, spd=cs); to_copy(C)
m2 = call(0x463F30, [COPY, 2]); m0 = call(0x463F30, [COPY, 0])
check(m2 == 0x5C6080 and m0 == 0x5C6040, f'flying carrier: M2 {m2:#x}, M0 {m0:#x}')
check(r(0x5C63F4) == PH and r(0x5C63F0) == PH, 'plane handlers kept in ORIG0/ORIG2')
check(call(0x463F30, [COPY, 3]) == PH, 'other messages untouched')
# registry entry for the carrier (as 0x4BDB30 would make it)
E = 0x58B850; w(0x58B828, 1, 2); w(E + 0xE6, C, 2)
# 2. rider on the deck
R = 7; w(0x4EB608, 0)
def place_local(i, lx, ly, lz):
    call(0x411D40, [OBJ(C), lx, ly, lz, 0x7f9000])
    for k in range(3): w(OBJ(i) + 0x11 + 4 * k, r(0x7f9000 + 4 * k))
mkobj(R, PL_T, 0, 0, 0, hdg=0x1000)
place_local(R, -30 << 8, 40 << 8, 600 << 8)
w(0x58E870, R, 2); w(0x58E872, E)
w(CNT, 0)
to_copy(C)
call(0x463F60, [2, 1, 0, 0, 0])
loc0 = [r(0x58E876 + 4 * k) for k in range(3)]
check(all(abs(a - b) <= 64 for a, b in zip(loc0, [-30 << 8, 40 << 8, 600 << 8])), f'captured local {[v / 256 for v in loc0]}')
# the carrier moves: 120 units forward-ish, turns, pitches, rolls
for a, dv in ((0x11, 50 << 8), (0x15, 10 << 8), (0x19, 110 << 8)): w(COPY + a, r(COPY + a) + dv)
w(COPY + 0x1d, 0x1400, 2); w(COPY + 0x1f, 0x300, 2); w(COPY + 0x21, 0x180, 2)
call(0x463F60, [2, 0, 0, 0, 0])
from_copy(C)
call(0x4129B0, [OBJ(R) + 0x11, OBJ(C), 0x7f9100])
loc1 = [r(0x7f9100 + 4 * k) for k in range(3)]
check(all(abs(a - b) <= 512 for a, b in zip(loc1, loc0)), f'rider local after the move {[v / 256 for v in loc1]}')
check(r(OBJ(R) + 0x1d, 2, False) == 0x1400, f'rider heading turned with the carrier: {r(OBJ(R) + 0x1d, 2, False):#x}')
check(r(CNT) == 2, f'plane message-2 handler still ran both times ({r(CNT)})')
check(r(0x58B820, 1) == 0, 'ship surface-check flag stays clear')
# 3. deck-relative speed
N = 9; mkobj(N, PL_T, 0, 0, 0, spd=0x50000); w(0x58E870 + 0x18, 0, 2)
to_copy(N)
w(0x5C5800, 1, 1); w(0x552928, 7777); w(0x5C5808, 7777); w(0x5C580C, N, 2); w(0x5C5804, 0x50000); w(0x5C581C, 1)
call(0x4BEB00, [], ecx=E)
check(r(COPY + 0x34) == 0x50000 - cs, f'touchdown speed {0x50000 >> 8} -> {r(COPY + 0x34) >> 8} (carrier {cs >> 8})')
check(r(0x58E870 + 0x18, 2) == N and r(0x58E872 + 0x18) == E, 'new rider entry written')
v0 = r(0x5C5804); tt = r(0x5C581C)
check(v0 == 0x50000 - cs and tt == max(512, min(3072, 2 * 900 * 256 // (v0 >> 8))), f'trap V0 {v0 >> 8}, roll-out {tt} ticks')
call(0x4BEB60)
check(r(COPY + 0x34) == 0x50000 and r(0x58E870 + 0x18, 2) == 0, f'leaving the deck: speed back to {r(COPY + 0x34) >> 8}')
# stock carrier riders untouched
w(OBJ(C) + 5, 0x613000); w(0x613000, 3, 1); w(0x613009, 0xc8331)
to_copy(N); call(0x4BEB00, [], ecx=E)
check(r(COPY + 0x34) == 0x50000, 'rider of a ship carrier keeps its speed')
call(0x4BEB60); check(r(COPY + 0x34) == 0x50000, 'and on leaving')
# 4. cockpit (bridge) view draws the flying carrier itself, still hides a plain PT
def self_draw(i):
    w(0x573322, 0x20, 1); w(0x573324, i, 2); w(0x7f8000 + 0x12, i, 2)
    mu.reg_write(UC_X86_REG_ESP, 0x7f8000); mu.reg_write(UC_X86_REG_ESI, 0)
    hit = {}
    def hook(uc, a, sz, u):
        if a in (0x4A7C84, 0x4A7CC1): hit['a'] = a; uc.emu_stop()
    h = mu.hook_add(UC_HOOK_CODE, hook); mu.emu_start(0x4E8B80, 0, count=200); mu.hook_del(h)
    return hit.get('a')
w(OBJ(C) + 5, TC_T)
check(self_draw(C) == 0x4A7C84, 'own flying carrier drawn in the cockpit view')
check(self_draw(3) == 0x4A7CC1, 'own plain plane hidden in the cockpit view (stock)')
# 5. FC3: a rider seen from below the deck sorts just behind its carrier (drawn first, the hull covers it)
SHP = 0x614000; w(TC_T + 0xF, SHP); w(SHP + 2, 1800, 2)
def ins_key(ret, idx, cam, cur=0):
    F = 0x7f7000; w(0x51CDD4, F); w(F + 4, ret); w(F + 0x24, idx, 2); w(CUR, cur, 2)
    for k in range(3): w(0x518316 + 4 * k, cam[k])
    w(0x518684, 0x51868C)
    mu.reg_write(UC_X86_REG_EBX, 0x1111); mu.reg_write(UC_X86_REG_EBP, 0x2222); mu.reg_write(UC_X86_REG_ESP, 0x7f8000)
    mu.emu_start(0x4D06A7, 0x4D06B8, count=2000)
    return (mu.reg_read(UC_X86_REG_EBP) & 0xFFFF) << 16 | (mu.reg_read(UC_X86_REG_EBX) & 0xFFFF)
co = [r(OBJ(C) + 0x11 + 4 * k) for k in range(3)]; ry = r(OBJ(R) + 0x15)
def ckey(cam):
    a, b, c = (abs(cam[k] - co[k]) for k in range(3))
    hi, lo = max(a, b), min(a, b)
    if c < hi: c, hi = hi, c
    return (c + (hi >> 2) + (lo >> 2) + (1800 << 8) + 0x100) & 0xFFFFFFFF
below = [co[0] + (900 << 8), ry - (300 << 8), co[2] - (2500 << 8)]
above = [below[0], ry + (300 << 8), below[2]]
k = ins_key(0x4A7CC1, R, below)
check(k == ckey(below), f'rider seen from below: key {k:#x} = carrier key + 1 ft {ckey(below):#x}')
check(ins_key(0x4A7CC1, R, above) == 0x22221111, 'rider seen from above: key unchanged')
check(ins_key(0x4A7D43, 0, below, cur=R) == ckey(below), 'rider shadow seen from below: same key')
check(ins_key(0x4A7CC1, 3, below) == 0x22221111, 'plane not on the deck: key unchanged')
check(ins_key(0x4432AF, R, below) == 0x22221111, 'other insert callers untouched')
w(OBJ(C) + 5, 0x613000)
check(ins_key(0x4A7CC1, R, below) == 0x22221111, 'rider of a ship carrier: key unchanged')
w(OBJ(C) + 5, TC_T)
# 6. FC4: a stopped rider of a flying carrier is locked to its deck spot (tilted deck, gravity, slide); throttle up unlocks
if r(0x5C6520, 1) == 0x60:
    w(OBJ(C) + 5, TC_T); w(OBJ(C) + 0x1d, 0x1400, 2); w(OBJ(C) + 0x1f, 0x400, 2); w(OBJ(C) + 0x21, 0x600, 2)
    P, SL = 11, 3; ent = 0x58E870 + SL * 0x18; LK = 0x5C6900 + SL * 8
    mkobj(P, PL_T, 0, 0, 0, hdg=0x1C00)
    place_local(P, 20 << 8, 30 << 8, 500 << 8); want = [r(OBJ(P) + 0x11 + 4 * k) for k in range(3)]
    w(ent, P, 2); w(ent + 2, E); w(ent + 6, 20 << 8); w(ent + 0xA, 30 << 8); w(ent + 0xE, 500 << 8); w(ent + 0x12, 0x800, 2)
    hit = []
    h = mu.hook_add(UC_HOOK_CODE, lambda uc, a, sz, u: (hit.append(1), uc.emu_stop()), begin=0x4BEB96, end=0x4BEB96)
    def frame(clock, spd, thr, dy=-50 << 8):
        hit.clear(); to_copy(P); w(0x552928, clock); w(COPY + 0x34, spd); w(0x50D072, thr, 2)
        w(COPY + 0x15, r(COPY + 0x15) + dy); w(0x50CFFF, 0x777); w(0x50D007, 0x555)
        call(0x4BEB90); locked = not hit
        if locked: from_copy(P)
        return locked
    lk = frame(1000, 0, 0)
    pos = [r(OBJ(P) + 0x11 + 4 * k) for k in range(3)]
    check(lk and pos == want, f'stopped rider locked at its deck spot (fell 50 ft, put back at {[v / 256 for v in pos]})')
    check(r(OBJ(P) + 0x1d, 2, False) == 0x1C00 and r(OBJ(P) + 0x34) == 0 and r(0x50CFFF) == 0 and r(0x50D007) == 0,
          f'heading = carrier + parked diff ({r(OBJ(P) + 0x1d, 2, False):#x}), speed and vertical rates zeroed')
    check(r(ent, 2) == P, 'still in the rider table (ground / removal check skipped)')
    check(frame(1020, 0x1800, 0) and [r(OBJ(P) + 0x11 + 4 * k) for k in range(3)] == want, 'sliding on the tilted deck: held in place')
    check(not frame(1040, 0, 30) and r(LK, 2) == 0, 'throttle up: unlocked, stock rider check runs')
    check(not frame(1060, 0x2000, 30), 'rolling after unlock: stock')
    check(frame(1080, 0, 0) and not frame(1100, 0, 5), 'stops again: locked; any throttle rise unlocks')
    frame(1120, 0, 0)
    check(not frame(1120 + 0x200, 0x9000, 0), 'stale lock (>1 s, re-landing at speed): not locked')
    w(OBJ(C) + 5, PL_T); check(not frame(1500, 0, 0), 'rider of a plain plane / ship carrier: stock'); w(OBJ(C) + 5, TC_T)
    w(ent, 0, 2); check(not frame(1520, 0, 0), 'not a rider: stock')
    mu.hook_del(h)
print('ALL PASS' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
