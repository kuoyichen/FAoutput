#!/usr/bin/env python3
"""zero_area_fix.py IN.SH OUT.SH   (Kuoyi 2026-12-17, hand-edited MIG15/F86F: vertices merged in the SH Editor)
Faces whose corners collapsed onto a line or point (ww2_check 'zero-area') draw nothing but can upset the filler.
Each such FC face is replaced in place by `38 rel16` = jump over its own bytes (the SH Editor's delete does the same),
so the file size and every other offset stay unchanged."""
import sys, os, json, struct, subprocess, tempfile
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', '..'))
from sh_subdivide import pe_sections


def flat_faces(sh):
    t = tempfile.mktemp(suffix='.json')
    subprocess.run(['node', os.path.join(H, '..', '..', 'ww2', 'ww2_flow_dump.cjs'), sh, t], check=True, capture_output=True)
    D = json.load(open(t)); os.remove(t); out = set()
    for r in D['runs']:
        for f in r.get('faces', []):
            if any(p is None for p in f['pts']) or len(f['pts']) < 3: continue
            P = np.array(f['pts'], float)
            if np.linalg.norm(sum(np.cross(P[k], P[(k + 1) % len(P)]) for k in range(len(P)))) < 1e-6: out.add(f['o'])
    return sorted(out)


def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    ro = next(s for s in pe_sections(d)[2] if s['name'] == 'CODE')['ro']
    fl0 = flat_faces(src)
    for o in fl0:
        p = ro + o
        assert d[p] == 0xFC, hex(o)
        fl = struct.unpack_from('<H', d, p + 1)[0]; q = p + 5
        if fl & 0x60: q += 6 + (3 if fl & 0x200 else 6)
        k = d[q]; q += 1; q += 2 * k if fl & 0x400 else k
        if fl & 4: q += k * (2 if fl & 0x100 else 4)
        d[p] = 0x38; struct.pack_into('<h', d, p + 1, q - p - 3)
        print(f'face 0x{o:x}: {q - p} bytes -> jump')
    open(dst, 'wb').write(d)
    print(f'{len(fl0)} zero-area faces removed; left: {len(flat_faces(dst))}')


if __name__ == '__main__': main(*sys.argv[1:3])
