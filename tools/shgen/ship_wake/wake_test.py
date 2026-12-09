#!/usr/bin/env python3
"""wake.py 的檢查：Unicorn 跑 F0 x86（多艘同型船、各種速度），再照 FA 的順序走尾跡位元組碼，畫預覽。
用法：python3 wake_test.py 輸出.SH _WAKE.PIC 原船SH 原船PIC preview.png"""
import os, struct, sys
import numpy as np
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EIP
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from sh_subdivide import pe_sections
import wake as W

KT = 1.68781


def code_of(d):
    pe, opt, secs = pe_sections(d); s = secs[0]
    return pe, bytearray(d[s['ro']:s['ro'] + s['vs']])


def run_f0(d, info, speeds, draw_idx):
    """把 SH 放在 ImageBase；物件表 0x553848，物件 i 的速度 = speeds[i]；跑 F0，回傳 (EVAR 指的入口, CODE 內容)。"""
    pe, c = code_of(d)
    base = 0x800000                      # FA 會重定位（ImageBase 0）：這裡自己套 .reloc
    rva, sz = struct.unpack_from('<II', d, pe + 24 + 96 + 40)
    _, _, secs = pe_sections(d); rs = next(x for x in secs if x['name'] == '.reloc')
    rt = d[rs['ro']:rs['ro'] + sz]; q = 0; c = bytearray(c)
    while q < len(rt):
        pg, bs = struct.unpack_from('<II', rt, q)
        for k in range(8, bs, 2):
            e = struct.unpack_from('<H', rt, q + k)[0]
            if e >> 12 == 3:
                off = pg + (e & 0xFFF) - 0x1000
                struct.pack_into('<I', c, off, struct.unpack_from('<I', c, off)[0] + base)
        q += bs
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(base, 0x20000)
    mu.mem_write(base + 0x1000, bytes(c))
    mu.mem_map(0x550000, 0x40000)
    objs = 0x560000
    mu.mem_write(0x553838, struct.pack('<H', len(speeds)))
    for i, v in enumerate(speeds):
        o = objs + 0x400 * i
        mu.mem_write(0x553848 + 4 * i, struct.pack('<I', o))
        mu.mem_write(o, b'\x0b'); mu.mem_write(o + 0x34, struct.pack('<i', int(v)))
    mu.mem_write(0x553848 + 4 * 0, struct.pack('<I', 0))   # 0 號空
    mu.mem_write(0x580BEC, struct.pack('<H', draw_idx))
    mu.mem_map(0x100000, 0x10000); mu.reg_write(UC_X86_REG_ESP, 0x10F000)
    thunk = base + info['thunk_va']
    start = base + 0x1000 + info['F0'] + 2
    stop = {}
    def hk(uc, addr, size, _):
        if addr == thunk:
            sp = uc.reg_read(UC_X86_REG_ESP)
            stop['ret'] = struct.unpack('<I', uc.mem_read(sp, 4))[0]; uc.emu_stop()
    mu.hook_add(UC_HOOK_CODE, hk)
    mu.emu_start(start, base + 0x20000, count=5000)
    cc = bytearray(mu.mem_read(base + 0x1000, len(c)))
    return stop['ret'] - base - 0x1000, cc


def walk(c, entry, v82):
    """走尾跡：載入 82（索引 0 起），從入口跑 12/40/48/FC/1E/00。回傳面 [(P, uv)]"""
    VT = {}          # 由入口的 12 呼叫 82 載入（照 FA 順序：F0 寫完才載入）
    out = []
    def go(o):
        while True:
            op = c[o]
            if op == 0x82:
                n2, t2 = struct.unpack_from('<HH', c, o + 2)
                for k in range(n2): VT[t2 // 8 + k] = np.array(struct.unpack_from('<hhh', c, o + 6 + 6 * k), float)
                o += 6 + 6 * n2; continue
            if op == 0x12: go(o + 4 + struct.unpack_from('<h', c, o + 2)[0]); o += 4; continue
            if op == 0x48: o = o + 4 + struct.unpack_from('<h', c, o + 2)[0]; continue
            if op == 0x40:
                o = o + 4 + struct.unpack_from('<h', c, o + 4)[0]; continue      # 第 0 格
            if op in (0x00, 0x1E): return
            if op == 0xFC:
                fl = struct.unpack_from('<H', c, o + 1)[0]; p = o + 5
                nrm = struct.unpack_from('<hhh', c, p); p += 12
                k = c[p]; p += 1; idx = list(c[p:p + k]); p += k
                uv = [(c[p + 2 * j], c[p + 2 * j + 1]) for j in range(k)]; p += 2 * k
                P = np.array([VT[i] for i in idx])
                # 法向量要朝上；繞向檢查（x,y 平面的 Σ 叉積 < 0）
                assert nrm[1] > 30000, nrm
                s = sum(P[j][0] * P[(j + 1) % k][1] - P[j][1] * P[(j + 1) % k][0] for j in range(k))
                assert s < 0 or (s == 0 and len(set(map(tuple, P))) == 1), s     # 彎曲版：退化成一點的面可以
                out.append((P, uv)); o = p; continue
            raise RuntimeError(hex(op) + ' at ' + hex(o))
    go(entry)
    return out


if __name__ == '__main__':
    shp, wpic, src, spic, png = sys.argv[1:6]
    d = open(shp, 'rb').read()
    A, U = W.make_atlas()
    _, info = W.build(src, U)
    # 多艘同型船：每艘依自己的速度
    speeds = [0, 30 * KT * 256, 5 * KT * 256, 0.5 * KT * 256, 18 * KT * 256, 45 * KT * 256, -12 * KT * 256]
    for i in range(len(speeds)):
        e, cc = run_f0(d, info, speeds, i)
        if e == info['NONE']: print(f'obj {i}: {speeds[i]/256/KT:5.1f} kt -> no wake'); continue
        m = info['ENTRY'].index(e)
        ty = struct.unpack_from('<h', cc, info['TAILV'] + 2)[0]
        print(f'obj {i}: {speeds[i]/256/KT:5.1f} kt -> {m} full + tail, tail y {ty} (len {(info["y0"]-ty)*4} ft)',
              [struct.unpack_from('<h', cc, info['TAILV'] + 6 * j)[0] for j in range(6)])
        faces = walk(cc, e, info['V82'])
        assert len(faces) == 3 * (m + 1)
    # 預覽：0/10/20/30 節
    sys.path.insert(0, '/mnt/project-files/sh-test/ticon'); import sh_view
    from PIL import Image, ImageDraw
    pal = sh_view.load_pal('/home/user/FAoutput/PIC/PALETTE.PAL')
    wt = sh_view.load_tex(wpic); st = sh_view.load_tex(spic)
    _, c0 = code_of(d)
    import wake_preview as WP
    WP.pal = pal
    def render(kt, eye, tgt, label, fov=0.85):
        e, cc = run_f0(d, info, [0, kt * KT * 256], 1)
        faces = [] if e == info['NONE'] else walk(cc, e, info['V82'])
        eye = np.array(eye, float); t = np.array(tgt, float)
        fwd = t - eye; fwd /= np.linalg.norm(fwd)
        right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
        H, Wd = 480, 760
        img = np.zeros((H, Wd, 3), np.uint8); img[:] = (20, 52, 112)
        F = Wd / 2 / np.tan(fov / 2)
        for P, uv in faces: WP.raster(img, P, eye, fwd, right, up, F, wt, np.array(uv, float))
        try: shipf = sh_view.run(bytes(c0), tuple(eye), START)
        except Exception: shipf = []
        for P, col, nrm, pt, fl, uv in shipf:
            if fl & 0x40 and nrm is not None:
                n = np.array([nrm[0], nrm[2], nrm[1]], float); q = np.array([pt[0], pt[2], pt[1]], float)
                if np.dot(n, eye - q) <= 0: continue
            if uv is not None:
                tt = st.copy()
                if col: tt = np.where(tt == 0xFF, col, tt)
                WP.raster(img, P, eye, fwd, right, up, F, tt, np.array(uv, float))
            else: WP.raster(img, P, eye, fwd, right, up, F, col=col)
        im = Image.fromarray(img); dr = ImageDraw.Draw(im); dr.rectangle((0, 0, 260, 26), fill=(0, 0, 0)); dr.text((8, 7), label, fill=(255, 255, 255))
        return im
    import re as _re
    nm = os.path.basename(src).split('.')[0].upper()
    START = 0x5a if not info['wasp'] else 0x6e
    k = info['geom']['length'] / 424; zw = info['zw']
    sc = lambda v: tuple(x * k for x in v)
    eye, tgt = sc((-420, -1150, 520)), (0, -330 * k, zw)
    ims = [render(kt, eye, tgt, f'{nm} wake, {kt} kt') for kt in (0, 10, 20, 30)]
    ims.append(render(30, sc((0, -600, 3400)), (0, -601 * k, zw), '30 kt top view (whole wake)'))
    ims.append(render(15, sc((900, -1500, 260)), (0, -500 * k, zw), '15 kt low side view'))
    g = Image.new('RGB', (760 * 2, 480 * 3))
    for k, im in enumerate(ims): g.paste(im, ((k % 2) * 760, (k // 2) * 480))
    g.save(png); print('saved', png)
