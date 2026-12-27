import sys, math
src, dst, ceil, vsl = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
# 1G high-speed side (fps): sea level vsl, falling to ~M0.88 at 36,000 ft, coffin corner at the ceiling
R1 = [(740, ceil), (820, ceil - 3000), (850, 36000), (900, 20000), (vsl, 0)]
def vright(h):
    pts = sorted([(a, v) for v, a in R1])
    for (a0, v0), (a1, v1) in zip(pts, pts[1:]):
        if a0 <= h <= a1: return round(v0 + (v1 - v0) * (h - a0) / (a1 - a0))
    return pts[-1][1]
VS1 = 180                                     # real 1G stall at sea level (~107 kt); env_land_feel then lifts 1G to 287
def block(g):
    if g == 1:
        L = [(VS1, 0), (330, 20000), (400, 30000), (480, 38000), (560, ceil)]
        R = R1
    else:
        n = {0: None, -1: 1.6, -2: 2.6}.get(g, g)
        if n is None: v0, h = 150, ceil + 1500
        else: v0, h = round(VS1 * math.sqrt(n)), {1.6: round(ceil * .8), 2.6: 26000, 2: 34000, 3: 26000, 4: 18000, 5: 12000, 6: 6000}[n]
        top = 570 if g != 0 else 560
        L = [(v0, 0), (round(v0 + (top - v0) * .27), round(h * .39)), (round(v0 + (top - v0) * .58), round(h * .75)), (top, h)]
        R = [(max(vright(h), top + 60), h), (vright(h // 2), h // 2), (vsl, 0)]
    pts = L + R
    alt = len(L) - 1
    spd = max(range(len(pts)), key=lambda k: (pts[k][0], -k))
    return g, pts, alt, spd
GS = range(-2, 7)
out = [':env', '']
for g in GS:
    g, pts, alt, spd = block(g)
    out.append(f';--- envelope for G = {g}')
    out += [f'    word {g}', f'    word {len(pts)}', f'    word {alt}', f'    word {spd}']
    for k in range(20):
        v, a = pts[k] if k < len(pts) else (0, 0)
        out += [f'    word {v}', f'    dword {a}']
    out.append('')
    print(g, pts, alt, spd)
raw = open(src, 'rb').read().decode('latin1'); nl = '\r\n' if '\r\n' in raw else '\n'
lines = raw.split(nl)
i = lines.index(':env'); j = i + 1; nv = 0
while nv < 7 * 44:
    t = lines[j].strip()
    if t.startswith('word') or t.startswith('dword'): nv += 1
    j += 1
lines[i:j] = out[:-1]
open(dst, 'wb').write(nl.join(lines).encode('latin1'))
