#!/usr/bin/env python3
"""_S3V.PIC = stock _E2C.PIC (same size and header) with its bottom 38 rows (v 0..37, unused by the S-3 faces) replaced
by the pictures s3_engine.py borrowed.  v2 ADDED 38 rows instead: FA crashed in external view (the 662-row PIC was
drawn with its row table unrelocated; F-18's 644 rows work, so keep FA PICs to their stock size).  Pictures: the four A-10 fan frames (_A10.PIC) and the A310 nacelle
pictures (_A310.PIC).  Band layout from s3v_band.json (written by s3_engine.py).
usage: s3_pic.py _E2C.PIC _A10.PIC _A310.PIC s3v_band.json OUT.PIC"""
import json, struct, sys


def read(path):
    b = open(path, 'rb').read()
    fmt, w, h, po, ps = struct.unpack('<HIIII', b[:18]); assert fmt == 0 and ps == w * h and w == 256
    return b, w, h, po


def main():
    e2c, a10, a310, bj, out = sys.argv[1:6]
    b, w, h, po = read(e2c)
    J = json.load(open(bj)); band = J['band']
    src = {'A10': read(a10), 'A310': read(a310)}
    pix = bytearray(b[po:po + w * h])
    for k, (pic, u0, v0, u1, v1, bu, bv) in J['place'].items():
        sb, sw, sh, spo = src[pic]
        for v in range(v0, v1 + 1):
            sr = sh - 1 - v; dv = bv + v - v0; dr = h - 1 - dv
            assert 0 <= dv < band
            pix[dr * w + bu: dr * w + bu + u1 - u0 + 1] = sb[spo + sr * sw + u0: spo + sr * sw + u1 + 1]
    out_b = bytearray(b); out_b[po:po + w * h] = pix
    open(out, 'wb').write(out_b)
    print(f'{out}: {w}x{h} (bottom {band} rows replaced), {len(J["place"])} pictures')


if __name__ == '__main__': main()
