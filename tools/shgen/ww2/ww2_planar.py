"""WWII planar skin ("貼圖重製", skill/FA_skin_retexture.MD) shared by the painter-tree builders.  Generalised from
tools/shgen/a6m/zero_paint.py (ZERO21_2/_3/_5); zero_paint now uses it and its output is byte-identical.

Every skin face gets a planar UV in one of the blocks appended under the stock PIC:
  top / bottom (x, fwd)   faces whose normal is mostly up / down
  side         (fwd, up)  mostly sideways (both sides share it: symmetric paint)
  front        (x, up)    mostly fore / aft;  nose: the fore / aft faces ahead of `nose_fwd` (cowling)
at D texels per unit.  `sc` draws plain blocks smaller (ZERO21_5: front D/2, nose D/4) so the PIC stays <= 1024 rows
(FA.EXE row-pointer table 0x55C070 has 1024 entries: ZERO21_3's 1043 rows crashed FA when the gear came down).

    PL = Planar(D=2.0, X=(-60, 60), F=(-56, 40), Z=(-18, 18), sc=dict(front=0.5, nose=0.25), nose_fwd=18)
    R = PL.regions(stock_rows)            # row offsets of the blocks
    PL.retexture(faces, R, stats, skin_cols=(148, 101, 157))      # faces: f.P() points, f.rec with col/fl/uv/aff
    px = PL.paint(px, R, colour)          # colour(kind, x, fw, z) -> palette index, called texel by texel
                                          # (top/bottom: z None, side: x None, front/nose: fw None)
Units are SH units, x right, fwd forward, up up (f6geom mesh convention)."""
import copy
import numpy as np

MAX_ROWS = 1024


class Planar:
    def __init__(s, D, X, F, Z, sc=None, nose_fwd=None, side_rule=None, check=True, max_rows=MAX_ROWS):
        s.D = D; s.X0, s.X1 = X; s.F0, s.F1 = F; s.Z0, s.Z1 = Z
        s.W = int((s.X1 - s.X0) * D); s.HT = int((s.F1 - s.F0) * D); s.HS = int((s.Z1 - s.Z0) * D)
        s.SC = dict(sc or {}); s.nose_fwd = nose_fwd; s.side_rule = side_rule; s.check = check; s.max_rows = max_rows

    def hb(s, kind): return int(round(s.HS * s.SC.get(kind, 1.0)))

    def regions(s, base):
        """row offsets of the blocks under the stock PIC (base rows); asserts the PIC stays <= max_rows"""
        R = dict(top=base, bottom=base + s.HT, side=base + 2 * s.HT, front=base + 2 * s.HT + s.HS)
        R['nose'] = R['front'] + s.hb('front'); R['end'] = R['nose'] + s.hb('nose')
        if s.check: assert R['end'] <= s.max_rows, R
        return R

    def affine(s, kind, R):
        """4x2 matrix: [x, fwd, up, 1] @ A -> (u, v)"""
        D = s.D; A = np.zeros((4, 2))
        if kind in ('top', 'bottom'):
            A[0, 0] = D; A[3, 0] = -s.X0 * D
            A[1, 1] = -D; A[3, 1] = s.F1 * D + R[kind]
        elif kind == 'side':
            A[1, 0] = -D; A[3, 0] = s.F1 * D
            A[2, 1] = -D; A[3, 1] = s.Z1 * D + R['side']
        else:
            d = D * s.SC.get(kind, 1.0)
            A[0, 0] = d; A[3, 0] = -s.X0 * d
            A[2, 1] = -d; A[3, 1] = s.Z1 * d + R[kind]
        return A

    def kind_of(s, P):
        """block for a polygon P (N x 3 mesh points, f6geom winding).  side_rule(P, n, a) may force a block first
        (ZERO21: rear-fuselage faces that are only partly sideways use the side block so the roundel stays whole)."""
        n = np.zeros(3)
        for k in range(len(P)): n -= np.cross(P[k], P[(k + 1) % len(P)])      # outward normal (f6geom.orient)
        L = np.linalg.norm(n)
        if L < 1e-9: return 'top'
        n /= L; a = np.abs(n)
        if s.side_rule is not None:
            k = s.side_rule(P, n, a)
            if k: return k
        if a[2] >= a[0] and a[2] >= a[1]: return 'top' if n[2] > 0 else 'bottom'
        if a[0] >= a[1]: return 'side'
        if s.nose_fwd is None: return 'front'
        return 'nose' if P[:, 1].mean() > s.nose_fwd else 'front'

    def retexture(s, faces, R, stats, skin_cols, newcol=148):
        """give every skin face a new record with the planar UV map (cond / normal kept); textured, flat-lit like
        the stock skin, never transparent.  Cockpit / glass / pilot / gear / engine faces (other colours) are left."""
        for f in faces:
            r = f.rec
            if r.col not in skin_cols: continue
            k = s.kind_of(f.P())
            r2 = copy.copy(r)
            r2.uv = None; r2.aff = s.affine(k, R)
            r2.col = newcol
            r2.fl = (r.fl | 0x8C) & ~0x10
            f.rec = r2
            stats[k] = stats.get(k, 0) + 1

    def world(s, kind, u, v):
        """texel centre (u, v inside the block) -> (x, fw, z) with None for the axis the block doesn't have"""
        D = s.D * s.SC.get(kind, 1.0)
        if kind in ('top', 'bottom'): return s.X0 + (u + 0.5) / D, s.F1 - (v + 0.5) / D, None
        if kind == 'side': return None, s.F1 - (u + 0.5) / D, s.Z1 - (v + 0.5) / D
        return s.X0 + (u + 0.5) / D, None, s.Z1 - (v + 0.5) / D

    def paint(s, px, R, colour, kinds=('top', 'bottom', 'side', 'front', 'nose')):
        """paint the blocks texel by texel (rows in order, u inner) with colour(kind, x, fw, z)."""
        h = R['end']
        if px.shape[0] < h: px = np.vstack([px, np.full((h - px.shape[0], px.shape[1]), 255, np.uint8)])
        for kind in kinds:
            if kind in ('top', 'bottom'): nv, nu = s.HT, s.W
            elif kind == 'side': nv, nu = s.HS, int((s.F1 - s.F0) * s.D)
            else: nv, nu = s.hb(kind), int(round(s.W * s.SC.get(kind, 1.0)))
            for v in range(nv):
                for u in range(nu):
                    px[R[kind] + v, u] = colour(kind, *s.world(kind, u, v))
        return px
