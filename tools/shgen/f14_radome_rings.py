#!/usr/bin/env python3
"""F-14 radome rebuilt the F-18 way: few long panels between a few rings, single colour, lit (Kuoyi 2026-12-27).

Kuoyi: the factory radome is 94 small Gouraud faces on 7 rings (fwd 100 .. 124).  F14_38 (textured) showed every facet,
F14_39 (unlit) lost the shape.  Wanted: the F-18 nose method (tip + one or two mid rings joined by long panels, like
F18E/F/M and F5EV_3), keep the outline, single colour 152 with the lighting flag.

What it does (F14.SH radome block `82 load(57 verts, slots 500..556); F6 shades; FC faces; 00 00`):
  * keeps the radome's base loop (the boundary of the old radome faces at fwd 95, incl. the detour round the two
    textured faces of the left-side panel at fwd 95..99) and picks rings from the old vertices, so the outline stays
    on the old surface: RINGS (default fwd 104..105 and 113..115) and the tip vertex (0, 124, -3);
  * stitches base -> ring1 -> ring2 -> tip with triangles (by angle round the ring centre, x/up plane);
  * faces: flags 0x673 / colour 152 like the old ones, outward FC normal = plane normal (optionally turned up to
    SMOOTH deg toward the mean of its vertices' F6 normals for an even look), plane point = its first vertex;
  * the old F6 records (vertex shading normals) are kept for every vertex still used, dropped for the rest;
  * the two textured panel faces are kept unchanged;
  * written back in place (the new block is smaller; the rest of the old span becomes 1E padding).  File size unchanged.
Painted radomes (liveries F14B/J/S/W: black anti-glare, red band, textured nose paint): give --pic/--pic-out.  Each new
triangle is sampled (28 points) against the OLD radome's look: all grey -> grey Gouraud face; all one flat colour (black)
-> that flat face; otherwise it becomes textured with its own planar map (D texels/unit: 4, else 3.5/3/2.5 when the PIC has no room) packed into PIC texels
no other face uses (u8 UVs, u16 when below row 255; the old radome's own texels are reused), baked texel by texel from the old paint (grey -> 255 transparent, so the Gouraud underlay shows).
Usage: python3 f14_radome_rings.py IN.SH OUT.SH [--rings 104-105,113-115] [--smooth 0] [--pic IN.PIC --pic-out OUT.PIC]
"""
import argparse, math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sh_scale import walk
from f14_gear_order import code_of
from f14_nose_tex import face_len

TIP_FWD = 124
ISLAND = 0.12                                        # paint under 12% of a face = stray speck, dropped
BLACK = {159, 160}                                   # FA black palette indexes


def build(d, rings=((104, 105), (113, 115)), smooth=0.0, tex=None, used_fn=None, drop_decals=False, D=4.0):
    pe, secs, code, c = code_of(d)
    ops, unk, c4t = walk(bytearray(c), follow_jcc=True)
    keys = sorted(ops)
    # the radome block = the 82 load of 57 verts at slot 500
    p82 = next(p for p in keys if ops[p] == '82' and struct.unpack_from('<HH', c, p + 2) == (57, 500 * 8))
    # the block body, following the 38 jumps of livery builds (their nose paint was packed into dead runs)
    items = []; segs = []; q = p82 + 6 + 6 * 57; s0 = q; seen = set()
    while True:
        assert q not in seen; seen.add(q)
        if c[q] == 0xF6: items.append(q); ops[q] = 'F6'; q += 7
        elif c[q] == 0xFC: items.append(q); ops[q] = 'FC'; q = face_len(c, q)[4]
        elif c[q] == 0x38: segs.append((s0, q + 3)); q = q + 3 + struct.unpack_from('<h', c, q + 1)[0]; s0 = q
        elif c[q] == 0x00 and c[q + 1] == 0x00: segs.append((s0, q + 2)); break
        else: raise SystemExit('radome block: unexpected op %02x at %x' % (c[q], q))
    V = {500 + k: np.array(struct.unpack_from('<3h', c, p82 + 6 + 6 * k), float) for k in range(57)}   # (x, fwd, up)
    f6 = {struct.unpack_from('<H', c, q + 1)[0]: q for q in items if ops[q] == 'F6'}
    faces = [q for q in items if ops[q] == 'FC']
    col_of = lambda q: struct.unpack_from('<H', c, q + 3)[0]
    texd = [q for q in faces if face_len(c, q)[0] & 0x04 and col_of(q) == 0]     # decals over the radome (kept)
    flat = [q for q in faces if q not in texd]                                    # the radome (livery paint incl.)
    # positions of the base-loop vertices outside the 82 load: the body load that holds all of them at fwd 93..101
    need = set(k for q in flat for k in face_len(c, q)[2]) - set(V)
    pos = None
    for p in keys:
        if ops[p] != '82': continue
        n, t = struct.unpack_from('<HH', c, p + 2)
        L = {t // 8 + k: np.array(struct.unpack_from('<3h', c, p + 6 + 6 * k), float) for k in range(n)}
        if need <= set(L) and all(93 <= L[k][1] <= 101 for k in need): pos = L; break
    assert pos is not None, 'no vertex load holds the radome base ring'
    pos = dict(pos); pos.update(V)
    # boundary loop of the old untextured radome faces
    from collections import Counter, defaultdict
    ec = Counter(); dir_ = {}
    for q in flat:
        idx = face_len(c, q)[2]
        for a, b in zip(idx, idx[1:] + idx[:1]):
            ec[frozenset((a, b))] += 1; dir_[(a, b)] = 1
    bedges = [(a, b) for (a, b) in dir_ if ec[frozenset((a, b))] == 1]
    nxt = defaultdict(list)
    for a, b in bedges: nxt[a].append(b)
    # the outer loop (the one at fwd ~95); faces wind outward, so boundary edges run one way round
    start = min((a for a, b in bedges), key=lambda a: pos[a][1])
    loop = [start]
    while True:
        b = nxt[loop[-1]]
        assert len(b) == 1, (loop[-1], b)
        if b[0] == start: break
        loop.append(b[0])
    assert len(loop) == len(set(a for a, b in bedges)), 'more than one boundary loop'
    ringsv = [[k for k, p in V.items() if lo <= p[1] <= hi and k not in loop] for lo, hi in rings]
    tip = next(k for k, p in V.items() if p[1] == TIP_FWD)

    def ang(k, cen):
        p = pos[k]; return math.atan2(p[2] - cen[1], p[0] - cen[0])
    def order(ks):
        cen = np.mean([[pos[k][0], pos[k][2]] for k in ks], 0)
        return sorted(ks, key=lambda k: ang(k, cen)), cen
    # orient the base loop like the rings (by angle, increasing)
    loop_o, cen0 = order(loop)
    # keep the loop's own sequence (the detour round the panel), only fix its direction/start
    a0 = [ang(k, cen0) for k in loop]
    inc = sum(((a0[(t + 1) % len(a0)] - a0[t] + math.pi) % (2 * math.pi) - math.pi) for t in range(len(a0)))
    if inc < 0: loop = loop[::-1]
    tris = []
    def stitch(A, B):
        """A, B rings (lists, increasing angle); triangles between them"""
        ca = np.mean([[pos[k][0], pos[k][2]] for k in A], 0); cb = np.mean([[pos[k][0], pos[k][2]] for k in B], 0)
        ua = np.unwrap([ang(k, ca) for k in A]); ub = [ang(k, cb) for k in B]
        # rotate B so it starts at the angle closest to A[0]
        s = min(range(len(B)), key=lambda t: abs(((ub[t] - ua[0] + math.pi) % (2 * math.pi)) - math.pi))
        B = B[s:] + B[:s]; ub = np.unwrap([ang(k, cb) for k in B])
        ub = ub + 2 * math.pi * round((ua[0] - ub[0]) / (2 * math.pi))
        ia = ib = 0; na, nb = len(A), len(B)
        while ia < na or ib < nb:
            ta = ua[ia + 1] if ia + 1 <= na - 1 else ua[0] + 2 * math.pi
            tb = ub[ib + 1] if ib + 1 <= nb - 1 else ub[0] + 2 * math.pi
            if ib >= nb or (ia < na and ta <= tb):
                tris.append((A[ia % na], A[(ia + 1) % na], B[ib % nb])); ia += 1
            else:
                tris.append((A[ia % na], B[(ib + 1) % nb], B[ib % nb])); ib += 1
    R = [loop] + [order(r)[0] for r in ringsv]
    for A, B in zip(R, R[1:]): stitch(A, B)
    last = R[-1]
    for t in range(len(last)): tris.append((last[t], last[(t + 1) % len(last)], tip))
    # left/right symmetric mesh: keep the right half (x > 0) of the stitched triangles and mirror it to the left
    # (the angle stitch breaks ties one way, so the two sides got different diagonals -> painted edge differed L/R)
    key_ = {tuple(int(v) for v in pos[k]): k for k in set(k for t in tris for k in t)}
    mir = {k: key_.get((-int(pos[k][0]),) + tuple(int(v) for v in pos[k][1:])) for k in key_.values()}
    if all(v is not None for v in mir.values()):
        cx = lambda t: sum(pos[k][0] for k in t)
        tris = [t for t in tris if cx(t) >= 0] + [tuple(mir[k] for k in t) for t in tris if cx(t) > 0]
    # outward winding: (x, up, fwd) cross must point away from the axis
    def xuf(k): p = pos[k]; return np.array([p[0], p[2], p[1]])
    out_tris = []
    for t in tris:
        a, b, e = (xuf(k) for k in t)
        if len(set(t)) < 3: continue
        n = np.cross(b - a, e - a)
        if np.linalg.norm(n) < 1e-9: continue
        m = (a + b + e) / 3                              # inside reference: on the axis, fwd clamped to 112
        if np.dot(n, m - np.array([0, -1.5, min(m[2], 112.0)])) < 0: t = (t[0], t[2], t[1]); n = -n
        out_tris.append((t, n / np.linalg.norm(n)))
    def f6n(k):
        if k not in f6: return None
        q = f6[k]; nx, nu, nf = struct.unpack_from('<3b', c, q + 4); v = np.array([nx, nu, nf], float)
        return v / (np.linalg.norm(v) or 1)
    # --- paint: what the old radome showed at a point (liveries: black / red / textured nose paint) ---
    OLD = []
    for q in flat:
        fl, n, idx, uvat, e = face_len(c, q)
        P = np.array([xuf(k) for k in idx])
        nn = np.array(struct.unpack_from('<3h', c, q + 5), float); nn /= np.linalg.norm(nn)
        M = None
        if fl & 0x04:
            UV = np.array([(c[uvat + 2 * t], c[uvat + 2 * t + 1]) if fl & 0x100 else struct.unpack_from('<2H', c, uvat + 4 * t)
                           for t in range(n)], float)
            M, *_ = np.linalg.lstsq(np.c_[P, np.ones(n)], UV, rcond=None)
        OLD.append(dict(q=q, fl=fl, col=col_of(q), P=P, n=nn, M=M))
    grey = Counter((o['fl'], o['col']) for o in OLD if not o['fl'] & 0x04 and o['fl'] & 0x02).most_common(1)[0][0]
    texfl = Counter(o['fl'] for o in OLD if o['fl'] & 0x04)
    texfl = texfl.most_common(1)[0][0] if texfl else None
    hit_fl = []; last_hit = [None]
    TRI = [(o, o['P'][0], o['P'][t], o['P'][t + 1]) for o in OLD for t in range(1, len(o['P']) - 1)]
    def sample(x):
        """class at world point x (x, up, fwd) of a new face = what the OLD surface showed where the ray from the radome
        axis through x meets it: ('G',) grey Gouraud / transparent texel, ('T', t) texel, ('F', col, fl) flat colour"""
        org = np.array([0.0, -1.5, min(x[2], 112.0) - 6.0]); dv = x - org; dv /= np.linalg.norm(dv)
        best = None
        for o, a_, b_, e_ in TRI:                         # Moller-Trumbore
            e1_, e2_ = b_ - a_, e_ - a_; pv = np.cross(dv, e2_); det = np.dot(e1_, pv)
            if abs(det) < 1e-9: continue
            tv = org - a_; u_ = np.dot(tv, pv) / det
            if u_ < -1e-3 or u_ > 1 + 1e-3: continue
            qv = np.cross(tv, e1_); v_ = np.dot(dv, qv) / det
            if v_ < -1e-3 or u_ + v_ > 1 + 1e-3: continue
            t_ = np.dot(e2_, qv) / det
            if t_ > 0 and (best is None or t_ < best[0]): best = (t_, o)
        if best is None: return ('G',)                    # off the old surface (tip / edges): plain colour
        o = best[1]; hp = org + dv * best[0]; last_hit[:] = [hp]
        x = hp
        hit_fl.append(o['fl'] if o['M'] is not None else None)
        if o['M'] is not None:
            u_, v_ = np.r_[x, 1] @ o['M']; t = int(tex_src[int(np.clip(np.floor(v_), 0, tex.shape[0] - 1)), int(np.clip(np.floor(u_), 0, tex.shape[1] - 1))])
            if t == 255: return ('G',)
            return ('K',) if t in BLACK else ('T', t)
        if o['fl'] & 0x02: return ('G',)
        return ('K',) if o['col'] in BLACK else ('F', o['col'], o['fl'])
    painted = any(o['M'] is not None for o in OLD) or len(set((o['fl'], o['col']) for o in OLD)) > 1
    if painted: assert tex is not None, 'this radome is painted: give --pic'
    bary = [(i_ / 6, j_ / 6) for i_ in range(7) for j_ in range(7 - i_)]
    free = None
    if painted and tex is not None:
        tex_src = tex.copy()
        # free texels: transparent or under the old radome faces (rebuilt here), and used by no other face
        usedmask = used_fn(skip=set(flat))
        from PIL import Image as _I, ImageDraw as _D
        im_ = _I.new('L', (tex.shape[1], tex.shape[0]), 0); dr_ = _D.Draw(im_)
        for q in flat:
            fl_, n_, idx_, uvat_, e_ = face_len(c, q)
            if fl_ & 0x04:
                dr_.polygon([(c[uvat_ + 2 * t], c[uvat_ + 2 * t + 1]) if fl_ & 0x100 else struct.unpack_from('<2H', c, uvat_ + 4 * t)
                             for t in range(n_)], fill=1, outline=1)
        oldm = np.array(im_).astype(bool)
        free = ((tex == 255) | oldm) & (usedmask == 0)
    # --- black/grey paint split along the paint edge (F14J/S anti-glare panel) ---
    # A triangle that is part black, part grey is cut along the paint edge into flat black + grey Gouraud faces
    # instead of a textured face: FA's texture mapper leaves the faces' 1-pixel edges to the Gouraud underlay (grey
    # F6 colour), which showed as light crack lines all over the black paint.  The cut points are new vertices put
    # in unused slots of the radome's 82 load; on the base loop the cut moves to the nearest loop vertex (no
    # T-junction with the fuselage).
    forced = {}; newv = {}; f6new = {}
    if painted and not os.environ.get('NO_SPLIT'):
        # The paint edge as a smooth, left/right symmetric line: angle from the top round the radome axis (0, -1.5)
        # where the old black ends, per fwd station (both sides averaged, smoothed).  Old J/S: ~57 deg at the
        # windscreen (fwd 95) -> ~68 deg near the tip.
        # The paint edge as one smooth line seen from the side (like the approved F14W side line Lq): up = L(fwd),
        # black above it.  L = straight least-squares fit of where the old black ends on both sides (old J/S: a
        # stepped texture edge), so the new edge is straight and the same left and right.
        pts_ = []
        for f_ in np.arange(95, 123.5, 0.5):
            for sd in (-1, 1):
                def pt(d_):
                    r_ = sample(np.array([sd * math.sin(math.radians(d_)) * 6.5, -1.5 + math.cos(math.radians(d_)) * 6.5, f_]))[0]
                    return r_, last_hit[0]
                prev = None
                for i in range(0, 181, 2):                # coarse 2 deg, then bisect
                    k_, _ = pt(i)
                    if k_ != 'K' and prev == 'K':
                        lo_, hi_ = i - 2.0, float(i)
                        while hi_ - lo_ > 0.05:
                            m_ = (lo_ + hi_) / 2
                            if pt(m_)[0] == 'K': lo_ = m_
                            else: hi_ = m_
                        h_ = pt((lo_ + hi_) / 2)[1]
                        if h_ is not None: pts_.append((h_[2], h_[1]))      # (fwd, up)
                        break
                    prev = k_
        edge_ok = len(pts_) > 40
        if edge_ok:
            pts_ = np.array(pts_)
            # through the tip (the old black ran out to the very tip), slope by least squares
            tp_ = pos[tip]; df_ = pts_[:, 0] - tp_[1]; m_ = float(np.dot(df_, pts_[:, 1] - tp_[2]) / np.dot(df_, df_))
            Lc = np.array([m_, tp_[2] - m_ * tp_[1]])
            Lfn = lambda f_: float(np.polyval(Lc, f_))
            fval = lambda P_: Lfn(P_[2]) - P_[1]                          # < 0: black (above the line)
            stats_edge = dict(edge_line=[round(Lfn(95), 2), round(Lfn(124), 2)],
                              edge_rms=round(float(np.sqrt(np.mean((np.polyval(Lc, pts_[:, 0]) - pts_[:, 1]) ** 2))), 2))
        def vcls(k):
            if edge_ok: return 'K' if fval(xuf(k)) < 1e-6 else 'G'
            r = sample(xuf(k)); return r[0] if r[0] in 'KG' else None
        VC = {k: vcls(k) for t, n in out_tris for k in t}
        usedV = set(k for t, n in out_tris for k in t)
        spare = [k for k in sorted(V) if k not in usedV]
        cut = {}
        def mirk(k):                                     # mirror vertex (x -> -x), new cut vertices included
            p_ = tuple(int(v) for v in pos[k]); q_ = (-p_[0], p_[1], p_[2])
            if p_[0] == 0: return k
            m_ = next((k_ for k_ in usedV if tuple(int(v) for v in pos[k_]) == q_), None) or \
                 next((k_ for k_, pp in newv.items() if pp == q_), None)
            if m_ is None:
                assert spare, 'no spare vertex slot for the paint cut'
                m_ = spare.pop(0); newv[m_] = q_; pos[m_] = np.array(q_, float)
                cr, nn_ = f6new[k]; f6new[m_] = (cr, nn_ * [-1, 1, 1])
            return m_
        def cutp(a, b):
            key = frozenset((a, b))
            if key in cut: return cut[key]
            if pos[a][0] + pos[b][0] < 0:                # left side: the right side's cut, mirrored
                cut[key] = mirk(cutp(mirk(a), mirk(b))); return cut[key]
            A_, B_ = xuf(a), xuf(b)
            if edge_ok:                                  # exact crossing of the edge line (bisection)
                lo_, hi_ = 0.0, 1.0; sa = fval(A_) < 0
                for _ in range(40):
                    m_ = (lo_ + hi_) / 2
                    if (fval(A_ + (B_ - A_) * m_) < 0) == sa: lo_ = m_
                    else: hi_ = m_
                same = (lo_ + hi_) / 2
            else:
                N_ = 48; same = sum(sample(A_ + (B_ - A_) * ((i + .5) / N_))[0] == VC[a] for i in range(N_)) / N_
            # whole-unit vertex nearest the line: candidates = the endpoints, earlier cut points and integer points
            # round the exact crossing; score = angle error (deg) + 8 x distance off the edge
            P_ = A_ + (B_ - A_) * same
            ed = (B_ - A_) / np.linalg.norm(B_ - A_)
            def score(Q):
                off = np.linalg.norm((Q - A_) - np.dot(Q - A_, ed) * ed)
                return (10 * abs(fval(Q)) if edge_ok else 0) + 8 * off + (0 if edge_ok else 3 * np.linalg.norm(Q - P_))
            cands = [(score(xuf(a)), a, None), (score(xuf(b)), b, None)]
            for dx in (0, 1):
                for du in (0, 1):
                    for dfw in (0, 1):
                        Q = np.array([math.floor(P_[0]) + dx, math.floor(P_[1]) + du, math.floor(P_[2]) + dfw], float)
                        cands.append((score(Q), None, (int(Q[0]), int(Q[2]), int(Q[1]))))
            sc, k, pi_ = min(cands, key=lambda c_: c_[0])
            if os.environ.get('DUMP_CUT'): print('CUT', pos[a], pos[b], round(same, 2), k, pi_, round(sc, 2))
            if k is None:
                k = next((k_ for k_ in usedV if tuple(int(v) for v in pos[k_]) == pi_), None)
            if k is None:
                k = next((k_ for k_, p_ in newv.items() if p_ == pi_), None)
            if k is None:
                assert spare, 'no spare vertex slot for the paint cut'
                k = spare.pop(0); newv[k] = pi_; pos[k] = np.array(pi_, float)
                na_, nb_ = f6n(a), f6n(b); nn_ = na_ * (1 - same) + nb_ * same; nn_ /= np.linalg.norm(nn_)
                f6new[k] = (c[f6[a] + 3], nn_)
            cut[key] = k; return k
        split = []
        for t, n in out_tris:
            cl = [VC[k] for k in t]
            if None in cl or len(set(cl)) == 1:
                split.append((t, n, cl[0] if edge_ok else None)); continue
            A_, B_, E_ = (xuf(k) for k in t)
            if not edge_ok:
                ss = set(sample(A_ + (B_ - A_) * u_ + (E_ - A_) * v_)[0] for u_, v_ in bary)
                if not ss <= {'K', 'G'}: split.append((t, n, None)); continue      # other colours: textured as before
            i = next(i for i in range(3) if cl.count(cl[i]) == 1)
            L, B, C = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            P1, P2 = cutp(L, B), cutp(C, L)
            for st, kc in (((L, P1, P2), VC[L]), ((P1, B, C), VC[B]), ((P1, C, P2), VC[B])):
                if len(set(st)) < 3: continue
                a_, b_, e_ = (xuf(k) for k in st); nv = np.cross(b_ - a_, e_ - a_)
                if np.linalg.norm(nv) < 1e-6: continue
                split.append((st, nv / np.linalg.norm(nv), kc))
        out_tris = [(t, n) for t, n, k in split]; forced = {tuple(t): k for t, n, k in split if k}
        stats_split = dict(cut_verts=len(newv), split_faces=sum(1 for x in split if x[2]), **(stats_edge if edge_ok else {}))
    else: stats_split = {}
    body = bytearray()
    used = set(k for t, n in out_tris for k in t)
    missing = [k for k in used if k not in f6 and k not in f6new]
    assert not missing, ('vertices without F6 shade', missing)
    grey_v = set()                                       # verts of grey Gouraud faces (keep their F6 colour)
    stats = dict(flat=0, black=0, textured=0); black_uv = None; black_v = set()
    for t, n in out_tris:
        if smooth > 0:
            m = [f6n(k) for k in t]; m = [v for v in m if v is not None]
            if m:
                s_ = np.mean(m, 0); s_ /= np.linalg.norm(s_); a = math.acos(max(-1, min(1, float(np.dot(n, s_)))))
                if a > 1e-6:
                    w = min(1.0, math.radians(smooth) / a); n = n * (1 - w) + s_ * w; n /= np.linalg.norm(n)
        p0 = xuf(t[0]).astype(int)
        A_, B_, E_ = (xuf(k) for k in t)
        fl, col, uvb = grey[0], grey[1], b''; black_face = False
        if painted:
            hit_fl.clear()
            cls = {(forced[tuple(t)],)} if tuple(t) in forced else \
                set(sample(A_ + (B_ - A_) * u_ + (E_ - A_) * v_ + n * 0.0) for u_, v_ in bary)
            if cls == {('G',)}: stats['flat'] += 1
            elif cls == {('K',)}:                         # all black paint: one flat black face
                col = 160; fl = (grey[0] & ~0x22) | 0x01; stats['black'] += 1      # unlit (lit 159 reads grey on top)
            elif len(cls) == 1 and next(iter(cls))[0] == 'F':
                _, col, fl = next(iter(cls)); stats['black'] += 1
            else:
                # own planar map for this triangle, packed into free texels, baked from the old paint
                from PIL import Image as _I, ImageDraw as _D
                spot = None
                for ea, eb in ((A_, B_), (B_, E_), (E_, A_)):      # try the three edges as the u axis
                    e1 = (eb - ea) / np.linalg.norm(eb - ea); e2 = np.cross(n, e1)
                    L2 = np.array([[np.dot(X - A_, e1), np.dot(X - A_, e2)] for X in (A_, B_, E_)]) * D
                    L2 -= L2.min(0); L2 += 2.0
                    w_, h_ = (np.ceil(L2.max(0)) + 3).astype(int)
                    im_ = _I.new('L', (int(w_), int(h_)), 0)
                    _D.Draw(im_).polygon([tuple(x) for x in np.round(L2)], fill=1, outline=1)
                    need_ = np.array(im_).astype(bool)
                    nd = need_.copy()                     # + two texels of margin (FA's mapper reads past the edge)
                    for du in (-2, -1, 0, 1, 2):
                        for dv in (-2, -1, 0, 1, 2): nd |= np.roll(np.roll(need_, du, 1), dv, 0)
                    for v0 in range(0, free.shape[0] - h_):
                        for u0 in range(0, free.shape[1] - w_):
                            if (free[v0:v0 + h_, u0:u0 + w_] | ~nd).all(): spot = (u0, v0); break
                        if spot: break
                    if spot: break
                assert spot, ("no free PIC room for a painted radome face", int(w_), int(h_), int(free.sum()), stats)
                u0, v0 = spot; free[v0:v0 + h_, u0:u0 + w_] &= ~nd
                UV = np.round(L2 + [u0, v0]).astype(int)
                # bake: every texel of the box, world point by the inverse affine map (texel centre)
                Mi, *_ = np.linalg.lstsq(np.c_[UV, np.ones(3)], np.array([A_, B_, E_]), rcond=None)
                for vv in range(v0, v0 + h_):
                    for uu in range(u0, u0 + w_):
                        if not nd[vv - v0, uu - u0]: continue
                        X = np.array([uu + .5, vv + .5, 1.0]) @ Mi
                        # clamp to the triangle (margin texels repeat the edge: no grey cracks along face edges)
                        T_ = np.array([A_, B_, E_]); Bm = np.linalg.lstsq(np.vstack([T_.T, np.ones(3)]), np.r_[X, 1], rcond=None)[0]
                        Bm = np.clip(Bm, 0, None); Bm /= Bm.sum(); X = Bm @ T_
                        k_ = sample(X)
                        tex[vv, uu] = {'G': 255, 'K': 160}.get(k_[0], k_[1] if len(k_) > 1 else 255)
                tf = Counter(f_ for f_ in hit_fl if f_ is not None)     # the paint's own flags (F14W black 0x7DE, band 0x7FE)
                fl = (tf.most_common(1)[0][0] if tf else (texfl or 0x7fe)) | 0x104; col = grey[1]
                inner = [int(tex[vv, uu]) for vv in range(v0, v0 + h_) for uu in range(u0, u0 + w_) if need_[vv - v0, uu - u0]]
                if sum(t_ != 255 for t_ in inner) < ISLAND * len(inner):
                    # only a speck of paint (stray bits of the old nose paint near the tip): plain colour face
                    fl, col, uvb = grey[0], grey[1], b''; stats['flat'] += 1; stats['specks'] = stats.get('specks', 0) + 1
                    body += b'\xfc' + struct.pack('<HH', fl, col) + struct.pack('<3h', *[int(round(v * 32767)) for v in n])
                    body += struct.pack('<3b', *p0) + bytes([3]) + struct.pack('<3H', *t)
                    continue
                baked = set(int(tex[vv, uu]) for vv in range(v0, v0 + h_) for uu in range(u0, u0 + w_) if nd[vv - v0, uu - u0])
                if baked - {255} and baked - {255} <= BLACK: fl &= ~0x20      # black paint only: no lighting (0x7DE rule)
                black_face = all(t_ in BLACK for t_ in inner)
                if UV.max() <= 255: uvb = bytes(int(v) for v in UV.flatten())
                else: fl &= ~0x100; uvb = struct.pack('<6H', *[int(v) for v in UV.flatten()])     # u16 UVs below row 255
                stats['textured'] += 1
        elif not painted:
            stats['flat'] += 1
        if fl & 0x02 and not uvb: grey_v.update(t)
        if painted and (col == 160 or (uvb and black_face)): black_v.update(t)
        elif painted: grey_v.update(t)              # anything showing grey/colour keeps the grey shade
        body += b'\xfc' + struct.pack('<HH', fl, col) + struct.pack('<3h', *[int(round(v * 32767)) for v in n])
        if fl & 0x200: body += struct.pack('<3b', *p0)
        else: body += struct.pack('<3h', *p0)
        body += bytes([3]) + struct.pack('<3H', *t) + uvb
    if not drop_decals:
        for q in texd: body += c[q:face_len(c, q)[4]]
    # F6 shades first.  A vertex that no grey face uses (inside the black anti-glare paint) gets F6 colour 160:
    # the textured faces' Gouraud underlay is then black there, so the 1-pixel edge it shows past the texture
    # mapper is black instead of a grey crack line (F14J/S).
    f6b = bytearray()
    for q in items:
        if ops[q] == 'F6':
            k = struct.unpack_from('<H', c, q + 1)[0]
            if k in used:
                r = bytearray(c[q:q + 7])
                if painted and k not in grey_v and black_v and k in black_v: r[3] = 160
                f6b += r
    for k, (colb, nn_) in f6new.items():
        f6b += b'\xf6' + struct.pack('<H', k) + bytes([160 if (k in black_v and k not in grey_v) else colb]) + \
               struct.pack('<3b', *[int(round(v * 127)) for v in nn_])
    body = f6b + body
    # write back into the old segments in order, chained with 38 jumps, 1E padding
    pieces = []; k_ = 0
    while k_ < len(body):                                # split body back into its records
        op = body[k_]
        ln = 7 if op == 0xF6 else face_len(body, k_)[4] - k_
        pieces.append(bytes(body[k_:k_ + ln])); k_ += ln
    out = bytearray(d); ro = code['ro']
    for k, p_ in newv.items(): out[ro + p82 + 6 + 6 * (k - 500):ro + p82 + 12 + 6 * (k - 500)] = struct.pack('<3h', *p_)
    pi = 0
    for si, (a0, a1) in enumerate(segs):
        last = si == len(segs) - 1
        blob = bytearray()
        while pi < len(pieces) and len(blob) + len(pieces[pi]) + (2 if last else 3) <= a1 - a0:
            blob += pieces[pi]; pi += 1
        if last:
            assert pi == len(pieces), 'radome does not fit in the old block'
            blob += b'\x00\x00'
        else:
            nxt0 = segs[si + 1][0]; rel = nxt0 - (a0 + len(blob) + 3); assert -32768 <= rel <= 32767
            blob += b'\x38' + struct.pack('<h', rel)
        out[ro + a0:ro + a1] = bytes(blob) + b'\x1e' * (a1 - a0 - len(blob))
    room = sum(a1 - a0 for a0, a1 in segs)
    stats.update(old_faces=len(flat), new_faces=len(out_tris), loop=len(loop), rings=[len(r) for r in ringsv],
                 bytes=len(body), room=room, **stats_split)
    return bytes(out), stats


def uv_used(sh_path, shape, skip=()):
    """PIC texels any face of the SH samples (SHCore face list via sh_uv_list.cjs, all LODs, gear up/down) + the
    afterburner flame frames (faces at the CODE offsets in skip are left out: the old radome, rebuilt here) (sh_ab_flame F14 SLOTS, 41x61 each), with one texel of margin"""
    import json, subprocess
    from PIL import Image, ImageDraw
    polys = json.loads(subprocess.check_output(['node', os.path.join(HERE, 'sh_uv_list.cjs'), sh_path]))
    im = Image.new('L', (shape[1], shape[0]), 0); dr = ImageDraw.Draw(im)
    for o, P in polys:
        if o not in skip: dr.polygon([tuple(x) for x in P], fill=1, outline=1)
    for u, v in ((184, 0), (178, 354), (178, 415)): dr.rectangle([u - 1, v - 1, u + 42, v + 62], fill=1)
    m = np.array(im); m2 = m.copy()
    for du in (-1, 0, 1):
        for dv in (-1, 0, 1): m2 |= np.roll(np.roll(m, du, 1), dv, 0)
    return m2


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--rings', default='104-105,113-115'); ap.add_argument('--smooth', type=float, default=0.0)
    ap.add_argument('--drop-decals', action='store_true', help='leave out the grey gun-vent decal on the left radome side (FIR/FBC: it shows grey on a coloured nose)')
    ap.add_argument('--pic', help='the SH texture (needed for painted radomes: liveries)')
    ap.add_argument('--pic-out', help='where to write the PIC with the baked radome paint')
    a = ap.parse_args()
    rings = tuple(tuple(map(int, r.split('-'))) for r in a.rings.split(','))
    d = open(a.src, 'rb').read()
    tex = used = None
    if a.pic:
        from f18m import pic_load, pic_save
        pb, offs, tex = pic_load(a.pic); tex0 = tex.copy()
        used = lambda skip: uv_used(a.src, tex.shape, skip)
    for D in ([float(os.environ['RADOME_D'])] if os.environ.get('RADOME_D') else [4.0, 3.5, 3.0, 2.5]):
        tex_try = tex.copy() if tex is not None else None
        try:
            out, st = build(d, rings, a.smooth, tex_try, used, a.drop_decals, D)
        except AssertionError as e:
            if 'no free PIC room' not in str(e): raise
            print('D', D, ': no PIC room, trying smaller'); continue
        tex = tex_try; st['D'] = D; break
    open(a.dst, 'wb').write(out); print('wrote', a.dst, len(out), st)
    if a.pic and st.get('textured'):
        assert a.pic_out, 'paint baked: give --pic-out'
        pic_save(pb, offs, tex, a.pic_out); print('wrote', a.pic_out, int((tex != tex0).sum()), 'texels changed')
