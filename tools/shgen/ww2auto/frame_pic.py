"""frame_pic.py NAME IN.PIC OUT.PIC: recolour the canopy frame texels of a built ww2auto PIC to the body colour
(same as ww2auto.frame_recolour at build time; Kuoyi 2026-12-11)."""
import sys, os
sys.argv, args = [sys.argv[0]], sys.argv[1:]
import numpy as np
import ww2auto as W
name, src, dst = args
W.load_spec(os.path.join(W.HERE, 'specs', name + '.py'))
img = W.readpic(src).copy()
f51 = W.readpic(os.path.join(W.REPO, 'PIC', '_F51.PIC'))
ref = f51[16:82, :256]
d = next((r for r in range(img.shape[0] - 65) if (img[r:r + 66, :256] == ref).all()), None)
if d is None: print(name, "no untouched F51 block (already recoloured?)"); W.write_pic(dst, img); sys.exit(0)
W.frame_recolour(img, d)
W.write_pic(dst, img)
print(name, 'F51 block at row', d)
