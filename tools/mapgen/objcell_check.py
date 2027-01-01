# Map rule (Kuoyi 2026-12-18, Midway MDW_5A confirmed): FA sinks an aircraft that stops on a cell whose T2 TYPE byte is 1
# (sea), even on a runway object. Every cell under a GROUND object (OT airfield/building, NT vehicle/gun) must have
# type != 1. The COLOUR byte (255 = drawn as FA sea) can stay 255, so the cell still looks like sea (no seam).
# Ships (NT whose typedef flag dword has no $800 ground bit, e.g. $131) are left alone: they need sea cells.
# usage: python3 objcell_check.py MAP.T2 MAP.MM [OUT.T2]   (with OUT.T2: write the fixed T2, those cells -> type 0)
import sys, os, re, numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
def find(d, n):
    for f in os.listdir(os.path.join(R, d)):
        if f.lower() == n.lower(): return os.path.join(R, d, f)
def is_ship(t):
    if not t.upper().endswith('.NT'): return False
    p = find('NT', t)
    if not p: return False
    m = re.search(r'dword \$([0-9a-fA-F]+)', open(p, encoding='latin1').read())
    return m is not None and not (int(m.group(1), 16) & 0x800)
t2, mm = sys.argv[1:3]; out = sys.argv[3] if len(sys.argv) > 3 else None
d = bytearray(open(t2, 'rb').read())
W = int.from_bytes(d[0x89:0x8D], 'little'); H = int.from_bytes(d[0x8D:0x91], 'little'); off = int.from_bytes(d[0x91:0x95], 'little')
g = np.frombuffer(bytes(d[off:off+W*H*3]), np.uint8).reshape(H, W, 3).copy()
txt = open(mm, 'rb').read().decode('latin1').replace('\r', '')
bad = {}; cache = {}
for blk in re.findall(r'\nobj\n(.*?)\n\t\.', txt, re.S):
    t = re.search(r'\ttype (\S+)', blk).group(1); X, _, Z = map(int, re.search(r'\tpos (\S+) (\S+) (\S+)', blk).groups())
    if t not in cache: cache[t] = is_ship(t)
    if cache[t]: continue
    c, r = X // 8192, Z // 8192
    if 0 <= r < H and 0 <= c < W and g[r, c, 1] == 1: bad.setdefault((c, r), []).append(t)
for (c, r), ts in sorted(bad.items()): print('cell col %d row %d colour %d type 1: %s' % (c, r, g[r, c, 0], ' '.join(sorted(set(ts)))))
print('%d ground-object cells with type 1 (sea)' % len(bad))
if out and bad:
    for (c, r) in bad: g[r, c, 1] = 0
    d[off:off+W*H*3] = g.tobytes()
    # block table (one entry per 8x8 block: colour of first cell, most common type, 0) after the grid
    nb = W // 8; bt = bytearray()
    for br in range(H // 8):
        for bc in range(nb):
            b = g[br*8:(br+1)*8, bc*8:(bc+1)*8]; v, n = np.unique(b[:, :, 1], return_counts=True)
            bt += bytes([b[0, 0, 0], v[n.argmax()], 0])
    tb = off + W*H*3
    assert len(d) == tb + len(bt), 'unexpected T2 tail'
    d[tb:] = bt
    open(out, 'wb').write(bytes(d)); print('wrote', out)
