# F-4 family film, step 2: composite the FA-rendered frames over a moving background with captions, mix Kuoyi's music, encode MP4
# usage: python3 compose.py <repo root> <work dir> <out.mp4> [font.ttc]
import sys, os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(__file__)); from film_data import PLANES, TICKER
R, W, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FONT = sys.argv[4] if len(sys.argv) > 4 else '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
FPS, SPIN, PAIR, TITLE, CARD, END = 24, 6.0, 9.0, 4.5, 2.5, 5.0
WD, HT = 1280, 720
F = lambda s: ImageFont.truetype(FONT, s)
fBig, fMid, fName, fEra, fCap, fTick, fSmall = F(76), F(40), F(46), F(26), F(26), F(58), F(22)
ACC, BLUE, RED = (255, 213, 74), (90, 140, 255), (255, 90, 80)
# ---- timeline: (kind, length s, data)
TL = [('title', TITLE, None), ('pair', PAIR, None), ('card', CARD, ('Short nose', 'F-4B · F-4J · F-4S · FGR.2 · F-4D'))]
TL += [('spin', SPIN, p) for p in PLANES if p['g'] == 's']
TL += [('card', CARD, ('Long nose', 'The gun-nosed F-4E, plus the F-4F ICE and F-4G Wild Weasel'))]
TL += [('spin', SPIN, p) for p in PLANES if p['g'] == 'l']
TL += [('end', END, None)]
TOTAL = sum(t[1] for t in TL)
# ---- background: navy gradient + two rows of large faint history lines drifting left
grad = np.zeros((HT, WD, 3), np.uint8)
for y in range(HT):
    k = y / HT; grad[y, :] = (int(14 + 18 * k), int(22 + 22 * k), int(34 + 26 * k))
GRAD = Image.fromarray(grad)
def strip(lines, font, gap=140):
    ws = [font.getbbox(s)[2] for s in lines]; total = sum(ws) + gap * len(lines)
    im = Image.new('L', (total * 2, 90), 0); d = ImageDraw.Draw(im); x = 0
    for _ in range(2):
        for s, w in zip(lines, ws): d.text((x, 8), s, font=font, fill=255); x += w + gap
    return im, total
ROW1, L1 = strip(TICKER[0::2], fTick); ROW2, L2 = strip(TICKER[1::2], fTick)
def background(t):
    im = GRAD.copy(); fg = Image.new('RGB', (WD, 90), (120, 150, 190))
    x1 = int(t * 55) % L1; x2 = int(t * 38 + 400) % L2
    im.paste(fg, (0, 70), ROW1.crop((x1, 0, x1 + WD, 90)).point(lambda v: v * 38 // 255))
    im.paste(fg, (0, 470), ROW2.crop((x2, 0, x2 + WD, 90)).point(lambda v: v * 30 // 255))
    return im
def keyed(path, crop, size):
    im = Image.open(path).convert('RGB').crop(crop)
    a = np.asarray(im); m = ~((a[:, :, 0] == 255) & (a[:, :, 1] == 0) & (a[:, :, 2] == 255))
    m[:30, :330] = False if crop[1] < 30 else m[:30, :330]                     # renderer's label (top-left)
    rgba = np.dstack([a, (m * 255).astype(np.uint8)])
    return Image.fromarray(rgba, 'RGBA').resize(size, Image.LANCZOS)
def fade(t, length, d=0.45):
    return max(0.0, min(1.0, t / d, (length - t) / d))
def text(d, xy, s, font, fill, a=1.0, anchor='la'):
    d.text(xy, s, font=font, fill=fill + (int(255 * a),), anchor=anchor)
def frame(kind, t, length, data, gt):
    im = background(gt).convert('RGBA'); ov = Image.new('RGBA', (WD, HT)); d = ImageDraw.Draw(ov); a = fade(t, length)
    if kind == 'title':
        text(d, (WD // 2, 300), 'F-4 Phantom II Family', fBig, (255, 255, 255), a, 'mm')
        text(d, (WD // 2, 380), 'Fighters Anthology · FAshion', fMid, ACC, a, 'mm')
        text(d, (WD // 2, 440), '9 shapes · 12 aircraft · drawn by FA\'s own renderer', fEra, (200, 210, 225), a, 'mm')
    elif kind == 'card':
        text(d, (WD // 2, 320), data[0], fBig, ACC, a, 'mm'); text(d, (WD // 2, 400), data[1], fMid, (230, 235, 240), a, 'mm')
    elif kind == 'end':
        text(d, (WD // 2, 300), 'FAshion Release #42', fBig, (255, 255, 255), a, 'mm')
        text(d, (WD // 2, 380), '3D viewer, loadouts, downloads', fMid, ACC, a, 'mm')
        text(d, (WD // 2, 440), 'kuoyichen.github.io/FAoutput/tools/f4.html', fEra, (200, 210, 225), a, 'mm')
    elif kind == 'pair':
        i = min(int(t * FPS), int(PAIR * FPS) - 1)
        for k, (seg, x, lab, col) in enumerate((('pair_fac', 5, '1997 factory F4.SH', BLUE), ('pair_new', 645, '2026 new F4E.SH', RED))):
            pl = keyed(f'{W}/fr/{seg}/{i:04d}.png', (10, 130, 790, 480), (630, 283))   # whole plane at every angle
            im.alpha_composite(pl, (x, 215))
            text(d, (x + 315, 165), lab, fName, col, a, 'mm')
        text(d, (WD // 2, 650), 'Same scale, same FA renderer: the factory model is smaller, with a short nose and a tiny tail', fCap, (225, 230, 238), a, 'mm')
    elif kind == 'spin':
        i = min(int(t * FPS), int(SPIN * FPS) - 1)
        pl = keyed(f'{W}/fr/{data["pt"]}/{i:04d}.png', (51, 90, 973, 666), (1088, 680))
        im.alpha_composite(pl, (96, -40))
        ca = fade(t - 0.3, length - 0.3, 0.5)
        pw = max([720] + [int(fCap.getlength(c)) + 48 for c in data['cap']])   # panel fits the longest caption
        panel = Image.new('RGBA', (pw, 175), (10, 14, 20, int(170 * ca))); im.alpha_composite(panel, (40, 515))
        text(d, (62, 528), data['name'], fName, (255, 255, 255), ca)
        text(d, (64, 584), data['era'] + '   ' + data['pt'] + '.PT · ' + data['sh'] + '.SH', fEra, ACC, ca)
        for k, s in enumerate(data['cap']): text(d, (64, 622 + 32 * k), s, fCap, (215, 222, 232), ca)
    im.alpha_composite(ov); return im.convert('RGB')
if len(sys.argv) > 5:   # stills for checking: compose.py ROOT WORK OUTPREFIX FONT t1,t2,...
    for T in map(float, sys.argv[5].split(',')):
        gt = 0.0
        for kind, length, data in TL:
            if T < gt + length: frame(kind, T - gt, length, data, T).save(f'{OUT}_{T:05.1f}.png'); break
            gt += length
    sys.exit(0)
# ---- music: Kuoyi's edited FA tracks (repo music/), 1.5 s crossfades, faded out at the end
SR = 44100
def track(n):
    a = np.fromfile(f'{R}/music/{n}.11K', np.uint8).astype(np.float32) / 128 - 1; a -= a.mean()
    return np.interp(np.arange(int(len(a) * SR / 11025)) * 11025 / SR, np.arange(len(a)), a).astype(np.float32)
mus = np.zeros(0, np.float32); X = int(1.5 * SR)
for n in ['AIR006', 'AIR110', 'AIR121', 'AIR122', 'AIR119']:
    a = track(n)
    if len(mus): a[:X] *= np.linspace(0, 1, X); mus[-X:] *= np.linspace(1, 0, X); mus = np.concatenate([mus[:-X], mus[-X:] + a[:X], a[X:]])
    else: mus = a
    if len(mus) > TOTAL * SR: break
mus = mus[:int(TOTAL * SR)]; fo = int(3 * SR); mus[-fo:] *= np.linspace(1, 0, fo)
mus *= 0.85 / max(1e-6, np.abs(mus).max())
wav = W + '/music.wav'
import wave
with wave.open(wav, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mus * 32767).astype(np.int16).tobytes())
# ---- encode
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WD}x{HT}', '-r', str(FPS), '-i', '-',
                      '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k',
                      '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
gt = 0.0; nfr = 0
for kind, length, data in TL:
    for i in range(int(round(length * FPS))):
        t = i / FPS; p.stdin.write(frame(kind, t, length, data, gt + t).tobytes()); nfr += 1
    gt += length
p.stdin.close(); p.wait(); print('frames', nfr, 'seconds', TOTAL, '->', OUT)
