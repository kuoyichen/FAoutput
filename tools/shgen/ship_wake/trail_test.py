#!/usr/bin/env python3
"""wake_curve.py 的檢查：Unicorn 連續跑 F0（遊戲時鐘前進、船轉彎），看尾跡的排是否落在船走過的路上。
用法：python3 trail_test.py 輸出.SH _WAKE.PIC preview.png [來源SH]"""
import os, struct, sys, math
import numpy as np
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from sh_subdivide import pe_sections
import wake_curve as W
from wake_test import code_of, walk

KT = 1.68781
FA = os.path.join(HERE, '..', '..', '..', 'FA.EXE')


class Sim:
    def __init__(self, d, info):
        pe, c = code_of(d)
        self.base = base = 0x800000
        rva, sz = struct.unpack_from('<II', d, pe + 24 + 96 + 40)
        _, _, secs = pe_sections(d); rs = next(x for x in secs if x['name'] == '.reloc')
        rt = d[rs['ro']:rs['ro'] + sz]; q = 0
        while q < len(rt):
            pg, bs = struct.unpack_from('<II', rt, q)
            for k in range(8, bs, 2):
                e = struct.unpack_from('<H', rt, q + k)[0]
                if e >> 12 == 3:
                    off = pg + (e & 0xFFF) - 0x1000
                    struct.pack_into('<I', c, off, struct.unpack_from('<I', c, off)[0] + base)
            q += bs
        self.n = len(c); self.info = info
        mu = self.mu = Uc(UC_ARCH_X86, UC_MODE_32)
        mu.mem_map(base, 0x20000); mu.mem_write(base + 0x1000, bytes(c))
        mu.mem_map(0x510000, 0x80000)
        fa = open(FA, 'rb').read()
        mu.mem_write(0x515A48, fa[0x515A48 - 0x4EB000 + 0xE9600:][:320 * 2 + 2])
        mu.mem_map(0x100000, 0x10000)
        mu.mem_map(0x440000, 0x10000)          # FA code page read by ship_smoke (effect table bounds); zero = no smoke
        self.thunk = base + info['thunk_va']
        self.stop = {}
        def hk(uc, addr, size, _):
            if addr == self.thunk:
                sp = uc.reg_read(UC_X86_REG_ESP)
                self.stop['ret'] = struct.unpack('<I', uc.mem_read(sp, 4))[0]; uc.emu_stop()
        mu.hook_add(UC_HOOK_CODE, hk)
        mu.mem_write(0x553838, struct.pack('<H', 8))

    def draw(self, i, now, X, Z, h, v):
        mu = self.mu; o = 0x560000 + 0x400 * i
        mu.mem_write(0x553848 + 4 * i, struct.pack('<I', o))
        mu.mem_write(o + 0x11, struct.pack('<i', int(X))); mu.mem_write(o + 0x19, struct.pack('<i', int(Z)))
        mu.mem_write(o + 0x1D, struct.pack('<H', int(h) & 0xFFFF)); mu.mem_write(o + 0x34, struct.pack('<i', int(v)))
        mu.mem_write(0x580BEC, struct.pack('<H', i)); mu.mem_write(0x552928, struct.pack('<i', int(now)))
        mu.reg_write(UC_X86_REG_ESP, 0x10F000)
        mu.emu_start(self.base + 0x1000 + self.info['F0'] + 2, self.base + 0x20000, count=200000)
        cc = bytearray(mu.mem_read(self.base + 0x1000, self.n))
        return self.stop['ret'] - self.base - 0x1000, cc


def path(kind, t):
    """船的航向（65536 = 一圈）與速度（呎/秒），t 秒"""
    if kind == 'zigzag': return 0x2000 * math.sin(2 * math.pi * t / 60), 30 * KT
    if kind == 'circle': return (t * 65536 / 120) % 65536, 30 * KT        # 2 分鐘一圈
    if kind == 'straight': return 0x1000, 20 * KT
    if kind == 'stop': return 0, (25 * KT if t < 100 else max(0.0, 25 * KT * (1 - (t - 100) / 20)))


def main():
    shp, wpic, png = sys.argv[1:4]
    src = sys.argv[4] if len(sys.argv) > 4 else None
    d = open(shp, 'rb').read()
    A, U = W.make_atlas()
    _, info = W.build(src, U)
    sim = Sim(d, info)
    unit = 2 ** (info['shift'] - 8)            # 呎/單位
    kinds = ['zigzag', 'circle', 'straight', 'stop']
    st = {k: dict(X=1e6 * 256 * (i + 1), Z=0.0, h=0.0, hist=[]) for i, k in enumerate(kinds)}
    dt = 0.25; res = {}
    for step in range(int(150 / dt)):
        t = step * dt; now = int(t * 256)
        for i, k in enumerate(kinds):
            s = st[k]; h, v = path(k, t); s['h'] = h % 65536
            a = s['h'] / 65536 * 2 * math.pi
            s['X'] += v * 256 * math.sin(a) * dt; s['Z'] += v * 256 * math.cos(a) * dt
            s['hist'].append((t, s['X'], s['Z'], s['h']))
            e, cc = sim.draw(i + 1, now, s['X'], s['Z'], s['h'], v * 256)
            res[k] = (e, cc, t)
    # 檢查：每排中心點換回世界座標，應落在 age = i*DT 時的船尾附近
    DT = info['DT'] / 256; y0 = info['y0']; NS = W.NSEG
    ok = True
    for k in kinds:
        e, cc, t = res[k]; s = st[k]
        if e == info['NONE']: print(k, 'no wake'); continue
        vb = info['V82'] + 6
        hh = s['h'] / 65536 * 2 * math.pi
        errs = []
        for i in range(NS):
            x0, f0 = struct.unpack_from('<hh', cc, vb + 6 * (6 * i))
            x1, f1 = struct.unpack_from('<hh', cc, vb + 6 * (6 * i + 1))
            bx, bf = (x0 + x1) / 2 * unit, (f0 + f1) / 2 * unit
            X = s['X'] / 256 + bx * math.cos(hh) + bf * math.sin(hh)
            Z = s['Z'] / 256 - bx * math.sin(hh) + bf * math.cos(hh)
            ta = t - i * DT
            j = min(range(len(s['hist'])), key=lambda q: abs(s['hist'][q][0] - ta))
            _, hx, hz, hh2 = s['hist'][j]; a2 = hh2 / 65536 * 2 * math.pi
            sx = hx / 256 + y0 * unit * math.sin(a2); sz = hz / 256 + y0 * unit * math.cos(a2)
            errs.append(math.hypot(X - sx, Z - sz))
        print(f'{k:8s} rows 0..{NS-1}: max error {max(errs):6.1f} ft (row spacing {30*KT*DT:.0f} ft at 30 kt)')
        ok &= max(errs) < 0.45 * 30 * KT * DT        # 蛇行時樣本間直線內插會切角：誤差 < 半排距
        try: faces = walk(cc, e, info['V82'])
        except AssertionError as ex: print('  face flipped/bad', ex); ok = False; faces = []
        for P, uv in faces:
            q = np.array(P)[:, :2]
            area = 0.5 * sum(q[j][0] * q[(j + 1) % len(q)][1] - q[j][1] * q[(j + 1) % len(q)][0] for j in range(len(q)))
            if area > 0.5: print('  face flipped', area); ok = False
    print('OK' if ok else 'FAIL')
    # 預覽：俯視，各種航線
    sys.path.insert(0, '/mnt/project-files/sh-test/ticon'); import sh_view
    import wake_preview as WP
    from PIL import Image, ImageDraw
    WP.pal = sh_view.load_pal(os.path.join(HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL'))
    wt = sh_view.load_tex(wpic)
    ims = []
    for k in kinds:
        e, cc, t = res[k]
        try: faces = [] if e == info['NONE'] else walk(cc, e, info['V82'])
        except AssertionError: faces = []
        L = W.LMAX
        eye = np.array([0, -L * 0.55, L * 1.9]); tgt = np.array([0, -L * 0.55 + 1, 0.0])
        fwd = tgt - eye; fwd /= np.linalg.norm(fwd); right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
        img = np.zeros((480, 760, 3), np.uint8); img[:] = (20, 52, 112)
        F = 380 / np.tan(0.85 / 2)
        for P, uv in faces: WP.raster(img, P, eye, fwd, right, up, F, wt, np.array(uv, float))
        im = Image.fromarray(img); dr = ImageDraw.Draw(im)
        # 船身輪廓（矩形）
        def proj(p):
            v = np.array(p, float) - eye; z = v @ fwd; return (380 + F * (v @ right) / z, 240 - F * (v @ up) / z)
        g = info['geom']; hw_ = max(8, info['HW0'])
        dr.polygon([proj((-hw_, g['stern'], 0)), proj((hw_, g['stern'], 0)), proj((hw_ * 0.6, g['bow'], 0)), proj((0, g['bow'] + 20, 0)), proj((-hw_ * 0.6, g['bow'], 0))], fill=(150, 150, 150))
        dr.rectangle((0, 0, 330, 26), fill=(0, 0, 0)); dr.text((8, 7), f'{k}: top view, t={t:.0f}s', fill=(255, 255, 255))
        ims.append(im)
    gimg = Image.new('RGB', (760 * 2, 480 * 2))
    for k, im in enumerate(ims): gimg.paste(im, ((k % 2) * 760, (k // 2) * 480))
    gimg.save(png); print('saved', png)
    return ok


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
