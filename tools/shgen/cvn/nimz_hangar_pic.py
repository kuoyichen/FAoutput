#!/usr/bin/env python3
"""_NIMZH.PIC: the Nimitz hangar interior texture (Kuoyi 2026-12-20, NIMZ_31): his 6-face unfolded hangar painting
ref/hangar_6face.png (1536 x 1024, magenta background) cut into 6 tiles, FA global palette, 256 x 336.
Unfold (seen from above, image right = forward): floor centre (x 181..1355 = f aft..fwd, y 490..854 = port..stbd),
port wall above it (y 348..488, floor edge at the bottom), ceiling above that (y 10..346, port edge at the bottom),
starboard wall below the floor (y 856..1012, floor edge at the top), aft end wall left (x 9..177, floor edge right),
fwd end wall right (x 1358..1527, floor edge left). The elevator door openings are cut by the geometry (nimz_build).
usage: python3 nimz_hangar_pic.py template256.PIC _NIMZH.PIC [preview.png]"""
import sys, os
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [HERE, os.path.join(HERE, '..', 'ww2cv')]

# tile: (u0, u1, v0, v1) in the PIC; u/v directions documented in nimz_build.hangar_uv
TILES = {'FLOOR': (0, 255, 0, 95), 'CEIL': (0, 255, 96, 191), 'WALLP': (0, 255, 192, 239), 'WALLS': (0, 255, 240, 287),
         'ENDA': (0, 127, 288, 335), 'ENDF': (128, 255, 288, 335),
         # NIMZ_35: door tunnel faces from Kuoyi's portal painting (ref/well_portal.png): lintel band, 2 jambs (pillars)
         'DLIN': (0, 127, 336, 359), 'DJA': (128, 159, 336, 431), 'DJF': (160, 191, 336, 431)}
H = 432
PORTAL = os.path.join(HERE, 'ref', 'well_portal.png')
SRC = os.path.join(HERE, 'ref', 'hangar_6face.png')

def build_img():
    import cv_pic
    im = Image.open(SRC).convert('RGB')
    def cut(box, tile, op=None):
        x0, y0, x1, y1 = box
        c = im.crop((x0, y0, x1 + 1, y1 + 1))
        if op: c = c.transpose(op)
        u0, u1, v0, v1 = TILES[tile]
        return tile, np.array(c.resize((u1 - u0 + 1, v1 - v0 + 1), Image.LANCZOS)).astype(int)
    parts = [
        cut((181, 490, 1355, 854), 'FLOOR'),                                  # u = f aft->fwd, v = x port->stbd
        cut((181, 10, 1355, 346), 'CEIL', Image.FLIP_TOP_BOTTOM),             # v = x port->stbd
        cut((181, 348, 1355, 488), 'WALLP'),                                  # v = z ceiling->floor
        cut((181, 856, 1355, 1012), 'WALLS', Image.FLIP_TOP_BOTTOM),          # v = z ceiling->floor
        cut((9, 490, 177, 854), 'ENDA', Image.ROTATE_270),                    # -> u = x stbd->port?, v = z
        cut((1358, 490, 1527, 854), 'ENDF', Image.ROTATE_90),
    ]
    pm = Image.open(PORTAL).convert('RGB')
    def pcut(box, tile):
        u0, u1, v0, v1 = TILES[tile]
        return tile, np.array(pm.crop(box).resize((u1 - u0 + 1, v1 - v0 + 1), Image.LANCZOS)).astype(int)
    parts += [pcut((18, 47, 1519, 259), 'DLIN'), pcut((18, 290, 200, 976), 'DJA'), pcut((1338, 290, 1520, 976), 'DJF')]
    img = np.full((H, 256), 0x9b, np.uint8)
    for name, rgb in parts:
        u0, u1, v0, v1 = TILES[name]
        h, w, _ = rgb.shape
        img[v0:v1 + 1, u0:u1 + 1] = cv_pic.nearest(rgb.reshape(-1, 3)).reshape(h, w)
    return img

if __name__ == '__main__':
    import cv_pic
    img = build_img()
    cv_pic.write_pic(sys.argv[1], sys.argv[2], img)
    if len(sys.argv) > 3: cv_pic.save_png(img, sys.argv[3], 3)
    print(sys.argv[2], img.shape)
