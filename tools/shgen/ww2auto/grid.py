#!/usr/bin/env python3
"""grid.py IMG x0 y0 x1 y1 SCALE OUT [step]: crop + enlarge a reference image with a labelled pixel grid (original
image coordinates) so outline points can be read off by eye (ww2auto measuring aid)."""
import sys
from PIL import Image, ImageDraw
img, x0, y0, x1, y1, k, out = sys.argv[1], *map(int, sys.argv[2:6]), float(sys.argv[6]), sys.argv[7]
step = int(sys.argv[8]) if len(sys.argv) > 8 else 10
im = Image.open(img).convert('RGB').crop((x0, y0, x1, y1))
im = im.resize((int((x1 - x0) * k), int((y1 - y0) * k)), Image.LANCZOS)
d = ImageDraw.Draw(im)
for x in range((x0 // step) * step, x1 + 1, step):
    if x < x0: continue
    X = (x - x0) * k; strong = x % (step * 5) == 0
    d.line([(X, 0), (X, im.size[1])], fill=(255, 0, 0) if strong else (255, 190, 190), width=1)
    if strong: d.text((X + 2, 2), str(x), fill=(200, 0, 0))
for y in range((y0 // step) * step, y1 + 1, step):
    if y < y0: continue
    Y = (y - y0) * k; strong = y % (step * 5) == 0
    d.line([(0, Y), (im.size[0], Y)], fill=(0, 0, 255) if strong else (190, 190, 255), width=1)
    if strong: d.text((2, Y + 2), str(y), fill=(0, 0, 200))
im.save(out)
