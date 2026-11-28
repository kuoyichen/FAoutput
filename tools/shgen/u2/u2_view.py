#!/usr/bin/env python3
"""Preview of a generated SH in FA's draw order (glb2sh/sh_paint.run, no z-buffer, back faces culled) with the
FA palette.  Usage: u2_view.py X.SH out.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', 'glb2sh'))
import numpy as np
from PIL import Image, ImageDraw
import sh_paint

PAL = open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768]
if max(PAL) < 64: PAL = bytes(min(255, x * 4) for x in PAL)


def draw(c, eye, S=520, R=190):
    faces = sh_paint.run(c, eye, START)
    eye = np.array(eye, float); fwd = -eye / np.linalg.norm(eye)
    upv = np.array([0, 0, 1.0]); right = np.cross(fwd, upv)
    if np.linalg.norm(right) < 1e-6: right = np.array([1.0, 0, 0])
    right /= np.linalg.norm(right); up = np.cross(right, fwd)
    im = Image.new('RGB', (S, S), (120, 150, 185)); dr = ImageDraw.Draw(im)
    light = np.array([0.4, 0.3, 0.85]); light /= np.linalg.norm(light)
    for P, col, nrm, fl in faces:
        sh = 1.0
        if nrm is not None and fl & 0x40:
            n = np.array([nrm[0], nrm[2], nrm[1]], float)
            if np.dot(n, eye - P.mean(0)) <= 0: continue
            sh = 0.55 + 0.7 * max(0, np.dot(n / 32767, light))
        base = np.array(list(PAL[3 * col:3 * col + 3]), float) if col else np.array([90, 90, 95.0])
        base = np.maximum(base, 22)
        c3 = tuple(int(min(255, x * sh)) for x in base)
        pts = []
        for p in P:
            q = p - eye; z = np.dot(q, fwd)
            k = S * 1.6 * np.linalg.norm(eye) / R / 2
            pts.append((S / 2 + np.dot(q, right) / z * k, S / 2 - np.dot(q, up) / z * k))
        dr.polygon(pts, fill=c3)
    return im


if __name__ == '__main__':
    c = sh_paint.load(sys.argv[1]); out = sys.argv[2]
    START = c.index(b'\xe2\x00', 0x60) + 16          # first op after the E2 texture op
    eyes = [(500, 380, 220), (-520, -300, 260), (0, 0, 900), (900, 0, 0), (420, 520, -110), (0, 900, 0)]
    S = 520; g = Image.new('RGB', (S * 3, S * 2))
    for k, e in enumerate(eyes):
        g.paste(draw(c, e, S=S, R=340 if k in (2, 3, 5) else 210), ((k % 3) * S, (k // 3) * S))
    g.save(out)
