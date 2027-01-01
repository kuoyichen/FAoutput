#!/usr/bin/env python3
"""IOWA 砲塔測試：Unicorn 跑 F0（目標、時鐘、幾艘同型交錯畫），照 FA 的 C4 換座標，畫預覽。
用法：python3 bb_test.py IOWA.SH _IOWA.PIC 輸出資料夾   （需要 bb_build 產生的 IOWA.SH.json）"""
import os, sys, struct, math, json
import numpy as np
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'invincible'), os.path.join(os.path.dirname(HERE), 'ship_sink')]
from sh_subdivide import pe_sections
import sh_view
from sink_test import render_faces

BASE = 0x800000


class Sim:
    def __init__(s, d):
        pe, opt, secs = pe_sections(d); cs = secs[0]
        c = bytearray(d[cs['ro']:cs['ro'] + cs['vs']])
        rva, sz = struct.unpack_from('<II', d, pe + 24 + 96 + 40)
        rs = next(x for x in secs if x['name'] == '.reloc')
        rt = d[rs['ro'] + rva - rs['va']:][:sz]; q = 0
        while q < len(rt):
            pg, bs = struct.unpack_from('<II', rt, q)
            if bs < 8: break
            for k in range(8, bs, 2):
                e = struct.unpack_from('<H', rt, q + k)[0]
                if e >> 12 == 3:
                    off = pg + (e & 0xFFF) - 0x1000
                    if off < len(c): struct.pack_into('<I', c, off, struct.unpack_from('<I', c, off)[0] + BASE)
            q += bs
        s.n = len(c)
        mu = s.mu = Uc(UC_ARCH_X86, UC_MODE_32)
        top = (max(x['va'] + x['vs'] for x in secs) + 0xFFFF) & ~0xFFFF
        mu.mem_map(BASE, top); mu.mem_write(BASE + 0x1000, bytes(c))
        idv = next(x for x in secs if x['name'] == '.idata')
        mu.mem_map(0x510000, 0x80000); mu.mem_map(0x100000, 0x10000)
        # 跳板 = FF 25 [IAT]：讓 IAT 指到一個假位址，碰到就停
        s.fake = 0x10E000
        for t in range(len(c) - 5):
            if c[t:t + 2] == b'\xff\x25':
                iat = struct.unpack_from('<I', c, t + 2)[0]
                if BASE <= iat < BASE + top: mu.mem_write(iat, struct.pack('<I', s.fake))
        s.stop = {}
        def hk(uc, addr, size, _):
            sp = uc.reg_read(UC_X86_REG_ESP)
            s.stop['ret'] = struct.unpack('<I', uc.mem_read(sp, 4))[0]; uc.emu_stop()
        mu.hook_add(UC_HOOK_CODE, hk, begin=s.fake, end=s.fake)
        mu.mem_write(0x553838, struct.pack('<H', 40))
        s.cur = 1

    def obj(s, i, x=0, y=0, z=0, h=0, hp=100, tgt=0):
        o = 0x560000 + 0x400 * i
        s.mu.mem_write(0x553848 + 4 * i, struct.pack('<I', o))
        s.mu.mem_write(o + 0xE, struct.pack('<h', hp))
        s.mu.mem_write(o + 0x11, struct.pack('<iii', int(x * 256), int(y * 256), int(z * 256)))
        s.mu.mem_write(o + 0x1D, struct.pack('<H', int(h * 65536 / 360) & 0xFFFF))
        s.mu.mem_write(o + 0xEE, struct.pack('<H', tgt))

    def f0(s, o):
        mu = s.mu
        mu.mem_write(0x580BEC, struct.pack('<H', s.cur)); mu.mem_write(0x552928, struct.pack('<i', s.now))
        mu.reg_write(UC_X86_REG_ESP, 0x10F000)
        s.stop = {}
        mu.emu_start(BASE + 0x1000 + o + 2, BASE + 0x40000, count=500000)
        return s.stop['ret'] - BASE - 0x1000

    def code(s): return bytes(s.mu.mem_read(BASE + 0x1000, s.n))


def Rot(h, p, r):
    h, p, r = (v * 2 * math.pi / 65536 for v in (h, p, r))
    ch, sh, cp, sp, cr, sr = math.cos(h), math.sin(h), math.cos(p), math.sin(p), math.cos(r), math.sin(r)
    Rh = np.array([[ch, 0, sh], [0, 1, 0], [-sh, 0, ch]])      # (x, 上, 前)：+航向 前→右舷
    Rp = np.array([[1, 0, 0], [0, cp, sp], [0, -sp, cp]])
    Rr = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Rh @ Rr @ Rp


def interp(sim, start, eye82, log=None):
    """回傳物件座標 (x, 前, 上) 的面；log 收集 F0 的回到位址"""
    out = []; VT = {}
    E = np.array([eye82[0], eye82[2], eye82[1]], float)              # (x, 上, 前)
    state = {'c': sim.code()}

    def go(o, M, t):
        e = M.T @ (E - t)                                              # 零件座標的眼睛 (x, 上, 前)
        ex, ey, ez = e[0], e[2], e[1]                                  # sh_view：ex, ey=前, ez=上
        while True:
            c = state['c']; op = c[o]
            if op == 0x82:
                n, tt = struct.unpack_from('<HH', c, o + 2)
                for k in range(n):
                    x, f, u = struct.unpack_from('<hhh', c, o + 6 + 6 * k)
                    w = M @ np.array([x, u, f], float) + t
                    VT[tt // 8 + k] = np.array([w[0], w[2], w[1]])
                o += 6 + 6 * n; continue
            if op == 0xF0:
                r = sim.f0(o); state['c'] = sim.code()
                if log is not None: log.append((o, r))
                o = r; continue
            if op == 0x06:
                n1, d1, n2, d2, n3, d3 = struct.unpack_from('<6h', c, o + 2)
                ra, rb = struct.unpack_from('<hh', c, o + 14)
                A = o + 16 + ra; B = o + 18 + rb
                v = n1 * (ex + d1) + n2 * (ez + d2) + n3 * (ey + d3)
                if v >= 0: go(A, M, t); go(B, M, t)
                else: go(B, M, t); go(A, M, t)
                o += 18; continue
            if op == 0xC4:
                px, pu, pf, h, p, r, rel = struct.unpack_from('<7h', c, o + 2)
                R = Rot(h, p, r)
                go(o + 16 + rel, M @ R, M @ np.array([px, pu, pf], float) + t)
                o += 16; continue
            if op == 0xE2: o += 16; continue
            if op == 0x48: o = o + 4 + struct.unpack_from('<h', c, o + 2)[0]; continue
            if op == 0x38: o = o + 3 + struct.unpack_from('<h', c, o + 1)[0]; continue
            if op == 0x12: go(o + 4 + struct.unpack_from('<h', c, o + 2)[0], M, t); o += 4; continue
            if op in (0x00, 0x1E): return
            if op == 0xFC:
                fl, col = struct.unpack_from('<HH', c, o + 1); p = o + 5; nrm = pt = None
                if fl & 0x60:
                    nrm = struct.unpack_from('<hhh', c, p); p += 6
                    pt = struct.unpack_from('<bbb' if fl & 0x200 else '<hhh', c, p); p += 3 if fl & 0x200 else 6
                n = c[p]; p += 1
                idx = [struct.unpack_from('<H', c, p + 2 * k)[0] if fl & 0x400 else c[p + k] for k in range(n)]
                p += n * (2 if fl & 0x400 else 1)
                uv = None
                if fl & 4:
                    if fl & 0x100: uv = [(c[p + 2 * k], c[p + 2 * k + 1]) for k in range(n)]; p += 2 * n
                    else: uv = [struct.unpack_from('<HH', c, p + 4 * k) for k in range(n)]; p += 4 * n
                N = Q = None
                if nrm is not None:
                    nn = M @ np.array([nrm[0], nrm[1], nrm[2]], float)        # FC 法向 (x, 上, 前)
                    qq = M @ np.array([pt[0], pt[1], pt[2]], float) + t
                    N = np.array([nn[0], nn[2], nn[1]]); Q = np.array([qq[0], qq[2], qq[1]])
                out.append((np.array([VT[i] for i in idx]), col & 0xFF, N, Q, fl, uv))
                o = p; continue
            raise RuntimeError(f'op {op:#x} at {o:#x}')
    go(start, np.eye(3), np.zeros(3))
    return out


def main():
    shp, pic, outdir = sys.argv[1:4]
    d = open(shp, 'rb').read(); info = json.load(open(shp + '.json'))
    os.makedirs(outdir, exist_ok=True)
    sim = Sim(d)
    tex = sh_view.load_tex(pic); pal = sh_view.load_pal(os.path.join(REPO, 'PIC', 'PALETTE.PAL'))
    R0 = 0x8c
    eye_far = (900, -1100, 500)
    # --- 1) 靜止：檢查 F0 都回到靜止區塊
    sim.obj(1, 0, 0, 0, 0, tgt=0); sim.now = 1000
    log = []; interp(sim, R0, eye_far, log)
    st = {I['static'] for _, I in info['MS']}; c4 = {I['c4'] for _, I in info['MS']}
    assert len(log) == len(info['MS']) and all(r in st for _, r in log), log
    print('靜止：', len(log), '座全部畫靜止區塊 OK')
    # --- 2) 水面目標 右前 40°、25000 呎：船 1 瞄準，船 3（同型、無目標）同時畫
    sim.obj(2, 25000 * math.sin(math.radians(40)), 0, 25000 * math.cos(math.radians(40)), 0, hp=50)
    sim.obj(1, 0, 0, 0, 0, tgt=2); sim.obj(3, 5000, 0, 0, 90, tgt=0)
    ims = []
    def shot(eye, tgt, lab, i=1):
        sim.cur = i
        F = interp(sim, R0, eye)
        im = render_faces(F, tex, pal, eye, tgt, W=760, H=380, fov=0.7)
        ImageDraw.Draw(im).text((8, 8), lab, fill=(255, 255, 255)); return im
    ok = True
    for step in range(0, 4 * 60):
        sim.now = 1000 + step * 64
        for i in (1, 3):
            sim.cur = i; lg = []; interp(sim, R0, eye_far, lg)
            if i == 3: ok &= all(r in st for _, r in lg)
        if step in (0, 40, 239):
            ims.append(shot((700, 120, 160), (0, 90, 30), f't={step/4:.0f}s target stbd 40 deg 25k ft'))
    s_ = struct.unpack_from('<4i', sim.code(), info['STATE'])
    print('船 3 無目標時一直靜止：', 'OK' if ok else 'FAIL')
    ims.append(shot((-700, 900, 300), (0, 0, 20), 'stbd bow view'))
    ims.append(shot((40, 330, 120), (0, 150, 40), 'fwd turrets close'))
    # --- 3) 空中目標 左舷後方 高 6000 呎 距 9000 呎
    sim.obj(2, -9000 * math.sin(math.radians(60)), 6000, -9000 * math.cos(math.radians(60)), 0, hp=50)
    for step in range(4 * 30):
        sim.now = 30000 + step * 64; sim.cur = 1; interp(sim, R0, eye_far)
    ims.append(shot((-650, -200, 180), (0, -40, 40), 'air target port quarter 6000 ft'))
    ims.append(shot((-300, -500, 260), (0, -150, 30), 'aft view, air target'))
    # --- 4) 目標消失 → 回收納
    sim.obj(2, 0, 0, 0, 0, hp=0)
    for step in range(4 * 40):
        sim.now = 60000 + step * 64; sim.cur = 1; lg = []; interp(sim, R0, eye_far, lg)
    print('目標消失 40 秒後全部回靜止：', 'OK' if all(r in st for _, r in lg) else 'FAIL', lg[:3])
    ims.append(shot((700, -900, 400), (0, 0, 10), 'stowed again'))
    # --- 5) header 的 LOD 入口（尾跡包裝 → 中 / 低 LOD 跳板）
    c = sim.code()
    for f, b_, nm in ((0x39, 0x3b, 'LOW via header 0x39'), (0x41, 0x43, 'MID via header 0x41'), (0x45, 0x49, 'MID via header A6 0x45'), (0x61, 0x63, 'MID via 0x61')):
        t0 = b_ + struct.unpack_from('<h', c, f)[0]
        sim.cur = 1; sim.now = 90000
        F = interp(sim, t0, (900, -1100, 500))
        im = render_faces(F, tex, pal, (900, -1100, 500), (0, 0, 0), W=760, H=380, fov=0.7)
        ImageDraw.Draw(im).text((8, 8), f'{nm}: {len(F)} faces', fill=(255, 255, 255)); ims.append(im)
        print(nm, hex(t0), len(F), '面')
    W_, H_ = ims[0].size
    sheet = Image.new('RGB', (W_ * 2, H_ * ((len(ims) + 1) // 2)))
    for k, im in enumerate(ims): sheet.paste(im, ((k % 2) * W_, (k // 2) * H_))
    p = os.path.join(outdir, 'turret_test.png'); sheet.save(p); print('預覽', p)


if __name__ == '__main__':
    main()
