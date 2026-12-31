import os, sys, struct, numpy as np
sys.path.insert(0, '/tmp/aw')
from flist import faces
import skin
from skin import face_parts
F, V = faces('/tmp/aw/AW12.SH')
def mirror(at):
    f = next(f for f in F if f['at'] == at); c = f['c'] * [-1, 1, 1]
    g = min(F, key=lambda g: np.linalg.norm(g['c'] - c) + 5 * np.linalg.norm(g['n'] - f['n'] * [-1, 1, 1]))
    assert np.linalg.norm(g['c'] - c) < 0.6, (hex(at), g['c'], c); return g['at']
FIN = [0x2a5a, 0x2dc7]                            # lower fin plate, both faces
WHITE = [0x669f, 0x4b59]                          # sponson undersides by the gear
BLACK = [0x52b0, 0x53ea, 0x47b2, 0x47c9]          # sponson outer rim beside the guns
ov = {a: 0x91 for a in FIN}
for a in WHITE: ov[a] = 0x91; ov[mirror(a)] = 0x91
for a in BLACK: ov[a] = 0x44; ov[mirror(a)] = 0x44
for f in F:
    if f['at'] in ov: print(hex(f['at']), hex(f['fl']), hex(f['col']), '->', hex(ov[f['at']]), f['c'].round(1))

NOSE_WHITE = False   # AW-15 tried it; Kuoyi: revert the nose
for f in F if NOSE_WHITE else []:   # flat nose underside behind the tip: white (Kuoyi: odd black block)
    if f['col'] in (0x44, 0x91) and f['n'][2] < -0.85 and 12 < f['c'][1] <= 38 and abs(f['c'][0]) <= 5: ov[f['at']] = 0x91
DROP_FLOOR = 0x6729
OUT = sys.argv[1] if len(sys.argv) > 1 else 'AW14'
# ---- texture with overrides
ops, c, end, blocks = skin.main('/tmp/aw/AW12.SH', '/tmp/aw/base14.PIC', '/tmp/aw/%s.SH' % OUT, '/tmp/aw/%s.PIC' % OUT, ov)

# ---- rotor discs: split each disc quad into an NxN grid so the hub sits on the mast and the art warps less
buf = ops[0]['raw']; n = struct.unpack_from('<H', buf, 2)[0]
VV = [struct.unpack_from('<3h', buf, 6 + 6 * k) for k in range(n)]
SLOT0 = 740                                   # gear parts use 713..736
newv = []; vidx = {}
def vert(p):
    p = tuple(int(round(x)) for x in p)
    if p not in vidx: vidx[p] = SLOT0 + len(newv); newv.append(p)
    return vidx[p]
uid = [0x200000]
def nid(): uid[0] += 1; return uid[0]
out = []; frames_at = []; split = 0
for o in ops:
    if o['kind'] == 'frames': frames_at.append(o)
    if o['kind'] == 'face':
        fl, col, cp, k, ids = face_parts(o['raw'])
        if fl & 4 and fl & 8 and col == 0 and k == 4 and min(ids) >= 676 and max(ids) <= 683:
            N = 4 if min(ids) >= 676 and max(ids) <= 679 else 2
            r = o['raw']; o2 = cp + 1 + 2 * k
            uv = np.array([struct.unpack_from('<HH', r, o2 + 4 * j) for j in range(4)], float)
            P = np.array([VV[i] for i in ids], float)
            bil = lambda A, s, t: (1 - s) * (1 - t) * A[0] + s * (1 - t) * A[1] + s * t * A[2] + (1 - s) * t * A[3]
            first = True
            for a in range(N):
                for b in range(N):
                    q = [(a, b), (a + 1, b), (a + 1, b + 1), (a, b + 1)]
                    qi = [vert(bil(P, s / N, t / N)) for s, t in q]
                    qu = [tuple(int(round(x)) for x in bil(uv, s / N, t / N)) for s, t in q]
                    raw = bytearray(r[:cp]) + bytes([4]) + struct.pack('<4H', *qi) + b''.join(struct.pack('<HH', *u) for u in qu)
                    out.append(dict(at=o['at'] if first else nid(), kind='face', raw=raw, rels=[], abs=[], extra=None)); first = False
            split += 1; continue
    out.append(o)
ops = [o for o in out if o['at'] != DROP_FLOOR]   # AW-17: down-facing cockpit floor painted over the nose underside in FA (no z-buffer)
# one 82 load of the new grid points right before each rotor frame switch (takes over its label)
blob82 = struct.pack('<HHH', 0x82, len(newv), SLOT0 * 8) + b''.join(struct.pack('<3h', *p) for p in newv)
out = []
for o in ops:
    if o['kind'] == 'frames':
        old = o['at']; o['at'] = nid()
        out.append(dict(at=old, kind='pbuf', raw=bytearray(blob82), rels=[], abs=[], extra=None))
    out.append(o)
ops = out
print('rotor faces split', split, 'new verts', len(newv), 'slots', SLOT0, SLOT0 + len(newv) - 1)
import gear
ops = gear.apply(ops, end - skin.R1)
gear.hub_pic('/tmp/aw/%s.PIC' % OUT, '/home/user/FAoutput/PIC/_F18.PIC')
import occl
if not os.environ.get('NOOCCL'): ops = occl.apply(ops, end - skin.R1)
import os, flame
if not os.environ.get('NOFLAME'):
    ops = flame.apply(ops, end - skin.R1)
    flame.flame_pic('/tmp/aw/%s.PIC' % OUT)
if os.environ.get("DBGFR"):
    import dbg_fr; dbg_fr.apply(ops, end - skin.R1); sys.exit()
import rotor
if not os.environ.get("NOROTOR"): ops = rotor.apply(ops, end - skin.R1)
import rt
print(rt.rebuild_with(ops, c, '/tmp/aw/%s.SH' % OUT, end - skin.R1))
