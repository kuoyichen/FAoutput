#!/usr/bin/env python3
"""SH 貼圖預覽（照 FA 的畫面順序畫，沒有 z-buffer），用來檢查 TICON。
用法：python3 sh_view.py X.SH _X.PIC PALETTE.PAL out.png [start_hex]"""
import sys, os, struct
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
import numpy as np
from PIL import Image
sys.path += [_REPO + '/tools/shgen']
from sh_subdivide import pe_sections


def load(path):
    d = open(path, 'rb').read(); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return d[code['ro']:code['ro'] + code['vs']]


def run(c, eye, start):
    out = []; VT = {}
    ex, ey, ez = eye

    def go(o, depth=0):
        while True:
            op = c[o]
            if op == 0x82:
                n, t = struct.unpack_from('<HH', c, o+2)
                for k in range(n): VT[t//8 + k] = np.array(struct.unpack_from('<hhh', c, o+6+6*k), float)
                o += 6 + 6*n; continue
            if op == 0xF6: o += 7; continue
            if op == 0xF0 and c[o+1] == 0 and bytes(c[o+2:o+6]) == b'\x9c\x60\x0f\xb7':   # INVINC 滑跳甲板 F0：跳到 push 的回到位址
                p = bytes(c).index(b'\x61\x9d\x68', o); o = struct.unpack_from('<I', c, p + 3)[0] - 0x1000; continue
            if op == 0x06:
                n1, d1, n2, d2, n3, d3 = struct.unpack_from('<6h', c, o+2)
                ra, rb = struct.unpack_from('<hh', c, o+14)
                A = o + 16 + ra; B = o + 18 + rb
                v = n1*(ex+d1) + n2*(ez+d2) + n3*(ey+d3)
                if v >= 0: go(A, depth+1); go(B, depth+1)
                else: go(B, depth+1); go(A, depth+1)
                o += 18; continue
            if op in (0x0C, 0x0E, 0x10):
                n1, d1, n2, d2 = struct.unpack_from('<4h', c, o+2); ra, rb = struct.unpack_from('<hh', c, o+10)
                A = o + 12 + ra; B = o + 14 + rb
                e = {0x0C: (ez, ey), 0x0E: (ex, ey), 0x10: (ex, ez)}[op]
                v = n1*(e[0]+d1) + n2*(e[1]+d2)
                if v >= 0: go(A, depth+1); go(B, depth+1)
                else: go(B, depth+1); go(A, depth+1)
                o += 14; continue
            if op == 0x6C:
                var, val, ra, rb = struct.unpack_from('<hhhh', c, o+2)
                A = o + 8 + ra; B = o + 10 + rb
                e = {6: ex, 8: ez, 0xA: ey}.get(var, 0)
                if e >= val: go(A, depth+1); go(B, depth+1)
                else: go(B, depth+1); go(A, depth+1)
                o += 10; continue
            if op == 0x38: o = o + 3 + struct.unpack_from('<h', c, o+1)[0]; continue
            if op == 0x12: go(o + 4 + struct.unpack_from('<h', c, o+2)[0], depth+1); o += 4; continue
            if op in (0x00, 0x1E): return
            if op == 0xE2: o += 16; continue
            if op == 0xFC:
                fl, col = struct.unpack_from('<HH', c, o+1); p = o + 5; nrm = pt = None
                if fl & 0x60:
                    nrm = struct.unpack_from('<hhh', c, p); p += 6
                    pt = struct.unpack_from('<bbb' if fl & 0x200 else '<hhh', c, p); p += 3 if fl & 0x200 else 6
                n = c[p]; p += 1
                idx = [struct.unpack_from('<H', c, p+2*k)[0] if fl & 0x400 else c[p+k] for k in range(n)]
                p += n * (2 if fl & 0x400 else 1)
                uv = None
                if fl & 4:
                    if fl & 0x100: uv = [(c[p+2*k], c[p+2*k+1]) for k in range(n)]; p += 2*n
                    else: uv = [struct.unpack_from('<HH', c, p+4*k) for k in range(n)]; p += 4*n
                out.append((np.array([VT[i] for i in idx]), col & 0xFF, nrm, pt, fl, uv))
                o = p; continue
            raise RuntimeError(f'op {op:#x} at {o:#x}')
    go(start)
    return out


def render(c, tex, pal, eye, target=(0, 0, -10), W=900, H=560, fov=1.0, start=0x5a, wire=False):
    faces = run(c, eye, start)
    eye = np.array(eye, float); tgt = np.array(target, float)
    fwd = tgt - eye; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    img = np.zeros((H, W, 3), np.uint8); img[:] = (40, 70, 110)
    F = W / 2 / np.tan(fov / 2)
    yy, xx = np.mgrid[0:H, 0:W]
    for P, col, nrm, pt, fl, uv in faces:
        if fl & 0x40 and nrm is not None:
            n = np.array([nrm[0], nrm[2], nrm[1]], float)
            q = np.array([pt[0], pt[2], pt[1]], float)
            if np.dot(n, eye - q) <= 0: continue
        Q = P - eye; z = Q @ fwd
        if (z < 1).any(): continue
        sx = W/2 + (Q @ right) / z * F; sy = H/2 - (Q @ up) / z * F
        for k in range(1, len(P) - 1):
            tri = [0, k, k+1]
            x0, x1 = int(max(0, np.floor(sx[tri].min()))), int(min(W-1, np.ceil(sx[tri].max())))
            y0, y1 = int(max(0, np.floor(sy[tri].min()))), int(min(H-1, np.ceil(sy[tri].max())))
            if x1 < x0 or y1 < y0: continue
            ax, ay = sx[0], sy[0]; bx, by = sx[k], sy[k]; cx, cy = sx[k+1], sy[k+1]
            den = (by - cy)*(ax - cx) + (cx - bx)*(ay - cy)
            if abs(den) < 1e-9: continue
            X = xx[y0:y1+1, x0:x1+1] + 0.5; Y = yy[y0:y1+1, x0:x1+1] + 0.5
            w0 = ((by - cy)*(X - cx) + (cx - bx)*(Y - cy)) / den
            w1 = ((cy - ay)*(X - cx) + (ax - cx)*(Y - cy)) / den
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not m.any(): continue
            reg = img[y0:y1+1, x0:x1+1]
            if uv is not None:
                # 透視正確的 UV
                iz = np.array([1/z[0], 1/z[k], 1/z[k+1]])
                U = np.array([uv[0][0], uv[k][0], uv[k+1][0]], float); Vv = np.array([uv[0][1], uv[k][1], uv[k+1][1]], float)
                wz = w0*iz[0] + w1*iz[1] + w2*iz[2]
                u = (w0*U[0]*iz[0] + w1*U[1]*iz[1] + w2*U[2]*iz[2]) / wz
                v = (w0*Vv[0]*iz[0] + w1*Vv[1]*iz[1] + w2*Vv[2]*iz[2]) / wz
                ui = np.clip(u.astype(int), 0, tex.shape[1]-1); vi = np.clip(v.astype(int), 0, tex.shape[0]-1)
                t = tex[vi, ui]
                ff = t == 0xFF
                if col: t = np.where(ff, col, t); ff = np.zeros_like(ff)
                mm = m & ~ff
                reg[mm] = pal[t[mm]]
            else:
                reg[m] = pal[col]
            if wire:
                pass
    return Image.fromarray(img)


def load_tex(pic):
    d = open(pic, 'rb').read()
    w, h = struct.unpack_from('<II', d, 2); po = struct.unpack_from('<I', d, 10)[0]
    a = np.frombuffer(d, np.uint8, w*h, po).reshape(h, w)
    return a[::-1]          # 檔案由下往上存：tex[v, u]


def load_pal(path):
    p = np.frombuffer(open(path, 'rb').read()[:768], np.uint8).reshape(256, 3).astype(int) * 4
    return np.clip(p, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    c = load(sys.argv[1]); tex = load_tex(sys.argv[2]); pal = load_pal(sys.argv[3])
    start = int(sys.argv[5], 16) if len(sys.argv) > 5 else 0x5a
    views = [((-420, -480, 200), (0, -40, -10)), ((450, 250, 160), (0, 0, -5)), ((-60, -260, 40), (0, -60, -5)),
             ((300, -330, 90), (0, -60, -5)), ((-380, 380, 120), (0, 40, 0)), ((0, -700, 600), (0, -10, -15))]
    ims = [render(c, tex, pal, e, t, W=720, H=450, start=start) for e, t in views]
    g = Image.new('RGB', (720*2, 450*3))
    for k, im in enumerate(ims): g.paste(im, ((k % 2)*720, (k//2)*450))
    g.save(sys.argv[4])
