#!/usr/bin/env python3
"""Textured preview of KITE.SH in FA's draw order (no z-buffer, back faces culled), with the four S-foil parts
rolled to a chosen opening.  Usage: kite_view.py X.SH X.PIC out.png [open 0..1]"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', 'shuttle'))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from sh_subdivide import pe_sections

PAL = open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768]
if max(PAL) < 64: PAL = bytes(min(255, x * 4) for x in PAL)
PALA = np.array(list(PAL), float).reshape(256, 3)


def load_code(path):
    d = open(path, 'rb').read(); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return d[code['ro']:code['ro'] + code['vs']]


def load_pic(path):
    d = open(path, 'rb').read()
    W, H, po = struct.unpack_from('<III', d, 2)
    px = np.frombuffer(d[po:po + W * H], np.uint8).reshape(H, W)[::-1]      # rows stored bottom-up
    return px


def rot_x(theta):
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])                       # (x, fwd, up): + lifts the x>0 tip


def run(c, eye, rolls, start=None):
    if start is None: start = c.index(b'\xe2\x00', 0x60) + 16
    """eye (x, fwd, up) model coords. rolls: {(x, up, fwd) C4 position: radians}. -> faces (P world, col, nrm world, uv)"""
    out = []; VT = {}
    def go(o, T, depth=0):
        R, off = T
        def world(v): return R @ v + off
        e_loc = R.T @ (np.array(eye, float) - off)
        ex, ey, ez = e_loc
        while True:
            op = c[o]
            if op == 0x82:
                n, t = struct.unpack_from('<HH', c, o + 2)
                for k in range(n):
                    x, y, z = struct.unpack_from('<hhh', c, o + 6 + 6 * k)
                    VT[t // 8 + k] = world(np.array([x, y, z], float))
                o += 6 + 6 * n; continue
            if op == 0xF6: o += 7; continue
            if op == 0x06:
                n1, d1, n2, d2, n3, d3 = struct.unpack_from('<6h', c, o + 2)
                ra, rb = struct.unpack_from('<hh', c, o + 14)
                A = o + 16 + ra; B = o + 18 + rb
                v = n1 * (ex + d1) + n2 * (ez + d2) + n3 * (ey + d3)
                if v >= 0: go(A, T, depth + 1); go(B, T, depth + 1)
                else: go(B, T, depth + 1); go(A, T, depth + 1)
                o += 18; continue
            if op in (0x0C, 0x0E, 0x10):
                n1, d1, n2, d2 = struct.unpack_from('<4h', c, o + 2); ra, rb = struct.unpack_from('<hh', c, o + 10)
                A = o + 12 + ra; B = o + 14 + rb
                e = {0x0C: (ez, ey), 0x0E: (ex, ey), 0x10: (ex, ez)}[op]
                v = n1 * (e[0] + d1) + n2 * (e[1] + d2)
                if v >= 0: go(A, T, depth + 1); go(B, T, depth + 1)
                else: go(B, T, depth + 1); go(A, T, depth + 1)
                o += 14; continue
            if op == 0x78: o += 10; continue
            if op == 0x6C:
                var, val, ra, rb = struct.unpack_from('<hhhh', c, o + 2)
                A = o + 8 + ra; B = o + 10 + rb
                e = {6: ex, 8: ez, 0xA: ey}.get(var, 0)
                if e >= val: go(A, T, depth + 1); go(B, T, depth + 1)
                else: go(B, T, depth + 1); go(A, T, depth + 1)
                o += 10; continue
            if op == 0x38: o = o + 3 + struct.unpack_from('<h', c, o + 1)[0]; continue
            if op == 0x48: o = o + 4 + struct.unpack_from('<h', c, o + 2)[0]; continue
            if op == 0x12: go(o + 4 + struct.unpack_from('<h', c, o + 2)[0], T, depth + 1); o += 4; continue
            if op == 0x00 or op == 0x1E: return
            if op in (0xE0, 0xD0): o += 4; continue
            if op == 0xE2: o += 16; continue
            if op == 0xF0:
                p = o + 2
                cond = c[p:p + 2] == b'\x66\x83'
                while not (c[p] == 0x68 and c[p + 5] == 0x68 and c[p + 10] == 0xC3): p += 1
                if cond and SKIP_COND(c, o):
                    # 'cmp word [var], 1 / jne else' with var false: jump to the else label (after the then-part)
                    rel = struct.unpack_from('<i', c, o + 12)[0]
                    q = o + 16 + rel                                         # L_else (inside the trailing F0)
                    while not (c[q] == 0x68 and c[q + 5] == 0x68 and c[q + 10] == 0xC3): q += 1
                    o = struct.unpack_from('<I', c, q + 1)[0] - 0x1000; continue
                o = struct.unpack_from('<I', c, p + 1)[0] - 0x1000; continue
            if op == 0xC4:
                x, up, fw = struct.unpack_from('<hhh', c, o + 2); r = struct.unpack_from('<h', c, o + 14)[0]
                th = rolls.get((x, up, fw), 0.0)
                Rn = R @ rot_x(th)
                go(o + 16 + r, (Rn, world(np.array([x, fw, up], float))), depth + 1); o += 16; continue
            if op == 0xFC:
                fl, col = struct.unpack_from('<HH', c, o + 1); p = o + 5; nrm = None
                if fl & 0x60:
                    nrm = np.array(struct.unpack_from('<hhh', c, p), float); nrm = R @ np.array([nrm[0], nrm[2], nrm[1]]); p += 9 if fl & 0x200 else 12
                n = c[p]; p += 1
                idx = [struct.unpack_from('<H', c, p + 2 * k)[0] if fl & 0x400 else c[p + k] for k in range(n)]
                p += n * (2 if fl & 0x400 else 1)
                uv = None
                if fl & 4:
                    if fl & 0x100: uv = [tuple(c[p + 2 * k:p + 2 * k + 2]) for k in range(n)]; p += 2 * n
                    else: uv = [struct.unpack_from('<HH', c, p + 4 * k) for k in range(n)]; p += 4 * n
                P = [VT.get(i) for i in idx]
                if all(q is not None for q in P): out.append((np.array(P), col & 0xFF, nrm, fl, uv))
                o = p; continue
            raise RuntimeError(f'op {op:#x} at {o:#x}')
    go(start, (np.eye(3), np.zeros(3)))
    return out


STATE = {}
AB = False
def SKIP_COND(c, o):
    """F0 'cmp word [thunk], 1': true -> skip the then-part (gear up / no afterburner per STATE)."""
    va = struct.unpack_from('<I', c, o + 5)[0]
    return not STATE.get(va, True)


def render(c, pic, eye, rolls, S=560, R=95, title=None, bg=(32, 36, 44)):
    faces = run(c, eye, rolls)
    eye = np.array(eye, float); fwd = -eye / np.linalg.norm(eye)
    upv = np.array([0, 0, 1.0]); right = np.cross(fwd, upv)
    if np.linalg.norm(right) < 1e-6: right = np.array([1.0, 0, 0]); upv = np.array([0, 1.0, 0])
    right /= np.linalg.norm(right); up = np.cross(right, fwd)
    img = np.zeros((S, S, 3), float); img[:] = bg
    light = np.array([0.35, 0.45, 0.82]); light /= np.linalg.norm(light)
    ortho = np.linalg.norm(eye) > 5000
    def proj(p):
        q = p - eye
        if ortho: return np.array([S / 2 + np.dot(q, right) / R * S / 2, S / 2 - np.dot(q, up) / R * S / 2])
        z = np.dot(q, fwd); k = S * 1.6 * np.linalg.norm(eye) / R / 2
        return np.array([S / 2 + np.dot(q, right) / z * k, S / 2 - np.dot(q, up) / z * k])
    for P, col, nrm, fl, uv in faces:
        sh = 0.85
        if nrm is not None and fl & 0x40:
            vdir = (-fwd if ortho else eye - P.mean(0))
            if np.dot(nrm, vdir) <= 0: continue
            sh = 0.5 + 0.6 * max(0, np.dot(nrm / 32767, light))
        Q = np.array([proj(p) for p in P])
        for k in range(1, len(P) - 1):
            tri = Q[[0, k, k + 1]]
            x0, y0 = np.floor(tri.min(0)).astype(int); x1, y1 = np.ceil(tri.max(0)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S - 1), min(y1, S - 1)
            if x1 < x0 or y1 < y0: continue
            ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            a, b, cc = tri
            den = (b[1] - cc[1]) * (a[0] - cc[0]) + (cc[0] - b[0]) * (a[1] - cc[1])
            if abs(den) < 1e-9: continue
            w0 = ((b[1] - cc[1]) * (xs + .5 - cc[0]) + (cc[0] - b[0]) * (ys + .5 - cc[1])) / den
            w1 = ((cc[1] - a[1]) * (xs + .5 - cc[0]) + (a[0] - cc[0]) * (ys + .5 - cc[1])) / den
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-3) & (w1 >= -1e-3) & (w2 >= -1e-3)
            if not m.any(): continue
            if uv is not None and fl & 4:
                U_ = np.array([uv[0], uv[k], uv[k + 1]], float)
                uu = np.clip((w0 * U_[0, 0] + w1 * U_[1, 0] + w2 * U_[2, 0]).astype(int), 0, pic.shape[1] - 1)
                vv = np.clip((w0 * U_[0, 1] + w1 * U_[1, 1] + w2 * U_[2, 1]).astype(int), 0, pic.shape[0] - 1)
                ci = pic[vv, uu]
                rgb = PALA[ci] * sh
                if col: m &= True
                m &= ci != 0xFF
                img[ys[m], xs[m]] = rgb[m]
            else:
                img[ys[m], xs[m]] = PALA[col] * sh
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    if title: ImageDraw.Draw(im).text((8, 6), title, fill=(230, 230, 230))
    return im


def sheet(sh, picp, out, opening=1.0):
    sys.path.insert(0, HERE)
    import kite
    c = load_code(sh); pic = load_pic(picp)
    import kite_core
    from sh_inspect import load as shload, thunks
    d0, _, secs0, code0, c0 = shload(sh)
    STATE.clear()
    for off, nm in thunks(d0, secs0, code0, c0).items():
        STATE[off + 0x1000] = {'_PLgearDown': opening < 0.5, '_PLafterBurner': AB}.get(nm, True)
    rolls = {}
    for name, (hx, hz, up) in kite.HINGES.items():
        p = kite.P(kite.HINGE_S, hx, hz); key = (int(round(p[0])), int(round(p[2])), int(round(p[1])))
        tip_up = up > 0
        th = np.radians(kite.OPEN_DEG * opening) * (1 if tip_up else -1) * (1 if hx > 0 else -1)
        rolls[key] = th
    views = [('3/4 front', (420, 560, 230)), ('3/4 rear', (-460, -520, 260)), ('front', (0, 99999, 0)),
             ('top', (0, 0, 99999)), ('side', (99999, 0, 0)), ('below', (300, 380, -320))]
    ims = [render(c, pic, e, rolls, title=t) for t, e in views]
    W = ims[0].width
    big = Image.new('RGB', (W * 3, W * 2))
    for k, im in enumerate(ims): big.paste(im, ((k % 3) * W, (k // 3) * W))
    big.save(out)


if __name__ == '__main__':
    a = sys.argv[1:]
    sheet(a[0], a[1], a[2], float(a[3]) if len(a) > 3 else 1.0)
