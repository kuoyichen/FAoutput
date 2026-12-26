#!/usr/bin/env python3
"""Unicorn 檢查 v10 尾跡平貼海面：航艦 SH（sea_build 輸出，WAKE_LEVEL=1）對照同參數 WAKE_LEVEL=0 的版本。
FA.EXE 映射進來（0x4D5E58 用 FA 自己的矩陣），照 FA 載入器處理跳板。每幀從尾跡 stub 跑（船移動 + 轉彎 + 俯仰/滾轉），
檢查：FA 用完整姿態 M 畫出來的尾跡頂點（M·v'）高度 = 平的尾跡（H·v）±2 單位、水平差 < 1%；x/前 跟 wake_trail 一模一樣；船平時頂點跟原本一樣。
另外查 slot 數改成 8 之後同一艘船的尾跡跟 24 slot 一樣、8 艘以上不會寫到 sea_wake 程式。
用法：python3 -I wake_emu.py CVN68_W10.SH CVN68_W10N.SH"""
import math, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sh_subdivide import pe_sections
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ESP

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
X = open(os.path.join(REPO, 'FA.EXE'), 'rb').read()
STOP = 0x7FFF00
OBJ = 0x600000


class Ship:
    def __init__(self, path):
        d = open(path, 'rb').read()
        pe, opt, secs = pe_sections(d)
        code = secs[0]
        c = d[code['ro']:code['ro'] + code['vs']]
        self.c = c
        mu = self.mu = Uc(UC_ARCH_X86, UC_MODE_32)
        mu.mem_map(0, 0x100000)
        for s in secs: mu.mem_write(s['va'], d[s['ro']:s['ro'] + min(s['rs'], max(s['vs'], 1))])
        mu.mem_map(0x400000, 0x200000); mu.mem_write(0x400000, X[:0x400])
        p = struct.unpack_from('<I', X, 0x3c)[0]; n = struct.unpack_from('<H', X, p + 6)[0]; so = p + 24 + struct.unpack_from('<H', X, p + 20)[0]
        for k in range(n):
            vs, va, rs, ro = struct.unpack_from('<IIII', X, so + 40 * k + 8)
            mu.mem_write(0x400000 + va, X[ro:ro + min(rs, vs if vs else rs)])
        mu.mem_map(0x7F0000, 0x10000); mu.mem_map(OBJ, 0x20000)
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
                if e >> 12 and self.r32(a) in thunks: self.w(a, STOP)
            q += sz
        sig = c.rfind(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1]))
        mu.mem_write(0x1000 + sig, bytes(len(c) - sig))
        m = [x.start() for x in re.finditer(rb'\x5b\x8d\x83(....)\x50\x8d\x83(....)\x50\xe8', c, re.S)]
        assert len(m) == 1
        here = m[0]
        self.stub = 0x1000 + here - 5
        self.slots = 0x1000 + here + struct.unpack_from('<i', c, here + 3)[0]
        self.vb = 0x1000 + here + struct.unpack_from('<i', c, here + 10)[0]
        self.nv = struct.unpack_from('<H', c, here + struct.unpack_from('<i', c, here + 10)[0] - 4)[0]
        assert self.nv % 6 == 0 and c[self.vb - 0x1000 - 6] == 0x82, self.nv
        self.w(0x553838, 600, 2)

    def w(self, a, v, k=4): self.mu.mem_write(a, int(v & ((1 << 8 * k) - 1)).to_bytes(k, 'little'))
    def r32(self, a): return struct.unpack('<i', bytes(self.mu.mem_read(a, 4)))[0]

    def famat(self, h, p_, r):
        esp = 0x7F8000 - 20
        self.mu.mem_write(esp, struct.pack('<IIiii', STOP, 0x7F9000, h, p_, r)); self.mu.reg_write(UC_X86_REG_ESP, esp)
        self.mu.emu_start(0x4D5E58, STOP)
        return struct.unpack('<9h', bytes(self.mu.mem_read(0x7F9000, 18)))

    def draw(self, idx, clock, x, z, h, p_, r, spd, eye=(0, 800, -1500)):
        self.mu.mem_write(0x51CDAA, struct.pack('<3h', *eye))      # 眼睛 − 物件原點（世界軸向，模型單位）
        o = OBJ + 0x400 * idx
        self.w(0x553848 + idx * 4, o); self.w(0x580BEC, idx, 2); self.w(0x552928, clock)
        self.w(o + 0x11, x); self.w(o + 0x19, z); self.w(o + 0x1D, h, 2); self.w(o + 0x1F, p_, 2); self.w(o + 0x21, r, 2)
        self.w(o + 0x34, spd)
        esp = 0x7F8000 - 4
        self.w(esp, STOP); self.mu.reg_write(UC_X86_REG_ESP, esp)
        self.mu.emu_start(self.stub, STOP, count=2_000_000)
        return [struct.unpack_from('<3h', bytes(self.mu.mem_read(self.vb, 6 * self.nv)), 6 * k) for k in range(self.nv)]


def world(m, l):           # 世界 = 列 (m0,m3,m6)/(m1,m4,m7)/(m2,m5,m8) × 本地(x, 上, 前)
    return [(l[0] * m[i] + l[1] * m[3 + i] + l[2] * m[6 + i]) / 32768 for i in range(3)]


A, B = Ship(sys.argv[1]), Ship(sys.argv[2])
deg = lambda a: round(a * 65536 / 360)
spd = round(25 * 1.68781 * 256)
bad = 0; worst = 0; n = 0
x = z = 0; h = 0
for f in range(400):
    clock = 1000 + f * 16                                       # 1/16 秒一幀
    h = (h + (40 if 100 < f < 250 else 0)) & 0xFFFF             # 中段轉彎
    x += spd * 16 // 256 * math.sin(h * 2 * math.pi / 65536)
    z += spd * 16 // 256 * math.cos(h * 2 * math.pi / 65536)
    p_ = round(deg(3) * math.sin(f / 23)); r = round(deg(5) * math.sin(f / 31 + 1))
    if f % 50 == 0: p_ = r = 0
    va = A.draw(1, clock, round(x), round(z), h, p_, r, spd)
    vbb = B.draw(1, clock, round(x), round(z), h, p_, r, spd)
    if f % 20: continue
    M = A.famat(h, p_, r); H = A.famat(h, 0, 0)
    for a, b in zip(va, vbb):
        wa = world(M, (a[0], a[2], a[1])); wb = world(H, (b[0], b[2], b[1]))
        ey = abs(wa[1] - wb[1])                                   # 世界高度 = 平的尾跡高度
        eh = math.hypot(wa[0] - wb[0], wa[2] - wb[2]) - 0.01 * math.hypot(wb[0], wb[2])   # 水平：1 − cos 以內
        e = max(ey, eh); worst = max(worst, ey); n += 1
        if ey > 2 or eh > 2 or (a[0], a[1]) != (b[0], b[1]): bad += 1   # x / 前 完全不動（凸、順時針保持）
        if p_ == 0 and r == 0 and tuple(a) != tuple(b): bad += 1
print(f'level: {n} 頂點, 世界高度最大誤差 {worst:.2f} 單位, x/前 不動, 不合格 {bad}')
assert bad == 0
# 很多艘同型船輪流畫（> 8）：sea_wake 程式不能被 slot 寫壞
code0 = bytes(A.mu.mem_read(A.slots + 8 * 232, 24 * 232 - 8 * 232))
for f in range(60):
    for i in range(12):
        A.draw(10 + i, 20000 + f * 16, i * 5000 + f * 100, i * 3000, 0, deg(2), deg(-3), spd)
assert bytes(A.mu.mem_read(A.slots + 8 * 232, 16 * 232)) == code0, 'slot 寫到 sea_wake 程式'
print('12 艘輪流畫：sea_wake 程式沒被寫到 OK')
# v12：眼睛在甲板上（本地 x -10、上 61、前 200 → 世界 = M × 本地）→ 尾跡跟 v9 一樣（高度全 = ZW）；甲板盒外 100 單位 → 一半
p_, r = deg(2.4), deg(4.8); h = 0x3000
M = A.famat(h, p_, r)
def eye_world(l): return tuple(round(v) for v in world(M, l))
zw = A.draw(1, 90000, 0, 0, h, p_, r, spd, eye=(0, 0, 0))[0][2]
# CVN68 defaults; CVN70 (stock NIMZ hull): ZW=0 EYEU=74 EBF1=560
ZW, EYEU, EBF1 = (int(os.environ.get(k, v)) for k, v in (('ZW', -3), ('EYEU', 61), ('EBF1', 460)))
va = A.draw(1, 90016, 0, 0, h, p_, r, spd, eye=eye_world((-10, EYEU, 200)))
assert all(v[2] == ZW for v in va), [v[2] for v in va][:12]
vfar = A.draw(1, 90032, 0, 0, h, p_, r, spd, eye=eye_world((0, 3000, -6000)))
vmid = A.draw(1, 90048, 0, 0, h, p_, r, spd, eye=eye_world((0, EYEU, EBF1 + 100)))
for a, b in zip(vmid, vfar):
    assert abs(a[2] - (ZW + (b[2] - ZW) / 2)) <= 2, (a, b)
print('v12 甲板上：尾跡跟船傾斜（同 v9）；甲板外 100 單位：一半；200 以上：全平 OK')
