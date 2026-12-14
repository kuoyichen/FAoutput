#!/usr/bin/env python3
"""二戰航艦通用貼圖 _<NAME>.PIC（256x256，FA 全域調色盤，u8 UV），從 shok_pic.py（翔鶴）一般化。
版面：
  v 0..127   全解析度甲板 tile（u 64 px）：WOOD、WIRE、ELEV（後/中升降機）、ELEVF（前升降機）
  v 128..191 半解析度甲板 tile（v 64 px），清單由船規格 S.HALF 決定（STRIPE、MARKA、BOW、MARKF、BARR、WIND…）
  v 192..255 船身/機庫/艦島 tile；迷彩船（S.SIDESTRIP）改成兩條整艘長的側面投影（右舷 192..215、左舷 216..239）+ 艦島小 tile
甲板 tile：v 沿 x（DECK_X0 左舷 → DECK_X1 右舷）；u 沿 f。
用法：python3 cv_pic.py <ship> 樣板.PIC 輸出.PIC [預覽.png]"""
import sys, os, struct, importlib
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, '..', '..', '..'))
sys.path.insert(0, _HERE)
import numpy as np

WHITE, RED, BLK, DARK, YEL = 0x91, 0xa1, 0x9e, 0x9d, 0xa4

def pal():
    p = np.frombuffer(open(_REPO + '/PIC/PALETTE.PAL', 'rb').read()[:768], np.uint8).reshape(256, 3).astype(int) * 4
    return p

def nearest(rgb, allowed=None):
    p = pal(); idx = np.array(allowed if allowed is not None else [i for i in range(256) if i not in range(0x3d, 0x40) and i not in (0xac, 0xad, 0xae, 0xff) and i >= 0x30])
    d = ((p[idx][None] - np.array(rgb)[:, None]) ** 2).sum(-1)
    return idx[d.argmin(1)]


class Pic:
    def __init__(self, S):
        self.S = S
        T = {'WOOD': (0, 63, 0, 127), 'WIRE': (64, 127, 0, 127), 'ELEV': (128, 191, 0, 127), 'ELEVF': (192, 255, 0, 127)}
        u = 0
        for name, w in S.HALF:
            T[name] = (u, u + w - 1, 128, 191); u += w
        assert u <= 256, 'HALF 超過 256'
        self.HI = getattr(S, 'SIDESTRIP', False) and getattr(S, 'STRIP_HI', True)
        self.H = 768 if self.HI else 256
        if self.HI:
            # 高解析度迷彩（Kuoyi 2026-12-15）：PIC 256x768，每舷一條 1024(f) x 62(z) 的長條，切前後兩半，
            # 轉 90 度放在 v 256..767 的四個 64 寬直欄（右舷後/前 = 欄 0/64，左舷後/前 = 欄 128/192），UV 用 u16。
            T.update({'STRIPS': (0, 1023, 0, 61), 'STRIPP': (0, 1023, 0, 61),          # 虛擬尺寸（給船規格 side_strip 用）
                      'ISL': (0, 63, 241, 255), 'BRIDGE': (64, 127, 241, 255), 'RADAR': (128, 159, 241, 255),
                      'MOUTH': (160, 191, 241, 255), 'GALLERY': (192, 255, 241, 255)})
            T['ISL2'] = T['ISL']; T['HANGAR2'] = T['GALLERY']; T['HANGAR'] = T['GALLERY']
        elif getattr(S, 'SIDESTRIP', False):
            T.update({'STRIPS': (0, 255, 193, 215), 'STRIPP': (0, 255, 217, 239),     # 上下各留一列保護（取樣不會跑到隔壁）
                      'ISL': (0, 63, 241, 255), 'BRIDGE': (64, 127, 241, 255), 'RADAR': (128, 159, 241, 255),
                      'MOUTH': (160, 191, 241, 255), 'GALLERY': (192, 255, 241, 255)})
            T['ISL2'] = T['ISL']; T['HANGAR2'] = T['GALLERY']; T['HANGAR'] = T['GALLERY']
        else:
            T.update({'HULL': (0, 63, 192, 223), 'HULL2': (64, 127, 192, 207), 'HANGAR': (64, 127, 208, 239),
                      'HANGAR2': (128, 191, 192, 223), 'GALLERY': (128, 191, 224, 239), 'ISL': (192, 255, 192, 223),
                      'BRIDGE': (192, 255, 224, 239), 'RADAR': (0, 31, 224, 255), 'MOUTH': (32, 63, 224, 255),
                      'ISL2': (64, 127, 240, 255), 'PLAT': (128, 191, 240, 255)})
        self.H0 = self.H                                   # 原船 PIC 高度
        self.WRECK = WRECK
        if WRECK:
            # 殘骸（Kuoyi 2026-12-15，比照 WASP_A：同船形，甲板兩大塊燒焦 + 全船煙燻）：PIC 下面加 256 列放兩塊燒焦甲板
            self.BURN = burn_zones(S)
            for k, (a, b) in enumerate(self.BURN):
                T['BURN%d' % (k + 1)] = (0, burn_w(a, b) - 1, self.H + 128 * k, self.H + 128 * k + 127)
            self.H += 256
        self.TILES = T
        self.X0, self.X1 = S.DECK_X0, S.DECK_X1
        self.PXV = 128 / (self.X1 - self.X0)

    # ------------------------------------------------ UV
    def xv(self, X): return (X - self.X0) * self.PXV

    def deck_uv(self, tile, fc, fa, fb):
        u0, u1, v0, v1 = self.TILES[tile]
        half = (v1 - v0) < 100
        span = tile in self.S.SPAN_TILES or fc is None or tile.startswith('BURN')
        su = self.S.TILE_SPAN.get(tile, 36)               # 這個 tile 的 u 寬對應多少 vu（中心模式）
        X0, PXV = self.X0, self.PXV
        def uv(p):
            f, x = p[1], p[0]
            if span: u = u0 + (f - fa) / (fb - fa) * (u1 - u0)
            else: u = (u0 + u1) / 2 + (f - fc) * (u1 - u0 + 1) / su
            v = v0 + (x - X0) * PXV * (0.5 if half else 1)
            return (min(max(u, u0), u1), min(max(v, v0), v1))
        return uv

    def tile_col(self, tile): return self.S.TILE_COL.get(tile, self.S.C_DECK)

    def fmid(self):
        fa, fb = self.S.STRIP_F
        return (fa + fb) / 2

    def strip_uv(self, s, ga=None, gb=None):
        S = self.S
        if self.HI:
            fa, fb = S.STRIP_F
            h = 0 if ga is None or (ga + gb) / 2 < self.fmid() else 1
            cb = (0 if s > 0 else 128) + 64 * h
            zt, zb = S.ZDB, S.ZB
            def uvh(p):
                t = (p[1] - fa) / (fb - fa) * 1024 - h * 512
                v = 256 + min(max(t, 0), 511.99)
                u = cb + 1 + min(max((zt - p[2]) / (zt - zb) * 61.99, 0), 61.99)
                return (u, v)
            return uvh
        u0, u1, v0, v1 = self.TILES['STRIPS' if s > 0 else 'STRIPP']
        fa, fb = S.STRIP_F
        zt, zb = S.ZDB, S.ZB
        def uv(p):
            u = u0 + (p[1] - fa) / (fb - fa) * (u1 - u0)
            v = v0 + (zt - p[2]) / (zt - zb) * (v1 - v0)
            return (min(max(u, u0), u1), min(max(v, v0), v1))
        return uv

    # ------------------------------------------------ 甲板 tile
    def wood(self, rng, h=128, w=64):
        S = self.S; k = h / 128
        a = np.zeros((h, w), np.uint8)
        pw = S.PLANK_W                               # 木板寬（px，全解析度）
        if S.PLANK_DIR == 'f':                       # 木板沿 f（日本、美國都是縱向）
            step = max(2, int(round(pw * k)))
            for v0 in range(0, h, step):
                u = int(rng.integers(0, w)); done = 0
                while done < w:
                    L = min(int(rng.integers(20, 48)), w - done)
                    c = S.WOODS[int(rng.integers(0, len(S.WOODS)))]
                    for uu in range(u, u + L): a[v0:v0 + step - 1, uu % w] = c
                    u += L; done += L
                if S.SEAM is not None: a[min(h - 1, v0 + step - 1), :] = S.SEAM
                else: a[min(h - 1, v0 + step - 1), :] = a[v0, :]
        xs = getattr(S, 'XSTRIP', 0)
        if xs:
            for u in range(0, w, xs): a[:, u] = S.SEAM2
        for X, kind in S.LINES:
            v = int(round(self.xv(X) * k))
            if kind == 'solid': a[v:v + 1 + (1 if h == 128 else 0), :] = S.LINE_C
            else:                                    # 虛線：沿 u 每 16 px 畫 9 px（tile 接起來連續）
                for u in range(w):
                    if (u % 16) < 9: a[v:v + 1, u] = S.LINE_C
        return a

    def wire(self, a, u, h=128):
        k = h / 128
        v0, v1 = int(round(self.xv(self.S.WIRE_SPAN[0]) * k)), int(round(self.xv(self.S.WIRE_SPAN[1]) * k))
        a[v0:v1, u] = BLK
        for v in (v0, v1 - 1): a[max(0, v - 2):v + 3, u - 1:u + 2] = BLK

    def elev(self, a, x0, x1, c=7, col=None, edge=BLK):
        col = self.S.C_ELEV if col is None else col
        v0, v1 = int(round(self.xv(x0))), int(round(self.xv(x1)))
        u0, u1 = 2, 61
        for v in range(v0, v1 + 1):
            for u in range(u0, u1 + 1):
                dv = max(0, max(v0 + c - v, v - (v1 - c))); du = max(0, max(u0 + c - u, u - (u1 - c)))
                r = (dv * dv + du * du) ** 0.5
                if r <= c - 1: a[v, u] = col
                elif r <= c: a[v, u] = edge
        for X, kind in self.S.LINES:
            v = int(round(self.xv(X)))
            for u in range(u0 + 2, u1 - 1):
                if kind == 'solid' or (u % 16) < 9: a[v, u] = self.S.LINE_C

    def stripe(self, w=32):
        a = np.full((64, w), WHITE, np.uint8)
        for v in range(64):
            if (v // 3) % 2 == 0: a[v, :] = RED
        a[:, 0] = 0x99
        return a

    def bow(self, w=64):
        a = np.full((64, w), self.S.C_BOWPLATE, np.uint8)
        a[:, w - 1] = BLK; a[0, :] = BLK; a[63, :] = BLK; a[:, 0] = BLK
        vc = self.xv(0) / 2
        for X in np.linspace(self.X0 * 0.6, self.X1 * 0.6, 9):
            vt = self.xv(X) / 2
            for u in range(1, w - 2):
                t = u / (w - 2.0)
                v = int(round(vt + (vc - vt) * t))
                if 0 < v < 63: a[v, u] = WHITE
        return a

    def hinomaru(self, rng, w=64, span=None, d=None):
        """木甲板上白框紅圓（u 寬對應 TILE_SPAN vu；直徑 d vu）"""
        S = self.S
        a = self.wood(rng, 64, w)
        span = span or S.TILE_SPAN.get('MARKF', 36)
        d = d or S.HINO_D
        cu, cv = (w - 1) / 2, self.xv(0) / 2
        su = w / span; sv = self.PXV / 2
        for v in range(64):
            for u in range(w):
                dx = (v - cv) / sv; df = (u - cu) / su
                r = (dx * dx + df * df) ** 0.5
                if r <= d / 2: a[v, u] = RED
                elif S.HINO_WHITE and r <= d / 2 + S.HINO_WHITE: a[v, u] = WHITE
        if S.HINO_WHITE == 'square':
            pass
        return a

    def glyph(self, a, strokes, fc, span, w, col=WHITE, th=1.2):
        """在半解析度 tile 上畫線段字（strokes = [[(f, x), ...], ...] 以 vu 為單位，fc = tile 中心 f）"""
        su = w / span
        U = lambda f: (w - 1) / 2 + (f - fc) * su
        V = lambda X: self.xv(X) / 2
        for st in strokes:
            for (f0, x0), (f1, x1) in zip(st[:-1], st[1:]):
                n = int(max(abs(U(f1) - U(f0)), abs(V(x1) - V(x0))) * 3) + 2
                for t in np.linspace(0, 1, n):
                    u = U(f0 + (f1 - f0) * t); v = V(x0 + (x1 - x0) * t)
                    r = th
                    a[max(0, int(v - r + .5)):int(v + r + .5), max(0, int(u - r + .5)):int(u + r + .5)] = col
        return a

    def sampled(self, w, h, fa, fb, plan_px, classes, rng, base='wood', r=0, xlim=None):
        """從參考平面圖取樣做甲板 tile（span：u = fa..fb，v = DECK_X0..X1）。
        classes = [(rgb, 動作)]：取樣色最接近哪個 rgb 就照動作上色；動作 'wood' = 程序木板、'keep' = 底圖、數字 = 調色盤色號。"""
        import importlib
        from PIL import Image
        S = self.S
        img = S.ref_img()
        if base == 'wood': a = self.wood(rng, h, w)
        else: a = np.full((h, w), base, np.uint8)
        wood = self.wood(rng, h, w)
        ref = np.array([c[0] for c in classes], float)
        k = h / 128
        pe = lambda f: float(np.interp(f, *zip(*S.PORT))); se = lambda f: float(np.interp(f, *zip(*S.STBD)))
        for v in range(h):
            x = self.X0 + (v + 0.5) / (self.PXV * k)
            for u in range(w):
                f = fa + (u + 0.5) / w * (fb - fa)
                if x < pe(f) + 1.5 or x > se(f) - 1.5: continue      # 甲板外（參考圖背景）不取樣
                if xlim is not None and abs(x) > xlim: continue
                px, py = plan_px(f, x)
                yy, xx = int(round(py)), int(round(px))
                if not (0 <= yy < img.shape[0] and 0 <= xx < img.shape[1]): continue
                c = img[max(0, yy - r):yy + r + 1, max(0, xx - r):xx + r + 1].reshape(-1, 3).mean(0)
                act = classes[int(((ref - c) ** 2).sum(1).argmin())][1]
                if act == 'wood': a[v, u] = wood[v, u]
                elif act == 'keep': pass
                else: a[v, u] = act
        return a

    def barr(self, rng, w=64):
        a = self.wood(rng, 64, w)
        v0, v1 = int(round(self.xv(self.S.WIRE_SPAN[0]) / 2)), int(round(self.xv(self.S.WIRE_SPAN[1]) / 2))
        for u in (w // 2 - 12, w // 2 - 6, w // 2 + 6, w // 2 + 12): a[v0:v1, u] = BLK
        return a

    def wind(self, rng, w=32):
        a = self.wood(rng, 64, w)
        v0, v1 = int(round(self.xv(-25) / 2)), int(round(self.xv(25) / 2))
        u0, u1 = w // 2 - 7, w // 2 + 7
        a[v0:v1, u0:u1 + 1] = 0x99
        for v in range(v0, v1, 3): a[v, u0:u1 + 1] = BLK
        a[v0:v1, u0] = BLK; a[v0:v1, u1] = BLK
        return a

    # ------------------------------------------------ 船身 tile（非迷彩船）
    def hull(self, rng):
        S = self.S
        a = np.full((32, 64), S.C_HULL, np.uint8)
        zrow = lambda z: int(round((S.ZQ - z) * 32 / (S.ZQ - S.ZB)))
        a[zrow(0):, :] = S.C_RED
        a[zrow(0) - 1, :] = S.C_BOOT
        for u in range(2, 64, 5): a[zrow(S.ZQ * 0.6), u] = BLK
        for u in range(4, 64, 7): a[zrow(S.ZQ * 0.35), u] = BLK
        return a

    def hull2(self):
        S = self.S
        a = np.full((16, 64), S.C_HULL, np.uint8)
        for u in range(1, 64, 4): a[7, u] = BLK
        return a

    def hangar(self, kind):
        S = self.S
        a = np.full((32, 64), S.C_UP, np.uint8)
        a[30:, :] = S.C_UPD
        if kind == 1:
            a[2:14, :] = DARK
            for u in range(0, 64, 8): a[2:14, u:u + 2] = S.C_UPD
            a[14, :] = 0x9b
            for u in range(3, 64, 6): a[20, u] = BLK
        else:
            a[3:9, :] = DARK
            for u in range(0, 64, 6): a[3:9, u] = S.C_UPD
            for u0 in (10, 42): a[14:29, u0:u0 + 8] = S.C_UPD; a[15:29, u0 + 1:u0 + 7] = BLK
            for u in range(2, 64, 5): a[22, u] = BLK
        return a

    def gallery(self, h=16):
        S = self.S
        a = np.full((h, 64), S.C_UPD, np.uint8)
        a[0:2, :] = S.C_UPL; a[2, :] = BLK
        a[h - 4:, :] = 0x9b if S.C_UPD in range(0x90, 0xa0) else S.C_UPD
        return a

    def isl(self, h=32):
        S = self.S
        a = np.full((h, 64), S.C_UP, np.uint8)
        a[0, :] = S.C_UPL
        for u in range(3, 64, 6): a[h * 6 // 32:h * 8 // 32, u:u + 2] = BLK
        for u in range(5, 64, 9): a[h * 18 // 32:h * 20 // 32, u:u + 2] = BLK
        a[h - 1, :] = S.C_UPD
        return a

    def bridge(self):
        S = self.S
        a = np.full((16, 64), S.C_UP, np.uint8)
        a[0:2, :] = S.C_UPL
        a[4:10, :] = 0x9c
        for u in range(0, 64, 4): a[4:10, u] = S.C_UPD
        a[12, :] = S.C_UPD
        return a

    def isl2(self):
        S = self.S
        a = np.full((16, 64), S.C_UP, np.uint8)
        a[0, :] = S.C_UPL; a[15, :] = S.C_UPD
        for u in range(4, 64, 8): a[6:8, u:u + 2] = BLK
        return a

    def radar(self, h=32):
        a = np.full((h, 32), 0xFF, np.uint8)
        a[0:2, :] = BLK; a[h - 2:, :] = BLK; a[:, 0:2] = BLK; a[:, 30:] = BLK
        for k in range(4, h - 2, 4): a[k, :] = DARK
        for k in range(4, 30, 4): a[:, k] = DARK
        return a

    def mouth(self, h=32):
        S = self.S
        a = np.full((h, 32), 0x9f, np.uint8)
        a[0:2, :] = S.C_UPD; a[h - 2:, :] = S.C_UPD; a[:, 0:2] = S.C_UPD; a[:, 30:] = S.C_UPD
        for k in range(6, 30, 6): a[2:h - 2, k] = 0x9e
        return a

    def plat(self):
        a = np.full((16, 64), self.S.C_UPD, np.uint8)
        for k in range(0, 64, 4): a[:, k] = 0x9b
        return a

    # ------------------------------------------------ 整張
    def build_img(self):
        S = self.S
        rng = np.random.default_rng(S.SEED)
        img = np.full((self.H, 256), S.C_UP, np.uint8)
        T = self.TILES
        def put(name, arr):
            u0, u1, v0, v1 = T[name]
            assert arr.shape == (v1 - v0 + 1, u1 - u0 + 1), (name, arr.shape)
            img[v0:v1 + 1, u0:u1 + 1] = arr
        put('WOOD', self.wood(rng))
        w = self.wood(rng); self.wire(w, 32); put('WIRE', w)
        e = self.wood(rng); self.elev(e, *S.ELEV_X); put('ELEV', e)
        e = self.wood(rng); self.elev(e, *S.ELEVF_X); put('ELEVF', e)
        for name, wd in S.HALF:
            put(name, S.half_tile(self, name, wd, rng))
        if self.HI:
            for s, c0 in ((1, 0), (-1, 128)):
                a = S.side_strip(self, s)
                assert a.shape == (62, 1024), a.shape
                for h in (0, 1):
                    blk = a[:, h * 512:(h + 1) * 512].T                     # (512 f, 62 z)
                    cb = c0 + 64 * h
                    img[256:768, cb + 1:cb + 63] = blk
                    img[256:768, cb] = blk[:, 0]; img[256:768, cb + 63] = blk[:, -1]
            put('ISL', self.isl(15)); put('BRIDGE', self.bridge()[1:]); put('RADAR', self.radar(15)); put('MOUTH', self.mouth(15))
            put('GALLERY', self.gallery(15))
        elif getattr(S, 'SIDESTRIP', False):
            put('STRIPS', S.side_strip(self, 1)); put('STRIPP', S.side_strip(self, -1))
            put('ISL', self.isl(15)); put('BRIDGE', self.bridge()[1:]); put('RADAR', self.radar(15)); put('MOUTH', self.mouth(15))
            put('GALLERY', self.gallery(15))
        else:
            put('HULL', self.hull(rng)); put('HULL2', self.hull2()); put('HANGAR', self.hangar(1)); put('HANGAR2', self.hangar(2))
            put('GALLERY', self.gallery()); put('ISL', self.isl()); put('BRIDGE', self.bridge()); put('RADAR', self.radar())
            put('MOUTH', self.mouth()); put('ISL2', self.isl2()); put('PLAT', self.plat())
        if hasattr(S, 'post_pic'): S.post_pic(self, img, rng)
        if self.WRECK: self.wreck_paint(img)
        return img

    # ------------------------------------------------ 殘骸
    def wreck_paint(self, img):
        S = self.S; rng = np.random.default_rng(S.SEED + 1000)
        p = pal()
        def shade(a, m, k):                               # 遮罩 m 內顏色變暗 k 倍（找最近的調色盤色）
            if not m.any(): return
            cols = np.unique(a[m]); lut = {}
            for c in cols:
                if c == 0xFF: lut[c] = c; continue
                lut[c] = darker(int(c), k)                  # 同色相變暗（木甲板不會變綠）
            a[m] = np.vectorize(lut.get)(a[m])
        def smooth(h, w, cell):                           # 低頻雜訊（-1..1），雙線性放大
            gh, gw = h // cell + 2, w // cell + 2
            g = rng.uniform(-1, 1, (gh, gw))
            y = np.arange(h) / cell; x = np.arange(w) / cell
            y0, x0 = y.astype(int), x.astype(int); fy, fx = (y - y0)[:, None], (x - x0)[None]
            return (g[y0][:, x0] * (1 - fy) * (1 - fx) + g[y0 + 1][:, x0] * fy * (1 - fx)
                    + g[y0][:, x0 + 1] * (1 - fy) * fx + g[y0 + 1][:, x0 + 1] * fy * fx)
        def field(h, w, spots):
            yy, xx = np.mgrid[0:h, 0:w]
            f = np.zeros((h, w))
            for cy, cx, ry, rx in spots:
                f = np.maximum(f, 1 - np.hypot((yy - cy) / ry, (xx - cx) / rx))
            return f + 0.22 * smooth(h, w, 10) + 0.08 * smooth(h, w, 3) + rng.uniform(-0.04, 0.04, (h, w))
        # 全船煙燻：甲板 tile 以外（艦島、船身、機庫側）少量大片淡黑斑
        H0 = self.H0
        reg = img[192:H0] if self.HI else img[0:0]; h = reg.shape[0]          # 只在整條迷彩（不重複）上煙燻；重複的船側 tile 會排成一列黑斑
        n = max(3, h // 40)
        f = field(h, 256, [(rng.uniform(0, h), rng.uniform(0, 256), rng.uniform(8, 20), rng.uniform(10, 30)) for _ in range(n)])
        shade(reg, (f > 0.25) & (reg != 0xFF), 0.6)
        shade(reg, (f > 0.6) & (reg != 0xFF), 0.6)
        # 兩塊燒焦甲板（span tile）：一大片焦黑 + 旁邊幾小片，邊緣不規則，中心炭黑、幾個破洞
        for k, (a, b) in enumerate(self.BURN):
            u0, u1, v0, v1 = self.TILES['BURN%d' % (k + 1)]
            w = u1 - u0 + 1
            t = self.wood(rng, 128, w)
            sp = [(rng.uniform(45, 83), w * rng.uniform(0.4, 0.6), rng.uniform(40, 55), w * rng.uniform(0.3, 0.4))]
            sp += [(rng.uniform(10, 118), rng.uniform(0, w), rng.uniform(10, 22), rng.uniform(10, 25)) for _ in range(4)]
            f = field(128, w, sp)
            shade(t, f > 0.05, 0.7)
            shade(t, f > 0.3, 0.55)
            core = f > 0.5
            ch = nearest([[16, 14, 12], [30, 26, 22], [42, 36, 30]])
            m = smooth(128, w, 4)
            t[core] = np.where(m[core] > 0.3, ch[2], np.where(m[core] > -0.3, ch[1], ch[0]))
            t[f > 0.9] = nearest([[4, 4, 4]])[0]
            img[v0:v1 + 1, u0:u1 + 1] = t


WRECK = False
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ship_wreck'))
from ship_wreck import darker      # noqa: E402


def burn_zones(S):
    """甲板上避開升降機/攔截索/標誌的兩段最大空檔（各最長 110 vu），當燒焦區"""
    feats = sorted([(a, b) for a, b, *_ in S.FEAT] + [(w - 8, w + 8) for w in S.WIRES])
    gaps, f = [], S.F_AFT + 15
    for a, b in feats:
        if a - f > 40: gaps.append((f, a))
        f = max(f, b)
    if S.F_FWD - 25 - f > 40: gaps.append((f, S.F_FWD - 25))
    gaps.sort(key=lambda g: g[0] - g[1])
    out = []
    for a, b in gaps[:2]:
        L = min(b - a - 4, 110); c = (a + b) / 2
        out.append((round(c - L / 2, 1), round(c + L / 2, 1)))
    return sorted(out)


def burn_w(a, b): return int(min(256, max(64, round((b - a) / 36 * 64))))


def write_pic(tmpl, out, img):
    d = bytearray(open(tmpl, 'rb').read())
    w, h = struct.unpack_from('<II', d, 2); po = struct.unpack_from('<I', d, 10)[0]
    assert (w, h) == (256, 256)
    H = img.shape[0]
    if H == 256:
        d[po:po + 65536] = img[::-1].tobytes()
        open(out, 'wb').write(d); return
    # 高的 PIC（像原廠 _A10.PIC 256x409）：表頭照樣板，改高度/像素大小/列表
    hd = bytearray(d[:0x40])
    struct.pack_into('<I', hd, 6, H); struct.pack_into('<I', hd, 14, 256 * H)
    struct.pack_into('<H', hd, 0x1e, H * 10 + 10)
    struct.pack_into('<II', hd, 0x22, 0x40 + 256 * H, 4 * H)
    rows = b''.join(struct.pack('<I', 0x40 + 256 * r) for r in range(H))
    open(out, 'wb').write(bytes(hd) + img[::-1].tobytes() + rows)


def save_png(img, path, scale=3):
    from PIL import Image
    p = np.clip(pal(), 0, 255).astype(np.uint8); p[0xFF] = (255, 0, 255)
    Image.fromarray(p[img]).resize((256 * scale, img.shape[0] * scale), Image.NEAREST).save(path)


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    S = importlib.import_module('ships.' + sys.argv[1].lower())
    WRECK = os.environ.get('CV_WRECK') == '1'
    P = Pic(S); img = P.build_img()
    write_pic(sys.argv[2], sys.argv[3], img)
    if len(sys.argv) > 4: save_png(img, sys.argv[4])
