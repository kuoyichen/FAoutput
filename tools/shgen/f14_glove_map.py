#!/usr/bin/env python3
"""Map tools/shgen/f14_glove_sel.json (offsets in SH/F14.SH) onto an F-14 livery SH
(F14B/F14J/F14S/F14W/FIR/FBC) whose CODE layout differs by inserted/changed livery faces.
Each offset is found by a unique byte window around it in the variant's CODE.
usage: f14_glove_map.py F14.SH VARIANT.SH sel.json out.json
"""
import json, struct, sys

def code(d):
    pe = struct.unpack('<I', d[0x3c:0x40])[0]; n = struct.unpack('<H', d[pe+6:pe+8])[0]
    so = pe + 24 + struct.unpack('<H', d[pe+20:pe+22])[0]
    for i in range(n):
        s = d[so+i*40:so+i*40+40]
        if s[:4] == b'CODE':
            raw = struct.unpack('<I', s[20:24])[0]; sz = struct.unpack('<I', s[16:20])[0]
            return d[raw:raw+sz]

def mapper(a, b):
    def m(o):
        for L in (24, 16, 12, 10, 8):
            for back in (0, 4, 8, 12, 16, -4, -8, 24, 32, 40, 48, 64, -16, -24, -32):
                st = o - back
                if st < 0 or st + L > len(a): continue
                w = a[st:st+L]
                if a.count(w) != 1: continue
                k = b.find(w)
                if k >= 0 and b.find(w, k+1) < 0:
                    return k + back
        raise SystemExit('no unique window for 0x%x' % o)
    return m

if __name__ == '__main__':
    A, B, S, O = sys.argv[1:5]
    a = code(open(A, 'rb').read()); b = code(open(B, 'rb').read())
    m = mapper(a, b); sel = json.load(open(S)); out = dict(sel)
    for side in ('R', 'L'):
        out[side] = {k: [m(o) for o in v] for k, v in sel[side].items()}
    # wing C4s: same rank among the wing hooks (their x86 pushes carry absolute VAs that shift)
    import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import f14_glove_order as G
    da, db = open(A, 'rb').read(), open(B, 'rb').read()
    _, _, ca, cA = G.code_of(da); _, _, cb, cB = G.code_of(db)
    main = {}
    for side, o in (('R', 0x3510), ('L', 0x3754)):
        ha = [w for w, _ in G.wing_hooks(cA, ca['va'], side)]; hb = [w for w, _ in G.wing_hooks(cB, cb['va'], side)]
        assert len(ha) == len(hb), (side, ha, hb)
        main[side] = hb[ha.index(o)]
    out['main'] = {k: '%x' % v for k, v in main.items()}
    out['below_first'] = ['%x' % m(int(x, 16)) for x in sel.get('below_first', [])]
    # every rd_force range sits right after a mapped anchor (wing C4 or below-first node)
    anchors = {0x3510: main['R'], 0x3754: main['L']}
    anchors.update({o: m(o) for o in [int(x, 16) for x in sel.get('below_first', [])]})
    rf = []
    for r in sel.get('rd_force', '').split(','):
        if not r: continue
        x, y = (int(t, 16) for t in r.split('-'))
        base = max(k for k in anchors if k <= x)
        nx = anchors[base] + (x - base)
        if cB[nx:nx + (y - x)] != cA[x:y] and base in (0x3510, 0x3754):
            print('  skip rd_force %x-%x (livery uses those bytes)' % (x, y)); continue
        rf.append('%x-%x' % (nx, nx + (y - x)))
    out['rd_force'] = ','.join(rf)
    json.dump(out, open(O, 'w'))
    print(B, {k: out[k] for k in ('main', 'below_first', 'rd_force')})
