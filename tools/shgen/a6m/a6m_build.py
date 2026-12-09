#!/usr/bin/env python3
"""A6M2b Zero Model 21 (A6M2B.SH): the F6F build (tools/shgen/f6f/f6f_build.py, F6F_15 lessons) adapted to the Zero.
Input = the KIN.SH overlay morph (base pipeline in this folder). Zero changes: only the wingtips fold (roll 90 deg up
about the hinge at |x| = 54), new rounded tip panels (added faces), main gear retracts inward (C4 roll), 3-blade
aluminium prop with red tip bands, no stores, no moving ailerons, half-chord flaps.

Original F6F notes follow.
F6F_4: F6F_3.SH (Kuoyi's hand-tuned Hellcat) rebuilt with moving parts (thread "F-6F Hellcat", 2026-12-05).

The faces of F6F_3's main LOD are taken as they are (flags, colours, UVs, E0 insignia, state faces of the flaps,
rudder, hook and gear doors) and drawn again from a new painter tree (glb2sh/bsp.py, like the U-2 / Bf 109
generators), with C4 parts for what moves:
  * propeller: 3 real blades (C4 roll) shown below 2.5 rev/s, the stock blur discs above (rotor_stop.py logic:
    power = thrust obj+0x1EE >= 3 % and HP > 0, or airborne; spin up 8 s, down 15 s)
  * main gear: 3D strut + tyre + spinning textured hubs (F-14 spin x86), retracts aft with _PLgearPos; tail wheel too
  * stores at Kuoyi's F6F.PT hardpoints: hp2 centre (F250.GAS tank), hp3 +-40 (MK-82), hp4 +-28 (MK-83 = BMP2.JT);
    kind from the loaded weapon (station record, f18_stores.py method)
  * outer wings fold back when parked (Sto-Wing): one C4 per side at the hinge (x = +-HX), heading + pitch
    (FA order validated: pitch first, then heading) driven by a fold timer (f18_wing_fold.py rules)
  * ailerons (C4 inside the wing part) and elevators (one C4 part): player stick, AI bank rate / G (F-22 method)
Usage: f6f_build.py F6F_3.SH _F6F.PIC OUTDIR NAME
"""
import os, sys, struct, math
HERE = os.path.dirname(os.path.abspath(__file__))
SHGEN = '/home/user/FAoutput/tools/shgen'
for p in (SHGEN, SHGEN + '/glb2sh', SHGEN + '/shuttle', SHGEN + '/u2', HERE, '/home/user/FAoutput/tools/shgen/a6m'):
    sys.path.insert(0, p)
import numpy as np
import bsp
from bsp import Face, Obj
from shasm import Asm
import u2_core as core
import hdr
from sh_inspect import load as sload, thunks
from f18g_growler import grow_vas
from sh_subdivide import pe_sections
import extract
from f6geom import Rec, Space, F, clip, move
import sh_crashfix as crashfix
CRASHFIX = os.environ.get("A6M_CRASHFIX", "0") == "1"   # Kuoyi rule 2026-11-30: twisted-face fix only when asked (F6F had it on request)
STATS = {'split': 0}
import keystone
KS = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
bsp.EPS = 0.35

# ------------------------------------------------------------------ design numbers (SH units, 10 per metre)
HX = 54                      # wing fold hinge |x|
HINGE = (54, 9, 2)           # (x, fwd, up) of the right hinge (left mirrored)
OVERLAP = 1                  # outer panel starts this far inboard (FA places C4 parts to whole units)
FOLD_HDG = 0.0              # folded: span swung back 82 deg ...
FOLD_PITCH = 0.0
FOLD_ROLL = float(os.environ.get("A6M_FROLL", 90.0))   # Zero: tip panel folds straight up (right +roll, left -roll)           # ... and the chord turned 75 deg leading edge down (upper surface outboard)
AIL = (int(os.environ.get("F6F_A0", 15)), int(os.environ.get("F6F_A1", 22)))               # aileron span |x| (F6F_9: inner fixed section only, Kuoyi; was 38..58 on the folding panel)
AIL_HINGE = ((AIL[0], -3.6 + (AIL[0] - 13) * 0.11), (AIL[1], -3.6 + (AIL[1] - 13) * 0.11))  # (|x|, fwd) hinge line ends (was (38,1.1)-(58,3.5))
AIL_MAX = 20.0               # deg
ELEV_HINGE = -41             # fwd of the elevator hinge line
ELEV_X0 = 3                  # elevators start at |x| = 3 (rudder between)
ELEV_UP, ELEV_DN = 25.0, 15.0
PARK_DEG = 11                # PT PLANE[65] parked pitch
MAIN_BOTTOM = -16.7          # main tyre bottom (F6F_3 gear)
HUB = (0, 34, 2)             # propeller hub (x, fwd, up)
PROP_R = 14.5
PROP_PLANE = 33              # prop drawn outside the tree on this fwd plane (cowl lip 30.6, disc 34)
MAIN_PIVOT = (18, 17, -4)    # gear C4 (x, fwd, up), F6F_3 values
TAIL_ATT = (0, -48, 1)      # tail wheel strut top
PIC_MAIN_HUB = (224, 0, 32)
PIC_TAIL_HUB = None          # set after the free-space search

def deg(a): return int(round(a * 65536 / 360))

# rest height: FA puts the origin -bbox ymin above the ground and pitches the model PARK_DEG about it
cs, sn = math.cos(math.radians(PARK_DEG)), math.sin(math.radians(PARK_DEG))
YMIN = math.floor(MAIN_BOTTOM * cs + MAIN_PIVOT[1] * sn + 0.5)     # main contact after the pitch
def body_up_of_ground(fwd): return (YMIN - fwd * sn) / cs              # ground line in body frame when parked
TAIL_BOTTOM = body_up_of_ground(TAIL_ATT[1] - 1.5)

# ------------------------------------------------------------------ helpers
def rec_of(F_, c, cond=None):
    fl, col = F_['fl'], F_['col']
    uv = None
    if fl & 4:
        q = F_['uvAt']; k = F_['k']
        uv = [(c[q + 2 * i], c[q + 2 * i + 1]) if F_['uv8'] else struct.unpack_from('<HH', c, q + 4 * i) for i in range(k)]
    return Rec(fl, col, None, F_['e0'], cond), uv


# ZERO21 (Kuoyi 2026-12-09): his hand edits in A6M2B_2.SH (main buffer, mesh x, fwd, up). His extra triangle at
# (6,-10,-2)/(6,-7,-2)/(6,-9,-2) is not added: after the (7,-7,-2) -> (6,-7,-2) move its three corners are collinear
# (zero area) and the move alone closes that crack.
EDITS = {(0, 9, 13): (0, 9, 12), (0, -7, 12): (0, -7, 11), (7, -7, -2): (6, -7, -2), (0, -14, 6): (0, -14, 9),
         (5, -6, 6): (3, -6, 6), (-5, -6, 6): (-3, -6, 6)}


def load_faces(path):
    faces, f6, bufs = extract.run(path)
    d = open(path, 'rb').read(); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); c = d[code['ro']:code['ro'] + code['vs']]
    M = Space('main'); out = dict(static=[], prop={0: [], 1: []}, gearc4=[], tailw=[])
    hook0 = []
    for p, F_ in sorted(faces.items()):
        ctx = F_['ctx']
        if F_['e0'] is not None: continue        # Zero: KIN's wing insignia slots (FA country roundel) dropped; hinomaru is painted
        rec, uv = rec_of(F_, c)
        ids = []
        F_['P'] = [EDITS.get(tuple(P), tuple(P)) for P in F_['P']]
        for slot, P in zip(F_['idx'], F_['P']):
            sf = f6.get(slot) if slot < 233 else None
            n = None; col = F_['col'] or 150
            if sf: col = sf[0]; n = np.array([sf[1][0], sf[1][2], sf[1][1]], float) / 127.0   # F6 (x, up, fwd) -> mesh
            ids.append(M.add(P, n, col, key=(slot, tuple(P))))
        if uv:
            rec.uv = dict(zip(ids, uv)); rec.fit(F_['P'], uv)
        f = F(M, ids, rec)
        if not ctx: out['static'].append(f); continue
        c0 = ctx[0]
        if c0.startswith('anim'):
            out['prop'][0 if ctx[-1] == 'anim0' else 1].append(f)
            continue
        if len(ctx) == 2 and ctx[1].startswith('c4@'): out['gearc4'].append(f); continue
        var, imm = c0.split('='); imm = int(imm)
        if var == 'hook' and imm == 1: continue              # lowered hook redrawn from the stowed one (hook_down)
        if var == 'hook' and imm == 0: hook0.append(F_)
        if var == 'gearDown' and max(abs(P[0]) for P in F_['P']) <= 1: out['tailw'].append(f); continue
        rec.cond = (var, imm); out['static'].append(f)
    out['static'] += hook_down(M, hook0, c)
    return M, out, c


HOOK_HINGE = (-44.0, -0.5)   # (fwd, up) front end of the stowed hook (A6M2B base)
HOOK_DEG = 20.0              # Kuoyi 2026-12-06: lowered 20 deg (F6F_3 had ~50)


def hook_down(M, hook0, c):
    """lowered hook = the stowed hook faces turned HOOK_DEG down about the hinge, then cut 0.5 above the parked
    ground line so the tail wheel, not the hook, stays on the deck"""
    a = math.radians(HOOK_DEG); hf, hu = HOOK_HINGE; out = []
    for F_ in hook0:
        rec, uv = rec_of(F_, c, ('hook', 1))
        P = []
        for x, fw, up in F_['P']:
            df, du = fw - hf, up - hu                     # aft = -fwd; turning the tip down
            P.append((x, hf + df * math.cos(a) - du * math.sin(a), hu + df * math.sin(a) + du * math.cos(a)))
        ids = [M.add(p, None, F_['col'] or 150, key=('hookdn', tuple(np.round(p, 3)))) for p in P]
        if uv: rec.uv = dict(zip(ids, uv)); rec.fit(P, uv)
        f = F(M, ids, rec)
        # ground line in the body frame (parked pitch): up = (YMIN - fwd sn) / cs  ->  n . p >= d keeps the part above
        n = np.array([0.0, sn, cs]); n /= np.linalg.norm(n); d = (YMIN + 0.5) / math.hypot(sn, cs)
        keep, cut = clip(f, n, d)
        if keep is not None: out.append(keep)
        print('hook face', np.round(P, 1).tolist(), 'cut' if cut is not None else '')
    return out


# ------------------------------------------------------------------ partition: body / wing panels / ailerons / elevators
def ail_plane(sx):
    """plane through the aileron hinge line, vertical; front side = toward the leading edge"""
    (x0, f0), (x1, f1) = AIL_HINGE
    t = np.array([x1 - x0, f1 - f0, 0.0]) * [sx, 1, 1]
    n = np.cross(t, [0, 0, 1.0]); n /= np.linalg.norm(n)
    p = np.array([sx * x0, f0, 0.0])
    if n[1] < 0: n = -n
    return n, float(n @ p)


NOAIL = os.environ.get('F6F_NOAIL', '1') == '1'          # F6F_15 (Kuoyi): no moving ailerons (their cuts left cracks)
FLAP_HALF = os.environ.get('F6F_FLAPHALF', '1') == '1'   # F6F_15 (Kuoyi): flap chord halved (along the fuselage axis)
FLAP_DEG = float(os.environ.get('F6F_FLAPDEG', '40'))


def _rodrigues(v, a, k, th):
    v = np.array(v, float) - a; c, s_ = math.cos(th), math.sin(th)
    return a + v * c + np.cross(k, v) * s_ + k * (k @ v) * (1 - c)


def half_flaps(body):
    """F6F_15: stock inner flap (body part |x| 8..HX) cut at half chord.  Front half = fixed wing (always drawn),
    rear half = the raised flap (cond 0); lowered flap (cond -1) = the rear half turned FLAP_DEG down about the
    upper-surface cut line, plus filler faces from the lower-surface cut line to the turned flap (no slot, no crack)
    and end caps.  Stock lowered faces dropped."""
    import copy
    out, flap = [], {}
    for f in body:
        cd = getattr(f.rec, 'cond', None)
        if cd and cd[0] in ('rflap', 'lflap'): flap.setdefault(cd[0], []).append(f)
        else: out.append(f)
    for var, fl in flap.items():
        raised = [f for f in fl if f.rec.cond[1] == 0]
        sx = 1 if var == 'rflap' else -1
        # hinge (front) and trailing edge of the raised flap, per end x (|x| 8 and HX)
        P = np.concatenate([f.P() for f in raised]); xa, xb = np.abs(P[:, 0]).min(), np.abs(P[:, 0]).max()
        def ends(xv):
            Q = P[np.abs(np.abs(P[:, 0]) - xv) < 0.6]
            return Q[:, 1].max(), Q[:, 1].min()
        (h0, t0), (h1, t1) = ends(xa), ends(xb)
        m0, m1 = (h0 + t0) / 2, (h1 + t1) / 2
        a2 = np.array([sx * xa, m0, 0.0]); b2 = np.array([sx * xb, m1, 0.0])
        tdir = b2 - a2; n = np.cross([0, 0, 1.0], tdir); n /= np.linalg.norm(n)
        if n[1] < 0: n = -n                                   # n points forward
        d = float(n @ a2)
        rear = []
        for f in raised:
            fr, bk = clip(f, n, d)
            if fr is not None:
                fr = F(fr.sp, fr.ids, copy.copy(fr.rec)); fr.rec.cond = None; out.append(fr)
            if bk is not None:
                bk = F(bk.sp, bk.ids, copy.copy(bk.rec)); out.append(bk); rear.append(bk)
        # cut line vertices: on the plane; upper = higher up at each end
        sp = rear[0].sp
        cut = sorted({i for f in rear for i in f.ids if abs(np.array(sp.V[i]) @ n - d) < 1e-3}, key=lambda i: sp.V[i][0])
        C = np.array([sp.V[i] for i in cut])
        def at_end(xv):
            idx = [i for i in cut if abs(abs(sp.V[i][0]) - xv) < 0.6]
            idx.sort(key=lambda i: sp.V[i][2]); return idx[-1], idx[0]      # (upper, lower)
        (u0, l0), (u1, l1) = at_end(xa), at_end(xb)
        A = np.array(sp.V[u0]); k = np.array(sp.V[u1]) - A; k /= np.linalg.norm(k)
        # sign: TE must go down
        th = math.radians(FLAP_DEG)
        te = P[np.argmin(P[:, 1])]
        if _rodrigues(te, A, k, th)[2] > _rodrigues(te, A, k, -th)[2]: th = -th
        km = {}
        def rv(i):
            if i not in km:
                p = np.array(sp.V[i])
                if np.linalg.norm(np.cross(p - A, k)) < 1e-6: km[i] = i
                else:
                    nn = sp.N[i]; nn = None if nn is None else _rodrigues(nn, np.zeros(3), k, th)
                    km[i] = sp.add(_rodrigues(p, A, k, th), nn, sp.C[i])
            return km[i]
        for f in rear:
            r = copy.copy(f.rec); r.cond = (var, -1)
            if f.rec.fl & 4: r.uv = {rv(i): f.rec.uv_at(i, sp.V[i]) for i in f.ids}
            out.append(F(sp, [rv(i) for i in f.ids], r))
        # filler (lower cut line -> turned lower cut line) and end caps, two-sided, flap colour
        base = rear[0].rec
        def solid(ids, col):
            r = Rec(FLAT, col); r.cond = (var, -1); return F(sp, ids, r)
        def area(ids):
            Q = np.array([sp.V[i] for i in ids]); return np.linalg.norm(np.cross(Q[1] - Q[0], Q[2] - Q[0])) / 2
        for ids in ([l0, l1, rv(l1)], [l0, rv(l1), rv(l0)]):
            if len(set(ids)) == 3 and area(ids) > 0.05: out.append(solid(ids, base.col)); out.append(solid(ids[::-1], base.col))
        for (u, l) in ((u0, l0), (u1, l1)):
            ids = [u, l, rv(l)]
            if len(set(ids)) == 3 and area(ids) > 0.05: out.append(solid(ids, 157)); out.append(solid(ids[::-1], 157))
        print('flap', var, 'x', round(xa, 1), round(xb, 1), 'hinge', round(h0, 1), round(h1, 1), 'TE', round(t0, 1), round(t1, 1),
              'cut', round(m0, 1), round(m1, 1), 'rear faces', len(rear))
    return out


TIP_X = 59.6                 # wing span 12.0 m (3-view)
TIP_FWD = 10.0               # fwd of the rounded tip's outermost point


def tip_panel(sp, sx):
    """Zero folding wingtip (added faces): flat two-sided plate continuing the stock wing's thin tip edge at
    |x| = HX (fwd 4..15, up 2) with the 5-deg dihedral, outline = straight LE / TE run into a half ellipse
    (3-view: tip at |x| 59.6, fwd 10). Starts OVERLAP inboard (FA places C4 parts to whole units)."""
    x0 = HX - OVERLAP
    le0, te0 = 14.8 + 0.098 * OVERLAP, 4.0 - 0.19 * OVERLAP     # stock LE / TE lines extended to x0
    le1, te1 = 14.3, 4.9                                         # at the hinge-side end of the ellipse (x = HX + 0.5)
    xe = HX + 0.5; a = TIP_X - xe
    pts = [(x0, te0), (x0, le0), (xe, le1)]
    for k in range(1, 8):
        t = k / 8 * math.pi
        cx = xe + a * math.sin(t)
        c = (le1 + te1) / 2 + (TIP_FWD - (le1 + te1) / 2) * math.sin(t)
        half = (le1 - te1) / 2 * math.cos(t)
        pts.append((cx, c + half))
    pts.append((xe, te1))
    P = [(sx * x, f, 2.0 + 0.1 * (x - HX)) for x, f in pts]
    up = np.array([-0.1 * sx, 0, 1.0])
    out = poly(sp, P, SILVER, up) + poly(sp, P, SILVER, -up)
    return out


# ZERO21 horizontal tail (Kuoyi 2026-12-09: the stock KIN stab was a pointed triangle whose root stopped short of the
# fuselage). Planform traced on his 3-view (top view, 2.87 px / unit): LE (3.8,-30.0)-(20.6,-35.6), rounded tip with
# its widest point x 23.1 at fwd -39.3, TE (19.9,-42.2)-(4.5,-44.0), hinge -40.6. Whole units (FA vertex grid), strictly
# convex outline (collinear corners are crash suspects). The root starts at x = 0 so the two halves form one plate
# through the tail cone (half width 2..2.6 there), i.e. the stab always meets the fuselage.
STAB_OUT = [(0, -29), (20, -35), (22, -36), (23, -37), (23, -40), (21, -42), (0, -44)]
STAB_Z = (2, 3)                 # bottom / top of the even-thickness slab (stock hinge level 3)


def is_stock_stab(f):
    P = f.P()
    return P[:, 1].max() <= -26 and np.abs(P[:, 0]).max() >= 3.5 and P[:, 2].min() >= 1 and P[:, 2].max() <= 5


def stab_slab(sp, sx):
    """one half of the tailplane: top + bottom plates and the edge band all round except the root (x = 0)"""
    z0, z1 = STAB_Z; out = []
    O = [(sx * x, f) for x, f in STAB_OUT]
    out += poly(sp, [(x, f, z1) for x, f in O], SILVER, (0, 0, 1.0))
    out += poly(sp, [(x, f, z0) for x, f in O], SILVER, (0, 0, -1.0))
    c = np.mean(np.array(O, float), 0)
    for k in range(len(O) - 1):          # last edge = root (back to (0,-29)) stays open inside the fuselage
        (xa, fa), (xb, fb) = O[k], O[k + 1]
        if xa == 0 and xb == 0: continue
        n = np.array([fb - fa, -(xb - xa), 0.0]) * (-sx)
        mid = np.array([(xa + xb) / 2, (fa + fb) / 2]); 
        if np.dot(n[:2], mid - c) < 0: n = -n
        out += poly(sp, [(xa, fa, z0), (xb, fb, z0), (xb, fb, z1), (xa, fa, z1)], SILVER, n)
    return out


# ZERO21: hand patches for openings the hole finder showed (right side, mirrored for the left; outward normal; drawn
# as triangle fans because some corners are collinear). Wing-root front below the belly line: the root of the wing's
# lower skin (x 5, fwd 15..20, z -6..-4) never met the belly edge (6,3,-4)-(5,21,-3) -> sky seen through the body.
# tried (5,15,-3)/(5,15,-5)/(5,18,-6)/(5,19,-5)/(6,20,-4)/(5,21,-3) +x: no gain (+3.5 KB of tree splits), left out
PATCHES = []


# ZERO21_2 (Kuoyi: "wing not joined to the fuselage"): the open-edge loop at the wing-root front, between the wing's
# upper root edge (6,14,-1)..(6,20,-4) and the belly edge (2,15,-5)..(6,20,-4) (the two chains run the same way, so
# one of the stock faces there faces inward): closed with a two-sided triangle fan from an inner point.
ROOT_LOOP = [(6, 14, -1), (6, 17, -2), (6, 18, -2), (6, 20, -4), (5, 19, -5), (3, 18, -6), (2, 15, -5)]
ROOT_C = (4, 17, -4)


def root_fill(sp):
    out = []
    for sx in (1, -1):
        L = [(sx * x, f, z) for x, f, z in ROOT_LOOP]; c = (sx * ROOT_C[0], ROOT_C[1], ROOT_C[2])
        for k in range(len(L)):
            a, b = L[k], L[(k + 1) % len(L)]
            P = np.array([c, a, b], float)
            if np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) < 1e-6: continue
            out += poly(sp, [c, a, b], SILVER, two=True)
    out += poly(sp, [(-3, 15, -4), (-1, 13, -6), (-2, 15, -5)], SILVER, two=True)   # belly slit (left only in the mesh)
    return out


def patch_faces(sp):
    out = []
    for pts, n in PATCHES:
        for sx in (1, -1):
            P = [(sx * x, f, z) for x, f, z in pts]; nn = (sx * n[0], n[1], n[2])
            for k in range(1, len(P) - 1): out += poly(sp, [P[0], P[k], P[k + 1]], SILVER, nn)
    return out


def fan_concave(faces):
    """A6M2B: the KIN -> Zero morph leaves a few non-planar quads that round to concave polygons (FA filler crash,
    F6F_9 lesson): split those into triangle fans (same rec, same UVs, same stored normal)."""
    out, n = [], 0
    for f in faces:
        P = np.round(f.P())
        if len(P) >= 4:
            nn = np.zeros(3)
            for i in range(len(P)): nn += np.cross(P[i], P[(i + 1) % len(P)])
            L = np.linalg.norm(nn)
            if L > 1e-6:
                nn /= L
                sg = [np.dot(np.cross(P[i] - P[i - 1], P[(i + 1) % len(P)] - P[i]), nn) for i in range(len(P))]
                if min(sg) < -0.05 * max(1e-6, max(sg)) or min(sg) < -0.05:
                    k = int(np.argmin(sg))               # fan from the reflex corner keeps every triangle inside
                    ids = f.ids[k:] + f.ids[:k]
                    for j in range(1, len(ids) - 1): out.append(F(f.sp, [ids[0], ids[j], ids[j + 1]], f.rec))
                    n += 1; continue
        out.append(f)
    print('fan_concave', n)
    return out


# ZERO21_2 (Kuoyi 2026-12-09): planar repaint of the whole skin (zero_paint.py) + cockpit floor behind the seat
Z21_PAINT = os.environ.get('Z21_PAINT', '0') == '1'
ZR = None


def rear_deck(sp):
    """cockpit floor under the rear (ex-KIN second seat) glass, textured with the cockpit floor art"""
    out = []
    for pts, uv in REAR_FACES:
        r = Rec(0x2cd, 158)
        ids = [sp.add(np.array(p, float), key=('deck', p)) for p in pts]
        P = np.array(pts, float); n = np.zeros(3)
        for k in range(len(P)): n -= np.cross(P[k], P[(k + 1) % len(P)])
        if n[2] < 0: ids = ids[::-1]; uv = uv[::-1]
        r.uv = dict(zip(ids, uv)); r.fit([sp.V[i] for i in ids], uv)
        out.append(F(sp, ids, r))
    return out


# the ex-KIN rear seat bay (fwd -6..-1, behind the seat) had no floor: see-through under the rear glass (Kuoyi
# 2026-12-09). Floor = cockpit floor art (PIC 4..40 x 140..162), corners on the existing cockpit vertices.
REAR_FACES = [([(3, -6, 6), (3, -1, 7), (-3, -1, 7), (-3, -6, 6)], [(40, 162), (40, 140), (4, 140), (4, 162)])]
BULKHEAD_UV = [(116, 137), (116, 165), (190, 165), (190, 137)]   # cockpit side-wall art (light panel)


def bulkhead_tex(faces):
    """black rear cockpit bulkhead (col 160, fwd -7..-6) -> textured with the cockpit wall art"""
    n = 0
    for f in faces:
        P = f.P()
        if f.rec.col != 160 or P[:, 1].min() < -7.5 or P[:, 1].max() > -5.5 or P[:, 2].min() < 5: continue
        r = Rec(0x2cd, 158); k = len(f.ids)
        uv = BULKHEAD_UV if k == 4 else BULKHEAD_UV[:k]
        # match corners by position: top (z high) -> v 137, left/right by x
        uv = [(int(116 + (p[0] + 3) / 6 * 74), int(165 - (p[2] - 6) / 4 * 28)) for p in P]
        r.uv = dict(zip(f.ids, uv)); r.fit(P, uv); f.rec = r; n += 1
    return n


def partition(static):
    body, wing = [], {1: [], -1: []}
    for f in static:
        for sx in (1, -1):
            if f is None: break
            # outer piece: sx*x >= HX - OVERLAP ; body keeps sx*x <= HX
            n = np.array([sx, 0, 0.0])
            P = f.P()
            if (sx * P[:, 0] <= HX + 1e-6).all() or P[:, 1].max() < -30: continue
            if (sx * P[:, 0] >= HX - 1e-6).all(): wing[sx].append(f); f = None; break
            outer, _ = clip(f, n, HX - OVERLAP)
            _, inner = clip(f, n, HX)
            if outer: wing[sx].append(outer)
            f = inner
        if f is not None: body.append(f)
    ail = {1: [], -1: []}
    if FLAP_HALF: body = half_flaps(body)
    for sx in (1, -1) if not NOAIL else ():
        keep = []
        n, d = ail_plane(sx)
        for f in body:
            if f.P()[:, 2].max() > 4 or f.P()[:, 2].min() < -8 or f.P()[:, 1].max() > 12 or f.P()[:, 1].min() < -20:
                keep.append(f); continue
            cd = getattr(f.rec, 'cond', None)
            if cd and cd[0] in ('rflap', 'lflap') and cd[1] != 0:
                keep.append(f); continue                       # lowered flap stays whole (aileron = the raised flap faces)
            P = f.P()
            if (P @ n >= d - 1e-6).all(): keep.append(f); continue   # wholly ahead of the hinge: leave uncut (no T-junction cracks)
            # only the trailing part of the panel between AIL[0] and AIL[1]
            a, rest = clip(f, np.array([sx, 0, 0.0]), AIL[0])
            pieces = [rest] if rest else []
            if a:
                b, out = clip(a, np.array([-sx, 0, 0.0]), -AIL[1])
                if out: pieces.append(out)
                if b:
                    front, back = clip(b, n, d)
                    if front: pieces.append(front)
                    if back: ail[sx].append(back)
            keep += [q for q in pieces if q]
        body = keep
    elev, body2 = [], []
    for f in body:
        P = f.P()
        if P[:, 1].max() <= -28 and np.ptp(P[:, 2]) <= 3 and P[:, 2].min() >= 1 and np.abs(P[:, 0]).max() > 5:
            pieces = []
            for sx in (1, -1):
                if f is None: break
                o, i = clip(f, np.array([sx, 0, 0.0]), ELEV_X0)
                if o:
                    fr, bk = clip(o, np.array([0, 1.0, 0]), ELEV_HINGE)
                    if bk:
                        # control-surface cap rule (Kuoyi 2026-12-06): fixed 2-unit strip |x| X0..X0+2 behind the hinge
                        # next to the tail cone, the moving elevator starts 1 unit inside it (FA draws C4 parts +-1 off)
                        cap, _ = clip(bk, np.array([-sx, 0, 0.0]), -(ELEV_X0 + 2))
                        mv, _ = clip(bk, np.array([sx, 0, 0.0]), ELEV_X0 + 1)
                        if cap: pieces.append(cap)
                        if mv: elev.append(mv)
                    if fr: pieces.append(fr)
                f = i
            if f is not None: pieces.append(f)
            body2 += pieces
        else: body2.append(f)
    # F6F_10 (Kuoyi): the folding panel's flap stub (|x| 24..35) stuck out as a notch when folded with flaps down:
    # on the panel keep only the raised flap, always drawn
    for sx in (1, -1):
        keep = []
        for f in wing[sx]:
            cd = getattr(f.rec, 'cond', None)
            if cd and cd[0] in ('rflap', 'lflap'):
                if cd[1] != 0: continue
                import copy; f.rec = copy.copy(f.rec); f.rec.cond = None   # rec is shared with the body piece
            keep.append(f)
        wing[sx] = keep
    return body2, wing, ail, elev


# ------------------------------------------------------------------ generated geometry
BLACK, YELLOW, WHITE, TYRE, OLIVE, GREY, DGREY = 0xA0, 0xBC, 129, 159, 156, 152, 155
ALU, RED, SILVER, GLEG = 150, 179, 148, 152
FLAT = 0x271


def frec(col, fl=FLAT): return Rec(fl, col)


def orient(sp, ids, out):
    P = np.array([sp.V[i] for i in ids], float); n = np.zeros(3)
    for k in range(len(P)): n += np.cross(P[k], P[(k + 1) % len(P)])
    return ids if np.dot(-n, out) >= 0 else ids[::-1]


def poly(sp, pts, col, out=None, two=False, fl=FLAT):
    ids = [sp.add(np.round(np.array(p, float)), key=tuple(np.round(np.array(p, float)))) for p in pts]
    if len(set(ids)) < 3: return []
    P = np.array(pts, float); c = P.mean(0)
    if out is None:
        n = np.cross(P[1] - P[0], P[2] - P[0]); out = n
    res = [F(sp, orient(sp, ids, out), frec(col, fl))]
    if two: res.append(F(sp, orient(sp, ids, -np.array(out, float)), frec(col, fl)))
    return res


def prism(sp, a, b, r, n, col, rot=0.0, caps=True):
    """n-sided prism from a to b (mesh coords), radius r"""
    a, b = np.array(a, float), np.array(b, float); ax = b - a; ax /= np.linalg.norm(ax)
    t = np.cross(ax, [0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.cross(ax, [1.0, 0, 0]); t /= np.linalg.norm(t)
    u = np.cross(ax, t)
    ring = lambda c: [c + r * (math.cos(2 * math.pi * k / n + rot) * t + math.sin(2 * math.pi * k / n + rot) * u) for k in range(n)]
    A, B = ring(a), ring(b); out = []
    for k in range(n):
        q = [A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]]
        out += poly(sp, q, col, np.mean(q, 0) - (a + b) / 2 - np.dot(np.mean(q, 0) - a, ax) * ax)
    if caps:
        out += poly(sp, A, col, -ax); out += poly(sp, B, col, ax)
    return out


def box(sp, lo, hi, col):
    x0, y0, z0 = lo; x1, y1, z1 = hi; out = []
    for ax in range(3):
        for s, v in ((-1, lo[ax]), (1, hi[ax])):
            q = []
            for a_, b_ in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0, 0, 0]; o = [k for k in range(3) if k != ax]
                p[ax] = v; p[o[0]] = (lo, hi)[a_][o[0]]; p[o[1]] = (lo, hi)[b_][o[1]]; q.append(p)
            n = [0, 0, 0]; n[ax] = s; out += poly(sp, q, col, n)
    return out


def lathe(sp, prof, n, col, cx=0.0, cz=0.0):
    """body of revolution about the fwd axis; prof [(fwd, r)] from nose to tail; r = 0 = a point"""
    rings = []
    for (y, r) in prof:
        if r <= 0: rings.append([np.array([cx, y, cz])])
        else: rings.append([np.array([cx + r * math.cos(2 * math.pi * (k + 0.5) / n), y, cz + r * math.sin(2 * math.pi * (k + 0.5) / n)]) for k in range(n)])
    out = []
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            if len(A) == 1: q = [A[0], B[k], B[(k + 1) % n]]
            elif len(B) == 1: q = [A[k], A[(k + 1) % n], B[0]]
            else: q = [A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]]
            m = np.mean(q, 0); o = m - np.array([cx, m[1], cz])
            if np.linalg.norm(o) < 1e-6: o = np.array([0, 1.0, 0])
            out += poly(sp, q, col, o)
    if len(rings[-1]) > 1: out += poly(sp, rings[-1], col, [0, -1, 0])
    if len(rings[0]) > 1: out += poly(sp, rings[0], col, [0, 1, 0])
    return out


def blades():
    sp = Space('blades'); out = []
    for b in range(3):
        t = math.radians(180 + 120 * b)            # frame 0: one blade straight down
        d = np.array([math.sin(t), 0, math.cos(t)]); w = np.array([math.cos(t), 0, -math.sin(t)])
        st = [(2.0, 2.2), (4.5, 2.7), (PROP_R - 1.8, 2.3), (PROP_R, 1.7)]
        P = [(r * d + c / 2 * w, r * d - c / 2 * w) for r, c in st]
        for k in range(len(st) - 1):
            col = RED if k == len(st) - 2 else ALU
            q = [P[k][0], P[k + 1][0], P[k + 1][1], P[k][1]]
            out += poly(sp, q, col, [0, 1, 0], two=True)
    return sp, out


def main_leg(sx):
    sp = Space('gear'); out = []
    ax = MAIN_BOTTOM - MAIN_PIVOT[2] + 3       # axle (local up), tyre r 3
    out += prism(sp, (0, 0, 0), (0, 0, ax - 1), 1.0, 4, GLEG, rot=0.0)      # r 1, rot 0: integer corners (0.7 rounded to a line)
    # strut door on the outboard side
    # tread: octagon band, not spinning
    r, hw = 3, 1.0
    R = r / math.cos(math.pi / 8)
    ring = lambda x: [np.array([x, R * math.cos(2 * math.pi * (k + 0.5) / 8), ax + R * math.sin(2 * math.pi * (k + 0.5) / 8)]) for k in range(8)]
    A, B = ring(-hw), ring(hw)
    for k in range(8):
        q = [A[k], A[(k + 1) % 8], B[(k + 1) % 8], B[k]]
        out += poly(sp, q, TYRE, np.mean(q, 0) - np.array([np.mean(q, 0)[0], 0, ax]))
    return sp, out, [(0, 0, ax, 'main')]


def tail_leg():
    sp = Space('tailg'); out = []
    axf, axu = -2, -3
    out += prism(sp, (0, 0.5, 1), (0, axf, axu), 1.0, 4, GLEG, rot=0.0)
    r, hw = 1.5, 0.6
    R = r / math.cos(math.pi / 8)
    ring = lambda x: [np.array([x, axf + R * math.cos(2 * math.pi * (k + 0.5) / 8), axu + R * math.sin(2 * math.pi * (k + 0.5) / 8)]) for k in range(8)]
    A, B = ring(-hw), ring(hw)
    for k in range(8):
        q = [A[k], A[(k + 1) % 8], B[(k + 1) % 8], B[k]]
        m = np.mean(q, 0); out += poly(sp, q, TYRE, m - np.array([m[0], axf, axu]))
    return sp, out, [(0, axf, axu, 'tail')]


def fins(sp, y0, y1, r0, span, col, n=4, rot=math.pi / 4):
    out = []
    for k in range(n):
        t = rot + 2 * math.pi * k / n; d = np.array([math.cos(t), 0, math.sin(t)])
        q = [d * r0 + [0, y0, 0], d * r0 + [0, y1, 0], d * (r0 + span) + [0, y1 + 0.5, 0], d * (r0 + span) + [0, y0 - 1, 0]]
        nrm = np.cross(d, [0, 1, 0])
        out += poly(sp, q, col, nrm, two=True)
    return out


BOMB_ROLL = float(os.environ.get("F6F_BROLL", 45))
RACK_SCALE = float(os.environ.get("F6F_RACK", 0.5))            # F6F_11: pylons half as tall (stores move up, touching the pylon)


def store_shape(kind):
    sp = Space('st_' + kind); out = []
    if kind == 'TANK':      # 150 US gal belly tank
        prof = [(17, 0), (13, 3.0), (6, 3.6), (-6, 3.4), (-17, 0)]
        out += lathe(sp, prof, 8, GREY)
    elif kind in ('B500', 'B1000'):
        # FA's own bomb shapes (Kuoyi: draw them like the real SH), at FA's size so they match the released bomb
        import fa_weapons
        V, FF = fa_weapons.load('MK82.SH' if kind == 'B500' else 'MK83.SH')
        # F6F_11 (Kuoyi): bombs hang rolled 45 deg (fins in an X)
        c45, s45 = math.cos(math.radians(BOMB_ROLL)), math.sin(math.radians(BOMB_ROLL))
        zc = (min(v[2] for v in V) + max(v[2] for v in V)) / 2      # bomb axis (MK82.SH spans up -6..0)
        V = [(v[0] * c45 - (v[2] - zc) * s45, v[1], v[0] * s45 + (v[2] - zc) * c45 + zc) for v in V]
        for fl, col, q in FF:
            ids = [sp.add(np.array(V[i], float), key=tuple(np.round(V[i], 4))) for i in q]
            out.append(F(sp, ids, frec(col)))
    else:
        # F6F_13 (Kuoyi): rocket weapons (B32.JT) hang as a UV-32-57 pod drawn like SU30MKM.SH's: 8-sided tube
        # r 3, fwd -12..10, flat dark rear, flat front textured with the tube mouths (PIC disc POD_UV)
        R_ = 3
        ring = lambda f: [np.array([round(R_ * math.cos(k * math.pi / 4 + math.pi / 8)), f,
                                    round(R_ * math.sin(k * math.pi / 4 + math.pi / 8))], float) for k in range(8)]
        PF = float(os.environ.get('F6F_PODF', '10')); A, B = ring(PF - 22), ring(PF)
        for k in range(8):
            q = [A[k], A[(k + 1) % 8], B[(k + 1) % 8], B[k]]
            m = np.mean(q, 0); col = 150 if k in (1, 2) else 152 if k in (0, 3) else 154
            out += poly(sp, q, col, m - np.array([0, m[1], 0]))
        out += poly(sp, A, 158, [0, -1, 0])
        u0, v0, sz = POD_UV; cu, cv = u0 + sz / 2, v0 + sz / 2
        rec = Rec(0x264, 151)
        rec.fit([b for b in B], [(cu + b[0] * 2.5, cv - b[2] * 2.5) for b in B])
        ids = [sp.add(b, key=tuple(np.round(b, 4))) for b in B]
        out.append(F(sp, orient(sp, ids, [0, 1, 0]), rec))
    return sp, out


POD_SLIDE = int(os.environ.get('F6F_PODSLIDE', '12'))     # F6F_13: pod slides aft this far when the wing is folded
POD_UV = (186, 2, 16)        # free 16x16 PIC block (checked against every textured face UV of F6F_12)


def paint_pod(pic_path):
    """UV-32-57 front: grey disc with 32 dark tube mouths (SU30MKM podtex.py)"""
    d = bytearray(open(pic_path, 'rb').read()); w, h = struct.unpack_from('<II', d, 2); ro = struct.unpack_from('<I', d, 0x22)[0]
    u0, v0, sz = POD_UV; cu, cv = u0 + 7.5, v0 + 7.5
    holes = [(0, 0)] + [(3.2 * math.cos(a), 3.2 * math.sin(a)) for a in [k * 2 * math.pi / 7 for k in range(7)]] + \
            [(5.6 * math.cos(a), 5.6 * math.sin(a)) for a in [k * 2 * math.pi / 14 + .2 for k in range(14)]]
    for v in range(v0, v0 + sz):
        s0 = struct.unpack_from('<I', d, ro + 4 * (h - 1 - v))[0]
        for u in range(u0, u0 + sz):
            col = 155 if math.hypot(u - cu, v - cv) > 6.6 else 153
            if any(math.hypot(u - cu - x, v - cv - y) <= 0.95 for x, y in holes): col = 159
            d[s0 + u] = col
    open(pic_path, 'wb').write(d)


def surface_ups(faces, x, y):
    """heights of the polygons above (x, y) (vertical line)"""
    out = []
    for f in faces:
        P = f.P()
        if not (P[:, 0].min() - 1e-6 <= x <= P[:, 0].max() + 1e-6 and P[:, 1].min() - 1e-6 <= y <= P[:, 1].max() + 1e-6): continue
        n = np.zeros(3)
        for k in range(len(P)): n += np.cross(P[k], P[(k + 1) % len(P)])
        if abs(n[2]) < 1e-6: continue
        # inside test in xy
        inside = False; m = len(P)
        for k in range(m):
            (x1, y1), (x2, y2) = P[k, :2], P[(k + 1) % m, :2]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): inside = not inside
        if not inside: continue
        z = P[0, 2] - (n[0] * (x - P[0, 0]) + n[1] * (y - P[0, 1])) / n[2]
        out.append(z)
    return out


# ------------------------------------------------------------------ face bytes
def face_bytes(rec, ids, sp, base, nrm):
    fl = rec.fl & ~0x500
    if any(base + i > 255 for i in ids): fl |= 0x400
    P = np.array([sp.V[i] for i in ids], float)
    uv = [rec.uv_at(i, sp.V[i]) for i in ids] if fl & 4 else []
    uv = [(max(0, u), max(0, v)) for u, v in uv]
    if uv and all(u <= 255 and v <= 255 for u, v in uv): fl |= 0x100
    b = bytearray()
    if fl & 0x60:
        nn = [int(round(nrm[0] * 32767)), int(round(nrm[2] * 32767)), int(round(nrm[1] * 32767))]
        c = P.mean(0); pt = [int(round(c[0])), int(round(c[2])), int(round(c[1]))]
        fl = fl | 0x200 if all(abs(v) <= 127 for v in pt) else fl & ~0x200
        b += struct.pack('<BHH', 0xFC, fl, rec.col) + struct.pack('<3h', *nn)
        b += struct.pack('<3b', *pt) if fl & 0x200 else struct.pack('<3h', *pt)
    else:
        b += struct.pack('<BHH', 0xFC, fl, rec.col)
    b.append(len(ids))
    b += b''.join(struct.pack('<H', base + i) for i in ids) if fl & 0x400 else bytes(base + i for i in ids)
    for u, v in uv: b += struct.pack('<BB', u, v) if fl & 0x100 else struct.pack('<HH', u, v)
    return bytes(b)


def ifloor(p): return tuple(int(round(v)) for v in p)


def _occl_graph(els, EPS=bsp.EPS):
    """bsp.occl_graph with no unbreakable object cycles: an object box that straddles a face plane is put on
    the side of its centre, and two overlapping object boxes get one fixed order (bigger box drawn first).
    Without this, gear / elevator / tank boxes that touch the hull left a 224-face cycle that fell back to a
    plane-offset sort (wing root and stab drawn behind the fuselage)."""
    n = len(els); E = [set() for _ in range(n)]
    for i, a in enumerate(els):
        for j, b in enumerate(els):
            if i == j: continue
            fa, fb = isinstance(a, Face), isinstance(b, Face)
            if fa and fb:
                if not ((a.P @ b.n - b.d) > EPS).any(): continue
                if not ((b.P @ a.n - a.d) < -EPS).any(): continue
                E[i].add(j)
            elif fb:    # object a vs face b: a obscures b if a is in front of b's plane
                v = a.P @ b.n - b.d
                if (v > EPS).any() and (v < -EPS).any():
                    if float(((a.lo + a.hi) / 2) @ b.n - b.d) >= 0: E[i].add(j)
                elif (v > EPS).any(): E[i].add(j)
            elif fa:    # face a vs object b: a obscures b if b is behind a's plane
                v = b.P @ a.n - a.d
                if (v > EPS).any() and (v < -EPS).any():
                    if float(((b.lo + b.hi) / 2) @ a.n - a.d) < 0: E[i].add(j)
                elif (v < -EPS).any(): E[i].add(j)
            else:
                sep = (a.hi < b.lo - EPS).any() or (b.hi < a.lo - EPS).any()
                if sep: E[i].add(j)
                elif np.prod(a.hi - a.lo) <= np.prod(b.hi - b.lo): E[i].add(j)
    return E


bsp.occl_graph = _occl_graph


BAL = float(os.environ.get('F6F_BAL', '3'))
OSTW = float(os.environ.get('F6F_OSTW', '200'))   # cost of a split plane through an object box


class MyOrder(core.DeepOrder):
    MAXD = 40
    """DeepOrder whose split plane must really divide the cycle: a face lying on the plane counts on the side
    its normal points to (the stock test accepted any plane with one coplanar face, so a 217-face cycle made
    no progress down to the depth limit and fell back to an offset sort)."""
    def build(s, faces, objs, depth=0):
        faces = [f for f in faces if f is not None]
        els = faces + objs
        if not els: return ('leaf', [], [])
        E = bsp.occl_graph(els); comps = bsp.sccs(E)
        big = [c for c in comps if len(c) > 1]
        def key_order(c):
            # greedy feedback-arc order: draw first what obscures the fewest remaining elements
            rem = set(c); out = []
            while rem:
                v = min(rem, key=lambda v: (len(E[v] & rem), -sum(v in E[u] for u in rem)))
                out.append(v); rem.remove(v)
            return out
        if not big or depth > s.MAXD:
            if big: STATS['cycles'] = STATS.get('cycles', 0) + sum(len(c) for c in big)
            return ('list', [els[v] for c in comps for v in (key_order(c) if len(c) > 1 else c)])
        comp = max(big, key=len)
        cf = [els[v] for v in comp if isinstance(els[v], Face)]
        co = [els[v] for v in comp if not isinstance(els[v], Face)]
        planes = [(f.n, f.d) for f in cf]
        for o in co:
            for ax in range(3):
                for val in (o.lo[ax], o.hi[ax]):
                    n = np.zeros(3); n[ax] = 1; planes.append((n, val))
        best = None
        for n, d in planes:
            fr_ = bk_ = 0
            for v in comp:
                e = els[v]; k = e.side(n, d)
                if k == 'C': k = 'F' if np.dot(getattr(e, 'n', n), n) > 0 else 'B'
                fr_ += k in 'FS'; bk_ += k in 'BS'
            if not fr_ or not bk_ or fr_ == len(comp) and bk_ == len(comp): continue
            sp = fr = bk = 0
            for f in faces:
                k = f.side(n, d); sp += k == 'S'; fr += k == 'F'; bk += k == 'B'
            ost = sum(o.side(n, d) == 'S' for o in objs)
            score = sp * 10 + ost * OSTW + abs(fr - bk) * 0.05 - min(fr_, bk_) * BAL
            ks = [o.side(n, d) for o in co]
            if 'F' in ks and 'B' in ks: score -= 1000      # separate the boxes first: faces alone never split objects
            if best is None or score < best[0]: best = (score, n, d)
        if best is None:
            STATS['cycles'] = STATS.get('cycles', 0) + sum(len(c) for c in big)
            return ('list', [els[v] for c in comps for v in (key_order(c) if len(c) > 1 else c)])
        _, n, d = best
        if os.environ.get('Z21_DBG'):
            nsp = sum(f.side(n, d) == 'S' for f in faces)
            if nsp: print('DBG depth', depth, 'faces', len(faces), 'objs', [o.name if hasattr(o, 'name') else '?' for o in objs], 'comp', len(comp), 'co', len(co), 'n', np.round(n, 2), 'd', round(float(d), 2), 'splits', nsp)
        F_, B_, coF, coB = [], [], [], []
        for f in faces:
            k = f.side(n, d)
            if k == 'F': F_.append(f)
            elif k == 'B': B_.append(f)
            elif k == 'C': (coF if np.dot(f.n, n) > 0 else coB).append(f)
            else:
                a, b = s.split(f, n, d)
                if a: F_.append(a)
                if b: B_.append(b)
        OF, OB = [], []
        for o in objs:
            k = o.side(n, d)
            if k == 'F': OF.append(o)
            elif k == 'B': OB.append(o)
            else: (OF if np.dot((o.lo + o.hi) / 2, n) - d >= 0 else OB).append(o)
        return ('node', n, d, s.build(B_, OB, depth + 1), s.build(F_, OF, depth + 1), coF, coB)


class Ctx:
    pic_name = None


def cond_eq(a, var, imm, then_fn):
    """if word [var] == imm (imm8 sign-extended): then_fn bytecode"""
    L_then, L_else, L_end = a.new(), a.new(), a.new()
    a.emit(b'\xF0\x00\x66\x83\x3D'); a.abs32(var); a.emit(struct.pack('<b', imm))
    a.emit(b'\x0F\x85'); a.rel32_to(L_else)
    a.f0_resume(L_then, 'RESUME')
    a.label(L_then); then_fn()
    a.emit(b'\xF0\x00'); a.label(L_else); a.f0_resume(L_end, 'RESUME')
    a.label(L_end)


VARMAP = {'gearDown': 'GEARDOWN', 'hook': 'HOOK', 'lflap': 'LFLAP', 'rflap': 'RFLAP', 'rudder': 'RUDDER'}


class MyTree(core.Tree):
    def __init__(s, sp, base): s.sp = sp; s.base = base; s.V = sp.V

    def one(s, a, f):
        rec = f.col
        if rec.e0 is not None: a.emit(bytes([0xE0, 0, rec.e0, 0]))
        ids = f.ids
        Vr = np.array([ifloor(s.sp.V[i]) for i in ids], float)
        if CRASHFIX and not rec.fl & 4 and len(ids) >= 4 and crashfix.metric(Vr) < 2.0:
            STATS['split'] += 1
            for t in crashfix.triangulate(Vr): a.emit(face_bytes(rec, [ids[k] for k in t], s.sp, s.base, f.n))
        else: a.emit(face_bytes(rec, ids, s.sp, s.base, f.n))
        if rec.e0 is not None:
            nm = Ctx.pic_name.encode(); a.emit(b'\xE2\x00' + nm + b'\0' * (14 - len(nm)))

    def run(s, a, els):
        k = 0
        while k < len(els):
            e = els[k]
            if isinstance(e, Face) and e.col.cond:
                j = k
                while j < len(els) and isinstance(els[j], Face) and els[j].col.cond == e.col.cond: j += 1
                grp = els[k:j]
                cond_eq(a, VARMAP[e.col.cond[0]], e.col.cond[1], lambda grp=grp: [s.one(a, g) for g in grp])
                k = j; continue
            if isinstance(e, Face): s.one(a, e)
            else: e.emit(a)
            k += 1

    def face(s, a, f): s.run(a, [f])

    def emit(s, a, t):
        if t[0] == 'list': s.run(a, t[1]); return
        if t[0] == 'leaf': return
        _, n, d, A, Bt, coF, coB = t
        la, lb, lend = a.new('A'), a.new('B'), a.new('E')
        p = np.array(n) * d
        nn = [int(round(n[0] * 32767)), int(round(n[2] * 32767)), int(round(n[1] * 32767))]
        dd = [-int(round(p[0])), -int(round(p[2])), -int(round(p[1]))]
        a.node3(nn, dd, la, lb); a.jmp(lend)
        a.label(la); s.run(a, coB); s.emit(a, A); a.ret()
        a.label(lb); s.run(a, coF); s.emit(a, Bt); a.ret()
        a.label(lend)


def to_bsp(faces):
    out = []
    for f in faces:
        ids = [i for k, i in enumerate(f.ids) if f.sp.V[i] != f.sp.V[f.ids[k - 1]]]
        if len(set(f.sp.V[i] for i in ids)) < 3: continue
        try: g = Face(ids, [f.sp.V[i] for i in ids], f.rec)
        except Exception: continue
        if not np.isfinite(g.n).all(): continue
        parts = [ids]
        if len(ids) > 3 and np.abs(np.array([f.sp.V[i] for i in ids]) @ g.n - g.d).max() > 0.3:
            parts = [[ids[0], ids[k], ids[k + 1]] for k in range(1, len(ids) - 1)]
        for pid in parts:
            try: h_ = Face(pid, [f.sp.V[i] for i in pid], f.rec)
            except Exception: continue
            if np.isfinite(h_.n).all(): out.append(h_)
    return out


def order(sp, faces, objs):
    B = MyOrder(sp.V, lambda p, i, j, t: sp.interp(i, j, t))
    return B.build(to_bsp(faces), objs)


def emit_buffer(a, sp, base, tree_faces):
    """82 + F6 for the vertices of smooth faces"""
    a.emit(struct.pack('<BBHH', 0x82, 0, len(sp.V), base * 8))
    for v in sp.V: a.emit(struct.pack('<3h', *ifloor(v)))
    sm = {}
    for f in tree_faces:
        if f.col.fl & 2:
            for i in f.ids: sm.setdefault(i, []).append(f.n)
    for i in sorted(sm):
        n = sp.N[i] if sp.N[i] is not None and np.linalg.norm(sp.N[i]) > 0.1 else np.mean(sm[i], 0)
        L = np.linalg.norm(n) or 1; n = n / L
        a.emit(struct.pack('<BHBbbb', 0xF6, base + i, sp.C[i] & 0xFF, int(round(n[0] * 127)), int(round(n[2] * 127)), int(round(n[1] * 127))))


def convex(ids, IP):
    P = np.array([IP[i] for i in ids], float); nn = np.zeros(3)
    for k in range(len(P)): nn += np.cross(P[k], P[(k + 1) % len(P)])
    if np.linalg.norm(nn) < 1e-9: return False
    for k in range(len(P)):
        e1, e2 = P[k] - P[k - 1], P[(k + 1) % len(P)] - P[k]
        if np.linalg.norm(e1) < 0.5 or np.linalg.norm(e2) < 0.5: return False
        if float(np.dot(np.cross(e1, e2), nn)) < 0: return False
    return True


def tjfix(sp, faces, tol=0.8):
    """insert the (rounded) vertices that lie on a face edge into that face: tree splits of non-planar faces
    leave T-junctions that open as slits once FA rounds the vertices (F6F_9 inner wing)"""
    IP = {i: np.array(ifloor(sp.V[i]), float) for f in faces for i in f.ids}
    allv = list(IP); n = 0
    for f in faces:
        ids = f.ids; new = []
        for k in range(len(ids)):
            a_, b_ = ids[k], ids[(k + 1) % len(ids)]; new.append(a_)
            A, B = IP[a_], IP[b_]; e = B - A; L2 = float(e @ e)
            if L2 < 1: continue
            ins = []
            for c in allv:
                if c in ids: continue
                C = IP[c]; t = float((C - A) @ e) / L2
                if t <= 0.01 or t >= 0.99: continue
                if np.linalg.norm(A + t * e - C) < tol and not any((IP[c] == IP[x]).all() for _, x in ins):
                    if (C == A).all() or (C == B).all(): continue
                    ins.append((t, c))
            for t, c in sorted(ins): new.append(c)
        if len(new) > len(ids) and convex(new, IP):   # never make a concave polygon (FA filler crash, F6F_9)
            n += len(new) - len(ids); f.ids = new
    return n


def tjfix_tree(sp, tree, tol=0.8):
    """F6F_15: like tjfix, but a face whose T-junction insertion would round to a concave polygon is replaced by
    a fan of triangles (apex chosen so every triangle keeps the face winding) instead of being left with a slit."""
    lists = []
    def w(t):
        if t[0] == 'list': lists.append(t[1]); return
        if t[0] == 'leaf': return
        lists.append(t[5]); lists.append(t[6]); w(t[3]); w(t[4])
    w(tree)
    faces = [e for l in lists for e in l if isinstance(e, Face)]
    IP = {i: np.array(ifloor(sp.V[i]), float) for f in faces for i in f.ids}
    allv = list(IP); n_ins = n_fan = 0
    def tri_ok(tr, nn):
        P = np.array([IP[i] for i in tr]); c = np.cross(P[1] - P[0], P[2] - P[0])
        return float(c @ nn) > 0.25
    for l in lists:
        out = []
        for f in l:
            if not isinstance(f, Face): out.append(f); continue
            ids = f.ids; new = []
            for k in range(len(ids)):
                a_, b_ = ids[k], ids[(k + 1) % len(ids)]; new.append(a_)
                A, B = IP[a_], IP[b_]; e = B - A; L2 = float(e @ e)
                if L2 < 1: continue
                ins = []
                for c in allv:
                    if c in ids: continue
                    C = IP[c]; t = float((C - A) @ e) / L2
                    if t <= 0.01 or t >= 0.99: continue
                    if np.linalg.norm(A + t * e - C) < tol and not any((IP[c] == IP[x]).all() for _, x in ins):
                        if (C == A).all() or (C == B).all(): continue
                        ins.append((t, c))
                for t, c in sorted(ins): new.append(c)
            # A6M2B: drop collinear / back-tracking corners after rounding (zero-area spikes read as concave)
            ch = True
            while ch and len(new) > 3:
                ch = False
                for k in range(len(new)):
                    A, B, C = IP[new[k - 1]], IP[new[k]], IP[new[(k + 1) % len(new)]]
                    if np.linalg.norm(np.cross(B - A, C - B)) < 1e-6 and float((B - A) @ (C - B)) <= 0:
                        new = new[:k] + new[k + 1:]; ch = True; break
            if len(new) == len(ids) and convex(new, IP): out.append(f); continue      # A6M2B: concave without insertion -> fan too
            if len(new) < len(ids) and convex(new, IP): f.ids = new; out.append(f); continue
            if convex(new, IP): f.ids = new; n_ins += len(new) - len(ids); out.append(f); continue
            P = np.array([IP[i] for i in new]); nn = np.zeros(3)
            for k in range(len(P)): nn += np.cross(P[k], P[(k + 1) % len(P)])
            done = False
            for ap in range(len(new)):
                m = len(new); tris = [[new[ap], new[(ap + k) % m], new[(ap + k + 1) % m]] for k in range(1, m - 1)]
                if all(tri_ok(tr, nn) for tr in tris):
                    for tr in tris:
                        g = Face(tr, [sp.V[i] for i in tr], f.col, nrm=f.n)
                        g.n = f.n; g.d = float(np.dot(g.n, g.P.mean(0)))    # parent's plane: same flat shading
                        out.append(g)
                    n_fan += 1; done = True; break
            if not done: out.append(f)
        l[:] = out
    return n_ins, n_fan


CRACK_ANG = float(os.environ.get('Z21_CRACK_ANG', '40'))     # max angle between the two open edges (deg)
CRACK_GAP = float(os.environ.get('Z21_CRACK_GAP', '3.0'))    # max distance between their far ends


def open_edges(faces, IP):
    """edges (face index, k, a, b) not covered by opposite-direction edges of other faces on the same line
    (1D interval cover on rounded positions, so T-junctions count as closed)"""
    from collections import defaultdict
    lines = defaultdict(list)
    for fi, f in enumerate(faces):
        ids = f.ids
        for k in range(len(ids)):
            A, B = IP[ids[k]], IP[ids[(k + 1) % len(ids)]]; e = B - A; L = float(np.linalg.norm(e))
            if L < 1e-9: continue
            u = e / L; s_ = next(v for v in u if abs(v) > 1e-9)
            if s_ < 0: u = -u
            p0 = A - (A @ u) * u
            key = (tuple(np.round(u, 4)), tuple(np.round(p0, 2)))
            lines[key].append((float(A @ u), float(B @ u), fi, k))
    out = []
    for segs in lines.values():
        for ta, tb, fi, k in segs:
            lo, hi, dn = min(ta, tb), max(ta, tb), ta < tb
            cov = sorted((min(a, b), max(a, b)) for a, b, fj, _ in segs if (a < b) != dn and fj != fi and max(a, b) > lo and min(a, b) < hi)
            x = lo; gap = 0.0
            for l, h in cov:
                if l > x + 0.05: gap += min(l, hi) - x
                x = max(x, h)
                if x >= hi: break
            if x < hi - 0.05: gap += hi - x
            if gap >= 0.3: out.append((fi, k))
    return out


def crackfill_tree(sp, tree, rounds=4):
    """ZERO21 (Kuoyi: "many broken triangles on the fuselage"): the KIN -> Zero morph and the tree splits round
    vertices to whole units, so two neighbouring faces often end on different points and leave a thin triangular
    slit (s, a, b): face A has edge s->a, face B has edge b->s, a != b. Fill each such slit with the triangle
    (a, s, b) [or (s, a, b)] using A's record (same paint / texture map), drawn right after A in A's list."""
    lists = []
    def w(t):
        if t[0] == 'list': lists.append(t[1]); return
        if t[0] == 'leaf': return
        lists.append(t[5]); lists.append(t[6]); w(t[3]); w(t[4])
    w(tree)
    total = 0
    for _ in range(rounds):
        where = [(l, f) for l in lists for f in l if isinstance(f, Face)]
        faces = [f for _, f in where]
        IP = {i: np.array(ifloor(sp.V[i]), float) for f in faces for i in f.ids}
        oe = open_edges(faces, IP)
        byS = {}
        for fi, k in oe:
            ids = faces[fi].ids; a_, b_ = ids[k], ids[(k + 1) % len(ids)]
            byS.setdefault(tuple(IP[a_]), []).append(('out', fi, a_, b_))     # edge leaves s
            byS.setdefault(tuple(IP[b_]), []).append(('in', fi, a_, b_))      # edge arrives at s
        used = set(); add = []
        for s_, L in byS.items():
            S_ = np.array(s_)
            for d1, fi, a1, b1 in L:
                if d1 != 'out' or (fi, a1, b1) in used: continue
                Af = IP[b1]                                                       # A: s -> Af
                best = None
                for d2, fj, a2, b2 in L:
                    if d2 != 'in' or fj == fi or (fj, a2, b2) in used: continue
                    Bf = IP[a2]                                                   # B: Bf -> s
                    if (Bf == Af).all(): continue
                    u1, u2 = Af - S_, Bf - S_
                    cs = float(u1 @ u2) / (np.linalg.norm(u1) * np.linalg.norm(u2))
                    ang = math.degrees(math.acos(max(-1, min(1, cs))))
                    gap = float(np.linalg.norm(Af - Bf))
                    if ang > CRACK_ANG or gap > CRACK_GAP: continue
                    if best is None or ang < best[0]: best = (ang, fj, a2, b2)
                if best is None: continue
                _, fj, a2, b2 = best
                tri = [b1, a1, a2]                                                 # Af -> s -> Bf (reverses both open edges)
                P = np.array([IP[i] for i in tri]); c = np.cross(P[1] - P[0], P[2] - P[0])
                if np.linalg.norm(c) < 0.4: continue
                fa, fb = faces[fi], faces[fj]
                nn = fa.n + fb.n
                if float(c @ nn) <= 0: continue                                      # would face inward
                used.add((fi, a1, b1)); used.add((fj, a2, b2))
                g = Face(tri, [sp.V[i] for i in tri], fa.col, nrm=fa.n)
                g.n = fa.n; g.d = float(np.dot(g.n, g.P.mean(0)))
                add.append((where[fi][0], fa, g))
        if not add: break
        for l, fa, g in add:
            l.insert(l.index(fa) + 1, g)
        total += len(add)
    return total


def tree_faces(t):
    out = []
    def w(t):
        if t[0] == 'list': out.extend(e for e in t[1] if isinstance(e, Face)); return
        if t[0] == 'leaf': return
        out.extend(t[5]); out.extend(t[6]); w(t[3]); w(t[4])
    w(t); return out


# ------------------------------------------------------------------ the per-object update (one F0 at the top of the tree)
class Syms:
    def __init__(s): s.names = []
    def __call__(s, name):
        if name not in s.names: s.names.append(name)
        return hex(0x6B005000 | (s.names.index(name) << 16))


def x86_blob(src, S):
    enc = bytes(KS.asm(src, 0)[0])
    fix = []
    for k in range(len(enc) - 3):
        v = struct.unpack_from('<I', enc, k)[0]
        if v >> 24 == 0x6B and 0x5000 <= (v & 0xFFFF) < 0x5100 and ((v >> 16) & 0xFF) < len(S.names):
            fix.append((k, S.names[(v >> 16) & 0xFF], (v & 0xFFFF) - 0x5000))
    for (k1, _, _), (k2, _, _) in zip(fix, fix[1:]): assert k2 >= k1 + 4, 'overlapping placeholders'
    return enc, fix


TANK, B500, B1000, ROCKET = 1, 2, 3, 4
KINDS = {TANK: 'TANK', B500: 'B500', B1000: 'B1000', ROCKET: 'ROCKET'}
# store slots: (name, station, rank, default kind, side)
PT_HP = {2: (1, -13, 9), 3: (9, -8, 9), 4: (int(os.environ.get('F6F_HP4X', '29')), -7, 12)}      # Kuoyi's F6F.PT 2026-12-06 (x, up, fwd)
SLOTS = []      # A6M2B_1: no stores yet (Kuoyi)
Z21_STORES = os.environ.get('Z21_STORES', '0') == '1'
if Z21_STORES:
    # ZERO21_6 (Kuoyi 2026-12-10, his ZERO21.PT): hp3 centre (0,-10,0) F150.GAS tank or a bomb ($701 allows both),
    # hp4 +-8 (-10, fwd 10) MK-82 pair. Bombs and tanks only: any non-tank JT is drawn as a bomb (no rocket pod).
    PT_HP = {3: (0, -10, 0), 4: (8, -10, 10)}
    SLOTS = [('C', 3, 1, TANK, 0), ('4R', 4, 2, B500, 1), ('4L', 4, 1, B500, -1)]
    if os.environ.get('Z21_SLOTSEL'): SLOTS = [SLOTS[int(c)] for c in os.environ['Z21_SLOTSEL']]
U = lambda rev: int(round(rev * 65536))
WMAX = U(10.0); ACC = round(WMAX / (8 * 256)); DEC = round(WMAX / (15 * 256)); SHOW = U(2.5)
AMAX = deg(AIL_MAX); KD = max(1, round(AMAX / 32)); EUP, EDN = deg(ELEV_UP), deg(ELEV_DN)
FOLD_THR = 20


def update_src(S):
    agl = (-YMIN + 8) << 8; fagl = (-YMIN + 3) << 8
    st = []
    for i, (nm, stn, rank, dk, side) in enumerate(SLOTS):
        st.append(f"""
        mov edi, {stn * 0x11}
        add edi, dword ptr [esi + 0x114]
        add edi, esi
        xor eax, eax
        movzx edx, word ptr [edi + 4]
        and edx, 0x7fff
        cmp edx, {rank}
        jb sw{i}
        mov edx, dword ptr [edi]
        test edx, edx
        jz sw{i}
        cmp byte ptr [edx], 8
        jne sj{i}
        mov al, {TANK}
        jmp sw{i}
    sj{i}:
        cmp byte ptr [edx], 7
        jne sw{i}
        mov edx, dword ptr [edx + 5]
        test edx, edx
        jz sw{i}
        mov al, {B500 if Z21_STORES else ROCKET}
        cmp dword ptr [edx], 0x382d4b4d
        jne sw{i}
        mov al, {B500}
        cmp byte ptr [edx + 4], 0x32
        je sw{i}
        mov al, {B1000}
    sw{i}:
        mov byte ptr [{S('KIND')} + {i}], al""")
    dflt = '\n'.join(f"        mov byte ptr [{S('KIND')} + {i}], {dk}" for i, (nm, stn, rank, dk, side) in enumerate(SLOTS))
    hd, pd = deg(FOLD_HDG), deg(FOLD_PITCH)
    fz = '\n'.join(f"        mov byte ptr [{S('KIND')} + {i}], 0" for i, (nm, stn, rank, dk, side) in enumerate(SLOTS)
                   if side and abs(PT_HP[stn][0]) >= HX) or '        nop'
    return f"""
        pushfd
        pushad
        mov eax, dword ptr [0x51ce26]
        test eax, eax
        jle noobj
        movzx ecx, word ptr [0x580bec]
        cmp ax, cx
        jne noobj
        test ecx, ecx
        jz noobj
        cmp cx, word ptr [0x553838]
        jae noobj
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz noobj
        cmp byte ptr [esi], 4
        jne noobj
        call prop
        call fold
        {'nop' if NOAIL else 'call ail'}
        call elev
{''.join(st)}
        cmp word ptr [{S('FOLDP')}], 0
        je fin
{fz if os.environ.get('F6F_HIDEFOLD', '0') == '1' else '        nop'}
        jmp fin
    noobj:
        mov byte ptr [{S('P_MODE')}], 1
        xor eax, eax
        mov word ptr [{S('PROPC4')} + 12], ax
        mov word ptr [{S('WRC4')} + 12], ax
        mov word ptr [{S('WLC4')} + 12], ax
{'' if NOAIL else f"        mov word ptr [{S('ARC4')} + 10], ax\n        mov word ptr [{S('ALC4')} + 10], ax"}
        mov word ptr [{S('ELC4')} + 10], ax
        mov word ptr [{S('ELC4L')} + 10], ax
{dflt}
        jmp fin

    prop:
        push ecx
        push esi
        xor edx, edx
        mov eax, dword ptr [esi + 0x15]
        sub eax, dword ptr [esi + 0x2f]
        cmp eax, {agl}
        jg prun
        cmp word ptr [esi + 0xe], 0
        je pstop
        cmp dword ptr [esi + 0x1ee], {FOLD_THR << 8}
        jge prun
        mov eax, dword ptr [esi + 0x34]
        add eax, 0xff
        cmp eax, 0x1fe
        jbe pstop
    prun:
        inc edx
    pstop:
        mov edi, ecx
        and edi, 31
        shl edi, 4
        add edi, {S('PTBL')}
        mov eax, dword ptr [0x552928]
        cmp word ptr [edi], cx
        jne pinit
        mov ebp, eax
        sub ebp, dword ptr [edi + 4]
        cmp ebp, 256
        ja pinit
        mov dword ptr [edi + 4], eax
        mov eax, dword ptr [edi + 12]
        test edx, edx
        jz pslow
        mov esi, ebp
        imul esi, esi, {ACC}
        add eax, esi
        cmp eax, {WMAX}
        jle pstw
        mov eax, {WMAX}
        jmp pstw
    pslow:
        mov esi, ebp
        imul esi, esi, {DEC}
        sub eax, esi
        jns pstw
        xor eax, eax
    pstw:
        mov dword ptr [edi + 12], eax
        imul eax, ebp
        sar eax, 8
        add dword ptr [edi + 8], eax
        jmp pout
    pinit:
        mov word ptr [edi], cx
        mov dword ptr [edi + 4], eax
        mov dword ptr [edi + 8], 0
        neg edx
        and edx, {WMAX}
        mov dword ptr [edi + 12], edx
    pout:
        mov eax, dword ptr [edi + 8]
        mov word ptr [{S('PROPC4')} + 12], ax
        xor eax, eax
        cmp dword ptr [edi + 12], {SHOW}
        jge pm
        inc eax
    pm:
        mov byte ptr [{S('P_MODE')}], al
        pop esi
        pop ecx
        ret

    fold:
        push ecx
        push esi
        xor edi, edi
        cmp word ptr [{S('GEARDOWN')}], 1
        jne ftgt
        mov edx, dword ptr [esi + 0x34]
        add edx, 0xff
        cmp edx, 0x1fe
        ja ftgt
        mov edx, dword ptr [esi + 0x15]
        sub edx, dword ptr [esi + 0x2f]
        cmp edx, {fagl}
        jg ftgt
        cmp dword ptr [esi + 0x1ee], {FOLD_THR << 8}
        jge ftgt
        mov edi, 1024
    ftgt:
        mov eax, ecx
        and eax, 15
        lea edx, [eax*8 + {S('FTBL')}]
        mov eax, dword ptr [0x552928]
        cmp word ptr [edx], cx
        jne fsnap
        mov esi, eax
        sub esi, dword ptr [edx + 4]
        cmp esi, 256
        ja fsnap
        mov dword ptr [edx + 4], eax
        movzx eax, word ptr [edx + 2]
        cmp eax, edi
        jl fup
        imul esi, esi, 341
        shr esi, 8
        sub eax, esi
        cmp eax, edi
        jge fstore
        mov eax, edi
        jmp fstore
    fup:
        imul esi, esi, 256
        shr esi, 8
        add eax, esi
        cmp eax, edi
        jle fstore
        mov eax, edi
        jmp fstore
    fsnap:
        mov word ptr [edx], cx
        mov dword ptr [edx + 4], eax
        mov eax, edi
    fstore:
        mov word ptr [edx + 2], ax
        mov word ptr [{S('FOLDP')}], ax
        imul eax, eax, {deg(FOLD_ROLL)}
        sar eax, 10
        mov word ptr [{S('WRC4')} + 12], ax
        neg eax
        mov word ptr [{S('WLC4')} + 12], ax
        pop esi
        pop ecx
        ret

    ail:
        push ecx
        push esi
        cmp cx, word ptr [0x520a1c]
        jne aai
        mov eax, dword ptr [0x5451e8]
        imul eax, eax, {AMAX}
        sar eax, 8
        jmp acl
    aai:
        and ecx, 31
        lea edi, [ecx*8 + {S('ATBL')}]
        mov eax, dword ptr [0x552928]
        mov ebp, eax
        sub ebp, dword ptr [edi + 4]
        je areuse
        mov dword ptr [edi + 4], eax
        movsx eax, word ptr [esi + 0x21]
        movsx edx, word ptr [edi]
        mov word ptr [edi], ax
        sub eax, edx
        cwde
        cmp ebp, 64
        ja areset
        imul eax, eax, {KD}
        cdq
        idiv ebp
        cmp eax, {-AMAX}
        jge ab1
        mov eax, {-AMAX}
    ab1:
        cmp eax, {AMAX}
        jle ab2
        mov eax, {AMAX}
    ab2:
        movsx edx, word ptr [edi + 2]
        add eax, edx
        sar eax, 1
        mov word ptr [edi + 2], ax
        neg eax
        jmp acl
    areset:
        xor eax, eax
        mov word ptr [edi + 2], ax
        jmp acl
    areuse:
        movsx eax, word ptr [edi + 2]
        neg eax
    acl:
        cmp eax, {-AMAX}
        jge ac1
        mov eax, {-AMAX}
    ac1:
        cmp eax, {AMAX}
        jle ac2
        mov eax, {AMAX}
    ac2:
        mov word ptr [{S('ALC4')} + 10], ax
        neg eax
        mov word ptr [{S('ARC4')} + 10], ax
        pop esi
        pop ecx
        ret

    elev:
        cmp cx, word ptr [0x520a1c]
        jne eai
        mov eax, dword ptr [0x5451ec]
        imul eax, eax, {-EUP}
        sar eax, 8
        jmp ecl
    eai:
        mov eax, dword ptr [esi + 0x19b]
        sub eax, 256
        imul eax, eax, -3
    ecl:
        cmp eax, {-EUP}
        jge ec1
        mov eax, {-EUP}
    ec1:
        cmp eax, {EDN}
        jle ec2
        mov eax, {EDN}
    ec2:
        mov word ptr [{S('ELC4')} + 10], ax
        mov word ptr [{S('ELC4L')} + 10], ax
        ret

    fin:
        popad
        popfd
    """


# ------------------------------------------------------------------ assembly
def compact(name, faces, off=(0, 0, 0)):
    sp = Space(name); km = {}
    return sp, [move(f, sp, off, km) for f in faces]


def rot(v, hdg, pitch):
    """FA C4 (SHCore rotateDeg, roll 0) on mesh coords (x, fwd, up)"""
    x, y, z = v; p = math.radians(-pitch); h = math.radians(hdg)
    up, fw = z * math.cos(p) - y * math.sin(p), z * math.sin(p) + y * math.cos(p)
    # FA C4 heading: +hdg turns fwd -> +x (F6F_4 fold direction confirmed right in game, 2026-12-06)
    return np.array([x * math.cos(h) + fw * math.sin(h), -x * math.sin(h) + fw * math.cos(h), up])


def rollv(v, roll):
    """FA C4 roll (emu.rotm convention) on mesh coords (x, fwd, up): +roll lifts +x"""
    x, y, z = v; r = math.radians(roll)
    return np.array([x * math.cos(r) - z * math.sin(r), y, x * math.sin(r) + z * math.cos(r)])


def xuf(p): return (int(round(p[0])), int(round(p[2])), int(round(p[1])))     # mesh -> C4 (x, up, fwd)


def bbox(faces_or_pts):
    P = np.concatenate([f.P() for f in faces_or_pts]) if faces_or_pts and isinstance(faces_or_pts[0], F) else np.array(faces_or_pts, float)
    return P.min(0), P.max(0)


def flag_cond(a, sym, mask, then_fn, else_fn):
    L_then, L_x, L_else, L_end = a.new(), a.new(), a.new(), a.new()
    a.emit(b'\xF0\x00\xF6\x05'); a.abs32(sym); a.emit(bytes([mask]))
    a.emit(b'\x0F\x84'); a.rel32_to(L_x)                  # jz -> x86 tail that resumes at the else branch
    a.f0_resume(L_then, 'RESUME')
    a.label(L_x); a.f0_resume(L_else, 'RESUME')
    a.label(L_then); then_fn(); a.jmp(L_end)
    a.label(L_else); else_fn()
    a.label(L_end)


def build(src, pic_src, outdir, name):
    os.makedirs(outdir, exist_ok=True)
    M, parts, c_old = load_faces(src)
    n0 = len(parts['static'])
    parts['static'] = [f for f in parts['static'] if not is_stock_stab(f)]
    print('stock stab faces dropped', n0 - len(parts['static']))
    for sx in (1, -1): parts['static'] += stab_slab(M, sx)
    parts['static'] += patch_faces(M)
    if Z21_PAINT and os.environ.get('Z21_ROOT', '1') == '1': parts['static'] += root_fill(M)
    body, wing, ail, elev = partition(parts['static'])
    for sx in (1, -1): wing[sx] += tip_panel(M, sx)
    if Z21_PAINT:
        import zero_paint
        st = {}
        for grp in [body, wing[1], wing[-1], elev, ail[1], ail[-1]]: zero_paint.retexture(grp, ZR, st)
        body += rear_deck(M)
        print('bulkhead textured', bulkhead_tex(body))
        print('ZERO21_2 skin retextured', st)
    HP = {sx: np.array([sx * HINGE[0], HINGE[1], HINGE[2]], float) for sx in (1, -1)}
    # ---- spaces
    main, body = compact('main', body)
    body = fan_concave(body)
    prop_faces = {fr: [move(f, main, (0, 0, 0), {}) for f in parts['prop'][fr]] for fr in (0, 1)}
    WS, WF, AS, AF, APOS = {}, {}, {}, {}, {}
    for sx in (1, -1):
        WS[sx], WF[sx] = compact('wing%d' % sx, wing[sx], HP[sx])
        if NOAIL: continue
        (x0, f0), (x1, f1) = AIL_HINGE
        zs = [np.array(f.sp.V[i])[2] for f in ail[sx] for i in f.ids]
        ap = np.array([sx * (x0 + x1) / 2, (f0 + f1) / 2, (min(zs) + max(zs)) / 2])
        APOS[sx] = np.round(ap)                                 # aileron hinge in the main frame (whole units)
        AS[sx], AF[sx] = compact('ail%d' % sx, ail[sx], APOS[sx])
    EPOS = np.array([0, ELEV_HINGE, 3.0])
    # two halves (own C4 each, same hinge): one box across the fin straddled it and the painter drew the
    # near stab behind the fin
    ESd, EFd = {}, {}
    for sx in (1, -1):
        ESd[sx], EFd[sx] = compact('elev%d' % sx, [f for f in elev if sx * np.mean([f.sp.V[i][0] for i in f.ids]) > 0], EPOS)
    ES, EF = ESd[1], EFd[1] + EFd[-1]
    BS, BF = blades()
    GS, GF, GW = {}, {}, {}
    for sx in (1, -1): GS[sx], GF[sx], GW[sx] = main_leg(sx)
    TS, TF, TW = tail_leg()
    KS_, KF = {}, {}
    for k, nm in KINDS.items(): KS_[k], KF[k] = store_shape(nm)
    kind_ext = {k: bbox(KF[k]) for k in KINDS}
    def body_top(k):          # highest point of the store on its centre plane x = 0 (the rack sits on the body, not on X fins)
        best = -1e9
        for f in KF[k]:
            P = f.P()
            for i in range(len(P)):
                p, q = P[i], P[(i + 1) % len(P)]
                if abs(p[0]) < 1e-6: best = max(best, p[2])
                if p[0] * q[0] < 0: t = p[0] / (p[0] - q[0]); best = max(best, p[2] + t * (q[2] - p[2]))
        return float(best)
    ktop = {k: body_top(k) for k in KINDS}
    # ---- store slot positions (container frame) and racks
    pt_hp = PT_HP
    slot_info = []
    for i, (nm, stn, rank, dk, side) in enumerate(SLOTS):
        x, u, fw = pt_hp[stn]; x = x * (side or 1)
        pos = np.array([x, fw, u], float)
        wing = side if abs(x) >= HX else 0                      # outer (folding) wing or body / centre section
        if wing == 0:
            cont, off, surf_faces = main, np.zeros(3), body
        else:
            cont, off, surf_faces = WS[side], HP[side], [move(f, Space('t'), (0, 0, 0), {}) for f in WF[side]]
        # surface above the store (container frame)
        ups = surface_ups([F(f.sp, f.ids, f.rec) for f in WF[wing]], *(pos - off)[:2]) if wing else surface_ups(body, x, fw)
        ups = [z for z in ups if z > (pos - off)[2]]
        top_surf = min(ups) if ups else (pos - off)[2] + 4
        p0 = pos - off
        rb = p0[2] + ktop[dk]                                    # rack bottom = top of the default store (PT point)
        rb_full = rb
        rb = top_surf - (top_surf - rb) * RACK_SCALE             # F6F_11: half-height pylon, stores raised to it
        L = 6.0
        rf = box(cont, (p0[0] - 0.5, p0[1] - L / 2, rb - 0.3), (p0[0] + 0.5, p0[1] + L / 2, top_surf + 0.5), DGREY)
        cen = {k: np.array([p0[0], p0[1], rb - ktop[k]]) for k in KINDS}
        print('slot', nm, 'rack', round(rb, 2), '..', round(top_surf, 2), 'top of X fins above rack bottom',
              {KINDS[k]: round(kind_ext[k][1][2] - ktop[k], 2) for k in KINDS})
        racks = dict(faces=rf, bottom=rb, cen=cen, drop=rb - rb_full)
        slot_info.append(dict(nm=nm, i=i, side=side, wing=wing, pos=pos - off, racks=racks, top=top_surf))
        print('slot', nm, 'store centre', (pos - off).round(1), 'surface', round(top_surf, 1))
    # ---- objects + trees
    S = Syms()
    def store_obj(si, a_cont):
        cen = si['racks']['cen']
        lo = np.min([cen[k] + kind_ext[k][0] for k in KINDS], 0) - 0.5
        if os.environ.get('F6F_SBOX', '1') == '1': lo[2] -= si['racks']['drop']   # sort box also spans the old (full pylon) store place
        if si['wing'] and POD_SLIDE: lo[1] = min(lo[1], cen[ROCKET][1] + kind_ext[ROCKET][0][1] - POD_SLIDE - 0.5)
        hi = np.max([cen[k] + kind_ext[k][1] for k in KINDS], 0) + 0.5
        hi[2] = max(cen[k][2] + kind_ext[k][1][2] for k in KINDS) + float(os.environ.get('F6F_SPAD', '0.05'))   # F6F_11: tight top (store hangs just under the belly / wing)
        if os.environ.get('F6F_RACKBOX', '0') == '1': hi[2] = max(hi[2], si['top'] + 0.5)   # F6F_11: box = store only (rack inside it would straddle the wing)
        def e(a, si=si):
            i = si['i']
            a.emit(b'\xF0\x00\x0F\xB6\x05'); a.abs32('KIND', i)
            a.emit(b'\xFF\x34\x85'); a.abs32('JT%d' % i)
            a.emit(b'\x68'); a.abs32('RESUME'); a.emit(b'\xC3')
            R = si['racks']; LR = 'RACK%d' % i
            for k in KINDS:
                a.label('SK%d_%d' % (i, k))
                la, lb, le = a.new('A'), a.new('B'), a.new('E')
                a.node3([0, 32767, 0], [0, -int(math.floor(R['bottom'])), 0], la, lb); a.jmp(le)
                # an 06 node runs BOTH subtrees (only their order depends on the eye): store below the rack bottom
                # plane, rack above it (F6F_4 had store + rack in both and drew each twice)
                if k == ROCKET and si['wing'] and POD_SLIDE:
                    # F6F_13: folded, the pod stands up (LE down) and went through the inner wing: it slides aft
                    # along its own axis with the fold progress FOLDP (0..1024)
                    c_ = xuf(R['cen'][k])
                    ops = b'\x0F\xBF\xC0\x6B\xC0' + struct.pack('<b', POD_SLIDE) + b'\xC1\xF8\x0A\xF7\xD8\x05' + struct.pack('<i', c_[2])
                    a.label(la); a.patch_c4('FOLDP', 6, ops, 'RESUME', lambda c_=c_, k=k: a.c4(c_, (0, 0, 0), 'part_k%d' % k)); a.ret()
                else:
                    a.label(la); a.c4(xuf(R['cen'][k]), (0, 0, 0), 'part_k%d' % k); a.ret()
                a.label(lb); a.call(LR); a.ret()
                a.label(le); a.jmp('SKEND%d' % i)
            a.label(LR)
            si['tree'].run(a, to_bsp(R['faces'])); a.ret()
            a.label('SKEND%d' % i)
        return Obj('store' + si['nm'], lo, hi, e)

    trees = {}; AOBJ = {}
    # wing panels
    for sx in (1, -1):
        tag = 'R' if sx > 0 else 'L'
        lo, hi = bbox(AF[sx]) if not NOAIL else (np.zeros(3), np.zeros(3)); lo, hi = lo + APOS.get(sx, 0), hi + APOS.get(sx, 0)
        ac = [rot(np.array([x, y, z]) - APOS.get(sx, 0), 0, 0) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        pts = []
        for d_ in (-AIL_MAX, 0, AIL_MAX):
            for p in ac: pts.append(rot(p, 0, d_) + APOS.get(sx, 0))
        alo, ahi = bbox(pts)
        def ail_e(a, sx=sx, tag=tag):
            a.label('A%sC4' % tag); a.c4(xuf(APOS[sx]), (0, 0, 0), 'part_a' + tag)
        AOBJ[sx] = Obj('ail' + tag, alo - 0.3, ahi + 0.3, ail_e)
        objs = []
        for si in slot_info:
            if si['wing'] == sx: objs.append(store_obj(si, WS[sx]))
        trees['w' + tag] = (WS[sx], order(WS[sx], WF[sx], objs))
        for si in slot_info:
            if si['wing'] == sx: si['tree'] = MyTree(WS[sx], 0)       # base patched later
    if not NOAIL: trees['aR'] = (AS[1], order(AS[1], AF[1], [])); trees['aL'] = (AS[-1], order(AS[-1], AF[-1], []))
    trees['elev'] = (ESd[1], order(ESd[1], EFd[1], [])); trees['elevL'] = (ESd[-1], order(ESd[-1], EFd[-1], []))
    trees['blades'] = (BS, order(BS, BF, []))
    for k in KINDS: trees['k%d' % k] = (KS_[k], order(KS_[k], KF[k], []))
    def wheel_obj(sp, w):
        x, y, z, kind = w; r, hw = core.WHEELS[kind]; c_ = np.array([x, y, z], float)
        def we(a, c_=c_, kind=kind): core.emit_spin_c4(a, xuf(c_), 'wheel_' + kind)
        return Obj('wheel', c_ - [hw + 0.3, r + 0.3, r + 0.3], c_ + [hw + 0.3, r + 0.3, r + 0.3], we)
    core.WHEELS.clear(); core.WHEELS.update({'main': (3, 1), 'tail': (1.5, 0.6)})
    for sx in (1, -1):
        tag = 'R' if sx > 0 else 'L'
        trees['g' + tag] = (GS[sx], order(GS[sx], GF[sx], [wheel_obj(GS[sx], w) for w in GW[sx]]))
    trees['gT'] = (TS, order(TS, TF, [wheel_obj(TS, w) for w in TW]))

    # main objects
    mobj = []
    hub = np.array(HUB, float)
    def prop_e(a):
        def blades_b():
            a.label('PROPC4'); a.c4(xuf(hub), (0, 0, 0), 'part_blades')
        def disc_b():
            labs = [a.new('F') for _ in (0, 1)]
            a.emit(struct.pack('<BBH', 0x40, 0, 2))
            for L in labs: a.rel16(L, -2)
            L_next = a.new('N')
            for L, fr in zip(labs, (0, 1)):
                a.label(L)
                for f in to_bsp(prop_faces[fr]): MAINT.face(a, f)
                a.emit(b'\x48\x00'); a.rel16(L_next)
            a.label(L_next)
        flag_cond(a, 'P_MODE', 1, blades_b, disc_b)
    # the prop is drawn outside the painter tree (BODYPROP: plane fwd = PROP_PLANE); its wide box straddled the cowl
    SAR1 = b'\x66\xD1\xF8'; NEG = b'\x66\xF7\xD8'
    for sx, tag, pos, gsp, gtr in ((1, 'R', np.array(MAIN_PIVOT, float), GS[1], 'gR'), (-1, 'L', np.array(MAIN_PIVOT, float) * [-1, 1, 1], GS[-1], 'gR'),
                                   (0, 'T', np.array(TAIL_ATT, float), TS, 'gT')):
        lo, hi = bbox(GF[1] if sx else TF)
        # Zero: main legs retract INWARD (C4 roll: right -gearPos/2, left +gearPos/2), tail wheel aft (pitch)
        fld, ops = (0x0A, SAR1 + NEG) if sx == 0 else (0x0C, SAR1 + NEG) if sx > 0 else (0x0C, SAR1)
        def g_e(a, pos=pos, gtr=gtr, fld=fld, ops=ops):
            a.cond('GEARDOWN', 'RESUME', lambda: a.patch_c4('GEARPOS', fld, ops, 'RESUME',
                                                             lambda: a.c4(xuf(pos), (0, 0, 0), 'part_' + gtr)))
        mobj.append(Obj('gear' + tag, lo + pos - 0.5, hi + pos + 0.5, g_e))
    for sx in (1, -1):
        tag = 'R' if sx > 0 else 'L'
        loc = [np.array(v) for v in WS[sx].V]
        for si in slot_info:
            if si['wing'] == sx:
                for k in KINDS: loc += [si['racks']['cen'][k] + kind_ext[k][0], si['racks']['cen'][k] + kind_ext[k][1]]
        pts = []
        wl = [np.array(v) for v in WS[sx].V]
        # sort box = unfolded wing only: a box swept over the fold overlaps the fuselage and the painter
        # tree then put a wing on the wrong side of the body in flight (folded = parked, order less critical)
        for p in loc: pts.append(p + HP[sx])
        lo, hi = bbox(pts)
        lo[2] = min(lo[2], float(os.environ.get('F6F_WBOX_ZLO', '-14')))   # F6F_11: keep the F6F_10 sort box (raised stores shrank it -> body/wing order errors)
        def w_e(a, sx=sx, tag=tag):
            # spread: drawn here in the painter tree; any fold progress: drawn by the fold wrapper instead
            L_then, L_sk, L_end = a.new(), a.new(), a.new()
            a.emit(b'\xF0\x00\x66\x83\x3D'); a.abs32('FOLDP'); a.emit(b'\x00')
            a.emit(b'\x0F\x85'); a.rel32_to(L_sk)
            a.f0_resume(L_then, 'RESUME')
            a.label(L_sk); a.f0_resume(L_end, 'RESUME')
            a.label(L_then); a.call('WSUB' + tag)
            a.label(L_end)
        if os.environ.get('F6F_WRAPALL', '1') != '1': mobj.append(Obj('wing' + tag, lo - 0.3, hi + 0.3, w_e))
        # F6F_11: the outer wings are always drawn by the far wing / body / near wing wrapper (planes x = +-FX), also
        # spread: in the tree their boxes overlapped the inner wing and the sort broke whenever a store moved
        print('wing', tag, 'box', lo.round(1), hi.round(1))
    for sx, lab, part in ((1, 'ELC4', 'part_elev'), (-1, 'ELC4L', 'part_elevL')):
        lo, hi = bbox(EFd[sx]); pts = []
        for d_ in (-ELEV_UP, 0, ELEV_DN):
            for x in (lo[0], hi[0]):
                for y in (lo[1], hi[1]):
                    for z in (lo[2], hi[2]): pts.append(rot((x, y, z), 0, d_) + EPOS)
        elo, ehi = bbox(pts)
        def el_e(a, lab=lab, part=part):
            a.label(lab); a.c4(xuf(EPOS), (0, 0, 0), part)
        mobj.append(Obj('elev' + lab, elo - 0.3, ehi + 0.3, el_e))
    if not NOAIL: mobj += [AOBJ[1], AOBJ[-1]]
    for si in slot_info:
        if si['wing'] == 0: mobj.append(store_obj(si, main)); si['tree'] = None
    main_tree = order(main, body, mobj)
    return locals()


def assemble_all(L, src, out, pic_name, grow=int(os.environ.get('F6F_GROW', '0x6000'), 16)):
    Ctx.pic_name = pic_name
    d = bytearray(open(src, 'rb').read())
    d = bytearray(grow_vas(d, grow))
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    H, _ = hdr.parse(src)
    d0, _, secs0, code0, c0 = sload(src)
    th = {v: k for k, v in thunks(d0, secs0, code0, c0).items()}
    R0, TR0 = H['r0'], H['trailer']
    R1 = bytes(c).find(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1]), TR0); assert R1 > 0
    VARS = {'GEARDOWN': th['_PLgearDown'], 'GEARPOS': th['_PLgearPos'], 'RESUME': th['do_start_interp'],
            'HOOK': th['_PLhook'], 'LFLAP': th['_PLleftFlap'], 'RFLAP': th['_PLrightFlap'], 'RUDDER': th['_PLrudder']}
    main = L['main']; trees = L['trees']; N0 = len(main.V)
    L1 = ['wR', 'wL', 'elev', 'elevL', 'blades', 'gR', 'gT'] + ([] if NOAIL else ['aR', 'aL'])
    L2 = ['k1', 'k2', 'k3', 'k4']
    PB = N0; QB = PB + max(len(trees[k][0].V) for k in L1)
    WBASE = QB + max(len(trees[k][0].V) for k in L2 + ['gR', 'gL', 'gT'] if k in L2)
    base = {k: PB for k in L1}; base.update({k: QB for k in L2})
    # wheels: nested in the gear parts -> after the gear buffers
    WBASE = PB + max(len(trees[k][0].V) for k in ('gR', 'gT'))
    WV = {k: core.wheel_verts(*v) for k, v in core.WHEELS.items()}
    top = max(QB + max(len(trees[k][0].V) for k in L2), WBASE + max(len(v) for v in WV.values()))
    print('slots: main', N0, 'L1 at', PB, 'L2 at', QB, 'wheels at', WBASE, 'top', top)
    assert top <= 880
    for si in L['slot_info']:
        if si['wing']: si['tree'].base = PB
    MAINT = MyTree(main, 0)
    L['prop_e'].__globals__['MAINT'] = MAINT
    for si in L['slot_info']:
        if si['wing'] == 0: si['tree'] = MAINT
    S = Syms(); usrc = update_src(S)
    allP = [np.array(v) for v in main.V]
    for t in np.linspace(0, 1, 3):
        for sx in (1, -1):
            for v in trees['wR' if sx > 0 else 'wL'][0].V: allP.append(rollv(v, sx * FOLD_ROLL * t) + L['HP'][sx])
    allP = np.array(allP)
    ext = np.abs(allP).max(0)
    EXT = (int(ext[0] * 2.3) + 4, int(ext[2] * 2.3) + 4, int(ext[1] * 2.3) + 4)
    part_hdr = core.PART_HDR_PREFIX + struct.pack('<3H', *EXT)

    if os.environ.get('F6F_TJ', '2') == '2':
        print('tjfix_tree main', tjfix_tree(main, L['main_tree']))
        for k in ('wR', 'wL', 'elev', 'elevL', 'gR', 'gT'): print('tjfix_tree', k, tjfix_tree(trees[k][0], trees[k][1]))
    if os.environ.get('Z21_CRACK', '1') == '1':
        print('crackfill main', crackfill_tree(main, L['main_tree']))
        for k in ('wR', 'wL', 'elev', 'elevL'): print('crackfill', k, crackfill_tree(trees[k][0], trees[k][1]))
    elif os.environ.get('F6F_TJ', '2') == '1': print('tjfix main', tjfix(main, tree_faces(L['main_tree'])))
    def assemble(delta):
        a = Asm(R0)
        for k, v in VARS.items(): a.ext[k] = v + delta
        emit_buffer(a, main, 0, tree_faces(L['main_tree']) + [f for fr in (0, 1) for f in to_bsp(L['prop_faces'][fr])])
        a.emit(b'\x38'); a.rel16('AFTER_TRL')
        a.label('TRL'); a.emit(bytes(c[TR0:TR0 + 18]))
        a.label('RET1E'); a.emit(b'\x1e\x1e')
        if NOAIL:                                              # F6F_15: no aileron C4s; the unused x86 ail routine writes here
            a.label('ARC4'); a.emit(bytes(16)); a.label('ALC4'); a.emit(bytes(16))
        a.label('AFTER_TRL')
        enc, fix = x86_blob(usrc, S)
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(enc)
        for k, nm, add in fix: a.abs.append((st + k, nm, add))
        Lc = a.new('U'); a.f0_resume(Lc, 'RESUME'); a.label(Lc)
        # folded wings lie beside the fuselage: far wing, body, near wing (plane x = +-FX), see fold_wrap
        L_fold, L_sk = a.new(), a.new()
        a.emit(b'\xF0\x00\x66\x83\x3D'); a.abs32('FOLDP'); a.emit(b'\x00')
        a.emit(b'\x0F\x85'); a.rel32_to(L_sk)
        a.f0_resume(L_fold if os.environ.get('F6F_WRAPALL', '1') == '1' else 'BODYPROP', 'RESUME')
        a.label(L_sk); a.f0_resume(L_fold, 'RESUME')
        a.label(L_fold)
        FX = HX
        if os.environ.get('F6F_SEL', '1') == '1':
            # F6F_12: x86 order selector (eye i16 x/up/fwd at 0x51cdaa/ac/ae). Folded and eye above the
            # panels near the centre line: body first, then the standing panels + their stores.
            UPMIN = int(os.environ.get('F6F_UPMIN', '16'))
            sp_, sn_, sa_, ss_, sb_ = a.new(), a.new(), a.new(), a.new(), a.new()
            xp, xn, xa, xs = a.new(), a.new(), a.new(), a.new()
            KX = int(os.environ.get('F6F_KX', '1'))
            xx = a.new()
            ABS = b'\x89\xCA\xC1\xFA\x1F\x31\xD1\x29\xD1'      # ecx = |ecx|
            # folded + eye above the stubs (up >= UPMIN, 2 up >= |fwd|, KX up >= |x|): body first, then far, near panel
            a.emit(b'\xF0\x00\x60\x66\x83\x3D'); a.abs32('FOLDP'); a.emit(b'\x00')     # pushad: keep the interpreter registers
            a.emit(b'\x0F\x84'); a.rel32_to(xx)
            a.emit(b'\x0F\xBF\x05' + struct.pack('<I', 0x51cdac))
            a.emit(b'\x83\xF8' + struct.pack('<b', UPMIN)); a.emit(b'\x0F\x8C'); a.rel32_to(xx)
            a.emit(b'\x8D\x04\x00')                               # eax = 2 up
            a.emit(b'\x0F\xBF\x0D' + struct.pack('<I', 0x51cdae)); a.emit(ABS)
            a.emit(b'\x39\xC8'); a.emit(b'\x0F\x8C'); a.rel32_to(xx)
            a.emit(b'\x0F\xBF\x05' + struct.pack('<I', 0x51cdac))
            a.emit(b'\x6B\xC0' + struct.pack('<b', KX))           # eax = KX up
            a.emit(b'\x0F\xBF\x0D' + struct.pack('<I', 0x51cdaa)); a.emit(ABS)
            a.emit(b'\x39\xC8'); a.emit(b'\x0F\x8C'); a.rel32_to(xx)
            a.emit(b'\x0F\xBF\x05' + struct.pack('<I', 0x51cdaa))
            a.emit(b'\x85\xC0'); a.emit(b'\x0F\x8D'); a.rel32_to(xa)   # x >= 0: L far
            a.emit(b'\x61'); a.f0_resume(sb_, 'RESUME')
            a.label(xx)
            a.emit(b'\x0F\xBF\x05' + struct.pack('<I', 0x51cdaa))
            a.emit(b'\x83\xF8' + struct.pack('<b', FX)); a.emit(b'\x0F\x8D'); a.rel32_to(xp)
            a.emit(b'\x83\xF8' + struct.pack('<b', -FX)); a.emit(b'\x0F\x8E'); a.rel32_to(xn)
            a.label(xs); a.emit(b'\x61'); a.f0_resume(ss_, 'RESUME')       # popad
            a.label(xp); a.emit(b'\x61'); a.f0_resume(sp_, 'RESUME')
            a.label(xn); a.emit(b'\x61'); a.f0_resume(sn_, 'RESUME')
            a.label(xa); a.emit(b'\x61'); a.f0_resume(sa_, 'RESUME')
            for lab, seq in ((sp_, ('WSUBL', 'BODYPROP', 'WSUBR')), (sn_, ('WSUBR', 'BODYPROP', 'WSUBL')),
                             (sa_, ('BODYPROP', 'WSUBL', 'WSUBR')), (sb_, ('BODYPROP', 'WSUBR', 'WSUBL')), (ss_, ('WSUBR', 'WSUBL', 'BODYPROP'))):
                # F6F_12: prop outside the sequence (eye behind the prop plane: prop first, it was drawn over the folded stores)
                lcore = a.new()
                a.label(lab); a.node3([0, 0, 32767], [0, 0, -PROP_PLANE], lcore, 'PROPONLY'); a.ret()
                a.label(lcore)
                for f in seq: a.call('MAINBODY' if f == 'BODYPROP' else f)
                a.ret()
        else:
            nl, wr, wl, mb = a.new(), a.new(), a.new(), a.new()
            a.node3([32767, 0, 0], [-FX, 0, 0], nl, wr); a.ret()
            a.label(nl); a.node3([-32767, 0, 0], [FX, 0, 0], mb, wl); a.ret()
            a.label(mb); a.call('BODYPROP'); a.ret()
            a.label(wl); a.call('WSUBL'); a.ret()
            a.label(wr); a.call('WSUBR'); a.ret()
        for tag, sx in (('R', 1), ('L', -1)):
            a.label('WSUB' + tag); a.label('W%sC4' % tag); a.c4(xuf(L['HP'][sx]), (0, 0, 0), 'part_w' + tag); a.ret()
        lbp, lpp = a.new(), a.new()
        a.label('BODYPROP'); a.node3([0, 0, 32767], [0, 0, -PROP_PLANE], lbp, lpp); a.ret()
        a.label(lbp); a.call('MAINBODY'); a.ret()
        a.label(lpp); a.label('PROPONLY'); L['prop_e'](a); a.ret()
        a.label('MAINBODY')
        MAINT.emit(a, L['main_tree'])
        a.ret()
        for k in L1 + L2:
            sp, t = trees[k]
            a.emit(part_hdr); a.label('part_' + k)
            emit_buffer(a, sp, base[k], tree_faces(t))
            MyTree(sp, base[k]).emit(a, t)
            a.ret()
        for k, wv in WV.items():
            a.emit(part_hdr); a.label('wheel_' + k)
            a.emit(struct.pack('<BBHH', 0x82, 0, len(wv), WBASE * 8))
            for v in wv: a.emit(struct.pack('<hhh', *v))
            a.emit(core.wheel_faces(wv, WBASE, core.HUB_UV[k]))
            a.ret()
        while a.here() % 4: a.emit(b'\x00')
        for i in range(len(SLOTS)):
            a.label('JT%d' % i); a.abs32('SKEND%d' % i)
            for k in KINDS: a.abs32('SK%d_%d' % (i, k))
        a.label('SPIN_TBL'); a.emit(bytes(32 * 8))
        a.label('PTBL'); a.emit(bytes(32 * 16))
        a.label('FTBL'); a.emit(bytes(16 * 8))
        a.label('ATBL'); a.emit(bytes(32 * 8))
        a.label('KIND'); a.emit(bytes(8))
        a.label('P_MODE'); a.emit(bytes(4))
        a.label('FOLDP'); a.emit(bytes(4))
        ob, rel = a.link(); labels.update(a.labels)
        return ob, rel

    labels = {}
    blob, _ = assemble(0)
    delta = len(blob) - (R1 - R0)
    blob, relocs = assemble(delta)
    nc = bytearray(c[:R0] + blob + c[R1:])
    assert nc[R1 + delta:R1 + delta + 9] == bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
    T = labels['TRL']
    p = H['f2']; struct.pack_into('<h', nc, p, T - (p + 2))
    tgt = H['e2'] if H['e2'] is not None else R0
    for p in H['c8']: struct.pack_into('<h', nc, p, tgt - (p + 2))
    if H['a6']: struct.pack_into('<h', nc, H['a6'], labels['RET1E'] - (H['a6'] + 2))
    nm = pic_name.encode(); nc[H['e2'] + 2:H['e2'] + 16] = nm + b'\0' * (14 - len(nm))
    R = int(np.ceil(1.15 * np.linalg.norm(allP, axis=1).max()))
    struct.pack_into('<H', nc, 4, R)
    struct.pack_into('<3H', nc, 8, *EXT)
    p78 = nc.find(b'\x78\x00', 0x20, 0x30)
    if p78 >= 0: struct.pack_into('<3h', nc, p78 + 4, R, R, R)
    bb = [int(np.floor(allP[:, 0].min())), int(np.ceil(allP[:, 0].max())), YMIN, int(np.ceil(allP[:, 2].max())),
          int(np.floor(allP[:, 1].min())), int(np.ceil(allP[:, 1].max()))]
    struct.pack_into('<i', nc, T, R << 8); struct.pack_into('<6h', nc, T + 4, *bb)
    room = nxt - code['va']
    print(f'block {R1 - R0} -> {len(blob)} ({delta:+d}); CODE {len(nc)} / room {room}; radius {R} EXT {EXT} bbox {bb}; cycles {STATS.get("cycles", 0)}')
    assert len(nc) <= room, 'CODE does not fit'
    if len(nc) > 0x7F00: print('WARNING: CODE over 32 KB')
    outb = rebuild2(d, pe, secs, code, nc, delta, relocs, R0, R1)
    assert len(outb) < 65536, len(outb)
    open(out, 'wb').write(outb)
    print(out, len(outb), 'bytes; crash-fix triangulated faces (both passes):', STATS['split'], 'unresolved cycle elements', STATS.get('cycles', 0))
    return labels


def rebuild2(d, pe, secs, code, nc, delta, new_relocs, R0, R1):
    """f14_glb.rebuild, but relocations pointing into the replaced region (unreachable donor LOD code) are
    dropped instead of fatal."""
    rel = next(s for s in secs if s['name'] == '.reloc')
    rdir = pe + 24 + 96 + 8 * 5; rva, rsz = struct.unpack_from('<II', d, rdir)
    ents, p = [], rel['ro'] + (rva - rel['va'])
    while p < rel['ro'] + (rva - rel['va']) + rsz:
        page, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e >> 12: ents.append(page + (e & 0xFFF))
        p += sz
    cva = code['va']; out_r = []
    for r in ents:
        off = r - cva
        if not 0 <= off < code['vs']: out_r.append(r); continue
        if R0 <= off < R1: continue
        if off >= R1: off += delta
        val = struct.unpack_from('<I', nc, off)[0] - cva
        if R0 <= val < R1: continue
        if R1 <= val < code['vs']: struct.pack_into('<I', nc, off, val + delta + cva)
        out_r.append(off + cva)
    out_r += [o + cva for o in new_relocs]
    tbl = bytearray(); pages = {}
    for r in sorted(out_r): pages.setdefault(r & ~0xFFF, []).append((3 << 12) | (r & 0xFFF))
    for pg, es in sorted(pages.items()):
        if len(es) % 2: es.append(0)
        tbl += struct.pack('<II', pg, 8 + 2 * len(es)) + b''.join(struct.pack('<H', e) for e in es)
    rel_rs = max(rel['rs'], (len(tbl) + 0x1FF) // 0x200 * 0x200); rgrow = rel_rs - rel['rs']
    falign = struct.unpack_from('<I', d, pe + 24 + 36)[0]
    new_rs = (len(nc) + falign - 1) // falign * falign
    shift = new_rs - code['rs']
    out = bytearray(d[:code['ro']]) + nc + b'\x00' * (new_rs - len(nc))
    for s in sorted(secs, key=lambda s: s['ro']):
        if s['ro'] > code['ro']:
            out += d[s['ro']:s['ro'] + s['rs']]
            if s is rel: out += b'\x00' * rgrow
    out += d[max(s['ro'] + s['rs'] for s in secs):]
    struct.pack_into('<I', out, code['hdr'] + 8, len(nc)); struct.pack_into('<I', out, code['hdr'] + 16, new_rs)
    for s in secs:
        if s['ro'] > code['ro']: struct.pack_into('<I', out, s['hdr'] + 20, s['ro'] + shift + (rgrow if s['ro'] > rel['ro'] else 0))
    struct.pack_into('<I', out, rel['hdr'] + 16, rel_rs); struct.pack_into('<I', out, rel['hdr'] + 8, max(rel['vs'], rel_rs))
    soc = struct.unpack_from('<I', out, pe + 24 + 4)[0]; struct.pack_into('<I', out, pe + 24 + 4, soc + shift)
    rel_ro = rel['ro'] + shift + (rva - rel['va'])
    out[rel_ro:rel_ro + rel_rs] = b'\x00' * rel_rs
    out[rel_ro:rel_ro + len(tbl)] = tbl
    struct.pack_into('<I', out, rdir + 4, len(tbl))
    return bytes(out)


def paint_hubs(pic_in, pic_out, hubs):
    d = bytearray(open(pic_in, 'rb').read()); w, h = struct.unpack_from('<II', d, 2); ro = struct.unpack_from('<I', d, 0x22)[0]
    px = np.zeros((h, w), np.uint8)
    for y in range(h):
        s0 = struct.unpack_from('<I', d, ro + 4 * y)[0]; px[h - 1 - y] = np.frombuffer(d[s0:s0 + w], np.uint8)
    for (u0, v0, sz) in hubs:
        c = sz / 2.0
        for vv in range(sz):
            for uu in range(sz):
                dx, dy = uu + 0.5 - c, vv + 0.5 - c; r = math.hypot(dx, dy) / c
                if r > 1.0: col = 255
                elif r > 0.72: col = 160                     # tyre side wall
                elif r > 0.64: col = 155                     # rim
                else:
                    col = 130                                # hub (white)
                    a = math.atan2(dy, dx)
                    for k in range(5):
                        t = 2 * math.pi * k / 5
                        if math.hypot(dx / c - 0.4 * math.cos(t), dy / c - 0.4 * math.sin(t)) < 0.11: col = 157
                    if r < 0.16: col = 155
                px[v0 + vv, u0 + uu] = col
    for y in range(h):
        s0 = struct.unpack_from('<I', d, ro + 4 * y)[0]; d[s0:s0 + w] = px[h - 1 - y].tobytes()
    open(pic_out, 'wb').write(d)


def fin_navy(src, pic_path):
    """Kuoyi 2026-12-06: fin + rudder in the fuselage navy.  Repaint the texels under the UVs of every textured
    face of the fin / rudder (|x| <= 4, fwd <= -36, reaching up >= 6): intermediate blue 78/79/76 -> navy 143/142."""
    from PIL import Image, ImageDraw
    faces, _, _ = extract.run(src)
    d = open(src, 'rb').read(); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    polys = []
    for f in faces.values():
        P = np.array(f['P'], float)
        if not f['fl'] & 4 or np.abs(P[:, 0]).max() > 4 or P[:, 1].max() > -36 or P[:, 2].max() < 6: continue
        o = code['ro'] + f['uvAt']; w = 2 if f['uv8'] else 4
        polys.append([struct.unpack_from('<BB' if f['uv8'] else '<HH', d, o + w * i) for i in range(f['k'])])
    b = bytearray(open(pic_path, 'rb').read()); W, H = struct.unpack_from('<II', b, 2); ro = struct.unpack_from('<I', b, 0x22)[0]
    m = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(m)
    for uv in polys: dr.polygon(uv, fill=255, outline=255)
    M = np.array(m) > 0; MAP = {78: 143, 76: 143, 79: 142}; n = 0
    for y in range(H):
        s0 = struct.unpack_from('<I', b, ro + 4 * y)[0]; v = H - 1 - y
        for u in np.nonzero(M[v])[0]:
            c = b[s0 + u]
            if c in MAP: b[s0 + u] = MAP[c]; n += 1
    open(pic_path, 'wb').write(b)
    print('fin navy: %d faces, %d texels' % (len(polys), n))


def free_block(pic_path, src, size, vmax=256):
    """first size x size PIC block (v < vmax) that no textured face UV touches and that is still blank (FF)"""
    d = open(pic_path, 'rb').read(); w, h = struct.unpack_from('<II', d, 2); ro = struct.unpack_from('<I', d, 0x22)[0]
    px = np.zeros((h, w), np.uint8)
    for y in range(h):
        s0 = struct.unpack_from('<I', d, ro + 4 * y)[0]; px[h - 1 - y] = np.frombuffer(d[s0:s0 + w], np.uint8)
    used = px != 255
    faces, _, _ = extract.run(src)
    dd = open(src, 'rb').read(); pe, opt, secs = pe_sections(dd); code = next(s for s in secs if s['name'] == 'CODE')
    for f in faces.values():
        if not f['fl'] & 4: continue
        o = code['ro'] + f['uvAt']; ww = 2 if f['uv8'] else 4
        U = np.array([struct.unpack_from('<BB' if f['uv8'] else '<HH', dd, o + ww * i) for i in range(f['k'])])
        used[max(0, U[:, 1].min() - 1):U[:, 1].max() + 2, max(0, U[:, 0].min() - 1):U[:, 0].max() + 2] = True
    for v in range(0, min(h, vmax) - size, 2):
        for u in range(0, w - size, 2):
            if not used[v:v + size, u:u + size].any(): return (u, v, size)
    raise Exception('no free %d block' % size)


def read_px(path):
    d = open(path, 'rb').read(); w, h = struct.unpack_from('<II', d, 2); ro = struct.unpack_from('<I', d, 0x22)[0]
    px = np.zeros((h, w), np.uint8)
    for y in range(h):
        s0 = struct.unpack_from('<I', d, ro + 4 * y)[0]; px[h - 1 - y] = np.frombuffer(d[s0:s0 + w], np.uint8)
    return d, px


def write_px(path, px, ref):
    """PIC with px (rows top-down) and ref's header (hino.py write_pic)"""
    H, W = px.shape; po = 0x40; ps = W * H; rt = po + ps
    h_ = bytearray(ref[:0x40]); struct.pack_into('<HIIIIII', h_, 0, 0, W, H, po, ps, 0, 0); struct.pack_into('<II', h_, 0x22, rt, 4 * H)
    body = b''.join(px[H - 1 - r].tobytes() for r in range(H)); table = b''.join(struct.pack('<I', po + r * W) for r in range(H))
    open(path, 'wb').write(bytes(h_) + body + table)


def main(src, pic, outdir, name):
    global ZR
    os.makedirs(outdir, exist_ok=True)
    if Z21_PAINT:
        import zero_paint
        ZR = zero_paint.regions(read_px(pic)[1].shape[0])
    mh = free_block(pic, src, 32)
    core.HUB_UV = {'main': mh, 'tail': (0, 0, 16)}
    tmp = os.path.join(outdir, '_tmp_hub.PIC'); paint_hubs(pic, tmp, [mh])
    core.HUB_UV['tail'] = free_block(tmp, src, 16); os.remove(tmp)
    print('hub UV blocks', core.HUB_UV)
    L = build(src, pic, outdir, name)
    pic_name = os.environ.get('A6M_PIC', '_A6M2B.PIC')      # ZERO21: A6M_PIC=_ZERO21.PIC
    labels = assemble_all(L, src, os.path.join(outdir, name + '.SH'), pic_name)
    po = os.path.join(outdir, '_' + name + '.PIC')
    paint_hubs(pic, po, [core.HUB_UV['main'], core.HUB_UV['tail']])
    if Z21_PAINT:
        import zero_paint
        d, px = read_px(po)
        write_px(po, zero_paint.paint(px, ZR), d)
    return L, labels


if __name__ == '__main__':
    main(*sys.argv[1:5])
