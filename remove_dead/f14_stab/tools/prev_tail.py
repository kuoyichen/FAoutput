import os
import sys, struct, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'shgen'))
import shreach as S, shdyn as D, paint2
from sh_paint import palette
from PIL import Image, ImageDraw
f = sys.argv[1]; out = sys.argv[2]
d, secs, code, c0 = S.load(f); c0 = bytearray(c0)
full, *_ = S.analyse(f); f0s = sorted(p for p, n in full.ops.items() if n == 'F0')
_, succ, _ = D.run_blocks(bytes(c0), c0.find(S.SIG), f0s, trials=40)
pal = palette()
C4R, C4L = 0xefc7, 0xf0e5
def frame(pr, pl, eye, title, W=520):
    c = bytearray(c0); struct.pack_into('<h', c, C4R + 10, pr); struct.pack_into('<h', c, C4L + 10, pl)
    rnd = random.Random(3); ch = {}
    def pick(k):
        if k not in ch:
            if isinstance(k, tuple): ch[k] = k[0] == 'C8' and False or (k[0] == 'A6' and False)
            else:
                o = sorted(succ.get(k, ())); ch[k] = o[0] if o else None
        return ch[k]
    L = paint2.run(bytes(c), 0x0E, eye, pick, 0)
    e = eye; n = math.sqrt(sum(x * x for x in e)); fwd = [-x / n for x in e]
    up0 = (0, 1, 0); rt = [up0[1] * fwd[2] - up0[2] * fwd[1], up0[2] * fwd[0] - up0[0] * fwd[2], up0[0] * fwd[1] - up0[1] * fwd[0]]
    rn = math.sqrt(sum(x * x for x in rt)); rt = [x / rn for x in rt]
    up = [fwd[1] * rt[2] - fwd[2] * rt[1], fwd[2] * rt[0] - fwd[0] * rt[2], fwd[0] * rt[1] - fwd[1] * rt[0]]
    im = Image.new('RGB', (W, W), (40, 48, 60)); dr = ImageDraw.Draw(im); sc = W / 120; cen = (0, 0, -45)
    for P, col, nrm, tex in L:
        pts = [(W / 2 + sc * sum((p[j] - cen[j]) * rt[j] for j in range(3)), W / 2 - sc * sum((p[j] - cen[j]) * up[j] for j in range(3))) for p in P]
        rgb = tuple(pal[col]) if col < len(pal) else (200, 200, 200)
        if len(pts) >= 3: dr.polygon(pts, fill=rgb, outline=(0, 0, 0))
        elif len(pts) == 2: dr.line(pts, fill=rgb)
    dr.text((8, 8), title, fill=(255, 255, 255))
    return im
views = [((-600, 5, 0), 'left side'), ((-300, 120, -500), 'rear quarter (left, above)')]
cases = [((0, 0), 'neutral'), ((-4551, -4551), 'full pull: TE up 25'), ((2730, 2730), 'full push: TE down 15'), ((-2275, 2275), 'roll right: R TE up, L TE down')]
tiles = [frame(pr, pl, (e[0], e[1], e[2] - 45), f'{vn} / {cn}') for e, vn in views for (pr, pl), cn in cases]
big = Image.new('RGB', (520 * 4, 520 * 2))
for i, t in enumerate(tiles): big.paste(t, ((i % 4) * 520, (i // 4) * 520))
big.save(out); print('saved', out)
