#!/usr/bin/env python3
"""船殘骸（Kuoyi 2026-12-15：比照原廠 WASP_A —— 同一個船形，只換燒焦貼圖）。
用法：python3 ship_wreck.py <builder.py> <NAME> <原船 PIC> <輸出資料夾>
  builder = tools/shgen/invincible/ 下用 essex_build 的建造程式（essex_build.py、shok_build.py、kaga_build.py…），
  照常從 WASP.SH 建，但開 SHIP_WRECK：高 LOD 甲板兩段貼圖改到新 tile（essex_build.wreck_remap）。
輸出 <NAME>_A.SH（沒有尾跡）+ 殘骸貼圖（_<NAME>_A.PIC，名字超過 8.3 就 _<NAME>W.PIC）：
原 PIC 加 256 列（兩塊 256x128 燒焦甲板，底圖從原甲板取樣，保留標線/升降機）+ 側面貼圖淡煙燻。
二戰航艦（ww2cv）用自己的 CV_WRECK=1 模式（同一套畫法）。"""
import sys, os, struct, subprocess
import numpy as np
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, '..', '..', '..'))


def pal():
    return np.frombuffer(open(_REPO + '/PIC/PALETTE.PAL', 'rb').read()[:768], np.uint8).reshape(256, 3).astype(int) * 4

def nearest(rgb):
    p = pal(); idx = np.array([i for i in range(256) if i not in range(0x3d, 0x40) and i not in (0xac, 0xad, 0xae, 0xff) and i >= 0x30])
    d = ((p[idx][None] - np.array(rgb, float)[:, None]) ** 2).sum(-1)
    return idx[d.argmin(1)]

def darker(c, k):
    """同色相變暗：距離 = RGB 差 + 色相（正規化 RGB）差，免得藍灰變成棕色"""
    p = pal(); src = p[c].astype(float); t = src * k
    idx = np.array([i for i in range(256) if i not in range(0x3d, 0x40) and i not in (0xac, 0xad, 0xae, 0xff) and i >= 0x30])
    q = p[idx].astype(float)
    hue = lambda x: x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-6)
    d = ((q - t) ** 2).sum(1) + 3 * ((hue(q) - hue(src)) ** 2).sum(1) * (np.linalg.norm(t) ** 2 + 400)
    return int(idx[d.argmin()])


def read_pic(path):
    d = open(path, 'rb').read()
    w, h = struct.unpack_from('<II', d, 2); po = struct.unpack_from('<I', d, 10)[0]
    assert w == 256
    return d, np.frombuffer(d, np.uint8, w * h, po).reshape(h, w)[::-1].copy()     # img[v, u]（v 由上往下）

def write_pic(tmpl, out, img):
    H = img.shape[0]
    hd = bytearray(tmpl[:0x40])
    struct.pack_into('<I', hd, 6, H); struct.pack_into('<I', hd, 14, 256 * H)
    struct.pack_into('<H', hd, 0x1e, H * 10 + 10)
    struct.pack_into('<II', hd, 0x22, 0x40 + 256 * H, 4 * H)
    rows = b''.join(struct.pack('<I', 0x40 + 256 * r) for r in range(H))
    open(out, 'wb').write(bytes(hd) + img[::-1].tobytes() + rows)


class Painter:
    def __init__(self, seed): self.rng = np.random.default_rng(seed); self.p = pal()

    def shade(self, a, m, k):
        if not m.any(): return
        lut = {int(c): (int(c) if c == 0xFF else darker(int(c), k)) for c in np.unique(a[m])}
        a[m] = np.vectorize(lut.get)(a[m])

    def smooth(self, h, w, cell):
        gh, gw = h // cell + 2, w // cell + 2
        g = self.rng.uniform(-1, 1, (gh, gw))
        y = np.arange(h) / cell; x = np.arange(w) / cell
        y0, x0 = y.astype(int), x.astype(int); fy, fx = (y - y0)[:, None], (x - x0)[None]
        return (g[y0][:, x0] * (1 - fy) * (1 - fx) + g[y0 + 1][:, x0] * fy * (1 - fx)
                + g[y0][:, x0 + 1] * (1 - fy) * fx + g[y0 + 1][:, x0 + 1] * fy * fx)

    def field(self, h, w, spots):
        yy, xx = np.mgrid[0:h, 0:w]
        f = np.zeros((h, w))
        for cy, cx, ry, rx in spots:
            f = np.maximum(f, 1 - np.hypot((yy - cy) / ry, (xx - cx) / rx))
        return f + 0.22 * self.smooth(h, w, 10) + 0.08 * self.smooth(h, w, 3) + self.rng.uniform(-0.04, 0.04, (h, w))

    def burn(self, t):
        """t: (128, w) 甲板底圖 → 一大片焦黑 + 幾小片，中心炭黑、破洞（同 ENTE_A）"""
        r = self.rng; w = t.shape[1]
        sp = [(r.uniform(45, 83), w * r.uniform(0.4, 0.6), r.uniform(40, 55), w * r.uniform(0.3, 0.4))]
        sp += [(r.uniform(10, 118), r.uniform(0, w), r.uniform(10, 22), r.uniform(10, 25)) for _ in range(4)]
        f = self.field(128, w, sp)
        self.shade(t, f > 0.05, 0.7)
        self.shade(t, f > 0.3, 0.55)
        core = f > 0.5
        ch = nearest([[16, 14, 12], [30, 26, 22], [42, 36, 30]])
        m = self.smooth(128, w, 4)
        t[core] = np.where(m[core] > 0.3, ch[2], np.where(m[core] > -0.3, ch[1], ch[0]))
        t[f > 0.9] = nearest([[4, 4, 4]])[0]
        return t

    def soot(self, img, mask):
        h = img.shape[0]; r = self.rng
        n = max(3, h // 40)
        f = self.field(h, 256, [(r.uniform(0, h), r.uniform(0, 256), r.uniform(8, 20), r.uniform(10, 30)) for _ in range(n)])
        self.shade(img, (f > 0.25) & mask & (img != 0xFF), 0.6)
        self.shade(img, (f > 0.6) & mask & (img != 0xFF), 0.6)


def wreck_pic(pic_in, pic_out, grid, side, seed=1):
    tmpl, img = read_pic(pic_in)
    H0 = img.shape[0]
    P = Painter(seed)
    mask = np.zeros(img.shape, bool)
    for u0, v0, u1, v1 in side:
        mask[max(0, int(v0)):min(H0, int(v1) + 1), max(0, int(u0)):min(256, int(u1) + 1)] = True
    # 側面不上煙燻：一般船的船側 tile 會重複，黑斑排成一列很假（WASP_A 也只燒甲板）
    out = np.vstack([img, np.zeros((256, 256), np.uint8)])
    for k, g in enumerate(grid):
        ok = g[..., 0] >= 0
        base = np.zeros((128, 256), np.uint8)
        uu = np.clip(g[..., 0].astype(int), 0, 255); vv = np.clip(g[..., 1].astype(int), 0, H0 - 1)
        _, orig = read_pic(pic_in)
        base[ok] = orig[vv[ok], uu[ok]]
        if (~ok).any():
            vals, cnt = np.unique(base[ok], return_counts=True); base[~ok] = vals[cnt.argmax()]
        out[H0 + 128 * k:H0 + 128 * k + 128] = P.burn(base)
    write_pic(tmpl, pic_out, out)
    return out


def tex_name(NAME):
    n = '_' + NAME + '_A'
    return (n if len(n) <= 8 else '_' + NAME[:6] + 'W') + '.PIC'


def main(builder, NAME, pic, outdir):
    os.makedirs(outdir, exist_ok=True)
    _, img = read_pic(pic)
    pre = os.path.join(outdir, 'wreck_' + NAME)
    env = dict(os.environ, SHIP_WRECK=pre, SHIP_WRECK_H0=str(img.shape[0]))
    sh = os.path.join(outdir, NAME + '_A.SH')
    r = subprocess.run([sys.executable, builder, _REPO + '/SH/WASP.SH', sh], env=env, capture_output=True, text=True)
    print('\n'.join(l for l in r.stdout.splitlines() if '殘骸' in l or 'region' in l or 'sizes' in l))
    if r.returncode: sys.exit(r.stdout + r.stderr)
    d = bytearray(open(sh, 'rb').read())
    old = ('_' + NAME + '.PIC').encode(); new = tex_name(NAME).encode()
    k = d.find(old + b'\0'); assert k > 0 and d.count(old) == 1, old
    d[k:k + 14] = new.ljust(14, b'\0'); assert len(new) <= 13
    open(sh, 'wb').write(d)
    grid = np.load(pre + '_grid.npy'); side = np.load(pre + '_side.npy')
    os.remove(pre + '_grid.npy'); os.remove(pre + '_side.npy')
    wreck_pic(pic, os.path.join(outdir, new.decode()), grid, side, seed=sum(NAME.encode()))
    print(sh, os.path.join(outdir, new.decode()))


if __name__ == '__main__':
    if len(sys.argv) != 5: sys.exit(__doc__)
    main(*sys.argv[1:])
