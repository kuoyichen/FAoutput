#!/usr/bin/env python3
"""F6F: period US 1942 insignia instead of FA's national insignia (Kuoyi 2026-12-10, WWII rule 7).

    python3 f6f_us42.py SH/F6F.SH PIC/_F6F.PIC OUT.SH OUT.PIC

In place (no byte moves, the file stays 65,024 bytes):
1. Wing decals: the upper-left / lower-right wing decal faces (spread wing + the folded copy) were drawn with
   E0 00 03/04 00 = FA's national insignia PIC (country roundel).  Each E0 op becomes `38 01 00 00` (jump +1 = no-op),
   so the faces use the aircraft's own _F6F.PIC, and their u8 UVs are rescaled into a new 52 x 44 block per side,
   painted with ww2_insignia.us_star(era '1942') as a true circle in world coordinates (white star, blue disc, one
   point forward), transparent (FF) outside the disc like the old decal.
2. Fuselage sides (none before): the skin faces whose side projection touches the star circle get planar (fwd, up)
   UVs on a new block per side; the block is filled from the faces' OLD texture (barycentric sampling, so paint and
   panel lines stay), then the star is drawn on top.
Faces are found by running the SH like FA.EXE (tools/sh_flow.js + E0 tracking) in flight and parked states."""
import os, sys, json, struct, subprocess, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SHGEN = os.path.join(HERE, '..'); TOOLS = os.path.join(SHGEN, '..')
sys.path[:0] = [os.path.join(SHGEN, 'a6m'), os.path.join(SHGEN, 'ww2')]
from shlib import load, face
from render import loadpic
import ww2_insignia as INS

C42 = dict(white=144, blue=141)               # FA palette: grey ramp top = white, blue-grey ramp (insignia blue)
WING_R = 5.2                                  # star disc radius on the wings (decal square is 11 x 16 units)
FUS = dict(fw=-27.0, up=1.5, r=4.2)           # fuselage star centre / radius (side view), between wing and tail
BW, BH = 44, 40                               # wing decal block (texels)
FD = 2.0                                      # fuselage block texels per unit


def flow_faces(sh):
    """faces drawn in flight + parked, with the E0 texture slot active when each was drawn"""
    td = tempfile.mkdtemp()
    src = open(os.path.join(TOOLS, 'sh_flow.js')).read()
    src = src.replace("case 0xD0: case 0xE0: p += 4; continue;",
                      "case 0xD0: p += 4; continue;\n        case 0xE0: R.curE0 = b(p + 2); R.curE0at = p - CB; p += 4; continue;")
    src = src.replace("case 0xE2: p += 16; continue;", "case 0xE2: R.curE0 = 0; p += 16; continue;")
    src = src.replace("R.faces.push({ o: p - CB,", "R.faces.push({ e0: R.curE0 || 0, e0at: R.curE0at, o: p - CB,")
    assert src.count('curE0') >= 4
    open(os.path.join(td, 'sh_flow.js'), 'w').write(src)
    open(os.path.join(td, 'sh_x86.js'), 'w').write(open(os.path.join(TOOLS, 'sh_x86.js')).read())
    js = os.path.join(td, 'd.cjs'); out = os.path.join(td, 'f.json')
    open(js, 'w').write(r"""
const fs=require('fs');const T=__dirname+'/';
function L(f,r){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(T+f,"utf8"))(m,m.exports,r||(x=>{throw new Error(x)}),undefined);return m.exports;}
const X=L("sh_x86.js"),F=L("sh_flow.js",()=>X);const u8=new Uint8Array(fs.readFileSync(process.argv[2]));
const fl={speed:400,thrust:80,g:256,alt:5000,agl:5000};
const S={flight:{obj:fl,vars:{_PLgearDown:0,_PLgearPos:0,_PLleftFlap:0,_PLrightFlap:0}},
 parked:{obj:{speed:0,thrust:0,g:256,alt:17,agl:0},vars:{_PLgearDown:1,_PLgearPos:0,_PLleftFlap:-1,_PLrightFlap:-1},clock:600000}};
const o={};for(const [k,s] of Object.entries(S)){const R=F.run(u8,{...s,eye:[4000,2500,6000]});o[k]=R.faces.map(f=>({e0:f.e0,e0at:f.e0at,o:f.o,fl:f.fl,uv:f.uv,pts:f.pts,nrm:f.nrm}));}
fs.writeFileSync(process.argv[3],JSON.stringify(o));""")
    subprocess.check_call(['node', js, sh, out])
    return json.load(open(out))


def used_map(sh, faces, px, skip):
    """texels referenced by any face (all LODs via SHCore + the drawn faces), except the decals being moved"""
    td = tempfile.mkdtemp(); js = os.path.join(td, 'e.cjs'); out = os.path.join(td, 'a.json')
    open(os.path.join(td, 'core.cjs'), 'w').write(open(os.path.join(TOOLS, 'sh_editor_core.js')).read())
    open(js, 'w').write("const S=require('./core.cjs'),fs=require('fs');const M=S.parseModel(new Uint8Array(fs.readFileSync(process.argv[2])));"
                        "fs.writeFileSync(process.argv[3],JSON.stringify(M.faces.map(f=>({o:f.o,uv:f.uv||null}))));")
    subprocess.check_call(['node', js, sh, out])
    used = px != 255
    for f in json.load(open(out)) + faces:
        if f['uv'] and f['o'] not in skip:
            U = np.array(f['uv']); used[max(0, U[:, 1].min() - 1):U[:, 1].max() + 2, max(0, U[:, 0].min() - 1):U[:, 0].max() + 2] = True
    return used


def place(used, w, h, vmax):
    for v in range(0, vmax - h):
        for u in range(0, used.shape[1] - w + 1):
            if not used[v:v + h, u:u + w].any():
                used[v:v + h, u:u + w] = True; return u, v
    raise SystemExit(f'no free {w}x{h} block below row {vmax}')


def fit_affine(src, dst):
    """least squares dst = [src, 1] @ A"""
    S = np.hstack([np.array(src, float), np.ones((len(src), 1))])
    A, *_ = np.linalg.lstsq(S, np.array(dst, float), rcond=None); return A


def main(sh, pic, osh, opic):
    d, ro, vs, c, ops = load(sh)
    px = loadpic(pic).copy(); old = px.copy()
    F = flow_faces(sh)
    dec = {}
    for st in F.values():
        for f in st:
            if f['e0']: dec.setdefault(f['o'], f)
    e0s = sorted({f['e0at'] for f in dec.values()})
    print('decal faces', len(dec), 'E0 ops', [hex(e) for e in e0s])
    allf = [f for st in F.values() for f in st]
    used = used_map(sh, allf, px, set(dec))
    # 1. fuselage sides: ONE block for both sides (symmetric paint and star), placed first (largest)
    sel = {}
    for side in (-1, 1):
        for f in F['flight']:
            if f['e0'] or not f['uv'] or None in f['pts'] or f['o'] in sel: continue
            P = np.array(f['pts'], float)
            w = -sum(np.cross(P[k], P[(k + 1) % len(P)]) for k in range(len(P))); w /= (np.linalg.norm(w) or 1)
            if w[0] * side < 0.4 or np.abs(P[:, 0]).max() > 9 or (P[:, 0] * side).min() < -0.5: continue
            if np.abs(P[:, 0]).max() < 1: continue                   # centre-plane plates (fin root, spine)
            Q = P[:, 1:3]; r = FUS['r'] + 0.3                         # bounding box touches the star circle's box
            if not (Q[:, 0].max() > FUS['fw'] - r and Q[:, 0].min() < FUS['fw'] + r and Q[:, 1].max() > FUS['up'] - r and Q[:, 1].min() < FUS['up'] + r): continue
            sel[f['o']] = f
    fs = list(sel.values())
    Q = np.array([p[1:3] for f in fs for p in f['pts']], float); lo = Q.min(0) - 0.5; hi = Q.max(0) + 0.5
    bw, bh = int(np.ceil((hi[0] - lo[0]) * FD)) + 2, int(np.ceil((hi[1] - lo[1]) * FD)) + 2
    u8 = any(face(c, f['o'])['uv8'] for f in fs)
    bu, bv = place(used, bw, bh, 256 if u8 else px.shape[0])
    def to_uv(fw, up): return bu + 1 + (hi[0] - fw) * FD, bv + 1 + (hi[1] - up) * FD   # fwd to the left, up = up
    # background: old texture sampled through each face's old UV map
    filled = np.zeros((bh, bw), bool)
    for f in sorted(fs, key=lambda f: -abs(np.mean([p[0] for p in f['pts']]))):   # outermost last wins
        P = np.array(f['pts'], float)[:, 1:3]; U = np.array(f['uv'], float)
        for k in range(1, len(P) - 1):
            tri = [0, k, k + 1]; T2 = np.array([to_uv(*P[t]) for t in tri])
            M = np.array([[T2[1, 0] - T2[0, 0], T2[2, 0] - T2[0, 0]], [T2[1, 1] - T2[0, 1], T2[2, 1] - T2[0, 1]]])
            if abs(np.linalg.det(M)) < 1e-9: continue
            Mi = np.linalg.inv(M)
            for j in range(int(T2[:, 1].min()) - 1, int(T2[:, 1].max()) + 2):
                for i in range(int(T2[:, 0].min()) - 1, int(T2[:, 0].max()) + 2):
                    if not (bu <= i < bu + bw and bv <= j < bv + bh): continue
                    a, b = Mi @ (np.array([i + 0.5, j + 0.5]) - T2[0])
                    if a < -0.15 or b < -0.15 or a + b > 1.15: continue
                    uo = U[tri[0]] + a * (U[tri[1]] - U[tri[0]]) + b * (U[tri[2]] - U[tri[0]])
                    px[j, i] = old[int(np.clip(uo[1], 0, old.shape[0] - 1)), int(np.clip(uo[0], 0, old.shape[1] - 1))]
                    filled[j - bv, i - bu] = True
    for j in range(bh):
        for i in range(bw):
            fw = hi[0] - (i + 0.5 - 1) / FD; up = hi[1] - (j + 0.5 - 1) / FD
            a = fw - FUS['fw']                       # the star's "up" point is up (symmetric across)
            col = INS.us_star(a, up - FUS['up'], FUS['r'], '1942', C=C42)
            if col is not None: px[bv + j, bu + i] = col
            elif not filled[j, i]: px[bv + j, bu + i] = old[bv + j, bu + i] if old[bv + j, bu + i] != 255 else 141
    for f in fs:
        Fc = face(c, f['o'])
        for k, p in enumerate(f['pts']):
            uu, vv = (int(round(t)) for t in to_uv(p[1], p[2]))
            if Fc['uv8']: assert uu < 256 and vv < 256; c[Fc['uvAt'] + 2 * k] = uu; c[Fc['uvAt'] + 2 * k + 1] = vv
            else: struct.pack_into('<HH', c, Fc['uvAt'] + 4 * k, uu, vv)
    print(f'fuselage both sides: {len(fs)} faces, block ({bu},{bv}) {bw}x{bh}')
    # 2. wings: ONE block for both decals (painted through the upper-left decal's uv -> world map; the lower-right
    #    decal runs v the other way along fwd, so its v is flipped to keep the star's point forward)
    slots = sorted({f['e0'] for f in dec.values()})
    ref = slots[0]
    spread = [f for f in F['flight'] if f['e0'] == ref]
    A = fit_affine([uv for f in spread for uv in f['uv']], [p[:2] for f in spread for p in f['pts']])   # ROUND uv -> (x, fwd)
    allU = np.array([uv for f in dec.values() for uv in f['uv']]); u0r, v0r = allU.min(0); u1r, v1r = allU.max(0)
    sx, sy = (BW - 1) / (u1r - u0r), (BH - 1) / (v1r - v0r)
    bu, bv = place(used, BW, BH, 256)
    P = np.array([p[:2] for f in spread for p in f['pts']], float); ctr = (P.min(0) + P.max(0)) / 2
    for j in range(BH):
        for i in range(BW):
            ur, vr = u0r + i / sx, v0r + j / sy
            x, fw = np.array([ur, vr, 1.0]) @ A
            col = INS.us_star(x - ctr[0], fw - ctr[1], WING_R, '1942', C=C42)
            px[bv + j, bu + i] = 255 if col is None else col
    for slot in slots:
        fs = [f for f in dec.values() if f['e0'] == slot]
        sp = [f for f in F['flight'] if f['e0'] == slot]
        B = fit_affine([uv for f in sp for uv in f['uv']], [p[:2] for f in sp for p in f['pts']])
        flip = np.sign(B[1, 1]) != np.sign(A[1, 1])            # v runs along -fwd here
        for f in fs:
            Fc = face(c, f['o']); assert Fc['uv8'] and Fc['k'] == len(f['uv'])
            for k, (u, v) in enumerate(f['uv']):
                vv = (v1r - v) if flip else (v - v0r)
                c[Fc['uvAt'] + 2 * k] = int(round(bu + (u - u0r) * sx)); c[Fc['uvAt'] + 2 * k + 1] = int(round(bv + vv * sy))
        print(f'wing decal slot {slot}: {len(fs)} faces, block ({bu},{bv}) {BW}x{BH}' + (' (v flipped)' if flip else ''))
    for e in e0s:
        assert c[e] == 0xE0 and c[e + 1] == 0 and c[e + 3] == 0, hex(e)
        c[e:e + 4] = bytes([0x38, 0x01, 0x00, 0x00])
    d[ro:ro + vs] = c; open(osh, 'wb').write(d)
    # PIC: same layout as the input (rows bottom-up + row table), only texels changed
    pd = bytearray(open(pic, 'rb').read()); w, h = struct.unpack_from('<II', pd, 2); rt = struct.unpack_from('<I', pd, 0x22)[0]
    for y in range(h):
        s = struct.unpack_from('<I', pd, rt + 4 * y)[0]; pd[s:s + w] = px[h - 1 - y].tobytes()
    open(opic, 'wb').write(pd)


if __name__ == '__main__':
    main(*sys.argv[1:5])
