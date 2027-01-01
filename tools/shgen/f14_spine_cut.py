#!/usr/bin/env python3
"""F14J / F14S: the black triangle on the spine behind the cockpit, cut along its paint edge (Kuoyi 2026-12-27).

Kuoyi (F14_42 test): "駕駛艙後的黑色三角形尖角也用不受光的方式，避免裂痕".  The triangle (apex on the centreline at
fwd 10, base at the canopy, fwd 51-53) is painted in the texture of 6 lit textured faces (0x2fe/0x3fe with the 0x02
Gouraud underlay).  Same two faults as the old radome paint: lit black texels read grey on top-facing faces, and FA's
texture mapper leaves each face's 1-pixel edge to the grey underlay -> light crack lines in the black.

Fix (same as f14_radome_rings.py on the J/S radome; F14_44 adds the shoulder faces on the u-canvas, see below): each of the 6 faces is cut along the paint edge into flat unlit
black faces (col 160, 0x651) and grey Gouraud faces (col 152, 0x673).  The edge is a straight line per side from the
apex, fitted to where the black texels end (|x| = k (fwd - f0)); cut points are whole-unit vertices next to it.
The new faces don't fit in the old face slots: each slot becomes `38 -> continuation` + 1E padding, and the
continuation (82 load of its cut vertices into free slots 880+, their F6 shades, the faces, `38 back`) goes into dead
1E bytes the radome rebuild left free (after the radome block's 00 00).  File size unchanged.

Usage: python3 f14_spine_cut.py IN.SH OUT.SH --pic _F14J.PIC --pic-out OUT.PIC     (run after f14_radome_rings.py)
"""
import argparse, json, math, os, struct, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sh_scale import walk
from f14_gear_order import code_of
from f14_nose_tex import face_len

UB = 118                                                 # canvas texel column where the black starts
SIDE_UP = 2.5                                            # side band black above this height is removed
SLOT0 = 880                                              # free vertex slots (the SH uses up to 806, limit 900)
BLACK = (159, 160)


def face_list(path):
    out = subprocess.run(['node', os.path.join(HERE, 'sh_face_list.cjs'), path], capture_output=True, text=True, check=True)
    return [json.loads(L) for L in out.stdout.splitlines() if L.strip()]


def build(d, sh_path, tex):
    pe, secs, code, c = code_of(d)
    ops, unk, c4t = walk(bytearray(c), follow_jcc=True)
    from PIL import Image, ImageDraw
    sel = []; FL = face_list(sh_path)
    for f in FL:
        v = np.array(f['v'], float)                     # (x, fwd, up)
        if not f['uv'] or v[:, 1].min() < 8 or v[:, 1].max() > 54 or v[:, 2].min() < 5 or abs(v[:, 0]).max() > 5: continue
        im = Image.new('L', (tex.shape[1], tex.shape[0]), 0); ImageDraw.Draw(im).polygon([tuple(x) for x in f['uv']], fill=1)
        t = tex[np.array(im).astype(bool)]
        if len(t) and np.isin(t, BLACK).mean() > 0.3: sel.append(f)
    assert len(sel) == 6, ('expected the 6 spine faces', [(f['o'], f['v']) for f in sel])
    # texel class at a point (x, fwd) of the spine (top projection through the face's affine UV map)
    def texel(x, fw):
        for f in sel:
            v = np.array(f['v'], float); uv = np.array(f['uv'], float)
            w = np.linalg.solve(np.c_[v[:, :2], np.ones(3)].T, np.array([x, fw, 1.0]))
            if (w >= -1e-6).all():
                u, vv = w @ uv; return tex[int(vv), int(u)] in BLACK
        return None
    # paint edge: per side and fwd, where black starts going inward; fit |x| = k (fwd - f0)
    pts = []
    for fw in np.arange(12, 38, 0.5):
        for sd in (-1, 1):
            prev = None
            for i in range(0, 61):
                x = sd * (5 - i * 5 / 60)
                b = texel(x, fw)
                if b and prev is False: pts.append((fw, abs(x))); break
                if b is not None: prev = b
    # vertices of the 6 faces (positions from SHCore, slots from the face records)
    vid = {}
    for f in sel:
        idx = face_len(c, f['o'])[2]
        for kk, p in zip(idx, f['v']): vid[tuple(p)] = kk
    apex = min(vid, key=lambda p: (abs(p[0]), p[1]))
    # the line runs through the apex vertex (the paint's point is there): |x| = k (fwd - f0), f0 = apex fwd
    pts = np.array(pts); f0 = float(apex[1]); k = float(np.dot(pts[:, 0] - f0, pts[:, 1]) / np.dot(pts[:, 0] - f0, pts[:, 0] - f0))
    g = lambda P: abs(P[0]) - k * (P[1] - f0)          # P (x, fwd, up); <= 0: black
    cls = {p: g(p) <= 1e-6 for p in vid}
    # the shoulder faces next to the triangle (F14J v10 spine canvas: UVs on texel rows 0-1, u 100-127, black from
    # u 118): the black there is the half-plane u >= 118 of each face's u ramp.  Cut them too, so the black runs on
    # past the triangle's corner up to the canopy (F14_43 left that piece grey).
    eu = {}; canvas = []
    for f in FL:
        if not f['uv'] or len(f['uv']) != 3 or not all(q[1] <= 2 and 100 <= q[0] <= 127 for q in f['uv']): continue
        us = [q[0] for q in f['uv']]
        if max(us) < UB: continue
        canvas.append(f)
        idx = face_len(c, f['o'])[2]
        for kk, p_, u_ in zip(idx, f['v'], us):
            vid[tuple(p_)] = kk; cls[tuple(p_)] = u_ >= UB
        for i in range(3):
            a_, b_ = tuple(f['v'][i]), tuple(f['v'][(i + 1) % 3])
            eu.setdefault(frozenset((a_, b_)), {a_: us[i], b_: us[(i + 1) % 3]})
    so = set(f['o'] for f in canvas); sel = canvas + [f for f in sel if f['o'] not in so]
    newv = {}                                            # (x, fwd, up) -> slot
    from collections import Counter
    ecount = Counter(frozenset((tuple(f['v'][i]), tuple(f['v'][(i + 1) % 3]))) for f in sel for i in range(3))
    def cut(a, b):
        A, B = np.array(a, float), np.array(b, float)
        E_ = eu.get(frozenset((a, b)))
        if E_:                                           # canvas edge: where the u ramp crosses 118
            lo = min(1.0, max(0.0, (UB - E_[a]) / (E_[b] - E_[a])))
        else:
            lo, hi = 0.0, 1.0; sa = g(A) <= 0
            for _ in range(40):
                m = (lo + hi) / 2
                if (g(A + (B - A) * m) <= 0) == sa: lo = m
                else: hi = m
        if ecount[frozenset((a, b))] == 1:            # border of the 6 faces (shared with other body faces):
            return a if lo < .5 else b                   # cut at the nearer corner, no T-junction / gap
        P = A + (B - A) * lo; ed = (B - A) / np.linalg.norm(B - A)
        best = None
        for dx in (0, 1):
            for df in (0, 1):
                for du in (0, 1):
                    Q = np.array([math.floor(P[0]) + dx, math.floor(P[1]) + df, math.floor(P[2]) + du])
                    off = np.linalg.norm((Q - A) - np.dot(Q - A, ed) * ed)
                    s = (10 * abs(np.dot(Q - P, ed)) if E_ else 10 * abs(g(Q))) + 8 * off
                    if best is None or s < best[0]: best = (s, tuple(int(v) for v in Q))
        return best[1]
    def cutsym(a, b):                                    # left side = the right side's cut, mirrored
        if a[0] + b[0] < 0:
            q = cut((-a[0],) + a[1:], (-b[0],) + b[1:]); return (-q[0],) + q[1:]
        return cut(a, b)
    def xuf(p): return np.array([p[0], p[2], p[1]], float)
    sites = []
    for f in sel:
        fl, n, idx, uvat, e = face_len(c, f['o'])
        vs = [tuple(p) for p in f['v']]
        nrm = np.array(struct.unpack_from('<3h', c, f['o'] + 5), float); nrm /= np.linalg.norm(nrm)
        cl = [cls[p] for p in vs]
        subs = []
        if len(set(cl)) == 1:
            if not cl[0] and f in canvas: continue      # all grey canvas face: keep the original
            subs = [(vs, cl[0])]
        else:
            i = next(i for i in range(3) if cl.count(cl[i]) == 1)
            L, B, C = vs[i], vs[(i + 1) % 3], vs[(i + 2) % 3]
            P1, P2 = cutsym(L, B), cutsym(C, L)
            for st, kc in (((L, P1, P2), cls[L]), ((P1, B, C), cls[B]), ((P1, C, P2), cls[B])):
                if len(set(st)) < 3: continue
                nv = np.cross(xuf(st[1]) - xuf(st[0]), xuf(st[2]) - xuf(st[0]))
                if np.linalg.norm(nv) < 1e-6: continue
                if np.dot(nv, nrm) < 0: st = (st[0], st[2], st[1]); nv = -nv
                subs.append((st, kc, nv / np.linalg.norm(nv)))
        sites.append((f['o'], e, subs, nrm))
    # continuation blocks
    def slot(p):
        if p in vid: return vid[p]
        if p not in newv: newv[p] = SLOT0 + len(newv)
        return newv[p]
    conts = []
    for o, e, subs, nrm in sites:
        nv_ = sorted(set(p for s in subs for p in s[0] if p not in vid), key=slot)
        blob = []
        for p in nv_:                                    # one 82 load per new vertex (slots need not be contiguous)
            blob.append(b'\x82\x00' + struct.pack('<HH', 1, slot(p) * 8) + struct.pack('<3h', *p))
        gv = set(p for s_ in subs if not s_[1] for p in s_[0])
        for p in [p for p in nv_ if p in gv]:            # F6 shade (grey faces only): grey, the face's normal
            blob.append(b'\xf6' + struct.pack('<H', slot(p)) + bytes([152]) + struct.pack('<3b', *[int(round(v * 127)) for v in nrm]))
        for s in subs:
            st, kc = s[0], s[1]; nv = s[2] if len(s) > 2 else nrm
            fl, col = (0x651, 160) if kc else (0x673, 152)
            p0 = xuf(st[0]).astype(int)
            blob.append(b'\xfc' + struct.pack('<HH', fl, col) + struct.pack('<3h', *[int(round(v * 32767)) for v in nv])
                        + struct.pack('<3b', *p0) + bytes([3]) + struct.pack('<3H', *[slot(p) for p in st]))
        # leading records go in the old face slot itself (before the jump), the rest in dead room
        pre = b''; k_ = 0
        while k_ < len(blob) and len(pre) + len(blob[k_]) + (0 if k_ == len(blob) - 1 else 3) <= e - o:
            pre += blob[k_]; k_ += 1
        conts.append((o, e, pre, b''.join(blob[k_:])))
    # dead room: unreachable runs of 1E bytes (the radome rebuild leaves them after its 00 00 and 38 jumps)
    reach = set(ops)
    runs = []; i = 0
    while i < len(c):
        if c[i] == 0x1E and i not in reach:
            j = i
            while j < len(c) and c[j] == 0x1E and j not in reach: j += 1
            if j - i >= 24: runs.append([i + 2, j - 2])      # keep 2 bytes clear at each end
            i = j
        else: i += 1
    place = []
    for o, e, pre, blob in sorted(conts, key=lambda x: -len(x[3])):
        if not blob: place.append((o, e, pre, blob, None)); continue
        r = next((r for r in runs if r[1] - r[0] >= len(blob) + 3), None)
        assert r, ('no dead room for the spine faces', len(blob), [r[1] - r[0] for r in runs])
        place.append((o, e, pre, blob, r[0])); r[0] += len(blob) + 3
    need = sum(len(b) + 3 for o, e, p_, b in conts if b)
    out = bytearray(d); ro = code['ro']
    # side faces under the cockpit sill (fwd 55-97, |x| >= 6): their texture carries a stepped black band just below
    # the sill's grey edge line (old J v9 side paint, up 3.2-6.3; Kuoyi F14_43: remove it).  Those texels -> 255
    # (transparent: the face's grey shows).  The F14S bolt outline on the same faces sits lower (up <= 1): kept.
    tex2 = tex.copy(); side = []; changed = 0
    sidef = [f for f in FL if f['uv'] and f['col'] == 152 and 55 <= min(p_[1] for p_ in f['v']) and
             max(p_[1] for p_ in f['v']) <= 97 and min(abs(p_[0]) for p_ in f['v']) >= 6]
    others = np.zeros(tex.shape, bool)
    for f in FL:
        if f['uv'] and f not in sidef:
            im = Image.new('L', (tex.shape[1], tex.shape[0]), 0); ImageDraw.Draw(im).polygon([tuple(x) for x in f['uv']], fill=1, outline=1)
            others |= np.array(im).astype(bool)
    for f in sidef:
        v = np.array(f['v'], float); uv = np.array(f['uv'], float)
        M, *_ = np.linalg.lstsq(np.c_[uv, np.ones(len(uv))], v, rcond=None)
        im = Image.new('L', (tex.shape[1], tex.shape[0]), 0); ImageDraw.Draw(im).polygon([tuple(x) for x in f['uv']], fill=1, outline=1)
        ys, xs = np.nonzero(np.array(im).astype(bool) & np.isin(tex, BLACK))
        P = np.c_[xs + .5, ys + .5, np.ones(len(xs))] @ M
        hit = P[:, 2] > SIDE_UP
        if not hit.any(): continue
        assert not others[ys[hit], xs[hit]].any(), ('side band texels shared with another face', f['o'])
        tex2[ys[hit], xs[hit]] = 255; changed += int(hit.sum()); side.append(f['o'])
    for o, e, pre, blob, at in place:
        if at is None:                                   # all of it fits in the old slot
            out[ro + o:ro + e] = pre + b'\x1e' * (e - o - len(pre)); continue
        full = blob + b'\x38' + struct.pack('<h', e - (at + len(blob) + 3))
        out[ro + at:ro + at + len(full)] = full
        jmp = pre + b'\x38' + struct.pack('<h', at - (o + len(pre) + 3))
        out[ro + o:ro + e] = jmp + b'\x1e' * (e - o - len(jmp))
    return bytes(out), tex2, dict(faces=sum(len(s[2]) for s in sites), cut_faces=len(sites), new_verts=len(newv), edge_k=round(k, 3), edge_f0=round(f0, 2),
                            cont=need, apex=apex, side_band_faces=side, side_band_texels=changed)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('--pic', required=True)
    ap.add_argument('--pic-out', required=True, help='PIC with the side band under the cockpit sill removed')
    a = ap.parse_args()
    from f18m import pic_load, pic_save
    pb, offs, tex = pic_load(a.pic)
    out, tex2, st = build(open(a.src, 'rb').read(), a.src, tex)
    open(a.dst, 'wb').write(out); print('wrote', a.dst, len(out), st)
    pic_save(bytearray(pb), offs, tex2, a.pic_out); print('wrote', a.pic_out)
