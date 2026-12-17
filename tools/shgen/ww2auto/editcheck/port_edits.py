#!/usr/bin/env python3
"""port_edits.py ORIG.SH HIS.SH NEW.SH OUT.SH   (Kuoyi 2026-12-14)
Carry Kuoyi's hand edits (HIS = ORIG with vertices moved in an editor, same size) over to NEW = a rebuild of the same
spec with the SAME geometry but a different draw-order tree (e.g. ww2auto with WW2_LEGACY=1 after a painter fix).
 - vertex buffers are matched in draw order (hook parts skipped: the hook is redrawn anyway); every buffer must hold
   the ORIG coordinates as a prefix in NEW (moved vertices copied by index); a buffer whose mesh changed (e.g. P38
   lighter booms) is matched by position: every NEW vertex at a moved ORIG vertex's old position moves with it
 - moved vertices are copied by index; NEW's extra vertices (tree splits) that lie on an ORIG edge are re-interpolated
   between the moved ends
Then run edit_check.py NEW OUT --fix (partial selections, F2 ground line, normals) as for his raw file."""
import sys, os, json, struct, subprocess
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
JS = r'''
const fs=require("fs"),path=require("path");const T=path.join(process.argv[2],"..","..","..");
function loadUMD(f,req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(path.join(T,f),"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports}
const X86=loadUMD("sh_x86.js"),Flow=loadUMD("sh_flow.js",()=>X86);const u8=new Uint8Array(fs.readFileSync(process.argv[1]));
const m=new Map();
const S=[{obj:{speed:400,thrust:80,g:256,alt:5000,agl:5000},vars:{_PLgearDown:0,_PLleftFlap:0,_PLrightFlap:0}},
 {obj:{speed:0,thrust:0,g:256,alt:17,agl:0},vars:{_PLgearDown:1,_PLleftFlap:-1,_PLrightFlap:-1},clock:600000,mem:{6291823:[1024,2]}}];
for(const st of S)for(const eye of [[0,3000,0],[0,-3000,0],[3000,0,0],[-3000,0,0],[0,0,3000],[0,0,-3000]]){const R=Flow.run(u8,{...st,eye});
 for(const b of R.bufs)if(!m.has(b.o))m.set(b.o,{o:b.o,n:b.n,part:b.inst>0})}
let off=-1;const R0=Flow.run(u8,{...S[0],eye:[0,3000,0]});const c=R0.code;
for(let i=0;i<u8.length-64;i++){let ok=true;for(let k=0;k<64;k++)if(u8[i+k]!==c[k]){ok=false;break}if(ok){off=i;break}}
console.log(JSON.stringify({off,bufs:[...m.values()].sort((a,b)=>a.o-b.o)}))'''


def layout(f):
    r = json.loads(subprocess.check_output(['node', '-e', JS, f, H]))
    hk = json.loads(subprocess.check_output(['node', os.path.join(H, 'hookfind.cjs'), f]))
    hooks = {b['o'] for b in hk['bufs']}
    return r['off'], [b for b in r['bufs'] if b['o'] not in hooks]


def verts(B, off, b):
    o = off + b['o']; return [list(struct.unpack('<3h', B[o + 6 + 6 * k:o + 12 + 6 * k])) for k in range(b['n'])]


def main():
    orig, his, new, out = sys.argv[1:5]
    Ob, Hb, Nb = open(orig, 'rb').read(), open(his, 'rb').read(), bytearray(open(new, 'rb').read())
    oo, ob = layout(orig); no, nb = layout(new)
    assert len(Ob) == len(Hb), 'HIS must be a same-size edit of ORIG'
    moved = split_fix = bypos = 0; lost = []; near = []; done = set(); gmap = {}
    NV = {b['o']: verts(Nb, no, b) for b in nb}
    pairs = list(zip(ob, nb)) if len(ob) == len(nb) and all(a['part'] == b['part'] for a, b in zip(ob, nb)) else None
    for ia, a in enumerate(ob):
        A = verts(Ob, oo, a); Hh = verts(Hb, oo, a)
        dl = {k: np.array(Hh[k]) - np.array(A[k]) for k in range(len(A)) if Hh[k] != A[k]}
        # PORT_MAXMOVE (2026-12-17 WWII flaps): his raw file may predate later spec changes, so some ORIG buffers no
        # longer line up with HIS and read as huge 'moves'; his hand moves are a few units, skip anything bigger
        mm = float(os.environ.get('PORT_MAXMOVE', 'inf'))
        skipped = [k for k, d in dl.items() if np.abs(d).max() > mm]
        for k in skipped: del dl[k]
        if skipped: print('  buffer %d: %d moves > %g units skipped (layout mismatch)' % (a['o'], len(skipped), mm))
        if not dl: continue
        if pairs: b = pairs[ia][1]
        else:      # NEW has other buffers (e.g. added rocket parts): the same-kind buffer sharing most ORIG positions
            sa = set(map(tuple, A))
            b = max((c for c in nb if c['part'] == a['part']), key=lambda c: (NV[c['o']][:len(A)] == A, len(sa & set(map(tuple, NV[c['o']])))))
        N = NV[b['o']]; done.add(b['o'])
        for k, d in dl.items(): gmap.setdefault(tuple(A[k]), set()).add(tuple(Hh[k]))
        if len(N) >= len(A) and N[:len(A)] == A:             # same geometry: by index
            for k, d in dl.items(): N[k] = list(np.array(N[k]) + d); moved += 1
        else:                                                # changed mesh (e.g. lighter booms): by position
            byp = {}
            for m, v in enumerate(N): byp.setdefault(tuple(v), []).append(m)
            for k, d in dl.items():
                hit = byp.get(tuple(A[k]), [])
                if not hit:                                  # 1 unit off in the rebuild: the nearest vertex takes his spot
                    Nn = np.array(N); dd = np.abs(Nn - np.array(A[k])).sum(1); m = int(dd.argmin())
                    if dd[m] <= 1 and (dd == dd[m]).sum() == 1:
                        N[m] = list(Hh[k]); moved += 1; near.append((a['o'], A[k], N[m])); continue
                    lost.append((a['o'], A[k], Hh[k])); continue
                for m in hit: N[m] = list(np.array(A[k]) + d)
                moved += 1
            bypos += 1
        Af = np.array(A, float)
        for k in range(len(A) if N[:len(A)] == A or len(N) < len(A) else 0, len(N)):   # split vertices: on which ORIG edge?
            if tuple(N[k]) in map(tuple, A) or tuple(N[k]) in map(tuple, Hh): continue
            p = np.array(N[k], float); best = None
            for i in range(len(A)):
                for j in range(i + 1, len(A)):
                    e = Af[j] - Af[i]; L2 = e @ e
                    if L2 < 1: continue
                    t = (p - Af[i]) @ e / L2
                    if not 0 < t < 1: continue
                    dist = np.linalg.norm(Af[i] + t * e - p)
                    if dist < 0.9 and (best is None or dist < best[0]): best = (dist, i, j, t)
            if best is None: continue
            _, i, j, t = best
            if i not in dl and j not in dl: continue
            Hi = np.array(Hh[i], float); Hj = np.array(Hh[j], float)
            q = np.round(Hi + t * (Hj - Hi)).astype(int); N[k] = list(q); split_fix += 1
        o = no + b['o']
        for k, v in enumerate(N): struct.pack_into('<3h', Nb, o + 6 + 6 * k, *[int(x) for x in v])
    # NEW-only buffers (e.g. FLAP parts cut out of the wing, Kuoyi 2026-12-17): vertices still sitting on a moved ORIG
    # position move with it (only when every ORIG vertex there moved the same way)
    extra = 0
    for b in nb:
        if b['o'] in done: continue
        N = NV[b['o']]; hit = False
        for k, v in enumerate(N):
            g = gmap.get(tuple(v))
            if g and len(g) == 1: N[k] = list(next(iter(g))); extra += 1; hit = True
        if hit:
            o = no + b['o']
            for k, v in enumerate(N): struct.pack_into('<3h', Nb, o + 6 + 6 * k, *[int(x) for x in v])
    if extra: print('  %d vertices in NEW-only buffers moved with his edits' % extra)
    # F2 trailer: his file never changes it; the ground line is moved by edit_check.py --fix
    open(out, 'wb').write(Nb)
    print('ported %d moved vertices (%d buffers by position), %d split vertices re-interpolated -> %s' % (moved, bypos, split_fix, out))
    for o, p, q in near: print('  nearest (1 unit) in NEW: buffer %d vertex %s -> %s' % (o, p, q))
    for o, p, q in lost: print('  NOT FOUND in NEW: buffer %d vertex %s -> %s' % (o, p, q))


if __name__ == '__main__': main()
