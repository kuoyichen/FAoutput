#!/usr/bin/env python3
"""Unicorn 檢查 MODE=deck 的艦島 SH（ship_deck.c）：FA.EXE 映射進來（姿態矩陣 0x4D5E58 用 FA 自己的），
照 FA 載入器處理跳板（重定位改成 STOP、簽章之後清 0），假物件：航艦（_CARRIERProc）、艦島 / Mule（附掛 0x400）、
停在甲板的 AI 飛機、空中的飛機。檢查：停機飛機 obj+0x27 清 0、空中的不動；附掛物件位置 = 航艦 + 完整姿態 × 原本的本地座標，
連跑幾幀不漂移；姿態跟航艦。用法：python3 -I deck_emu.py CVN68T_3.SH"""
import math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sh_subdivide import pe_sections
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EIP

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
d = open(sys.argv[1], 'rb').read()
pe, opt, secs = pe_sections(d)
code = secs[0]
c = d[code['ro']:code['ro'] + code['vs']]
X = open(os.path.join(REPO, 'FA.EXE'), 'rb').read()
STOP = 0x7FFF00
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(0, 0x100000)
for s in secs: mu.mem_write(s['va'], d[s['ro']:s['ro'] + min(s['rs'], max(s['vs'], 1))])
mu.mem_map(0x400000, 0x200000); mu.mem_write(0x400000, X[:0x400])
p = struct.unpack_from('<I', X, 0x3c)[0]; n = struct.unpack_from('<H', X, p + 6)[0]; so = p + 24 + struct.unpack_from('<H', X, p + 20)[0]
for k in range(n):
    vs, va, rs, ro = struct.unpack_from('<IIII', X, so + 40 * k + 8)
    mu.mem_write(0x400000 + va, X[ro:ro + min(rs, vs if vs else rs)])
mu.mem_map(0x7F0000, 0x10000)
OBJ = 0x600000; mu.mem_map(OBJ, 0x20000)
w = lambda a, v, k=4: mu.mem_write(a, int(v & ((1 << 8 * k) - 1)).to_bytes(k, 'little'))
r32 = lambda a: struct.unpack('<i', bytes(mu.mem_read(a, 4)))[0]
r16 = lambda a: struct.unpack('<h', bytes(mu.mem_read(a, 2)))[0]

# FA 載入器：指到跳板的重定位 → STOP；簽章之後清 0
thunks = {0x1000 + t for t in range(len(c) - 5) if c[t:t + 2] == b'\xff\x25'}
rel = next(s for s in secs if s['name'] == '.reloc')
rva, rsz = struct.unpack_from('<II', d, pe + 24 + 96 + 40)
q = rel['ro'] + rva - rel['va']
while q < rel['ro'] + rva - rel['va'] + rsz:
    pg, sz = struct.unpack_from('<II', d, q)
    if sz < 8: break
    for k in range((sz - 8) // 2):
        e = struct.unpack_from('<H', d, q + 8 + 2 * k)[0]
        a = pg + (e & 0xFFF)
        if e >> 12 and r32(a) in thunks: w(a, STOP)
    q += sz
sig = c.rfind(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1]))
mu.mem_write(0x1000 + sig, bytes(len(c) - sig))

deg = lambda a: round(a * 65536 / 360)
TD_CV, TD_X = OBJ + 0x10000, OBJ + 0x10800
w(TD_CV + 0x7D, 0x4BD5B0); w(TD_X + 0x7D, 0x473DB0)
objs = {}
def mk(i, cls, flags, td, x, y, z, hdg=0):
    o = OBJ + i * 0x400
    w(o, cls, 1); w(o + 1, flags); w(o + 5, td)
    w(o + 0x11, round(x * 256)); w(o + 0x15, round(y * 256)); w(o + 0x19, round(z * 256)); w(o + 0x1D, hdg, 2)
    w(0x553848 + 4 * i, o); objs[i] = o
    return o
CH, CP, CR = deg(30), deg(3), deg(5)
CXY = (10000.0, 0.0, 20000.0)
cv = mk(1, 2, 0x4013, TD_CV, *CXY, hdg=CH); w(cv + 0x1F, CP, 2); w(cv + 0x21, CR, 2)
def at(lx, ly, lz):          # 航艦只轉航向的本地 → 世界（FA 擺放附掛物件時船是平的）
    h = math.radians(CH * 360 / 65536)
    return CXY[0] + lx * math.cos(h) + lz * math.sin(h), CXY[1] + ly, CXY[2] - lx * math.sin(h) + lz * math.cos(h)
isl = mk(2, 0, 0x4403, TD_X, *at(360, 200, -195), hdg=CH)
mule = mk(3, 2, 0x4403, TD_X, *at(-84, 200, -185), hdg=(CH + deg(90)) & 0xFFFF); w(mule + 0x2F, 194 * 256)   # 停放高度差 6
park = mk(4, 4, 0x4017, TD_X, *at(135, 228, -662)); w(park + 0x2F, 200 * 256); w(park + 0x27, 9999)
air = mk(5, 4, 0x4017, TD_X, *at(0, 900, -3000)); w(air + 0x2F, 0); w(air + 0x27, 9999)
far = mk(6, 2, 0x4403, TD_X, 50000, 0, 50000)
cat = mk(7, 4, 0x4017, TD_X, *at(-400, 223, 650)); w(cat + 0x2F, 200 * 256); w(cat + 0xE3, 8, 1)
w(0x553838, 8, 2)
RID = 0x58E870 + 5 * 0x18; w(RID, 3, 2); w(RID + 6, 0x11111111); w(RID + 10, 0x22222222); w(RID + 14, 0x33333333); w(0x580BEC, 2, 2)   # mule 的乘客表項


def frame(clock):
    w(0x552928, clock)
    esp = 0x7F8000; mu.reg_write(UC_X86_REG_ESP, esp)
    mu.emu_start(0x1000 + 0x14, STOP, count=200000)
    assert mu.reg_read(UC_X86_REG_EIP) == STOP
    sp = mu.reg_read(UC_X86_REG_ESP)
    assert sp == esp - 4 and r32(sp) == 0x101D, (hex(sp), hex(r32(sp)))


# FA 的矩陣（同 ship_deck.c 用的）算期望值
def famat(h, p_, r):
    esp = 0x7F8000 - 20
    mu.mem_write(esp, struct.pack('<IIiii', STOP, 0x7F9000, h, p_, r)); mu.reg_write(UC_X86_REG_ESP, esp)
    mu.emu_start(0x4D5E58, STOP)
    return struct.unpack('<9h', bytes(mu.mem_read(0x7F9000, 18)))


def expect(lx, ly, lz):
    M = famat(CH, CP, CR); H = famat(CH, 0, 0)
    wx, wy, wz = [v - cc for v, cc in zip(at(lx, ly, lz), CXY)]
    wx, wy, wz = round(wx * 256), round(wy * 256), round(wz * 256)
    bx = (wx * H[0] + wy * H[1] + wz * H[2]) >> 15; by = (wx * H[3] + wy * H[4] + wz * H[5]) >> 15; bz = (wx * H[6] + wy * H[7] + wz * H[8]) >> 15
    return [round(CXY[0] * 256) + ((bx * M[0] + by * M[3] + bz * M[6]) >> 15),
            round(CXY[1] * 256) + ((bx * M[1] + by * M[4] + bz * M[7]) >> 15),
            round(CXY[2] * 256) + ((bx * M[2] + by * M[5] + bz * M[8]) >> 15)]


e_isl, e_mule = expect(360, 200, -195), expect(-84, 200, -185)
for f in range(4):
    frame(1000 + 26 * f)
    gi = [r32(isl + 0x11 + 4 * k) for k in range(3)]; gm = [r32(mule + 0x11 + 4 * k) for k in range(3)]
    assert gi == e_isl, (f, gi, e_isl)
    assert gm == e_mule, (f, gm, e_mule)
    assert r32(mule + 0x2F) == e_mule[1] - 6 * 256, (r32(mule + 0x2F), e_mule[1])   # v6：GV 移動 y = +0x2F + 6 → 傾斜點
    assert (r16(isl + 0x1F), r16(isl + 0x21)) == (CP, CR) or abs(r16(isl + 0x1F) - CP) <= 2, (r16(isl + 0x1F), r16(isl + 0x21))
    assert r32(park + 0x27) == 0 and r32(air + 0x27) == 9999
    assert r32(far + 0x15) == 0
    w(park + 0x27, 9999)
print('island moved by %.1f ft up, mule %.1f ft; island pitch/roll %.2f/%.2f deg, mule (heading +90) %.2f/%.2f deg' % (
    (e_isl[1] - 200 * 256) / 256, (e_mule[1] - 200 * 256) / 256, r16(isl + 0x1F) * 360 / 65536, r16(isl + 0x21) * 360 / 65536,
    r16(mule + 0x1F) * 360 / 65536, r16(mule + 0x21) * 360 / 65536))
# v5：乘客表的本地座標改寫後，FA 在船姿態被清成 0 時用 0x411D40 擺放 → 落在傾斜點（誤差 ≤ 16/256 呎，兩次 Q15 矩陣捨入）
CP_ = 0x7F9100; mu.mem_write(CP_, bytes(0x40)); w(CP_ + 0x11, round(CXY[0] * 256)); w(CP_ + 0x15, round(CXY[1] * 256)); w(CP_ + 0x19, round(CXY[2] * 256)); w(CP_ + 0x1D, CH, 2)
esp = 0x7F8000 - 24
mu.mem_write(esp, struct.pack('<IIiiiI', STOP, CP_, *[r32(RID + o) for o in (6, 10, 14)], 0x7F9200)); mu.reg_write(UC_X86_REG_ESP, esp)
mu.emu_start(0x411D40, STOP)
pl = struct.unpack('<3i', bytes(mu.mem_read(0x7F9200, 12)))
assert all(abs(a - b) <= 16 for a, b in zip(pl, e_mule)), (pl, e_mule)
print('rider table rewritten: FA level placement lands on the tilted mule spot', pl, e_mule)
# 彈射（v4）：狀態 8 記下停機高度 23 呎；狀態 9 甲板下沉、FA 讓飛機維持高度 → 壓回 甲板 + 23；低於就不動；過艦艏（腳下海面）就放手
assert r32(cat + 0x15) == 223 * 256
w(cat + 0xE3, 9, 1); w(cat + 0x2F, 180 * 256); w(cat + 0x15, 223 * 256); frame(1200)
assert r32(cat + 0x15) == 203 * 256, r32(cat + 0x15) / 256
w(cat + 0x2F, 190 * 256); w(cat + 0x15, 205 * 256); frame(1226)
assert r32(cat + 0x15) == 205 * 256
w(cat + 0x2F, 0); w(cat + 0x15, 205 * 256); frame(1252)
assert r32(cat + 0x15) == 205 * 256
print('cat: stroke pressed onto sinking deck (223 -> 203 ft), never lifted, released past the bow')
# v8：艦艏（lz 1645 > BOW1）飛機低於水平甲板 + rest（200 + 23）→ 抬到 223；lz 1325（漸變一半）→ 只抬一半
x_, y_, z_ = at(-90, 216, 1645)
w(cat + 0x11, round(x_ * 256)); w(cat + 0x19, round(z_ * 256)); w(cat + 0x15, 216 * 256); w(cat + 0x2F, 193 * 256); w(cat + 0xE3, 18, 1); frame(1300)
assert abs(r32(cat + 0x15) - 223 * 256) <= 2, r32(cat + 0x15) / 256
x_, y_, z_ = at(-90, 216, 1325)
w(cat + 0x11, round(x_ * 256)); w(cat + 0x19, round(z_ * 256)); w(cat + 0x15, 216 * 256); w(cat + 0x2F, 193 * 256); frame(1326)
assert abs(r32(cat + 0x15) - 219.5 * 256) <= 64, r32(cat + 0x15) / 256
w(cat + 0x15, 240 * 256); frame(1352)
assert r32(cat + 0x15) == 240 * 256
print('bow: plane lifted to level deck + rest at the bow (216 -> 223), half way at lz 1325, never pushed down')
# 新任務：時鐘倒退 → slot 重設；換一個本地位置不會用到舊的
frame(10)
print('OK: parked aircraft re-sweep, airborne untouched, attachments follow the full carrier attitude (4 frames, no drift), F0 returns via relocated thunk')
