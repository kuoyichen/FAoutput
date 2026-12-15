#!/usr/bin/env python3
"""TORP.SH v3 檢查（Unicorn）：模擬一顆魚雷物件從 H 高度滑向船（JT 的實際飛行），每 0.25 秒跑一次 F0，
算出「畫面上的雷身中心」世界高度、走哪個分支（雷身／航跡／水花），確認：先照 16t² 落下、著水後貼海面、水花 1 秒、之後有航跡。
也模擬 FA 的載入：CODE 內的跳板清成 0、有 reloc 的 push 指到別處（BALAO_1 當機教訓）。
用法：python3 torp_test.py [高度=1500] [俯仰度=-3]（現場用 torp_build 建一份）"""
import sys, struct, math, os
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from sh_subdivide import pe_sections

def main():
    global PTOK
    PTOK = [0]
    global COSMIN
    COSMIN = [1.0]
    global WORST
    WORST = [None]
    import torp_build as TB, tempfile
    d, LL = TB.build(tempfile.mkdtemp(), 'test')
    H = float(sys.argv[1]) if len(sys.argv) > 1 else 1500
    pdeg = float(sys.argv[2]) if len(sys.argv) > 2 else -3
    pe, opt, secs = pe_sections(d)
    cs = secs[0]; c = bytearray(d[cs['ro']:cs['ro'] + cs['vs']])
    rs = next(x for x in secs if x['name'] == '.reloc'); rt = d[rs['ro']:rs['ro'] + rs['vs']]
    base = 0x800000; q = 0; rel = []
    while q + 8 <= len(rt):
        pg, bs = struct.unpack_from('<II', rt, q)
        if bs < 8: break
        for k in range(8, bs, 2):
            e = struct.unpack_from('<H', rt, q + k)[0]
            if e >> 12 == 3: rel.append(pg + (e & 0xFFF) - 0x1000)
        q += bs
    sig = bytes(c).rfind(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])); th = bytes(c).find(b'\xff\x25', sig)
    FAKE = 0x44F000
    for off in rel:
        v = struct.unpack_from('<I', c, off)[0]
        struct.pack_into('<I', c, off, FAKE if v == 0x1000 + th else v + base)
    c[th:th + 6] = bytes(6)
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(base, 0x20000); mu.mem_write(base + 0x1000, bytes(c))
    mu.mem_map(0x440000, 0x10000); mu.mem_map(0x510000, 0x80000); mu.mem_map(0x100000, 0x10000)
    stop = {}
    PUFFS = []
    NOWT = [0]
    mu.mem_map(0x4d0000, 0x10000)
    mu.mem_write(0x4d5e58, b'\xc2\x10\x00')                 # 矩陣：ret 16（航向 0）
    mu.mem_write(0x4d64d8, b'\xc2\x08\x00')                 # 旋轉：ret 8（航向 0 = 不變）
    LV = float(os.environ.get('LAUNCH_FPS', '300'))
    mu.mem_write(0x553848 + 8, struct.pack('<I', 0x561000)); mu.mem_write(0x561034, struct.pack('<i', int(LV * 256)))
    mu.mem_write(0x443e80, b'\xb8\x00\x40\x10\x00\xc2\x1c\x00')      # mov eax, 0x104000; ret 28（假煙團）
    def hk(uc, addr, size, _):
        if addr == 0x443e80:
            sp = uc.reg_read(UC_X86_REG_ESP); a = struct.unpack('<7i', uc.mem_read(sp + 4, 28))
            pos = struct.unpack('<3i', uc.mem_read(a[2], 12))
            PUFFS.append((NOWT[0], a[1], tuple(round(v / 256, 1) for v in pos), a[4], a[5]))
        if addr == FAKE:
            sp = uc.reg_read(UC_X86_REG_ESP); stop['ret'] = struct.unpack('<I', uc.mem_read(sp, 4))[0]; uc.emu_stop()
    mu.hook_add(UC_HOOK_CODE, hk)
    mu.mem_write(0x553838, struct.pack('<H', 4))
    o = 0x560000; mu.mem_write(0x553848 + 4, struct.pack('<I', o)); mu.mem_write(0x580BEC, struct.pack('<H', 1))
    f0, vb, J1, END, WF, SF = LL['F0'], LL['VB'], LL['J1'], LL['END'], LL['WF'], LL['SF']
    n = struct.unpack_from('<H', c, vb + 2)[0]
    t0 = 1000 * 256; launch = (t0 >> 6) & 0xFFFF
    P = pdeg / 360 * 65536
    sp, cp = math.sin(math.radians(pdeg)), math.cos(math.radians(pdeg))
    spd = 100 * 1.68781 * 256
    D = 6000.0
    res = []
    for step in range(0, 4 * 40):
        t = step / 4
        Y = max(0.0, H - H * min(1, t * spd / 256 / D))     # 物件沿斜線滑
        now = int(t0 + t * 256); NOWT[0] = t
        for addr, fmt, v in ((o + 0x15, '<i', int(Y * 256)), (o + 0x2F, '<i', 0), (o + 0x1F, '<h', int(P)), (o + 0x34, '<i', int(spd)),
                             (o + 0xE8, '<H', launch), (o + 0xE2, '<H', 2), (0x552928, '<i', now)):
            mu.mem_write(addr, struct.pack(fmt, v))
        mu.reg_write(UC_X86_REG_ESP, 0x10F000)
        mu.emu_start(base + 0x1000 + f0 + 2, base + 0x20000, count=500000)
        assert stop.pop('ret') == base + 0x1000 + vb, 'entry'
        cc = bytes(mu.mem_read(base + 0x1000, len(c)))
        V = [struct.unpack_from('<3h', cc, vb + 6 + 6 * k) for k in range(n)]
        # 每個面的平面點 = 第一個頂點 (x, 上, 前)
        npt = 0
        for a, b in ((vb + 6 + 6 * n, LL['J0']), (LL['AF'], J1), (WF, SF - 3), (SF, END)):
            p = a
            while p < b:
                assert cc[p] == 0xFC, hex(p)
                fl = struct.unpack_from('<H', cc, p + 1)[0]
                pt = struct.unpack_from('<3h', cc, p + 11); k = cc[p + 17]; i0 = cc[p + 18]
                v = V[i0]
                assert pt == (v[0], v[2], v[1]), (hex(p), pt, v)
                # 法向量檢查：FA 存 -(Newell(x,前,上)) 的 (x, 上, 前)；要與目前頂點一致（夾角 < 15°）
                ids = list(cc[p + 18:p + 18 + k]); Pp = [V[j] for j in ids]
                nn = [0, 0, 0]
                for j in range(k):
                    a1, b1 = Pp[j], Pp[(j + 1) % k]
                    nn[0] += a1[1]*b1[2]-a1[2]*b1[1]; nn[1] += a1[2]*b1[0]-a1[0]*b1[2]; nn[2] += a1[0]*b1[1]-a1[1]*b1[0]
                want = (-nn[0], -nn[2], -nn[1]); got = struct.unpack_from('<3h', cc, p + 5)
                lw = sum(x*x for x in want) ** .5; lg = sum(x*x for x in got) ** .5
                if lw > 40:
                    cs = sum(a1*b1 for a1, b1 in zip(want, got)) / lw / lg
                    if cs < COSMIN[0]: COSMIN[0] = cs; WORST[0] = (hex(p), cc[p+3], ids, round(lw))
                p += 18 + k + (4 * k if fl & 4 and not fl & 0x100 else (2 * k if fl & 4 else 0)); npt += 1
        PTOK[0] = npt
        # 雷身中心 = 前 nb 個頂點平均；世界上 = 前*sinP + 上*cosP
        nb = n - 14 - len(TB.splash_tmpl())
        bc = [sum(V[k][i] for k in range(nb)) / nb for i in range(3)]
        up = bc[1] * sp + bc[2] * cp
        fw = bc[1] * cp - bc[2] * sp
        jl = struct.unpack_from('<h', cc, J1 + 1)[0] + J1 + 3
        j0 = struct.unpack_from('<h', cc, LL['J0'] + 1)[0]
        bcol = struct.unpack_from('<H', cc, vb + 6 + 6 * n + 3)[0]
        air = '翼槳' if j0 == 0 else '無翼槳'
        br = {SF: '水花', WF: '航跡', END: '雷身'}.get(jl, hex(jl))
        extra = ''
        if br == '航跡':
            w = [V[k] for k in range(nb, nb + 14)]
            extra = f' 航跡尾 前{w[-1][1]*cp - w[-1][2]*sp:7.1f} 高{Y + w[-1][1]*sp + w[-1][2]*cp:6.1f}'
        if br == '水花':
            w = [V[k] for k in range(nb + 14, n)]
            extra = f' 水花頂 {Y + max(v[1]*sp + v[2]*cp for v in w):6.1f}'
        res.append((t, Y, Y + up, fw, br + extra + f' [{air} 色{bcol:#x}]'))
    # 讀分支：直接重算 J1 太繁，改看水花/航跡頂點有沒有被寫（頂點會變）
    for t, Y, vis, fw, br in res:
        if t in (0, 1, 2, 3, 4, 5, 6, 8, 9, 9.5, 10, 10.5, 11, 15, 20, 30, 39) or int(t * 4) % 20 == 0:
            exp = max(0.0, H - 16 * t * t)
            print(f't={t:5.2f}s 物件高 {Y:7.1f}  畫面雷身中心 {vis:7.1f}（前後偏 {fw:5.1f}）(自由落體 {exp:7.1f}) {br}')
    for p in PUFFS: print('  白煙 t=%.2f type %d 位置(x,y,z) %s 半徑 %d->%d' % p)
    print('平面點檢查 OK，面數', PTOK[0], '法向量最小 cos', round(COSMIN[0], 3), WORST[0])
    return res

if __name__ == '__main__':
    main()
