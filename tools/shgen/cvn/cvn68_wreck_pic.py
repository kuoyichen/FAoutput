#!/usr/bin/env python3
"""_CVN68_A.PIC: the CVN68 wreck texture = _CVN68.PIC with two burnt deck zones (ship_wreck Painter, same look as the
other wrecks we made: ~33% and ~68% of the deck length on the deck map), hull number kept.
usage: python3 cvn68_wreck_pic.py _CVN68.PIC _CVN68_A.PIC"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ship_wreck'))
import ship_wreck as W
import nimz_pic as P
tmpl, img = W.read_pic(sys.argv[1])
paint = W.Painter(7)
v0, v1 = P.DV0, P.DV1
for k in (0.36, 0.68):
    r = int(v0 + k * (v1 - v0)) - 64
    img[r:r + 128] = paint.burn(img[r:r + 128].copy())
W.write_pic(tmpl, sys.argv[2], img)
print(sys.argv[2], img.shape)
