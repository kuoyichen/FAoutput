#!/usr/bin/env python3
"""Unicorn test for buddy_pod.py output (runs the root F0 x86 with fake FA objects, the SUB tank check and the far return).
usage: python3 buddy_pod_test.py IN.SH --st 2 --at 0,-11,-6"""
import argparse, math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
import buddy_pod as K

ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('--st', type=int, default=2); ap.add_argument('--at', default='0,-11,-6'); ap.add_argument('--always', action='store_true')
a = ap.parse_args()
at = tuple(int(v) for v in a.at.split(','))
try: info = K.build(a.src, '/tmp/_bp_test.SH', a.st, at, always=a.always)
except K.NeedRoom as e:     # MQ-25 (2026-12-27): CODE room grown like buddy_pod's own main
    info = K.build(a.src, '/tmp/_bp_test.SH', a.st, at, always=a.always, grow=(e.args[0] + 0xFFF) // 0x1000 * 0x1000)
d = open('/tmp/_bp_test.SH', 'rb').read(); pe, opt, secs = pe_sections(bytearray(d))
code = next(s for s in secs if s['name'] == 'CODE'); c = d[code['ro']:code['ro'] + code['vs']]
L, cfg, H = info['L'], info['cfg'], info['H']; TAIL = info['tail']
T = lambda o: TAIL + o
B = 0x02000000
DEG = 65536 / 360
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(B, 0x20000); mu.mem_write(B, bytes(c))
mu.mem_map(0x400000, 0x300000); mu.mem_map(0x7f0000, 0x10000)
for f in (0x48d410, 0x48d420, 0x48e950): mu.mem_write(f, b'\xC3')
TIMEF = 0x48f100; mu.mem_write(TIMEF, b'\xA1' + struct.pack('<I', 0x552928) + b'\xC3')   # time = clock (test)
mu.mem_write(0x593758, struct.pack('<I', TIMEF))
THUNK = 0x7f0200; mu.mem_write(THUNK, b'\xC3')
calls = []
def hk(uc, addr, size, ud):
    if addr == 0x48d420:
        p = uc.reg_read(UC_X86_REG_ECX); t = struct.unpack('<I', uc.mem_read(p, 4))[0]
        calls.append(bytes(uc.mem_read(t, 20)).split(b'\0')[0])
mu.hook_add(UC_HOOK_CODE, hk, begin=0x48d000, end=0x48f000)
w = lambda adr, fmt, *v: mu.mem_write(adr, struct.pack(fmt, *v))
r = lambda adr, fmt: struct.unpack(fmt, mu.mem_read(adr, struct.calcsize(fmt)))[0]
if L['thunk_dw'] is not None: w(B + L['thunk_dw'], '<I', THUNK)
FM = info['F']
if FM: w(B + L['thunk_root'], '<I', THUNK)
EYE = [-30]
TK, PL, TD = 0x600000, 0x601000, 0x602000
GAS, GNAME, TANKG, TNAME = 0x604000, 0x604100, 0x604200, 0x604300
w(0x553848 + 5 * 4, '<I', TK); w(0x553848 + 9 * 4, '<I', PL)
w(0x553838, '<H', 10); w(0x580bec, '<H', 5); w(0x520a1c, '<H', 9)
for o in (TK, PL):
    w(o, '<B', 4); w(o + 1, '<I', 1); w(o + 0xe, '<H', 270); w(o + 9, '<B', 0); w(o + 5, '<I', TD)
w(TD + 0x165, '<I', 10860)
mu.mem_write(GAS, b'\x08' + struct.pack('<I', GNAME)); mu.mem_write(GNAME, b'Buddy Refuel Pod\0')
mu.mem_write(TANKG, b'\x08' + struct.pack('<I', TNAME)); mu.mem_write(TNAME, b'300 Gallon Tank\0')
w(TK + 0x114, '<I', 0x2B7)
def station(typ, cnt=1): w(TK + 0x2B7 + a.st * 0x11, '<IH', typ, cnt)
station(GAS)
SHP = 0x603000; NOSE = 102
w(TD + 0xf, '<I', SHP); w(SHP + 0xe, '<H', 0xf2); w(SHP + 0x10, '<H', 0x100); w(SHP + 0x112 + 14, '<h', NOSE)
clock = [1000]
U = cfg.U


def frame(th_deg, rel_fwd, rel_up, rel_right, fuel=None, spd=(400, 400), skip=0):
    h = th_deg * math.pi / 180
    tx, ty, tz = 50000.0, 20000.0, -30000.0
    px = tx + rel_right * math.cos(h) + rel_fwd * math.sin(h)
    pz = tz - rel_right * math.sin(h) + rel_fwd * math.cos(h)
    for o, (x, y, z), sp in ((TK, (tx, ty, tz), spd[0]), (PL, (px, ty + rel_up, pz), spd[1])):
        w(o + 0x11, '<3i', int(x * 256), int(y * 256), int(z * 256)); w(o + 0x1d, '<H', int(th_deg * DEG) & 0xffff)
        w(o + 0x34, '<i', sp * 256)
    if fuel is not None: w(PL + 0x1fc, '<i', fuel * 256)
    clock[0] += 64 + skip; w(0x552928, '<I', clock[0]); w(0x51cdac, '<h', EYE[0])
    sp = 0x7f8000; mu.reg_write(UC_X86_REG_ESP, sp)
    mu.emu_start(B + (T(FM['pre']) if FM else L['root']) + 2, THUNK, count=500000)
    esp = mu.reg_read(UC_X86_REG_ESP); assert esp == sp - 4, hex(esp)
    ret = r(esp, '<I') - B
    if FM:
        flag = r(B + T(info['D']['FLAG']), '<B')
        if ret == T(FM['jplane']) and not flag: return 'OFF'
        assert (ret == T(FM['jplane']) and flag) or ret == T(FM['before']), hex(ret)
        order = 'plane,pod' if flag else 'pod,plane'
    else:
        if ret == T(info['o_off']): return 'OFF'
        assert ret == T(info['o_on']), hex(ret)
        order = ''
    o = T(info['o_h'])
    Ln = r(B + o + H['nd_d'], '<h')
    vo, off = H['verts'][0]; assert r(B + o + vo, '<h') == -Ln + off
    po, poff = H['pts'][0]; assert r(B + o + po, '<h') == -Ln + poff
    for fo, uo, k, u0 in H['mid']:
        assert r(B + o + fo, '<h') == -(Ln * k >> 3) and r(B + o + uo, '<h') == u0 - (Ln * K.sag_g(k) >> 8), k
    fo = info['podf'][0][0]; green = r(B + T(fo) + 3, '<B') == K.C_GREEN
    c4 = T(info['c4'])
    return (round(r(B + c4 + 10, '<h') / DEG, 1), round(r(B + c4 + 8, '<h') / DEG, 1), Ln) + (('GREEN',) if green else ()) + ((order,) if order else ()), \
        round(r(PL + 0x1fc, '<i') / 256, 1), 'roll', r(B + T(info['o_pc']) + 12, '<h')


def rel(Lf, P, Y=0):
    piv = [k * U for k in cfg.piv]
    p, y = math.radians(P), math.radians(Y)
    return (piv[2] - Lf * math.cos(p) * math.cos(y) - NOSE, piv[1] - Lf * math.sin(p), piv[0] + Lf * math.cos(p) * math.sin(y))


def run(n, *x, **k):
    for _ in range(n): f = frame(*x, **k)
    return f


print('far              ', frame(0, -5000, 0, 0, fuel=1000))
print('approach 1500    ', run(40, 0, -1500, -300, 0))
print('150 ft 20 deg    ', run(40, 0, *rel(150, 20)))
print('300 ft 10 yaw-10 ', run(40, 0, *rel(300, 10, -10)))
print('heading 90       ', run(5, 90, *rel(150, 20)))
print('speed diff 80    ', run(2, 0, *rel(150, 15), spd=(400, 480)))
print('fuel near full   ', frame(0, *rel(150, 15), fuel=10850)); print('full', frame(0, *rel(150, 15)))
EYE[0] = 0; print('eye above pod    ', frame(0, *rel(150, 15))); EYE[0] = -30
print('not drawn 5 s    ', frame(0, *rel(150, 15), skip=5 * 256), run(5, 0, *rel(150, 15)))
w(TK + 0x2f, '<i', int((20000 - 12) * 256))      # tanker on the runway / deck
print('ON GROUND contact', run(60, 0, *rel(150, 15), fuel=1000))
w(TK + 0x2f, '<i', 0); print('airborne again   ', run(60, 0, *rel(150, 15)))
print('leave            ', run(80, 0, -5000, 0, 0))
station(TANKG); print('normal tank      ', frame(0, *rel(150, 15)))
station(0); print('empty station    ', frame(0, *rel(150, 15)))
station(GAS, 0); print('pod, count 0     ', frame(0, *rel(150, 15))[0])
w(0x580bec, '<H', 0); print('no object        ', frame(0, *rel(150, 15)))
print('messages', calls)


# SUB tank check: enter at the patched cmp with esi = type
def chk(typ):
    mu.reg_write(UC_X86_REG_ESI, typ)
    stop = {B + L['tank_test'] + 5: 'JT path', B + L['none_at']: 'NONE', B + L['tank_at']: 'TANK'}
    hit = []
    def h2(uc, addr, size, ud):
        if addr in stop: hit.append(stop[addr]); uc.emu_stop()
    hh = mu.hook_add(UC_HOOK_CODE, h2)
    mu.emu_start(B + L['tank_test'], B + 0x1ffff, count=50)
    mu.hook_del(hh)
    return hit
mu.mem_write(0x605000, b'\x07')
if not a.always: print('SUB: buddy', chk(GAS), 'tank', chk(TANKG), 'JT', chk(0x605000))
# far returns
def far(at, flag=None):
    if flag is not None: w(B + T(info['D']['FLAG']), '<B', flag)
    mu.reg_write(UC_X86_REG_ESP, 0x7f8000)
    mu.emu_start(B + at + 2, THUNK, count=100)
    return r(0x7f8000 - 4, '<I') - B
if FM:
    for nm, at_, fl, want in (('jplane', T(FM['jplane']), None, L['V1']), ('jcont', T(FM['jcont']), None, L['cont']),
                              ('post flag0', T(FM['post']), 0, L['cont']), ('post flag1', T(FM['post']), 1, T(FM['pafter']))):
        got = far(at_, fl); print('far', nm, '->', hex(got), 'want', hex(want)); assert got == want
    q = open('/tmp/_bp_test.SH', 'rb').read(); cb = code['ro']
    print('root dword ->', hex(struct.unpack_from('<I', q, cb + L['root'] + 3)[0]), 'pre', hex(0x1000 + T(FM['pre'])),
          ' back dword ->', hex(struct.unpack_from('<I', q, cb + L['back'] + 3)[0]), 'post', hex(0x1000 + T(FM['post'])))
else:
    got = far(T(info['o_ret'])); print('far return ->', hex(got), 'want', hex(L['root'] + 14)); assert got == L['root'] + 14
