#!/usr/bin/env python3
"""_S3V.PIC = stock _E2C.PIC + a band of rows ON TOP (v is counted from the bottom row, so the E-2C UVs keep their
values) holding the pictures s3_engine.py borrowed: the four A-10 fan frames (_A10.PIC) and the A310 nacelle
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
    rows = [bytearray([0xFF] * w) for _ in range(band)]      # transparent
    H = h + band
    for k, (pic, u0, v0, u1, v1, bu, bv) in J['place'].items():
        sb, sw, sh, spo = src[pic]
        for v in range(v0, v1 + 1):
            sr = sh - 1 - v; dv = bv + v - v0; dr = H - 1 - dv
            assert 0 <= dr < band
            rows[dr][bu:bu + u1 - u0 + 1] = sb[spo + sr * sw + u0: spo + sr * sw + u1 + 1]
    pix = b''.join(rows) + b[po:po + w * h]
    hdr = bytearray(b[:po])
    struct.pack_into('<I', hdr, 6, H); struct.pack_into('<I', hdr, 14, w * H)
    struct.pack_into('<I', hdr, 30, 10 * H + 10)              # FA sizes a per-row table from this (stock: rows*10+10); a stale value crashed FA (S3VIK_2)
    ro = po + w * H; struct.pack_into('<II', hdr, 0x22, ro, 4 * H)
    tbl = b''.join(struct.pack('<I', po + i * w) for i in range(H))
    open(out, 'wb').write(bytes(hdr) + pix + tbl)
    print(f'{out}: {w}x{H} (+{band} rows), {len(J["place"])} pictures')


if __name__ == '__main__': main()
