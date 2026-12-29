"""F-16 family film (tools/f16.html): every F-16 on the new shapes, and the old factory/JKP shapes beside the new ones.
Aircraft are drawn by FA.EXE's own renderer (tools/fa_render), each on a turntable with its PT default loadout.
  python3 tools/f16film/film.py frames OUTDIR --jobs 4 [--old DIR]   (DIR = factory SH/PIC unpacked from Lib_factory/FA_2.LIB)
  python3 tools/f16film/film.py still T OUT.png
"""
import os, sys, math, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'tools', 'fa_render'))
import fa_render as FR  # noqa: E402

W, H, FPS = 1280, 720, 25
KEY = 7
FA_OLD = os.environ.get('F16_OLD', '/tmp/fac')        # factory SH/PIC
JKP_OLD = os.environ.get('F16_JKPOLD', '/tmp/old')    # old JKP MTF2.SH + _MTF2.PIC (git 7025117)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FONTB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONTZ = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
_fc = {}
def font(sz, kind='b'):
    k = (sz, kind)
    if k not in _fc: _fc[k] = ImageFont.truetype({'b': FONTB, 'r': FONT, 'z': FONTZ}[kind], sz)
    return _fc[k]

SHD, PICD = os.path.join(REPO, 'SH'), os.path.join(REPO, 'PIC')
# (old SH path, extra dirs, old label EN, ZH) -> (new SH, PT, new label EN, ZH)
PAIRS = [
    (('F16.SH', FA_OLD), 'Factory F16.SH (1996)', '原廠 F16.SH', ('F16', 'F16C'), 'New F16.SH: F-16C Blk 50', '新 F16.SH：F-16C Blk 50'),
    (('F16E.SH', FA_OLD), 'Factory F16E.SH (used by F16G, F16U, F31E)', '原廠 F16E.SH（F16G、F16U、F31E 用）', ('F16AN', 'F16AN'), 'F16AN: F-16A Netz, Israeli camo', 'F16AN：以色列 F-16A Netz 迷彩'),
    (('F16F.SH', FA_OLD), 'Factory F16F.SH (used by F31F)', '原廠 F16F.SH（F31F 用）', ('F16CFT', 'F16C52'), 'F16C52: F-16C Blk 52+, conformal tanks', 'F16C52：F-16C Blk 52+ 保形油箱'),
    (('FSX.SH', FA_OLD), 'Factory FSX.SH (old F16X AFTI)', '原廠 FSX.SH（舊 F16X AFTI）', ('F16CCV', 'F16CCV'), 'F16CCV: YF-16 CCV, moving canards', 'F16CCV：YF-16 CCV 可動前翼'),
    (('MTF2.SH', JKP_OLD), 'Old JKP MTF2.SH (F31V)', '舊 JKP MTF2.SH（F31V）', ('F2A', 'F2A'), 'F2A: Mitsubishi F-2A', 'F2A：三菱 F-2A'),
]
FAMILY = [
    ('F16', 'F16', 'F16 / F16C / F16E / F16F', 'F-16A Blk 15, F-16CJ Blk 50, F-16C Blk 40 / 30 (factory names kept)', 'F-16A Blk 15、F-16CJ Blk 50、F-16C Blk 40/30（保留原廠名稱）'),
    ('F16D', 'F16D52', 'F16D52 / F16B', 'F-16D Blk 52, and the ROCAF F-16B Blk 20', 'F-16D Blk 52，以及台灣 F-16B Blk 20'),
    ('F16AN', 'F16AN', 'F16AN', 'F-16A Netz, Israeli Air Force', '以色列空軍 F-16A Netz'),
    ('F16DBK', 'F16DBK', 'F16DBK', 'F-16D Blk 40, Israeli camo, dorsal spine', '以色列 F-16D Blk 40 迷彩，背脊'),
    ('F16DSP', 'F16DGR', 'F16DGR', 'F-16D Blk 50, Hellenic Air Force', '希臘空軍 F-16D Blk 50'),
    ('F16DPL', 'F16DPL', 'F16DPL', 'F-16D Blk 52+, Polish Air Force (spine + CFT)', '波蘭空軍 F-16D Blk 52+（背脊 + 保形油箱）'),
    ('F16I', 'F16I', 'F16I', 'F-16I Sufa, Israeli desert camo', '以色列 F-16I Sufa 沙漠迷彩'),
    ('F16CFT', 'F16V70', 'F16V70 / F16C52', 'F-16V Blk 70 ROCAF, conformal tanks', '台灣 F-16V Blk 70，保形油箱'),
    ('F16V20', 'F16V20', 'F16V20', 'F-16V ROCAF, Apollo livery', '台灣 F-16V 太陽神塗裝'),
    ('F16TB', 'F16TB', 'F16TB', 'Thunderbirds', '雷鳥特技小組'),
    ('F16N', 'F16N', 'F16N', 'F-16N aggressor', 'F-16N 假想敵'),
    ('F16TI', 'F16TI', 'F16TI', 'Tiger Meet stripes', '老虎會虎紋'),
    ('F16CCV', 'F16CCV', 'F16CCV', 'YF-16 CCV with moving canards', 'YF-16 CCV 可動前翼'),
    ('F2A', 'F2A', 'F2A', 'Mitsubishi F-2A', '三菱 F-2A'),
    ('F16XL', 'F16XL', 'F16XL', 'F-16XL cranked arrow', 'F-16XL 曲柄箭形翼'),
    ('F16XLE', 'F16XLE', 'F16XLE', 'F-16XL, black livery', 'F-16XL 黑色塗裝'),
]
T_TITLE, T_PAIR, T_FAM, T_END = 5.0, 6.5, 4.0, 6.0
T_PAIRS0 = T_TITLE + 1.5
T_FAM0 = T_PAIRS0 + T_PAIR * len(PAIRS) + 1.5
T_END0 = T_FAM0 + T_FAM * len(FAMILY)
DUR = T_END0 + T_END


def background(w, h):
    y = np.linspace(0, 1, h)[:, None]
    top, bot = np.array([38, 74, 122]), np.array([150, 186, 214])
    img = top * (1 - y[..., None]) + bot * y[..., None]
    img = np.broadcast_to(img, (h, w, 3)).copy()
    x = np.linspace(-1, 1, w)[None, :]; yy = np.linspace(-1, 1, h)[:, None]
    img *= (1 - 0.25 * (x ** 2 + yy ** 2))[..., None]
    return img.clip(0, 255).astype(np.uint8)
BG = background(W, H); BG2 = background(W // 2, H)

_R = {}
def renderer(sh, dirs, w):
    k = (sh, tuple(dirs), w)
    if k not in _R:
        f = FR.FARender(width=w, height=H, dirs=list(dirs)); f.set_weather('DAY1.LAY')
        _R[k] = [f, os.path.join(dirs[0], sh), None]
    return _R[k]


def draw_plane(sh, dirs, pt, w, hdg, el=14, distk=1.0, bg=None, t=0.0):
    f, path, _ = renderer(sh, dirs, w)
    code = f.load_sh(path)
    st = FR.pt_stations(pt) if pt else {}
    f.set_object(speed=900, thrust=30, alt=5000, agl=5000, stations=st, clock=int(1000 + t * 1000))
    d = f.auto_dist() * distk
    cam = FR.orbit(0, el, d)
    f.clear(KEY)
    try:
        f.draw([dict(code=code, ang=(int(hdg * 65536 / 360) & 0xFFFF, 0, 0))], cam_pos=cam, cam_ang=FR.look_at(cam), zoom=0x2EB0)
    except Exception as e:
        print('render fail', sh, e, file=sys.stderr)
        return bg.copy()
    fr = f.frame(); m = fr != KEY
    out = bg.copy(); out[m] = f.pal[fr][m]
    return out


def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def text_block(img, lines, x, y, alpha=1.0, anchor='l'):
    """lines: [(text, size, kind, colour)]"""
    if alpha <= 0: return img
    base = img.convert('RGBA'); lay = Image.new('RGBA', base.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
    ws = [dr.textlength(t, font=font(s, k)) for t, s, k, c in lines]
    hs = sum(int(s * 1.35) for t, s, k, c in lines)
    bw = max(ws) + 44
    x0 = x if anchor == 'l' else x - bw / 2
    dr.rounded_rectangle([x0, y, x0 + bw, y + hs + 22], 10, fill=(10, 14, 20, int(150 * alpha)))
    dr.rectangle([x0, y + 10, x0 + 5, y + hs + 12], fill=(255, 213, 74, int(255 * alpha)))
    yy = y + 10
    for (t, s, k, c), tw in zip(lines, ws):
        tx = x0 + 22 if anchor == 'l' else x0 + (bw - tw) / 2
        dr.text((tx, yy), t, font=font(s, k), fill=c + (int(255 * alpha),)); yy += int(s * 1.35)
    return Image.alpha_composite(base, lay).convert('RGB')


def fade(img, a):
    return Image.fromarray((np.asarray(img).astype(np.float32) * a).astype(np.uint8)) if a < 1 else img

WHITE, GREY, GOLD = (255, 255, 255), (215, 222, 230), (255, 213, 74)


def frame(t):
    if t < T_PAIRS0:          # title
        lt = t
        img = Image.fromarray(draw_plane('F16.SH', [SHD, PICD], os.path.join(REPO, 'PT', 'F16C.PT'), W, 200 + 18 * lt, 10, 0.85, BG, t))
        a = smooth(lt / 0.8) * (1 - smooth((lt - T_TITLE + 0.6) / 0.6))
        img = text_block(img, [('THE F-16 FAMILY', 54, 'b', WHITE), ('F-16 家族  ·  JKP601 v055', 30, 'z', GOLD),
                               ('Every F-16 in Fighters Anthology, rebuilt', 22, 'r', GREY)], W / 2, H - 190, a, 'c')
        return fade(img, smooth(lt / 0.6) * (1 - smooth((lt - T_PAIRS0 + 0.5) / 0.5)))
    if t < T_FAM0 - 1.5 + 0.0001 or t < T_FAM0:
        lt = t - T_PAIRS0
        if lt < 0 or lt >= T_PAIR * len(PAIRS):     # section card
            img = Image.fromarray(BG)
            return text_block(img, [('Meet the family', 44, 'b', WHITE), ('家族登場', 30, 'z', GOLD)], W / 2, 290, 1.0, 'c')
        i = int(lt // T_PAIR); pt_ = lt - i * T_PAIR
        (osh, odir), oen, ozh, (nsh, npt), nen, nzh = PAIRS[i]
        hdg = 150 + 40 * pt_
        old = draw_plane(osh, [odir, SHD, PICD], None, W // 2, hdg, 16, 1.0, BG2, t)
        new = draw_plane(nsh + '.SH', [SHD, PICD], os.path.join(REPO, 'PT', npt + '.PT'), W // 2, hdg, 16, 1.0, BG2, t)
        arr = np.concatenate([old, new], 1); arr[:, W // 2 - 1:W // 2 + 1] = 240
        img = Image.fromarray(arr)
        img = text_block(img, [('BEFORE  舊', 24, 'z', GOLD)], 30, 30)
        img = text_block(img, [('AFTER  新', 24, 'z', GOLD)], W // 2 + 30, 30)
        img = text_block(img, [(oen, 20, 'b', WHITE), (ozh, 20, 'z', GREY)], 30, H - 120)
        img = text_block(img, [(nen, 20, 'b', WHITE), (nzh, 20, 'z', GREY)], W // 2 + 30, H - 120)
        if i == 0 and pt_ < 2.5: img = text_block(img, [('Old shapes vs new shapes', 26, 'b', WHITE), ('新舊外型比較', 22, 'z', GOLD)], W / 2, 300, 1 - smooth((pt_ - 1.8) / 0.7), 'c')
        return fade(img, smooth(pt_ / 0.4) * (1 - smooth((pt_ - T_PAIR + 0.4) / 0.4)))
    if t < T_END0:
        lt = t - T_FAM0; i = int(lt // T_FAM); ft = lt - i * T_FAM
        sh, pt, en, sub, zh = FAMILY[i]
        img = Image.fromarray(draw_plane(sh + '.SH', [SHD, PICD], os.path.join(REPO, 'PT', pt + '.PT'), W, 120 + 45 * ft, 13 + 4 * math.sin(ft), 0.95, BG, t))
        img = text_block(img, [(en, 34, 'b', WHITE), (sub, 22, 'r', GREY), (zh, 22, 'z', GREY)], 40, H - 170, smooth((ft - 0.2) / 0.4))
        img = text_block(img, [('%d / %d' % (i + 1, len(FAMILY)), 20, 'b', GOLD)], W - 130, 30)
        return fade(img, smooth(ft / 0.3) * (1 - smooth((ft - T_FAM + 0.3) / 0.3)))
    lt = t - T_END0
    img = Image.fromarray(draw_plane('F16CFT.SH', [SHD, PICD], os.path.join(REPO, 'PT', 'F16V70.PT'), W, 210 + 20 * lt, 12, 1.0, BG, t))
    img = text_block(img, [('JKP601 v055', 44, 'b', WHITE), ('fashion-hawke.vercel.app/tools/f16.html', 24, 'r', GOLD),
                           ('by hawke (kuoyichen)  ·  FA.EXE renderer', 20, 'r', GREY)], W / 2, 60, smooth(lt / 0.8), 'c')
    return fade(img, smooth(lt / 0.5) * (1 - smooth((lt - T_END + 0.8) / 0.8)))


def _range(args):
    out, a, b = args
    for n in range(a, b):
        frame(n / FPS).save(os.path.join(out, '%05d.jpg' % n), quality=92)
    return b - a


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('a'); ap.add_argument('b', nargs='?')
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    if a.cmd == 'still':
        frame(float(a.a)).save(a.b); return
    os.makedirs(a.a, exist_ok=True)
    n = int(DUR * FPS); k = a.jobs; step = (n + k - 1) // k
    from multiprocessing import Pool
    with Pool(k) as p: print(sum(p.map(_range, [(a.a, i, min(n, i + step)) for i in range(0, n, step)])), 'frames,', DUR, 's')


if __name__ == '__main__':
    main()
