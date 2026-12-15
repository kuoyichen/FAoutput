#!/usr/bin/env python3
"""ship_sink 檢查：Unicorn 跑殘骸 SH 的 LOD 包裝 F0（時鐘前進、幾艘同型船交錯畫），
照 FA 的 C4（Rr·Rp·v + pos，Unicorn 確認過）把零件換回物件座標，用 sh_view 的畫法（畫面順序、背面剔除）出預覽圖。
用法：python3 sink_test.py OUT.SH 殘骸.PIC 輸出資料夾 [原始殘骸.SH]
  原始殘骸 SH 用來重算版面資訊（sink_build.build）；預設 = repo SH/<名>.SH"""
import os, sys, struct, math
import numpy as np
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'invincible')]
from sh_subdivide import pe_sections
import sink_build as SB
import sh_view


class Sim:
    def __init__(self, d, info):
        pe, opt, secs = pe_sections(d); s = secs[0]
        c = bytearray(d[s['ro']:s['ro'] + s['vs']])
        self.base = base = 0x800000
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
                    struct.pack_into('<I', c, off, struct.unpack_from('<I', c, off)[0] + base)
            q += bs
        self.n = len(c); self.info = info
        mu = self.mu = Uc(UC_ARCH_X86, UC_MODE_32)
        mu.mem_map(base, 0x20000); mu.mem_write(base + 0x1000, bytes(c))
        mu.mem_map(0x510000, 0x80000)
        mu.mem_map(0x100000, 0x10000)
        self.thunk = base + info['thunk_va']
        self.stop = {}
        def hk(uc, addr, size, _):
            if addr == self.thunk:
                sp = uc.reg_read(UC_X86_REG_ESP)
                self.stop['ret'] = struct.unpack('<I', uc.mem_read(sp, 4))[0]; uc.emu_stop()
        mu.hook_add(UC_HOOK_CODE, hk, begin=self.thunk, end=self.thunk)
        mu.mem_write(0x553838, struct.pack('<H', 40))

    def draw(self, i, now, lod):
        mu = self.mu; o = 0x560000 + 0x400 * i
        mu.mem_write(0x553848 + 4 * i, struct.pack('<I', o))
        mu.mem_write(0x580BEC, struct.pack('<H', i)); mu.mem_write(0x552928, struct.pack('<i', int(now)))
        mu.reg_write(UC_X86_REG_ESP, 0x10F000)
        key, _ = self.info['targets'][lod]
        self.stop = {}
        mu.emu_start(self.base + 0x1000 + self.info['WR'][key] + 2, self.base + 0x20000, count=2000000)
        cc = bytearray(mu.mem_read(self.base + 0x1000, self.n))
        st = struct.unpack_from('<5i', cc, self.info['STATE'])
        return self.stop['ret'] - self.base - 0x1000, cc, st


def Rmat(pitch, roll):
    p = pitch * 2 * math.pi / 65536; r = roll * 2 * math.pi / 65536
    cp, sp, cr, sr = math.cos(p), math.sin(p), math.cos(r), math.sin(r)
    Rp = np.array([[1, 0, 0], [0, cp, sp], [0, -sp, cp]])
    Rr = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Rr @ Rp                                  # (x, 上, 前)


def to82(v): return np.array([v[0], v[2], v[1]], float)     # (x,上,前) ↔ (x,前,上)


def render_faces(faces, tex, pal, eye, target, W=640, H=300, fov=0.9, wl=None):
    eye = np.array(eye, float); tgt = np.array(target, float)
    fwd = tgt - eye; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    F = W / 2 / np.tan(fov / 2)
    img = np.zeros((H, W, 3), np.uint8); img[:] = (34, 66, 104)          # 海
    # 天空：地平線以上
    hz = H / 2 - F * (up @ np.array([0, 0, 0.0]) + 0)                    # 近似：遠處海平面
    yy, xx = np.mgrid[0:H, 0:W]
    dirs = (np.stack([(xx - W / 2) / F, -(yy - H / 2) / F, np.ones_like(xx, float)], -1))
    wz = dirs[..., 0] * right[2] + dirs[..., 1] * up[2] + dirs[..., 2] * fwd[2]
    for P, col, nrm, pt, fl, uv in faces:
        if fl & 0x40 and nrm is not None:
            if np.dot(nrm, eye - pt) <= 0: continue
        Q = P - eye; z = Q @ fwd
        if (z < 1).any(): continue
        sx = W / 2 + (Q @ right) / z * F; sy = H / 2 - (Q @ up) / z * F
        for k in range(1, len(P) - 1):
            tri = [0, k, k + 1]
            x0, x1 = int(max(0, np.floor(sx[tri].min()))), int(min(W - 1, np.ceil(sx[tri].max())))
            y0, y1 = int(max(0, np.floor(sy[tri].min()))), int(min(H - 1, np.ceil(sy[tri].max())))
            if x1 < x0 or y1 < y0: continue
            ax, ay = sx[0], sy[0]; bx, by = sx[k], sy[k]; cx, cy = sx[k + 1], sy[k + 1]
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9: continue
            X = xx[y0:y1 + 1, x0:x1 + 1] + 0.5; Y = yy[y0:y1 + 1, x0:x1 + 1] + 0.5
            w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
            w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not m.any(): continue
            reg = img[y0:y1 + 1, x0:x1 + 1]
            if uv is not None:
                iz = np.array([1 / z[0], 1 / z[k], 1 / z[k + 1]])
                U = np.array([uv[0][0], uv[k][0], uv[k + 1][0]], float); Vv = np.array([uv[0][1], uv[k][1], uv[k + 1][1]], float)
                wzz = w0 * iz[0] + w1 * iz[1] + w2 * iz[2]
                u = (w0 * U[0] * iz[0] + w1 * U[1] * iz[1] + w2 * U[2] * iz[2]) / wzz
                v = (w0 * Vv[0] * iz[0] + w1 * Vv[1] * iz[1] + w2 * Vv[2] * iz[2]) / wzz
                ui = np.clip(u.astype(int), 0, tex.shape[1] - 1); vi = np.clip(v.astype(int), 0, tex.shape[0] - 1)
                t = tex[vi, ui]; ff = t == 0xFF
                if col: t = np.where(ff, col, t); ff = np.zeros_like(ff)
                mm = m & ~ff
                reg[mm] = pal[t[mm]]
            else:
                reg[m] = pal[col]
    return Image.fromarray(img)


def frame(cc, info, ret, st, eye82, tgt82, tex, pal, body_start, label):
    """eye82/tgt82：物件座標 (x, 前, 上)。"""
    if ret == info['NONE']:
        faces = []
    else:
        if ret in info['C4B'].values():
            px, pu, pf, _, pitch, roll = struct.unpack_from('<6h', cc, ret + 2)
        else:
            px = pu = pf = pitch = roll = 0
        R = Rmat(pitch, roll); pos = np.array([px, pu, pf], float)
        e_obj = np.array([eye82[0], eye82[2], eye82[1]], float)
        e_part = R.T @ (e_obj - pos)
        raw = sh_view.run(cc, to82(e_part), body_start)
        faces = []
        for P, col, nrm, pt, fl, uv in raw:
            Pw = np.array([to82(R @ to82(p) + pos) for p in P])
            n = None; q = None
            if nrm is not None:
                n = to82(R @ np.array(nrm, float)); q = to82(R @ np.array(pt, float) + pos)
            faces.append((Pw, col, n, q, fl, uv))
    im = render_faces(faces, tex, pal, eye82, tgt82)
    dr = ImageDraw.Draw(im)
    dr.text((8, 8), label, fill=(255, 255, 255))
    return im


def main():
    shp, pic, outdir = sys.argv[1:4]
    src = sys.argv[4] if len(sys.argv) > 4 else os.path.join(REPO, 'SH', os.path.basename(shp).split('.')[0].rstrip('0123456789') + '.SH')
    d = open(shp, 'rb').read()
    _, info = SB.build(src, SB.parse_kv(sys.argv[5:]))
    info['C4B'] = {k: v for k, v in info['C4B'].items()}
    sim = Sim(d, info)
    tex = sh_view.load_tex(pic); pal = sh_view.load_pal(os.path.join(REPO, 'PIC', 'PALETTE.PAL'))
    os.makedirs(outdir, exist_ok=True)
    # 主 LOD：最後一個目標（WASP 容器 = push 的 C8 → 48 → E2 主 LOD）。主 LOD 本體 = 第一個 82 前面的 E2
    lod = len(info['targets']) - 1
    b0 = info['blocks'][0][0]
    body = b0 - 16 if sh_view_load_ok(d, b0) else b0
    # 三艘同型：交錯畫，檢查共用位元組
    ok = True; log = []
    ships = [1, 2, 3]
    starts = {1: 0, 2: 30, 3: 60}
    shots = {}
    for step in range(0, 200 * 4):
        t = step / 4
        for i in ships:
            if t < starts[i]: continue
            now = int(t * 256)
            ret, cc, st = sim.draw(i, now, lod)
            kind = st[4]
            if step % 40 == 0: log.append((t, i, st))
            if i == 1 and step % 40 == 0 and t >= starts[1]: shots[t] = (ret, cc, st)
            if ret not in (info['NONE'],) and kind == 1:
                assert ret in info['C4B'].values(), hex(ret)
    # 甲板上的飛機：船 1 在 (0,0) 航向 0；物件 20.. = 飛機（typedef 第一個 byte 5）
    mu = sim.mu
    mu.mem_write(0x585000, bytes([5])); mu.mem_write(0x585100, bytes([3]))
    cases = [  # (說明, x ft, y ft, z ft, 地面高 ft, 人類, typedef, 應該清掉)
        ('parked fwd deck', 20, 60, 300, 38, 0, 0x585000, True),
        ('parked aft deck', -30, 60, -900, 38, 0, 0x585000, True),
        ('flying over deck', 0, 400, 0, 38, 0, 0x585000, False),
        ('player on deck', 10, 60, 100, 38, 1, 0x585000, False),
        ('beside ship', 600, 30, 0, 0, 0, 0x585000, False),
        ('ship object', 0, 0, 500, 0, 0, 0x585100, False),
    ]
    o1 = 0x560000 + 0x400 * 9
    mu.mem_write(o1 + 0x11, struct.pack('<iii', 0, 0, 0)); mu.mem_write(o1 + 0x1D, struct.pack('<H', 0))
    for k, (nm, x, y, z, gh, hum, td, exp) in enumerate(cases):
        i = 20 + k; o = 0x560000 + 0x400 * i
        mu.mem_write(0x553848 + 4 * i, struct.pack('<I', o))
        mu.mem_write(o + 1, bytes([1])); mu.mem_write(o + 5, struct.pack('<I', td)); mu.mem_write(o + 0x10, bytes([0x80 if hum else 0]))
        mu.mem_write(o + 0x11, struct.pack('<iii', x * 256, y * 256, z * 256)); mu.mem_write(o + 0x2F, struct.pack('<i', gh * 256))
    for tt in (2.0, 300.0):                  # 船 1：開始前（爆炸中）→ 不清；下沉後 → 清
        sim.draw(9, int((1000 + tt) * 256), lod)
        for k, (nm, x, y, z, gh, hum, td, exp) in enumerate(cases):
            o = 0x560000 + 0x400 * (20 + k)
            gone = not (mu.mem_read(o + 1, 1)[0] & 1)
            want = exp and tt > 5
            print(f'  t+{tt:5.0f}s {nm:18s} removed={gone} expected={want}')
            ok &= gone == want
    print('deck clear', 'OK' if ok else 'FAIL')
    for t, i, st in log:
        print(f't={t:6.1f} ship{i}: t_sink={st[0]/256:6.1f}s depth={st[1]:4d} roll={st[2]*360/65536:6.1f} pitch={st[3]*360/65536:6.1f} kind={st[4]}')
    # 預覽（ship 1）：左 = 側面低角度、右 = 船尾斜後方，每 10 秒一排
    ims = []
    for t in sorted(shots)[:12]:
        ret, cc, st = shots[t]
        lab = f't={t:.0f}s  depth {st[1]}  roll {st[2]*360/65536:+.1f}  pitch {st[3]*360/65536:+.1f}  ' + ['wreck', 'sinking', 'gone'][st[4]]
        ims.append(frame(cc, info, ret, st, (-900, 40, 70), (0, 0, 0), tex, pal, body, lab))
        ims.append(frame(cc, info, ret, st, (-260, -620, 120), (0, 0, 0), tex, pal, body, lab))
    W_, H_ = ims[0].size
    sheet = Image.new('RGB', (W_ * 2, H_ * ((len(ims) + 1) // 2)))
    for k, im in enumerate(ims): sheet.paste(im, ((k % 2) * W_, (k // 2) * H_))
    out = os.path.join(outdir, os.path.basename(shp).split('.')[0] + '_sink.png')
    sheet.save(out); print('preview', out)


def sh_view_load_ok(d, b0):
    pe, opt, secs = pe_sections(d); s = secs[0]
    return d[s['ro'] + b0 - 16] == 0xE2


if __name__ == '__main__':
    main()
