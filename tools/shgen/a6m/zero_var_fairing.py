"""zero_var_fairing.py NAME.SH _NAME.PIC: paint the rear canopy fairing (the opaque ex-KIN glazing behind the pilot,
6 stock-UV faces fwd < -5, up > 6) in the body green (Kuoyi 2026-12-16: "behind the canopy is grey-white on both").
Only texels of those faces (dilated 2) that no other stock-UV face uses are repainted, in place."""
import json, os, sys, subprocess, tempfile, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sh, pic = sys.argv[1:3]; sys.argv = sys.argv[:1]
import a6m_build as B
from PIL import Image, ImageDraw
tf = tempfile.mktemp(suffix='.json')
env = dict(os.environ, FD_OBJ='{"speed":400,"thrust":80,"agl":5000,"alt":5000}')
subprocess.run(['node', os.path.join(HERE, '..', 'ww2auto', 'flowdump.cjs'), sh, tf, 'flight', '0', '89', '300'], check=True, env=env, stdout=subprocess.DEVNULL)
d = json.load(open(tf)); os.remove(tf)
dd, px = B.read_px(pic)
def mask(sel):
    m = Image.new('L', (px.shape[1], px.shape[0]), 0); dr = ImageDraw.Draw(m)
    for f in sel: dr.polygon([tuple(u) for u in f['uv']], fill=1, outline=1)
    return np.array(m, bool)
def dil(m, k):
    for _ in range(k):
        n = m.copy(); n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; m = n
    return m
st = [f for f in d['faces'] if f.get('uv') and max(u[1] for u in f['uv']) < 443]
rear = [f for f in st if f['col'] == 0 and np.mean([p[1] for p in f['P']]) < -5 and np.mean([p[2] for p in f['P']]) > 6]
assert len(rear) == 6, len(rear)
M = dil(mask(rear), 2) & ~mask([f for f in st if f not in rear])
rng = np.random.default_rng(7)
for y, x in zip(*np.nonzero(M)):
    r = rng.random(); px[y, x] = 110 if r < 0.8 else (109 if r < 0.9 else 111)
B.write_px(pic, px, dd); print(pic, 'fairing texels', int(M.sum()))
