#!/usr/bin/env python3
"""overlay.py SPEC.py mesh.json OUT.png [old_mesh.json]: overlay method (Kuoyi 2026-12-04) on the line drawing.
The spec's OVL dict calibrates each view of the reference image:
  OVL = dict(img='.../NAME_line.jpg', side=dict(o=(x, y), ppf=px per ft, es=(1, 0), box=(x0, y0, x1, y1)),
             top=dict(o=(x, y), ppf=..., es=(1, 0), ea=(0, 1), box=...), front=...)
  o = image pixel of the nose (s 0) on the thrust line / centre line; es = image direction of +s (aft);
  ea = image direction of +z (side, default (0, -1)) or +x (top, mirrored too).
Red = the new shape's silhouette (filled polygons, outline), blue = old_mesh.json (previous version) if given."""
import sys, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

spec, mj, out = sys.argv[1:4]
old = sys.argv[4] if len(sys.argv) > 4 else None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ww2auto as W
W.load_spec(spec)
OVL = W.OVL
img = Image.open(OVL['img']).convert('RGB')


def sil(meshfile, view, cfg, size):
    d = json.load(open(meshfile)); U, S0 = d['U'], d['S0']
    o = np.array(cfg['o'], float); es = np.array(cfg.get('es', (1, 0)), float); ppf = cfg['ppf']
    ppa = cfg.get('ppa', ppf)
    ea = np.array(cfg.get('ea', (0, -1) if view == 'side' else (0, 1)), float)
    m = Image.new('L', size, 0); dr = ImageDraw.Draw(m)
    for pl in d['polys']:
        P = np.array(pl, float)
        s = S0 - P[:, 1] / U; x = P[:, 0] / U; z = P[:, 2] / U
        if view == 'side': a = z
        elif view == 'top': a = x
        else: continue
        pts = [tuple(o + s_ * ppf * es + a_ * ppa * ea) for s_, a_ in zip(s, a)]
        if len(pts) >= 3: dr.polygon(pts, fill=255)
    return m


W, H = img.size
canvas = img.copy()
for view in ('side', 'top'):
    if view not in OVL: continue
    cfg = OVL[view]
    for mf, col in ((old, (40, 80, 255)), (mj, (230, 0, 0))):
        if not mf or not os.path.exists(mf): continue
        m = sil(mf, view, cfg, (W, H))
        edge = np.array(m.filter(ImageFilter.FIND_EDGES)) > 0
        a = np.array(canvas); a[edge] = col; canvas = Image.fromarray(a)
k = 3
parts = []
for view in ('side', 'top'):
    if view in OVL and 'box' in OVL[view]:
        parts.append(canvas.crop(OVL[view]['box']))
if not parts: parts = [canvas]
parts = [p.resize((p.size[0] * k, p.size[1] * k), Image.NEAREST) for p in parts]
Wt = max(p.size[0] for p in parts); Ht = sum(p.size[1] for p in parts) + 30
sheet = Image.new('RGB', (Wt, Ht), 'white'); y = 30
ImageDraw.Draw(sheet).text((6, 8), 'overlay: red = new %s, blue = previous version, black = reference line drawing' % os.path.basename(mj), fill=(0, 0, 0))
for p in parts: sheet.paste(p, (0, y)); y += p.size[1]
sheet.save(out)
