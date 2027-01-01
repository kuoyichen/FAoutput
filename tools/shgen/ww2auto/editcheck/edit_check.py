#!/usr/bin/env python3
"""edit_check.py ORIG.SH EDITED.SH [--fix OUT.SH]   (Kuoyi 2026-12-12, his hand-tuned ww2 planes)
Checks a hand-edited SH (same size, vertices moved in an editor) against the SH it came from:
  moved    : moved vertices per 82 buffer (body / part), mean and max shift
  partial  : part buffers moved by ONE shift where some vertices in the same height band were left behind (editor box
             selection caught half a tyre ring / strut) -> wheels sheared, strut below the tyre
  ground   : lowest point parked (gear down) before / after -> F2 trailer ground line (up-min) must follow
  occlusion: painter (FA order) vs z-buffer from 96 views, flight + parked; pixels where FA shows something that is behind
--fix: completes partial buffers (same shift), moves the F2 ground line, recomputes face normals (sh_renormal.py).
Twisted faces: run ../../sh_crashfix_emu.py EDITED.SH --e2 --fast separately (minutes)."""
import sys, os, json, struct, subprocess, tempfile
from collections import defaultdict, Counter
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', '..'))
import sh_order as so
so.W, so.H = 320, 240


def node(script, *a):
    return subprocess.run(['node', os.path.join(H, script), *a], check=True, capture_output=True, text=True).stdout


def views(sh):
    t = tempfile.mktemp(suffix='.json'); node('views.cjs', sh, t); D = json.load(open(t)); os.remove(t); return D


def occlusion(D, tol=1.5):
    tot = 0
    for v in D:
        E = np.array([v['eye'][0], v['eye'][2], v['eye'][1]], float)
        cam = so.Cam(-E / np.linalg.norm(E), np.linalg.norm(E), (0, 0, 0)); N = so.W * so.H
        pid = np.full(N, -1); pdep = np.full(N, np.inf); zid = np.full(N, -1); zdep = np.full(N, np.inf)
        for i, f in enumerate(v['f']):
            P = np.array([[p[0], p[2], p[1]] for p in f['P']], float)
            if f['fl'] & 0x60 and float(so.outward(f['P']) @ (E - P[0])) <= 0: continue
            r = so.raster(cam, P)
            if r is None: continue
            px, dp = r; pid[px] = i; pdep[px] = dp
            m = dp < zdep[px]; zdep[px[m]] = dp[m]; zid[px[m]] = i
        tot += int(((pid >= 0) & (pid != zid) & (pdep > zdep + tol)).sum())
    return tot


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    orig, ed = a[0], a[1]; out = sys.argv[sys.argv.index('--fix') + 1] if '--fix' in sys.argv else None
    t = tempfile.mktemp(suffix='.json'); node('moved.cjs', orig, ed, t); d = json.load(open(t)); os.remove(t)
    off = d['off']; B = bytearray(open(ed, 'rb').read())
    g = defaultdict(list)
    for m in d['moved']: g[(m['o'], m['part'])].append(m)
    print('moved vertices:', len(d['moved']))
    partial = []
    for (o, part), L in sorted(g.items()):
        dl = np.array([[b - a_ for a_, b in zip(m['a'], m['b'])] for m in L])
        W = np.array([m['wa'] for m in L])
        print('  buf %6d %s n%3d mean %s max %s at x%s f%s u%s' % (o, 'part' if part else 'body', len(L), dl.mean(0).round(1),
              np.abs(dl).max(0), (round(W[:, 0].min()), round(W[:, 0].max())), (round(W[:, 1].min()), round(W[:, 1].max())),
              (round(W[:, 2].min()), round(W[:, 2].max()))))
        ds = {tuple(x) for x in dl.tolist()}
        if part and len(ds) == 1:
            n = struct.unpack('<H', B[off + o + 2:off + o + 4])[0]; mv = {m['k'] for m in L}; hi = max(m['a'][2] for m in L)
            vs = [struct.unpack('<3h', B[off + o + 6 + 6 * k:off + o + 12 + 6 * k]) for k in range(n)]
            un = [k for k in range(n) if k not in mv and vs[k][2] <= hi]
            if un: partial.append((o, list(ds)[0], un)); print('    PARTIAL: %d of %d vertices in the band left behind' % (len(un), n))
    Do, De = views(orig), views(ed)
    gmin = lambda D: min(p[2] for v in D if v['st'] == 'parked' for f in v['f'] for p in f['P'])
    go, ge = gmin(Do), gmin(De)
    print('ground (lowest parked point): %.0f -> %.0f' % (go, ge))
    oo, oe = occlusion(Do), occlusion(De)
    print('occlusion error pixels (96 views): %d -> %d (%+.1f%%)' % (oo, oe, 100.0 * (oe - oo) / max(oo, 1)))
    if out:
        for o, dv, un in partial:
            for k in un:
                q = off + o + 6 + 6 * k; v = list(struct.unpack('<3h', B[q:q + 6])); struct.pack_into('<3h', B, q, *[v[i] + dv[i] for i in range(3)])
        tmp = out + '.tmp'; open(tmp, 'wb').write(B)
        subprocess.run([sys.executable, os.path.join(H, '..', '..', 'sh_renormal.py'), ed, tmp, out], check=True); os.remove(tmp)
        if partial:
            ge = gmin(views(out)); print('after completing partial buffers: ground %.0f' % ge)
        B = bytearray(open(out, 'rb').read())
        i = B.find(b'\xf2\x00', off, off + 0x40); T = i + 4 + struct.unpack('<h', B[i + 2:i + 4])[0]
        bb = list(struct.unpack('<6h', B[T + 4:T + 16])); dz = int(round(ge - go))
        if dz: bb[2] += dz; struct.pack_into('<6h', B, T + 4, *bb); print('F2 ground line %d -> %d' % (bb[2] - dz, bb[2]))
        open(out, 'wb').write(B); print('wrote', out)


if __name__ == '__main__': main()
