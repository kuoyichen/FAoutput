"""Release #44 film: Macchi M.33 and Curtiss R3C spin showcase + a 30 s simulated dogfight.

The aircraft are drawn by FA.EXE's own renderer (tools/fa_render, emulated) from repo SH/M33.SH and SH/R3C.SH;
sky, clouds, sea, tracers, smoke and captions are drawn here. Every frame is a pure function of its time, so
the film renders in parallel chunks:

    python3 tools/seaplanefilm/film.py frames OUTDIR [--jobs 4] [--from T0 --to T1] [--step N]
    python3 tools/seaplanefilm/film.py still T OUT.png
    python3 tools/seaplanefilm/mix.py OUTDIR/audio.wav  ;  ffmpeg ... (see README.md)
"""
import os, sys, math, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import (W, H, FPS, DEG, G, Plane, Background, basis, look_angles, project, focal, caption, corner_tag, font)  # noqa: E402

URL = 'fashion-hawke.vercel.app/tools/seaplanes.html'

# ---------------- timeline (seconds) ----------------
T_TITLE, T_SPIN1, T_SPIN2, T_FIGHT, T_END, T_TOTAL = 0.0, 3.5, 15.5, 27.5, 57.5, 62.0
SHOT = 6.0
SHOTS = ['Ground camera', 'Chase camera', 'Gun sight', 'Air camera', 'Top camera']


def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


# ---------------- the dogfight (dogfight time 0..30 s) ----------------
DT = 0.01
N = int(31.5 / DT) + 1


def _sched_r3c(t):
    """R3C turn rate (deg/s, + right), flight-path angle (deg), speed (ft/s)"""
    if t < 6: return 4, 0, 300
    if t < 12: return -17, 2, 300
    if t < 18: return 9 * math.sin(2 * math.pi * (t - 12) / 3.2), 0, 295
    if t < 24: return 13, 9, 290
    return -7, -8, 265


def _smooth_arr(a, sec):
    k = int(sec / DT) | 1; ker = np.ones(k) / k
    pad = np.concatenate([np.repeat(a[:1], k, 0), a, np.repeat(a[-1:], k, 0)])
    if a.ndim == 1: return np.convolve(pad, ker, 'same')[k:-k]
    return np.stack([np.convolve(pad[:, i], ker, 'same')[k:-k] for i in range(a.shape[1])], 1)


def _attitude(P, roll_extra=None):
    """positions (N,3) -> velocity, heading, pitch, FA roll (= -bank), load factor; bank from the lift vector"""
    V = np.gradient(P, DT, axis=0); V = _smooth_arr(V, 0.15)
    A = np.gradient(V, DT, axis=0); A = _smooth_arr(A, 0.5)
    hdg = np.arctan2(V[:, 0], V[:, 2]); pit = np.arctan2(V[:, 1], np.hypot(V[:, 0], V[:, 2]))
    L = A + np.array([0, G, 0])
    f = V / np.linalg.norm(V, axis=1, keepdims=True)
    r0 = np.cross(np.array([0, 1.0, 0]), f); r0 /= np.linalg.norm(r0, axis=1, keepdims=True)
    u0 = np.cross(f, r0)
    Lp = L - f * np.sum(L * f, 1, keepdims=True)
    bank = np.arctan2(np.sum(Lp * r0, 1), np.sum(Lp * u0, 1))
    bank = np.unwrap(bank)
    if roll_extra is not None: bank = bank + roll_extra
    nload = np.linalg.norm(L, axis=1) / G
    return V, hdg, pit, -bank, nload


class Fight:
    def __init__(s):
        ts = np.arange(N) * DT
        # R3C (leader)
        sch = np.array([_sched_r3c(t) for t in ts], float)
        sch = _smooth_arr(sch, 0.9)
        P = np.zeros((N, 3)); psi = -100 * DEG; gam = 0.0
        p = np.array([0.0, 150.0, 0.0])
        for i in range(N):
            P[i] = p
            w, g, v = sch[i]; psi += w * DEG * DT; gam = g * DEG
            p = p + v * DT * np.array([math.sin(psi) * math.cos(gam), math.sin(gam), math.cos(psi) * math.cos(gam)])
        s.ts, s.R = ts, P
        s.Rv, s.Rh, s.Rp, s.Rr, s.Rn = _attitude(P)
        # M33 (pursuer): turns toward the R3C's lead point at a limited rate, speed keeps a set distance
        M = np.zeros((N, 3))
        d0 = s.Rv[0] / np.linalg.norm(s.Rv[0])
        p = P[0] - d0 * 320 + np.array([25, 10, 0]); vd = d0.copy()
        for i in range(N):
            t = ts[i]; M[i] = p
            if t < 25.2:
                lead = 0.55 if 12 < t < 18.5 else 0.35
                tp = P[i] + s.Rv[i] * lead
                dist_t = 220 if t < 6 else 250 if t < 12 else 165 if t < 18 else 200 if t < 24 else 230
            else:                      # break away: pull up and to the right
                f = vd; r = np.cross(np.array([0, 1.0, 0]), f); r /= np.linalg.norm(r)
                tp = p + f * 600 + np.array([0, 260.0, 0]) + r * 160; dist_t = None
            want = tp - p; want /= np.linalg.norm(want)
            k = 3.2 if t < 25.2 else 1.6
            vd = vd + (want - vd) * min(1, k * DT); vd /= np.linalg.norm(vd)
            dist = np.linalg.norm(P[i] - p)
            spd = 300 if dist_t is None else np.clip(300 + 0.9 * (dist - dist_t), 240, 390)
            p = p + vd * spd * DT
        s.M = M
        # victory roll 27.0 .. 29.2 (a full roll to the right on top of the pull-up)
        extra = np.array([2 * math.pi * smooth((t - 27.0) / 2.2) for t in ts])
        s.Mv, s.Mh, s.Mp, s.Mr, s.Mn = _attitude(M, roll_extra=extra)
        # gun bursts (M33) and hits on the R3C
        s.bursts = [(13.2, 13.8), (15.3, 16.4), (22.4, 23.3)]
        s.hits = [(15.7, 16.4), (22.8, 23.3)]
        rng = np.random.default_rng(5)
        s.tracers = []
        for a, b in s.bursts:
            t = a
            while t < b:
                i = s.idx(t); F, R, U = basis(s.Mh[i], s.Mp[i], s.Mr[i])
                for side in (-1, 1):
                    p0 = M[i] + F * 9 + R * side * 1.6 + U * 1.2
                    v0 = s.Mv[i] + (F + rng.normal(0, 0.006, 3)) * 2600
                    s.tracers.append((t, p0, v0))
                t += 0.055
        s.sparks = []
        for a, b in s.hits:
            t = a
            while t < b:
                s.sparks.append((t, rng.normal(0, 4.0, 3), rng.random()))
                t += 0.045
        s.puffs = []
        t = 15.9
        while t < 31.0:
            i = s.idx(t); F, R, U = basis(s.Rh[i], s.Rp[i], s.Rr[i])
            heavy = 0.25 if t < 23.0 else 1.0
            s.puffs.append((t, P[i] + F * 4 + U * 2 + rng.normal(0, 1.0, 3), heavy, rng.random()))
            t += 0.02

    def idx(s, t): return int(min(N - 1, max(0, round(t / DT))))

    def plane(s, which, t):
        i = s.idx(t)
        if which == 'R3C': return s.R[i], (s.Rh[i], s.Rp[i], s.Rr[i]), s.Rv[i], s.Rn[i]
        return s.M[i], (s.Mh[i], s.Mp[i], s.Mr[i]), s.Mv[i], s.Mn[i]

    def firing(s, t): return any(a <= t < b for a, b in s.bursts)

    def smoke_level(s, t):
        return 0 if t < 15.9 else 0.25 if t < 23.0 else 1.0


FIGHT = None


def fight():
    global FIGHT
    if FIGHT is None: FIGHT = Fight()
    return FIGHT


# ---------------- cameras for the five dogfight shots ----------------
def camera_fight(t):
    """dogfight time t -> (cam pos, cam angles (h,p,r FA convention), zoom, shot index)"""
    fg = fight(); k = min(4, int(t // SHOT)); u = t - k * SHOT
    Rp, Ra, Rv, _ = fg.plane('R3C', t); Mp, Ma, Mv, _ = fg.plane('M33', t)
    if k == 0:      # ground camera: on the sea, the pair passes low overhead
        i = fg.idx(3.3); d = fg.Rv[i] / np.linalg.norm(fg.Rv[i]); r = np.array([d[2], 0, -d[0]])
        cam = fg.R[i] - r * 300 + d * 100; cam[1] = 7 + 0.8 * math.sin(t * 2.1)
        tgt = Rp * 0.6 + Mp * 0.4
        h, p = look_angles(cam, tgt)
        return cam, (h, p, 0.03 * math.sin(t * 1.3)), 0x3C00, k
    if k == 1:      # chase camera behind and above the M33
        F, R, U = basis(*Ma)
        hh = Ma[0]
        F0 = np.array([math.sin(hh), 0, math.cos(hh)])
        cam = Mp - F * 80 - F0 * 15 + np.array([0, 18.0, 0])
        tgt = Mp * 0.45 + Rp * 0.55
        h, p = look_angles(cam, tgt)
        return cam, (h, p, Ma[2] * 0.45), 0x3200, k
    if k == 2:      # gun sight: from the M33 pilot's seat
        F, R, U = basis(*Ma)
        cam = Mp + F * -3.6 + U * 2.4
        return cam, (Ma[0], Ma[1] + 1.5 * DEG, Ma[2]), 0x2400, k
    if k == 3:      # air camera flying alongside on the left of the pair
        mid = Rp * 0.5 + Mp * 0.5
        i0 = fg.idx(18.0); i1 = fg.idx(24.0)
        hh = fg.Rh[fg.idx(t)] * 0.5 + 0.5 * (fg.Rh[i0] + (fg.Rh[i1] - fg.Rh[i0]) * (u / SHOT))
        F0 = np.array([math.sin(hh), 0, math.cos(hh)]); L0 = np.array([-F0[2], 0, F0[0]])
        mid = Rp * 0.6 + Mp * 0.4
        cam = mid + L0 * 400 - F0 * (40 - 25 * u) + np.array([0, -40.0, 0])
        h, p = look_angles(cam, mid)
        return cam, (h, p, 0), 0x3000, k
    # top camera: above and behind the M33, the smoking R3C below, then the M33's victory roll
    hh = Ma[0]; F0 = np.array([math.sin(hh), 0, math.cos(hh)]); L0 = np.array([-F0[2], 0, F0[0]])
    w = smooth((t - 26.0) / 1.8)
    tgt = (Rp * 0.5 + Mp * 0.5) * (1 - w) + Mp * w
    cam = Mp - F0 * (230 - 60 * w) + L0 * 80 + np.array([0, 190.0 - 80 * w, 0])
    h, p = look_angles(cam, tgt)
    return cam, (h, p, 0), 0x4200 - int(0x1000 * w), k


# ---------------- overlays drawn in the world ----------------
def _tracer_items(t, cam, ang, zoom):
    fg = fight(); out = []
    for t0, p0, v0 in fg.tracers:
        a = t - t0
        if a < 0 or a > 0.9: continue
        p = p0 + v0 * a + np.array([0, -16.1 * a * a, 0])
        tail = p - v0 / np.linalg.norm(v0) * 70
        A = project(p, cam, ang, zoom)
        if A is None: continue
        B = project(tail, cam, ang, zoom)
        if B is None:      # tail behind the camera: cut it 4 ft in front of the lens
            F_ = basis(*ang)[0]; za = (p - cam) @ F_; zb = (tail - cam) @ F_
            B = project(p + (tail - p) * ((za - 4) / (za - zb)), cam, ang, zoom)
            if B is None: continue
        out.append((A[2], 'line', (A[0], A[1], B[0], B[1], max(2.2, min(6, 1400 / A[2])))))
    return out


def _spark_items(t, cam, ang, zoom):
    fg = fight(); out = []
    for t0, off, rr in fg.sparks:
        a = t - t0
        if a < 0 or a > 0.18: continue
        Rp, Ra, Rv, _ = fg.plane('R3C', t)
        A = project(Rp + off, cam, ang, zoom)
        if A is None: continue
        rad = max(2, (0.7 + 1.1 * rr) * focal(zoom) / A[2]) * (1 - a / 0.18 * 0.6)
        out.append((A[2] - 5, 'spark', (A[0], A[1], rad)))
    return out


def _smoke_items(t, cam, ang, zoom):
    fg = fight(); out = []
    for t0, p0, heavy, rr in fg.puffs:
        a = t - t0
        if a < 0 or a > 3.2: continue
        p = p0 + np.array([6.0, 4.0, 3.0]) * a
        A = project(p, cam, ang, zoom)
        if A is None: continue
        rad_ft = (2.5 + 9 * a) * (0.6 + 0.8 * heavy)
        rad = rad_ft * focal(zoom) / A[2]
        if rad < 0.6: continue
        al = (0.42 if heavy > 0.5 else 0.22) * (1 - a / 3.2) ** 1.4
        g = int(70 + 110 * (1 - heavy) + 30 * rr)
        out.append((A[2], 'puff', (A[0], A[1], rad, g, al)))
    return out


def _draw_items(img, items):
    if not items: return img
    puffs = [d for _, k, d in items if k == 'puff']
    if puffs:     # smoke: drawn at half size, blurred, so the puffs merge into one trail
        sl = Image.new('RGBA', (W // 2, H // 2), (0, 0, 0, 0)); sd = ImageDraw.Draw(sl)
        for x, y, r, g, al in puffs:
            x, y, r = x / 2, y / 2, max(0.8, r / 2)
            sd.ellipse([x - r, y - r, x + r, y + r], fill=(g, g, g, int(255 * al)))
        sl = sl.filter(ImageFilter.GaussianBlur(2.2)).resize((W, H), Image.BILINEAR)
        img = Image.alpha_composite(img.convert('RGBA'), sl).convert('RGB')
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
    for _, kind, d in items:
        if kind == 'line':
            x0, y0, x1, y1, w = d
            dr.line([x1, y1, x0, y0], fill=(255, 226, 120, 235), width=int(round(w)))
            dr.ellipse([x0 - w, y0 - w, x0 + w, y0 + w], fill=(255, 250, 210, 255))
        elif kind == 'spark':
            x, y, r = d
            dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 200, 70, 230))
            dr.ellipse([x - r * 0.5, y - r * 0.5, x + r * 0.5, y + r * 0.5], fill=(255, 255, 220, 255))
    return Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB')


def gunsight(img, alpha=1.0):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
    cx, cy = W / 2, H / 2; c = (255, 120, 60, int(220 * alpha))
    for r in (90, 46):
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=3)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        dr.line([cx + dx * 100, cy + dy * 100, cx + dx * 130, cy + dy * 130], fill=c, width=3)
    dr.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=c)
    return Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB')


# ---------------- frame composition ----------------
class Film:
    def __init__(s):
        s.bg = Background()
        s.pl = {'M33': Plane('M33'), 'R3C': Plane('R3C')}

    def scene(s, cam, ang, zoom, planes, t_clock, extra_items=(), foreground=None):
        """planes: list of (name, pos, att, vel, nload, thrust); painter order by distance"""
        img = s.bg.draw(cam, ang, zoom)
        layers = []
        for nm, pos, att, vel, nl, thr in planes:
            dist = float(np.linalg.norm(np.asarray(pos) - cam))
            if dist > 18000: continue
            r = s.pl[nm].render(pos, att, cam, ang, zoom, speed=float(np.linalg.norm(vel)), thrust=thr, t=t_clock, g=nl)
            if r is not None: layers.append((dist, 'plane', r))
        items = list(extra_items) + layers
        items.sort(key=lambda q: -q[0])
        pil = Image.fromarray(img)
        batch = []
        for it in items:
            if it[1] == 'plane':
                pil = _draw_items(pil, batch); batch = []
                a = np.asarray(pil).copy(); rgb, m = it[2]; a[m] = rgb[m]; pil = Image.fromarray(a)
            else:
                batch.append(it)
        pil = _draw_items(pil, batch)
        if foreground is not None:
            a = np.asarray(pil).copy(); rgb, m = foreground; a[m] = rgb[m]; pil = Image.fromarray(a)
        return pil

    # --- spin showcase: the plane flies north at 600 ft, the camera circles it ---
    def spin(s, name, u, dur):
        spd = 250.0
        pos = np.array([0.0, 600.0, spd * u])
        az = (25 + 360 * smooth(u / dur) + 15 * u / dur) * DEG
        el = (14 + 9 * math.sin(2 * math.pi * u / dur)) * DEG
        dist = 80.0 if name == 'M33' else 60.0
        cam = pos + dist * np.array([math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el)])
        tgt = pos + np.array([0, 1.0, 0])
        h, p = look_angles(cam, tgt)
        return s.scene(cam, (h, p, 0), 0x2EB0, [(name, pos, (0.0, 0.0, 0.0), np.array([0, 0, spd]), 1.0, 100)], 100 + u)

    def frame(s, T):
        if T < T_SPIN1:
            img = s.title(T)
        elif T < T_SPIN2:
            u = T - T_SPIN1; img = s.spin('M33', u, T_SPIN2 - T_SPIN1)
            img = caption(img, 'Macchi M.33  (Italy, 1925)', 'M33.SH  ·  drawn by FA\'s own renderer', alpha=smooth((u - 0.5) / 0.6) * smooth((11.4 - u) / 0.6))
        elif T < T_FIGHT:
            u = T - T_SPIN2; img = s.spin('R3C', u, T_FIGHT - T_SPIN2)
            img = caption(img, 'Curtiss R3C  (USA, 1925)', 'R3C.SH  ·  drawn by FA\'s own renderer', alpha=smooth((u - 0.5) / 0.6) * smooth((11.4 - u) / 0.6))
        elif T < T_END:
            img = s.fight_frame(T - T_FIGHT)
        else:
            img = s.end(T - T_END)
        # crossfade into each section
        for b in (T_SPIN1, T_SPIN2, T_FIGHT, T_END):
            if b <= T < b + 0.35 and b > 0:
                prev = s.frame_raw(b - 0.04)
                a = (T - b) / 0.35
                img = Image.blend(prev, img, a)
        if T < 0.6: img = Image.blend(Image.new('RGB', (W, H)), img, T / 0.6)
        if T > T_TOTAL - 0.8: img = Image.blend(Image.new('RGB', (W, H)), img, max(0, (T_TOTAL - T) / 0.8))
        return img

    def frame_raw(s, T):
        if T < T_SPIN1: return s.title(T)
        if T < T_SPIN2: return caption(s.spin('M33', T - T_SPIN1, 12), 'Macchi M.33  (Italy, 1925)', 'M33.SH  ·  drawn by FA\'s own renderer', alpha=0)
        if T < T_FIGHT: return s.spin('R3C', T - T_SPIN2, 12)
        return s.fight_frame(T - T_FIGHT)

    def fight_frame(s, t):
        fg = fight()
        cam, ang, zoom, k = camera_fight(t)
        planes = []
        for nm in ('R3C', 'M33'):
            pos, att, vel, nl = fg.plane(nm, t)
            planes.append((nm, pos, att, vel, nl, 100 if not (nm == 'R3C' and t > 24.2) else 30))
        fgd = None
        if k == 2: planes = [p for p in planes if p[0] != 'M33']     # the M33 is the camera
        items = _tracer_items(t, cam, ang, zoom) + _spark_items(t, cam, ang, zoom) + _smoke_items(t, cam, ang, zoom)
        img = s.scene(cam, ang, zoom, planes, t, items, fgd)
        u = t - k * SHOT
        if k == 2: img = gunsight(img)
        a = smooth((u - 0.3) / 0.5) * smooth((SHOT - 0.4 - u) / 0.5)
        sub = 'Macchi M.33 vs Curtiss R3C' if k else 'A rematch of the 1925 Schneider Trophy, in FA'
        img = caption(img, SHOTS[k], sub, alpha=a)
        img = corner_tag(img, 'SIMULATED DOGFIGHT', alpha=smooth(t / 0.6))
        return img

    def title(s, T):
        cam = np.array([0.0, 260.0 + 40 * T, -400.0 + 120 * T]); ang = (8 * DEG, 4 * DEG - 0.6 * DEG * T, 0)
        img = Image.fromarray(s.bg.draw(cam, ang, 0x2400)).convert('RGBA')
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
        dr.rectangle([0, 0, W, H], fill=(8, 12, 18, 120))
        a = int(255 * smooth((T - 0.3) / 0.7))
        t1, t2, t3 = 'Macchi M.33  ·  Curtiss R3C', 'The real seaplanes behind Porco Rosso', 'FAshion Release #44  ·  for Jane\'s Fighters Anthology'
        for txt, f, y, c in ((t1, font(64, True), 250, (255, 255, 255)), (t2, font(34), 345, (255, 213, 74)), (t3, font(24), 410, (210, 218, 226))):
            w = dr.textlength(txt, font=f); dr.text(((W - w) / 2, y), txt, font=f, fill=c + (a,))
        return Image.alpha_composite(img, lay).convert('RGB')

    def end(s, u):
        cam = np.array([0.0, 300.0, 1000.0 * u]); ang = (0.0, 3 * DEG, 0)
        img = Image.fromarray(s.bg.draw(cam, ang, 0x2400)).convert('RGBA')
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
        dr.rectangle([0, 0, W, H], fill=(8, 12, 18, 150))
        a = int(255 * smooth((u - 0.2) / 0.6))
        rows = (('M33.SH  ·  R3C.SH', font(46, True), 255, (255, 255, 255)),
                ('Download, 3D view and the story:', font(26), 335, (210, 218, 226)),
                (URL, font(34, True), 380, (255, 213, 74)))
        for txt, f, y, c in rows:
            w = dr.textlength(txt, font=f); dr.text(((W - w) / 2, y), txt, font=f, fill=c + (a,))
        return Image.alpha_composite(img, lay).convert('RGB')


def _render_range(args):
    out, frames = args
    fm = Film()
    for n in frames:
        p = os.path.join(out, '%05d.jpg' % n)
        if os.path.exists(p): continue
        fm.frame(n / FPS).save(p, quality=92)
    return len(frames)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd'); ap.add_argument('a'); ap.add_argument('b', nargs='?')
    ap.add_argument('--jobs', type=int, default=4); ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--from', dest='t0', type=float, default=0); ap.add_argument('--to', dest='t1', type=float, default=T_TOTAL)
    o = ap.parse_args()
    if o.cmd == 'still':
        Film().frame(float(o.a)).save(o.b); return
    out = o.a; os.makedirs(out, exist_ok=True)
    frames = list(range(int(o.t0 * FPS), int(o.t1 * FPS), o.step))
    if o.jobs <= 1: _render_range((out, frames)); return
    from multiprocessing import Pool
    chunks = [frames[i::o.jobs] for i in range(o.jobs)]
    with Pool(o.jobs) as pool: print(sum(pool.map(_render_range, [(out, c) for c in chunks])), 'frames')


if __name__ == '__main__':
    main()
