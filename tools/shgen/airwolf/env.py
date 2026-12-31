"""Airwolf envelope = helicopter low-speed edge (KA50) + F-16 high-speed edge and ceiling, G -4..9."""
import re, sys
def blocks(path):
    L = open(path, encoding='latin1').read().splitlines(); out = {}
    for i, l in enumerate(L):
        m = re.match(r';--- envelope for G\s*=\s*(-?\d+)', l)
        if m:
            v = [int(L[i + k].split()[1]) for k in range(1, 45)]
            n = v[1]; pts = [(v[4 + 2 * k], v[5 + 2 * k]) for k in range(n)]
            out[v[0]] = dict(n=n, alt=v[2], spd=v[3], pts=pts)
    return out
heli, f16 = blocks(sys.argv[1]), blocks(sys.argv[2])
def top(pts): return max(range(len(pts)), key=lambda i: (pts[i][1], -i))
new = {}
for g in range(-4, 10):
    F = f16[g]['pts']; ti = top(F)
    if g in heli:
        H = heli[g]['pts']; hi = top(H)
        left = H[:hi + 1]; htop = H[hi][1]
        left += [p for p in F[:ti + 1] if p[1] > htop]
        pts = left + F[ti + 1:] if F[ti][1] > htop else left + [p for p in F[ti + 1:] if True]
    else:
        pts = F
    # drop duplicate consecutive points
    q = [pts[0]]
    for p in pts[1:]:
        if p != q[-1]: q.append(p)
    pts = q; assert len(pts) <= 20
    ai = max(range(len(pts)), key=lambda i: (pts[i][1], -i)); si = max(range(len(pts)), key=lambda i: (pts[i][0], -i))
    new[g] = dict(n=len(pts), alt=ai, spd=si, pts=pts)
    print(g, len(pts), ai, si, pts)
raw = open(sys.argv[3], encoding='latin1', newline='').read(); NL = '\r\n' if '\r\n' in raw else '\n'; src = raw.split(NL)
a = next(i for i, l in enumerate(src) if l.strip() == ':env')
b = next(i for i in range(a, len(src)) if src[i].startswith(';----') and 'envelope' not in src[i])
txt = [':env', '']
for g in range(-4, 10):
    e = new[g]; txt.append(';--- envelope for G = %d' % g)
    txt += ['    word %d' % v for v in (g, e['n'], e['alt'], e['spd'])]
    for k in range(20):
        s, al = e['pts'][k] if k < e['n'] else (0, 0)
        txt += ['    word %d' % s, '    dword %d' % al]
    txt.append('')
out = src[:a] + txt + src[b:]
open(sys.argv[4], 'w', encoding='latin1', newline='').write(NL.join(out))
