#!/usr/bin/env python3
"""F14J / F14S: the black triangle on the spine behind the cockpit, cut along its paint edge (Kuoyi 2026-12-27).

Kuoyi (F14_42 test): "駕駛艙後的黑色三角形尖角也用不受光的方式，避免裂痕".  The triangle (apex on the centreline at
fwd 10, base at the canopy, fwd 51-53) is painted in the texture of 6 lit textured faces (0x2fe/0x3fe with the 0x02
Gouraud underlay).  Same two faults as the old radome paint: lit black texels read grey on top-facing faces, and FA's
texture mapper leaves each face's 1-pixel edge to the grey underlay -> light crack lines in the black.

Fix (same as f14_radome_rings.py on the J/S radome): each of the 6 faces is cut along the paint edge into flat unlit
black faces (col 160, 0x651) and grey Gouraud faces (col 152, 0x673).  The edge is a straight line per side from the
apex, fitted to where the black texels end (|x| = k (fwd - f0)); cut points are whole-unit vertices next to it.
The new faces don't fit in the old face slots: each slot becomes `38 -> continuation` + 1E padding, and the
continuation (82 load of its cut vertices into free slots 880+, their F6 shades, the faces, `38 back`) goes into dead
1E bytes the radome rebuild left free (after the radome block's 00 00).  File size unchanged.

Usage: python3 f14_spine_cut.py IN.SH OUT.SH --pic _F14J.PIC     (run after f14_radome_rings.py)
"""
import argparse, json, math, os, struct, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sh_scale import walk
from f14_gear_order import code_of
from f14_nose_tex import face_len

SLOT0 = 880                                              # free vertex slots (the SH uses up to 806, limit 900)
BLACK = (159, 160)


def face_list(path):
    out = subprocess.run(['node', os.path.join(HERE, 'sh_face_list.cjs'), path], capture_output=True, text=True, check=True)
    return [json.loads(L) for L in out.stdout.splitlines() if L.strip()]


def build(d, sh_path, tex):
    pe, secs, code, c = code_of(d)
    ops, unk, c4t = walk(bytearray(c), follow_jcc=True)
    from PIL import Image, ImageDraw
    sel = []
    for f in face_list(sh_path):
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
    newv = {}                                            # (x, fwd, up) -> slot
    from collections import Counter
    ecount = Counter(frozenset((tuple(f['v'][i]), tuple(f['v'][(i + 1) % 3]))) for f in sel for i in range(3))
    def cut(a, b):
        A, B = np.array(a, float), np.array(b, float)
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
                    s = 10 * abs(g(Q)) + 8 * off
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
        if len(set(cl)) == 1: subs = [(vs, cl[0])]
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
        blob = bytearray()
        for p in nv_:                                    # one 82 load per new vertex (slots need not be contiguous)
            blob += b'\x82\x00' + struct.pack('<HH', 1, slot(p) * 8) + struct.pack('<3h', *p)
        for p in nv_:                                    # F6 shade: grey, the face's normal
            blob += b'\xf6' + struct.pack('<H', slot(p)) + bytes([152]) + struct.pack('<3b', *[int(round(v * 127)) for v in nrm])
        for s in subs:
            st, kc = s[0], s[1]; nv = s[2] if len(s) > 2 else nrm
            fl, col = (0x651, 160) if kc else (0x673, 152)
            p0 = xuf(st[0]).astype(int)
            blob += b'\xfc' + struct.pack('<HH', fl, col) + struct.pack('<3h', *[int(round(v * 32767)) for v in nv])
            blob += struct.pack('<3b', *p0) + bytes([3]) + struct.pack('<3H', *[slot(p) for p in st])
        conts.append((o, e, blob))
    # dead room: the 1E run after the radome block's final 00 00
    p82 = next(p for p in sorted(ops) if ops[p] == '82' and struct.unpack_from('<HH', c, p + 2) == (57, 500 * 8))
    q = p82 + 6 + 6 * 57; seen = set()
    while True:
        assert q not in seen; seen.add(q)
        if c[q] == 0xF6: q += 7
        elif c[q] == 0xFC: q = face_len(c, q)[4]
        elif c[q] == 0x38: q = q + 3 + struct.unpack_from('<h', c, q + 1)[0]
        elif c[q] == 0 and c[q + 1] == 0: q += 2; break
        else: raise SystemExit('radome block: unexpected op %02x' % c[q])
    reach = sorted(p for p in ops if p >= q)
    end = q
    while end < len(c) and c[end] == 0x1E and (not reach or end < reach[0]): end += 1
    need = sum(len(b) + 3 for o, e, b in conts)
    assert need <= end - q, ('no dead room for the spine faces', need, end - q)
    out = bytearray(d); ro = code['ro']; at = q
    for o, e, blob in conts:
        full = blob + b'\x38' + struct.pack('<h', e - (at + len(blob) + 3))
        out[ro + at:ro + at + len(full)] = full
        jmp = b'\x38' + struct.pack('<h', at - (o + 3))
        out[ro + o:ro + e] = jmp + b'\x1e' * (e - o - 3)
        at += len(full)
    return bytes(out), dict(faces=sum(len(s[2]) for s in sites), new_verts=len(newv), edge_k=round(k, 3), edge_f0=round(f0, 2),
                            cont=need, room=end - q, apex=apex)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('--pic', required=True)
    a = ap.parse_args()
    from f18m import pic_load
    pb, offs, tex = pic_load(a.pic)
    out, st = build(open(a.src, 'rb').read(), a.src, tex)
    open(a.dst, 'wb').write(out); print('wrote', a.dst, len(out), st)
