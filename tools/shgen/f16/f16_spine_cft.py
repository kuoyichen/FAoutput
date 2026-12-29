#!/usr/bin/env python3
"""F-16 dorsal avionics spine (S) and conformal fuel tanks (C) as REAL new geometry (Kuoyi 2026-12-29:
"F16D = 雙座+機背艙 (Brakeet / Singapore D+), F16I = 雙座+機背艙+CFT (Sufa, Block 52+/60/70 two-seat),
F16CC = 單座+CFT (Greece, Poland, UAE E) ... 要實際增加點面來處理", "CFT 有微妙的曲線").
The var1 attempt (f16_var.py: vertex lifts only) was rejected as invisible.

What is added (new 82 table at slot XSLOT, a `F6` shade record per new point, Gouraud faces colour 156 like the body):
  S  spine: starts as the canopy's rear ring at fwd 20 (canopy top 12), widens to x +-5 at fwd -21 (top 11) and runs into
     the fin leading edge root (+-1, -27, 11) / (0, -29, 12); a bulkhead cap at fwd 20 is seen through the rear glass.
     The cockpit's rear glass taper (fwd 20 -> 7, now inside the spine) is skipped, the cockpit deck is cut at fwd 20.
  C  CFTs: one loft per side from the body ring at fwd 28 (zero height) over rings 20 / 6 / -8 / -21 / -34 to the body
     ring at fwd -48, 5 points across (inner base on the x 5 line, crest ~ up 9.4, outer wall down to the strake / wing
     root); the height envelope rises fast at the front and tapers long at the rear (the CFT's subtle curve).
Old faces now inside the new shapes are skipped with `38` (top strips x 0..3 + fin fillet for S; shoulder / strake
strips x 5..11 between fwd 28 and -48 for C), so a later shcompact gets their bytes back.
Draw order: one `6E 00 rel32` call just before the cockpit (after the whole upper body, before canopy and fin), whose
block draws far CFT, spine, near CFT (two x = 0 nodes) and then the cockpit / pilot face it replaced.
usage: f16_spine_cft.py IN.SH OUT.SH FLAGS      (FLAGS: S, C or SC; IN = F16D_6 (two-seat) or F16_35 (one-seat))"""
import json, math, os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path[:0] = [SG, os.path.join(SG, 'f15'), HERE]
import numpy as np
from sh_subdivide import pe_sections, insert_blocks
from f15_ctl import parse_face, plane_of
from f18_gear import shrink_reloc
from f18g_growler import grow_vas

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
XSLOT = int(os.environ.get('XSLOT', '700'))
COL = int(os.environ.get('COL', '153'))                                         # body grey (the F6 colour of the upper body points)
FL = int(os.environ.get('FL', '0x663'), 0)                                        # u16 idx | short pt | cull | lit | Gouraud | mono (body 0x263 + 0x400)
SPV = int(os.environ.get('SPV', '4'))            # spine: 1 = F16D_7 / F16I_2, 2 = Kuoyi's tune (F16D_8), 3 = + to the tail (F16D_9)
SPTEX = int(os.environ.get('SPTEX', '1' if SPV == 2 else '0'))   # stock spine texture on the new spine top
CFTTEX = int(os.environ.get('CFTTEX', '1' if SPV == 2 else '0'))  # stock shoulder skin (panel lines) on the CFTs
# CFT skin islands of _F16.PIC (u along fwd, v inner base -> outer base): (fwd a, fwd b, u at a, u at b, v inner, v outer);
# 20..-21 reuses the -21..-48 island (the stock 20..-21 one is at v > 255 = u16 UVs, too many bytes)
CFT_TEX = [(28, 20, 109, 81, 58, 45), (20, -21, 71, 0, 183, 171), (-21, -48, 71, 0, 183, 171)]
SCTEX = int(os.environ.get('SCTEX', '1' if SPV >= 3 else '0'))   # Kuoyi's spine / CFT pictures (f16_sc_pic.py)
# unrolled picture strips in the free _F16.PIC rows 226-255 (u8 UVs): (u0, v0, columns, rows, fwd at column 0, fwd at last)
SP_REG = (0, 226, 178, 15, 20, -56)
CFT_REG = (0, 241, 178, 15, 28, -48)
def strip_uv(R, f, a):
    u0, v0, nc, nr, fa, fb = R
    return (round(u0 + (fa - f) / (fa - fb) * (nc - 1)), round(v0 + a * (nr - 1)))
TEXFL = 0x76c if SCTEX else 0x7ee              # textured; with Kuoyi's painted pictures no Gouraud underlay (no F6)
BODYREF = int(os.environ.get('BODYREF', '1' if SPV >= 2 else '0'))   # reuse main-buffer slots for points on the body                                    # textured Gouraud (u16 index, u8 UV) like the stock skin faces
ENDCOL = int(os.environ.get('ENDCOL', '154'))     # flat end of the long spine at fwd -56
CAPCOL = int(os.environ.get('CAPCOL', '158'))     # spine bulkhead seen through the rear glass

# ---- CFT parameters (right side; the left one uses the left mesh's own boundary points)
CFTSEAM = int(os.environ.get('CFTSEAM', '1'))
CFT_ST = [28, 20, 6, -8, -21, -34, -48]                      # ring stations (fwd)
CFT_S8 = int(os.environ.get('CFT_S8', '-12' if CFTSEAM else '-8'))   # CFTSEAM: ring 4 at -12 = the body's strake corner (11,-12,2)
# (at -8 the CFT outer base cut inside that corner: a thin open sliver at the wing root)
CFT_ST[3] = CFT_S8
CFT_E = [0.0, 0.55, 0.95, 1.0, 0.85, 0.45, 0.0]              # height envelope per ring
CFT_S = [0.0, 0.25, 0.5, 0.78, 1.0]                           # points across: inner base .. outer base
CFT_UP = [None, float(os.environ.get('CFT_U1', '9.2')), float(os.environ.get('CFT_U2', '9.4')),
          float(os.environ.get('CFT_U3', '7.6')), None]       # full-size heights of the 3 upper points
CFT_OUT = {28: (10, 2), 20: (11, 2), 6: (11, 2), CFT_S8: (11, 2), -21: (10, 1), -34: (9, None), -48: (7, 2)}   # outer base


def fexp(sh):
    tj = tempfile.mktemp(suffix='.json')
    subprocess.run(['node', os.path.join(SG, 'f15', 'fexp.cjs'), sh, tj], check=True)
    J = json.load(open(tj)); os.unlink(tj); return J


def flow_faces(sh, eyes):
    """faces FA draws (sh_flow) incl. the ones in 6E-called blocks, with their points"""
    js = r"""const fs=require('fs');const T=process.argv[2];
function L(f,r){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(T+f,"utf8"))(m,m.exports,r||(x=>{throw new Error(x)}),undefined);return m.exports;}
const X=L("sh_x86.js"),F=L("sh_flow.js",()=>X);const u8=fs.readFileSync(process.argv[3]);const E=JSON.parse(process.argv[4]);
console.log(JSON.stringify(E.map(e=>F.run(u8,{vars:{_PLgearDown:0},eye:e,obj:{stations:[]}}).faces.map(f=>({o:f.o,p:f.pts,fl:f.fl,col:f.col})))));"""
    tf = tempfile.mktemp(suffix='.cjs'); open(tf, 'w').write(js)
    out = subprocess.run(['node', tf, os.path.join(SG, '..') + '/', sh, json.dumps(eyes)], capture_output=True, check=True).stdout
    os.unlink(tf); return json.loads(out)


class Surface:
    """height of the original upper body (LOD 0 main buffer faces facing up) at (x, fwd)"""
    def __init__(s, J):
        s.T = []
        for f in J:
            if f['lod'] != 0 or f['buf'] != 0 or not f['P'] or len(f['P']) < 3: continue
            P = np.array(f['P'], float)
            for k in range(1, len(P) - 1):
                tri = P[[0, k, k + 1]]
                n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                if abs(n[2]) > 1e-6 and tri[:, 2].min() >= 0: s.T.append(tri)
    def __call__(s, x, f):
        best = None
        for t in s.T:
            (x0, f0, u0), (x1, f1, u1), (x2, f2, u2) = t
            den = (f1 - f2) * (x0 - x2) + (x2 - x1) * (f0 - f2)
            if abs(den) < 1e-9: continue
            a = ((f1 - f2) * (x - x2) + (x2 - x1) * (f - f2)) / den
            b = ((f2 - f0) * (x - x2) + (x0 - x2) * (f - f2)) / den
            c = 1 - a - b
            if min(a, b, c) < -1e-6: continue
            u = a * u0 + b * u1 + c * u2
            best = u if best is None else max(best, u)
        return best


class Mesh:
    def __init__(s):
        s.pts = []; s.faces = []                      # faces: (piece, [point idx], colour, outward reference point, uv map)
    def p(s, q):
        q = tuple(int(v) for v in q)
        if q not in s.pts: s.pts.append(q)
        return s.pts.index(q)
    def face(s, piece, Q, col, inside, uv=None):
        idx = []
        for q in Q:
            k = s.p(q)
            if k not in idx: idx.append(k)
        if len(idx) < 3: return
        P = np.array([s.pts[k] for k in idx], float)
        if np.linalg.norm(np.cross(P[1] - P[0], P[-1] - P[0])) < 1e-6 and len(idx) == 3: return
        # planarity: split quads that twist
        if len(idx) == 4:
            n = np.cross(P[2] - P[0], P[3] - P[1]); n /= np.linalg.norm(n)
            dev = abs(np.dot(P[1] - P[0], n)) + abs(np.dot(P[3] - P[0], n))
            tw = float(os.environ.get("TWIST", "1.0"))
            if SPV >= 4: tw = float(os.environ.get("TWIST_S", "1.3"))   # as in Kuoyi's tuned spine (and the CFTs: bytes for F16I)
            if dev > tw:
                d02 = np.linalg.norm(P[2] - P[0]); d13 = np.linalg.norm(P[3] - P[1])
                if d02 <= d13: tris = [[0, 1, 2], [0, 2, 3]]
                else: tris = [[0, 1, 3], [1, 2, 3]]
                for t in tris: s.face(piece, [s.pts[idx[k]] for k in t], col, inside, uv)
                return
        s.faces.append((piece, idx, col, tuple(inside), uv))


def newell_xfu(P):
    n = np.zeros(3)
    for k in range(len(P)):
        a, b = np.array(P[k], float), np.array(P[(k + 1) % len(P)], float)
        n += np.cross(a, b)
    return n


def build(J, flags, sym_map):
    """sym_map(p_right) -> the left mesh's point for a right-side boundary point"""
    surf = Surface(J)
    M = Mesh()
    def floor_surf(x, f):
        u = surf(x, f); assert u is not None, (x, f)
        return math.floor(u + 1e-6)
    if 'C' in flags:
        for side in (1, -1):
            piece = 'R' if side > 0 else 'L'
            rings = []
            for st, e in zip(CFT_ST, CFT_E):
                if st == 28:
                    R = [(5, 28, 8), (6, 28, 6), (8, 28, 4), (9, 28, 3), (10, 28, 2)]
                elif st == -48:
                    R = [(5, -48, 6), (6, -48, 4), (6, -48, 4), (7, -48, 2), (7, -48, 2)]
                else:
                    xi = 5; xo, uo = CFT_OUT[st]
                    R = []
                    for s, ufull in zip(CFT_S, CFT_UP):
                        x = xi + s * (xo - xi)
                        if s == 0:      # inner base: on / below the surface, never outside the removed strip
                            xs = 5 if side > 0 else (4 if st <= -21 else (5 if st >= 20 else 4))
                            if CFTSEAM:  # Kuoyi 2026-12-29 thin crack: the body strip edge (5,20,8)-(5,-21,7) / (-4,-48,6)-(-4,-21,7)
                                # runs above these inner points (gap up to 0.66) -> put them 1 unit inboard, over the strip
                                # (the strip is drawn just before its side's CFT, so the CFT covers it; no thin faces added)
                                xs = (4 if st in (6, CFT_S8, -34) else 5) if side > 0 else (3 if st == -34 else xs)
                            R.append((xs, st, None)); continue
                        if s == 1:
                            R.append((xo, st, uo)); continue
                        b = surf(side * x, st)
                        R.append((x, st, b + e * max(0.0, ufull - b)))
                    R2 = []
                    for (x, f, u) in R:
                        if u is None: u = floor_surf(side * x, f)
                        R2.append((x, f, u))
                    R = [(round(x) if k not in (0, 4) else x, f, round(u) if k not in (0, 4) else u) for k, (x, f, u) in enumerate(R2)]
                if side > 0:
                    rings.append([tuple(int(v) for v in q) for q in R])
                else:
                    rings.append([sym_map(q, st in (28, -48)) for q in R])
            # outward reference: a point inside the tank (low, mid)
            inside = (side * 7.5, -8, 3)
            # arc fraction of each ring point from the inner base (s 0) to the outer base (s 1), in (x, up)
            sfr = []
            for R in rings:
                a = [0.0]
                for k in range(1, len(R)): a.append(a[-1] + math.hypot(R[k][0] - R[k - 1][0], R[k][2] - R[k - 1][2]))
                sfr.append([v / a[-1] if a[-1] else 0 for v in a])
            for i in range(len(rings) - 1):
                f0, f1 = CFT_ST[i], CFT_ST[i + 1]
                isl = next(t for t in CFT_TEX if t[0] >= f0 and f1 >= t[1]) if CFTTEX else None
                for j in range(len(CFT_S) - 1):
                    Q = [rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j]]
                    uv = None
                    if SCTEX:     # Kuoyi's CFT picture, unrolled: column = fwd, row = arc inner base -> outer base
                        S = [sfr[i][j], sfr[i][j + 1], sfr[i + 1][j + 1], sfr[i + 1][j]]
                        uv = {tuple(int(v) for v in q): strip_uv(CFT_REG, q[1], sk) for q, sk in zip(Q, S)}
                    elif isl:
                        (fa, fb, ua, ub, vi, vo) = isl
                        S = [sfr[i][j], sfr[i][j + 1], sfr[i + 1][j + 1], sfr[i + 1][j]]
                        uv = {tuple(int(v) for v in q): (round(ua + (q[1] - fa) * (ub - ua) / (fb - fa)), round(vi + sk * (vo - vi)))
                              for q, sk in zip(Q, S)}
                    M.face(piece, Q, COL, inside, uv)
            M.ring_dump = getattr(M, 'ring_dump', {}); M.ring_dump[piece] = rings
    if 'S' in flags:
        if SPV == 1:
            R20 = [(3, 20, 9), (3, 20, 10), (2, 20, 11), (0, 20, 12)]
            bR = floor_surf(5, -21); bL = floor_surf(-5, -21)
            R21 = {1: [(5, -21, bR), (4, -21, 10), (2, -21, 11), (0, -21, 11)],
                   -1: [(-5, -21, bL), (-4, -21, 10), (-2, -21, 11), (0, -21, 11)]}
        else:   # Kuoyi's hand tune of F16D_7 (2026-12-29): top +1, base at fwd -21 on the raised body points (5/-4, -21, 8)
            R20 = [(3, 20, 9), (3, 20, 10), (2, 20, 12), (0, 20, 13)]
            R21 = {1: [(5, -21, 8), (4, -21, 10), (2, -21, 12), (0, -21, 12)],
                   -1: [(-4, -21, 8), (-4, -21, 10), (-2, -21, 12), (0, -21, 12)]}
            if SPV >= 4:    # Kuoyi's 2nd tune (F16D_10): narrower spine, walls x +-3, body points under its base moved in
                R21 = {k: [(3 * k, -21, 8), (3 * k, -21, 10), (2 * k, -21, 12), (0, -21, 12)] for k in (1, -1)}
        h21 = R21[1][2][2]
        mir = lambda q: (-q[0], q[1], q[2])
        inside = (0, -5, 7)
        uv = {}
        if SPTEX:   # the stock spine strip (_F16.PIC u 186-202, v 24 at fwd -21 .. v 127 at fwd 20: panel lines, AR door)
            for side in (1, -1):
                for R in ([(side * q[0], q[1], q[2]) for q in R20], R21[side]):
                    a = [0.0]
                    for k in range(len(R) - 1, 0, -1):
                        a.insert(0, a[0] + math.hypot(R[k][0] - R[k - 1][0], R[k][2] - R[k - 1][2]))
                    for q, ak in zip(R, a):
                        uv[tuple(int(v) for v in q)] = (194 + side * min(8, round(8 * ak / 3)),   # stock scale (8 texels / 3 units)
                                                      round(24 + (q[1] + 21) * 103 / 41))
        if SPV >= 3:     # Kuoyi 2026-12-29 (Polish F-16D photo): the spine runs to the tail and covers the whole fin root
            RRr = [[(5, -34, 7), (4, -34, 10), (2, -34, 12), (0, -34, 12)],
                   [(5, -48, 6), (4, -48, 9), (2, -48, 11), (0, -48, 11)],
                   [(3, -56, 5), (3, -56, 8), (2, -56, 10), (0, -56, 11)]]
            # left: mirrored, but the base at -34 / -48 sits on the (asymmetric) left body points x -4
            RR = {1: RRr, -1: [[(-4 if (k == 0 and q[0] == 5) else -q[0], q[1], q[2]) for k, q in enumerate(R)] for R in RRr]}
            if SPV >= 4:
                RRr = [[(3, -34, 7), (3, -34, 10), (2, -34, 12), (0, -34, 12)],
                       [(3, -48, 6), (3, -48, 9), (2, -48, 11), (0, -48, 11)],
                       [(1, -56, 5), (1, -56, 8), (1, -56, 10), (0, -56, 11)]]
                RR = {1: RRr, -1: [[(-q[0], q[1], q[2]) for q in R] for R in RRr]}
            M.ring_dump = getattr(M, 'ring_dump', {}); M.ring_dump['S'] = [R20, R21[1]] + RR[1]
            for side in (1, -1):
                rings = [R20 if side > 0 else [mir(q) for q in R20], R21[side]] + RR[side]
                if SCTEX:    # Kuoyi's spine picture, unrolled: column = fwd, row = arc base -> top centre line
                    uv = {}
                    for R in rings:
                        a = [0.0]
                        for k in range(1, len(R)): a.append(a[-1] + math.hypot(R[k][0] - R[k - 1][0], R[k][2] - R[k - 1][2]))
                        for q, ak in zip(R, a): uv[tuple(q)] = strip_uv(SP_REG, q[1], ak / a[-1])
                for i in range(len(rings) - 1):
                    A, B = rings[i], rings[i + 1]
                    for j in range(3):
                        M.face('S', [A[j], A[j + 1], B[j + 1], B[j]], COL, (0, (A[0][1] + B[0][1]) / 2, 7), (uv or None) if (i == 0 or SCTEX) else None)
            end = RR[1][-1] + [mir(q) for q in RR[1][-1][::-1]][1:]
            M.face('S', end, ENDCOL, (0, 0, 8))
            cap = R20 + [mir(q) for q in R20[::-1]][1:]
            M.face('S', cap, CAPCOL, (0, 10, 10))
            return M
        for side in (1, -1):
            A = R20 if side > 0 else [mir(q) for q in R20]
            B = R21[side]
            for j in range(3):
                M.face('S', [A[j], A[j + 1], B[j + 1], B[j]], COL, inside, uv or None)
            # rear taper into the fin root
            F1, F0 = (side, -27, 11), (side, -27, 8)
            M.face('S', [B[1], B[2], F1], COL, inside)
            M.face('S', [B[0], B[1], F1, F0], COL, inside)
        M.face('S', [(2, -21, h21), (-2, -21, h21), (-1, -27, 11), (1, -27, 11)], COL, inside)
        M.face('S', [(1, -27, 11), (-1, -27, 11), (0, -29, 12)], 149, (0, -35, 8))
        # bulkhead cap at fwd 20 (behind the rear seat, seen through the glass)
        cap = R20 + [mir(q) for q in R20[::-1]][1:]
        M.face('S', cap, CAPCOL, (0, 10, 10))
    return M


def face_record(M, k):
    piece, idx, col, inside, uv = M.faces[k]
    P = [M.pts[i] for i in idx]
    cen = np.mean(np.array(P, float), axis=0)
    out = cen - np.array(inside, float)
    n = newell_xfu(P)
    if np.dot(n, out) > 0: idx = idx[::-1]; P = P[::-1]          # FA: Newell in (x, fwd, up) points INWARD
    ref = (out[0], out[2], out[1])                                # (x, up, fwd)
    nrm, pt = plane_of(P, ref, True)
    fl = TEXFL if uv else (FL if col == COL else (FL & ~0x2))
    b = bytearray(struct.pack('<BHH', 0xFC, fl, col))
    b += struct.pack('<3h', *[round(v) for v in nrm]) + struct.pack('<3b', *[round(v) for v in pt])
    b += bytes([len(idx)]) + b''.join(struct.pack('<H', SLOT[i]) for i in idx)
    if uv: b += b''.join(bytes(uv[M.pts[i]]) for i in idx)
    return bytes(b), np.array(nrm) / 32767.0


def code_of(d):
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def main(src, dst, flags):
    d = bytearray(open(src, 'rb').read())
    J = fexp(src)
    allv = set(tuple(p) for f in J if f['lod'] == 0 and f['buf'] == 0 and f['P'] for p in f['P'])
    def sym_map(q, exact):
        m = (-q[0], q[1], q[2])
        if not exact or m in allv: return m
        best = min((v for v in allv if v[0] < 0 and v[1] == q[1]), key=lambda v: abs(v[0] - m[0]) + abs(v[2] - m[2]))
        return best
    M = build(J, flags, sym_map)
    # points that ARE main-buffer body points (CFT end rings, spine base) use the body's slot (loaded, shaded) -> no copy
    global SLOT
    body = {}
    if BODYREF:
        for f in J:
            if f['lod'] == 0 and f['buf'] == 0 and f['P']:
                for p, v in zip(f['P'], f['vids']): body.setdefault(tuple(p), v)
    own = [i for i, p in enumerate(M.pts) if p not in body]
    SLOT = [body[p] if p in body else XSLOT + own.index(i) for i, p in enumerate(M.pts)]
    print('points: %d new, %d on body points' % (len(own), len(M.pts) - len(own)))
    assert XSLOT + len(own) <= 900

    # ---- faces of the old body now inside the new shapes
    skip = []
    for f in J:
        if f['lod'] != 0 or f['buf'] != 0 or not f['P']: continue
        P = [tuple(p) for p in f['P']]
        if 'S' in flags:
            if all(abs(p[0]) <= 3 and -21 <= p[1] <= 20 and p[2] >= 8 for p in P): skip.append(f['o'])
            if (0, -9, 8) in P: skip.append(f['o'])                 # the stock fin fillet (now inside the spine)
            if SPV >= 3:
                if all(abs(p[0]) <= 1 and -55 <= p[1] <= -27 and 7 <= p[2] <= 12 for p in P): skip.append(f['o'])   # fin root box
                if all(-4 <= p[0] <= 5 and -48 <= p[1] <= -21 and p[2] >= 6 for p in P): skip.append(f['o'])        # top under it
        if 'C' in flags:
            for s in (1, -1):
                if all(s * p[0] >= 4 and s * p[0] <= 11 and -48 <= p[1] <= 28 and p[2] >= 2 for p in P) and \
                        any(s * p[0] >= 6 for p in P) and not all(p[1] == 28 for p in P) and \
                        not any(s * p[0] == 4 and p[1] > -21 for p in P) and \
                        not (any(p[1] == 28 for p in P) and any(p[2] <= 2 and s * p[0] >= 11 for p in P)):
                    skip.append(f['o'])
    skip = sorted(set(skip))
    print('skipped old faces:', len(skip), [hex(o) for o in skip])

    pe, secs, code, c = code_of(d)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    tail = bytes(c).find(SIG)

    # ---- hook: the cockpit call (two-seat) or the first one-seat pilot billboard
    hook = None; hook_kind = None
    for o in range(0x1000, tail - 6):
        if c[o] == 0x6E and c[o + 1] == 0:
            t = o + 6 + struct.unpack_from('<i', c, o + 2)[0]
            if 0 < t < tail and c[t] == 0x82 and struct.unpack_from('<H', c, t + 4)[0] == 600 * 8:
                n = struct.unpack_from('<H', c, t + 2)[0]
                T = [struct.unpack_from('<3h', c, t + 6 + 6 * i) for i in range(n)]
                if (0, 7, 9) in T: hook, hook_kind, ck = o, 'cockpit', t
    if hook is None:
        for f in sorted(J, key=lambda f: f['o']):
            if f['lod'] == 0 and f['buf'] == 0 and f['fl'] == 0x74c and f['P'] and all(abs(p[0]) <= 4 and 25 <= p[1] <= 62 for p in f['P']):
                hook, hook_kind = f['o'], 'face'; break
    assert hook is not None
    print('hook', hex(hook), hook_kind)

    # cockpit fixes for the spine (two-seat): skip the rear glass taper, cut the deck at fwd 20
    if 'S' in flags and hook_kind == 'cockpit':
        n = struct.unpack_from('<H', c, ck + 2)[0]
        T = [struct.unpack_from('<3h', c, ck + 6 + 6 * i) for i in range(n)]
        tip = 600 + T.index((0, 7, 9))
        o = ck + 6 + 6 * n; ns = 0
        while c[o] != 0x1E:
            if c[o] == 0xF6: o += 7; continue
            f = parse_face(c, o)
            if tip in f['idx']:
                if len(f['idx']) == 3:
                    c[o:o + 3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3)); ns += 1
                else:                                   # deck: drop the tip point (record shrinks, jump over the rest)
                    k = f['idx'].index(tip)
                    idx = f['idx'][:k] + f['idx'][k + 1:]; uv = f['uv'][:k] + f['uv'][k + 1:] if f['uv'] else None
                    w = 2 if f['fl'] & 0x400 else 1
                    b = bytearray(c[o:f['ci']]) + bytes([len(idx)])
                    b += b''.join(struct.pack('<H', i) if w == 2 else bytes([i]) for i in idx)
                    if uv: b += b''.join(struct.pack('<HH', *u) if not f['fl'] & 0x100 else bytes(u) for u in uv)
                    rest = f['end'] - o - len(b); assert rest >= 3
                    b += b'\x38' + struct.pack('<h', rest - 3) + b'\x1e' * (rest - 3)
                    c[o:f['end']] = b; ns += 1
            o = f['end']
        print('cockpit: %d rear-taper faces skipped / cut' % ns)
        if SPV >= 2:      # Kuoyi's tune: rear deck top (+-2, 20, 11) / (0, 20, 12) up 1 with the spine; renormal its faces
            mv = {(2, 20, 11): (2, 20, 12), (-2, 20, 11): (-2, 20, 12), (0, 20, 12): (0, 20, 13)}
            T2 = [mv.get(tuple(q), tuple(q)) for q in T]
            moved = {600 + i for i, (p0, p1) in enumerate(zip(T, T2)) if p0 != p1}
            for i in moved: struct.pack_into('<3h', c, ck + 6 + 6 * (i - 600), *T2[i - 600])
            o = ck + 6 + 6 * n; nr = 0
            while c[o] != 0x1E:
                if c[o] == 0xF6: o += 7; continue
                if c[o] == 0x38: o += 3 + struct.unpack_from('<h', c, o + 1)[0]; continue
                f = parse_face(c, o)
                if moved & set(f['idx']) and f['pl']:
                    q, short = f['pl']; old = struct.unpack_from('<3h', c, q)
                    P = [T2[i - 600] for i in f['idx']]
                    nrm, pt = plane_of(P, old, short)
                    struct.pack_into('<3h', c, q, *[round(v) for v in nrm])
                    struct.pack_into('<3b' if short else '<3h', c, q + 6, *[round(v) for v in pt]); nr += 1
                o = f['end']
            print('cockpit deck: %d points raised, %d faces renormalled' % (len(moved), nr))

    global C0
    C0 = bytes(c)
    for o in skip:
        f = parse_face(c, o); c[o:o + 3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3))

    # ---- block
    recs = [face_record(M, k) for k in range(len(M.faces))]
    # old faces drawn from the block (their place in the BSP got them painted over the new shapes):
    #   strips beside / behind the spine (x 0..5, fwd 20..-48) first, the fin-root box walls / top in the x order
    J0 = [f for f in J if f['lod'] == 0 and f['buf'] == 0 and f['P'] and f['o'] not in skip]
    def P_(f): return [tuple(p) for p in f['P']]
    strips = [f['o'] for f in J0 if all(abs(p[0]) <= 5 and -48 <= p[1] <= 20 and p[2] >= 6 for p in P_(f))
              and any(abs(p[0]) >= 2 for p in P_(f)) and not all(abs(p[0]) <= 1 for p in P_(f))]
    if SPV >= 3 and 'S' in flags:     # rear fuselage top under / beside the long spine's tail end: drawn first too
        strips += [f['o'] for f in J0 if all(-61 <= p[1] <= -48 and abs(p[0]) <= 6 and p[2] >= 3 for p in P_(f))
                   and not all(p[1] == -61 for p in P_(f)) and f['o'] not in strips]
    if SPV >= 4 and 'S' in flags:   # narrow spine: the shoulder strips beside it (x 3..7, partly under the CFTs) drawn first
        shoulder = [f['o'] for f in J0 if all(-48 <= p[1] <= 20 and abs(p[0]) <= 8 and p[2] >= 4 for p in P_(f))
                    and any(abs(p[0]) == 3 for p in P_(f)) and any(abs(p[0]) >= 5 for p in P_(f))]
        strips += [o for o in shoulder if o not in strips]
    box = [f for f in J0 if all(abs(p[0]) <= 1 and -44 <= p[1] <= -27 and 7 <= p[2] <= 12 for p in P_(f))]
    fil = [f for f in J0 if (0, -9, 8) in P_(f)]                  # stock fin fillet (still there without the spine)
    lw = [f['o'] for f in box if all(p[0] == -1 for p in P_(f))]
    rw = [f['o'] for f in box if all(p[0] == 1 for p in P_(f))]
    mid = [f['o'] for f in fil] + [f['o'] for f in box if f['o'] not in lw + rw]
    print('moved into the block: strips', [hex(o) for o in strips], 'fin box L', [hex(o) for o in lw], 'R', [hex(o) for o in rw], 'top', [hex(o) for o in mid])
    def old(os_):
        b = b''
        for o in os_:
            f = parse_face(C0, o); b += C0[o:f['end']]
            c[o:o + 3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3))
        return b

    # F6 per point: averaged normals of its faces
    acc = [np.zeros(3) for _ in M.pts]
    for (piece, idx, col, inside, _), (b, n) in zip(M.faces, recs):
        for i in idx: acc[i] += n
    blk = bytearray(struct.pack('<BBHH', 0x82, 0, len(own), XSLOT * 8))
    for i in own: blk += struct.pack('<3h', *M.pts[i])
    gpts = {i for (piece, idx, col, inside, uv) in M.faces if not uv and col == COL for i in idx}
    for i, a in enumerate(acc):
        if i not in own or i not in gpts: continue
        a = a / (np.linalg.norm(a) or 1) * 127
        blk += struct.pack('<BHB3b', 0xF6, SLOT[i], COL, *[int(round(v)) for v in a])
    pieces = {pc: b''.join(r[0] for f, r in zip(M.faces, recs) if f[0] == pc) for pc in ('L', 'S', 'R')}
    entry = len(blk); blk += b'\x00' * 4                       # 38 rel16 to the root node (patched below)
    def sub(b):                                                   # a subroutine = bytes + 1E, returns its offset
        at = len(blk); blk.extend(b + b'\x1e'); return at
    def node(n, dd, A, B):
        at = len(blk)
        blk.extend(struct.pack('<BB6h', 0x06, 0, n[0], dd[0], n[1], dd[1], n[2], dd[2]) + struct.pack('<hh', A - (at + 16), B - (at + 18)) + b'\x00\x00')
        return at
    XN = ((16384, 0, 0), (0, 0, 0))
    strip_b = old(strips)                                         # under the spine / between the CFTs
    if SPV >= 3 and 'S' in flags:
        # long spine: the fin stands on it -> spine halves on each side of the fin in the x chain, fin (+ end caps) in
        # the middle; the body strips under everything are drawn first
        def half(k):
            cx = np.mean([M.pts[i][0] for i in M.faces[k][1]])
            return 'SL' if cx < -0.25 else ('SR' if cx > 0.25 else 'SC')
        sp = {h: b''.join(r[0] for k, (f, r) in enumerate(zip(M.faces, recs)) if f[0] == 'S' and half(k) == h) for h in ('SL', 'SC', 'SR')}
        fin = [f['o'] for f in J0 if all(abs(p[0]) <= 1 and p[2] >= 11 and -66 <= p[1] <= -27 for p in P_(f)) and f['o'] not in strips]
        print('fin faces drawn from the block:', [hex(o) for o in fin])
        if SPV >= 4:    # strips by side, each drawn just before its own side's CFT (a strip lies partly under it)
            def cxo(o): f = next(f for f in J0 if f['o'] == o); return np.mean([p[0] for p in P_(f)])
            stL = [o for o in shoulder if cxo(o) < 0]; stR = [o for o in shoulder if cxo(o) > 0]
            strips = [o for o in strips if o not in stL + stR]
            strip_b = old(strips)
            order = [old(stL) + pieces['L'], sp['SL'], old(lw), sp['SC'] + old(mid) + old(fin), old(rw), sp['SR'], old(stR) + pieces['R']]
        else:
            order = [pieces['L'], sp['SL'], old(lw), sp['SC'] + old(mid) + old(fin), old(rw), sp['SR'], pieces['R']]
    else:
        order = [pieces['L'], old(lw), strip_b + pieces['S'] + old(mid), old(rw), pieces['R']]
    order = [o for o in order if o]
    subs = [sub(o) for o in order]
    def chain(k):                                                 # x >= 0: subs[k] first, then the rest; else reversed
        if k == len(subs) - 1: return subs[k]
        return node(*XN, subs[k], chain(k + 1))
    xroot = chain(0)
    if SPV >= 3 and 'S' in flags and strip_b:
        st = sub(strip_b)
        PIECES = len(blk); blk.extend(b'\x12\x00\x00\x00' + b'\x12\x00\x00\x00' + b'\x1e')
        struct.pack_into('<h', blk, PIECES + 2, st - (PIECES + 4))
        struct.pack_into('<h', blk, PIECES + 6, xroot - (PIECES + 8))
    else:
        PIECES = len(blk); blk.extend(b'\x12\x00\x00\x00' + b'\x1e')
        struct.pack_into('<h', blk, PIECES + 2, xroot - (PIECES + 4))
    if hook_kind == 'cockpit':
        old_t = hook + 6 + struct.unpack_from('<i', c, hook + 2)[0]
        CK = len(blk); blk.extend(b'\x6e\x00\0\0\0\0\x1e')
        struct.pack_into('<i', blk, CK + 2, old_t - (tail + CK + 6))
        struct.pack_into('<i', c, hook + 2, tail - (hook + 6))
    else:
        f = parse_face(C0, hook)
        CK = sub(C0[hook:f['end']])
        c[hook:hook + 9] = b'\x6e\x00' + struct.pack('<i', tail - (hook + 6)) + b'\x38' + struct.pack('<h', f['end'] - (hook + 9))
    root = node((0, 0, 16384), (0, 0, -20), PIECES, CK)          # eye in front of fwd 20: shapes first, cockpit after
    blk[entry:entry + 3] = b'\x38' + struct.pack('<h', root - (entry + 3)); blk[entry + 3] = 0x1E
    # the block starts at tail+0: 82 / F6 then the jump to the root node
    if nxt - code['va'] - len(c) < len(blk) + 64:
        d = bytearray(grow_vas(d, 0x1000)); pe, secs, code, _c = code_of(d)
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk))
    out = shrink_reloc(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: {flags}: {len(M.pts)} points, {len(M.faces)} faces (L {sum(f[0]=="L" for f in M.faces)} S {sum(f[0]=="S" for f in M.faces)} R {sum(f[0]=="R" for f in M.faces)}), block {len(blk)} B, file {len(out)} B')
    if hasattr(M, 'ring_dump'):
        for k, v in M.ring_dump.items(): print(k, v)
        if os.environ.get('RINGS_OUT'):
            json.dump({k: [[list(map(float, q)) for q in R] for R in v] for k, v in M.ring_dump.items()}, open(os.environ['RINGS_OUT'], 'w'))


if __name__ == '__main__':
    main(*sys.argv[1:4])
