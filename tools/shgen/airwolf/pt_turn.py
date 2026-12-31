"""AIRWOLF.PT high-speed turn tune (Kuoyi 2026-12-31): G blocks 2..9 get the 1G high-speed edge (x 0.995^(G-1)),
so 9 G is available up to ~1,290 fps at sea level (was 1,010); G drag PLANE[84] 90 -> 45."""
import sys, re
src, dst = sys.argv[1:3]
txt = open(src, 'rb').read().decode('latin1'); lines = txt.split('\r\n')
k = lines.index(':env') + 1
def val(s): return int(s.split(';')[0].split()[1].replace('$', ''), 0) if '$' not in s else int(s.split()[1][1:], 16)
blocks = {}; pos = {}
j = k
while len(blocks) < 14:
    if lines[j].startswith(';--- envelope'):
        b = [x for x in range(j + 1, len(lines)) if lines[x].strip() and not lines[x].startswith(';')][:44]
        v = [val(lines[x]) for x in b]; blocks[v[0]] = v; pos[v[0]] = b; j = b[-1]
    j += 1
def pts(v): return [(v[4 + 2 * i], v[5 + 2 * i]) for i in range(v[1])]
one = pts(blocks[1]); hi1 = one[blocks[1][2] + 1:]          # 1G high side, alt descending
hi1 = [one[blocks[1][2]]] + hi1
def vmax(h):
    for (s0, a0), (s1, a1) in zip(hi1, hi1[1:]):
        if a1 <= h <= a0: return s0 + (s1 - s0) * (h - a0) / (a1 - a0) if a0 != a1 else max(s0, s1)
    raise ValueError(h)
for g in range(2, 10):
    v = blocks[g]; P = pts(v); a = v[2]; low = P[:a + 1]; top = low[-1][1]; f = 0.995 ** (g - 1)
    alts = [top] + [al for s, al in hi1 if al < top]
    high = [(round(vmax(h) * f), h) for h in alts]
    if high[0][0] <= low[-1][0]: high[0] = (low[-1][0] + 10, top)
    new = low + high; assert len(new) <= 20
    spd = max(range(len(new)), key=lambda i: new[i][0])
    out = [g, len(new), a, spd] + [x for p in new for x in p] + [0] * (40 - 2 * len(new))
    for x, nv in zip(pos[g], out):
        lines[x] = re.sub(r'(-?\d+|\$[0-9a-fA-F]+)\s*$', str(nv), lines[x], count=1)
    print(g, 'max SL', P[-1][0], '->', new[-1][0], '| pts', new)
# PLANE[84] G drag: 85th value after START OF PLANE_TYPE header line
p0 = next(i for i, l in enumerate(lines) if 'START OF PLANE_TYPE' in l)
vals = [i for i in range(p0 + 1, len(lines)) if lines[i].strip() and not lines[i].strip().startswith(';')]
gi = vals[84]; assert val(lines[gi]) == 90, lines[gi]
lines[gi] = lines[gi].replace('90', '45'); print('Gdrag', lines[gi].strip())
open(dst, 'wb').write('\r\n'.join(lines).encode('latin1'))
