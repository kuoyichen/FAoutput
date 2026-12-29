"""Split thin untextured store faces (list from thinscan.cjs) into triangles.
Per face (slot length L in place):
  1. corners exactly on their neighbours' line are dropped (same outline);
  2. if the rest is a triangle or no longer thin -> that one face, else ear-clip triangles;
  3. as many of the new faces as fit go in the face's own bytes; the rest go to a block before the CODE signature,
     reached by `38 rel16` and jumping back to the face end; leftover in-place bytes are skipped with `38`.
usage: python3 thinfix.py IN.SH OUT.SH scan.json [--T 0.6] [--max N]"""
import os, sys, json, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.join(HERE, '..')
sys.path[:0] = [SG]
from sh_crashfix import metric, SIG, MAX_FILE, find_thunk
from sh_crashfix_emu import earclip
from sh_subdivide import pe_sections, parse_face, insert_blocks

def plan_face(f, P, T):
    q = list(range(f['n'])); P = np.array(P, float)
    while len(q) > 3:
        Q = P[q]; n = len(q)
        d = [np.linalg.norm(np.cross(Q[i] - Q[i-1], Q[(i+1) % n] - Q[i-1])) for i in range(n)]
        i = min(range(n), key=d.__getitem__)
        if d[i] > 1e-6: break
        del q[i]
    if len(q) == 3 or metric(P[q]) >= T: return [q]
    from sh_crashfix_emu import concave
    if not concave(P[q]):
        # convex: cut off only the thin corners as triangles; the rest stays one polygon (fewer bytes than a fan)
        out = []
        while len(q) > 3:
            Q = P[q]; n = len(q)
            dist = []
            for i in range(n):
                a_, b_, c_ = Q[i-1], Q[i], Q[(i+1) % n]; L = np.linalg.norm(c_ - a_)
                dist.append(np.linalg.norm(np.cross(b_ - a_, c_ - a_)) / L if L else 0)
            i = min(range(n), key=dist.__getitem__)
            if dist[i] >= T: break
            out.append([q[i-1], q[i], q[(i+1) % n]]); del q[i]
        out.append(q)
        return out
    tris = earclip(P[q])
    assert tris, 'earclip failed'
    return [[q[a] for a in t] for t in tris]

def face_bytes(f, corners):
    wide = f['fl'] & 0x400
    return b'\xfc' + f['head'] + bytes([len(corners)]) + b''.join(struct.pack('<H', f['idx'][i]) if wide else bytes([f['idx'][i]]) for i in corners)

def build(d, items, regions=(), patches=()):
    """items: [(face dict, [corner lists])]; regions: [(start, end)] dead CODE bytes that take blocks in place (no
    re-layout); patches: [(offset, bytes)] -> new file bytes. Blocks that fit no region go before the CODE signature."""
    d = bytearray(d); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    need = sum(sum(len(face_bytes(f, cs)) for cs in L) + 8 for f, L in items) + 64
    nxt = min(s['va'] for s in secs if s['va'] > code['va']); room = nxt - code['va'] - code['vs']
    if room < need:
        from f18g_growler import grow_vas
        d = bytearray(grow_vas(bytes(d), (need - room + 0xFFF) // 0x1000 * 0x1000))
        pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    for o, b in patches: c[o:o + len(b)] = b
    tail = bytes(c).find(SIG); assert tail > 0
    free = [[a, b] for a, b in regions]
    blob = bytearray(); log = []; inreg = 0
    for f, L in items:
        assert parse_face(c, f['o'])['end'] == f['end']
        p, end = f['o'], f['end']; Ln = end - p
        fb = [face_bytes(f, cs) for cs in L]
        k, used = 0, 0
        while k < len(fb) and used + len(fb[k]) + (0 if k == len(fb) - 1 else 3) <= Ln: used += len(fb[k]); k += 1
        if k == len(fb):
            left = Ln - used
            if left == 0: c[p:end] = b''.join(fb); log.append('inplace'); continue
            if left >= 3:
                c[p:end] = b''.join(fb) + b'\x38' + struct.pack('<h', left - 3) + bytes(left - 3); log.append('inplace+skip'); continue
            k -= 1; used -= len(fb[k])
            while k > 0 and used + 3 > Ln: k -= 1; used -= len(fb[k])
        body = b''.join(fb[k:]); blen = len(body) + 3
        reg = next((r for r in free if r[1] - r[0] >= blen and abs(r[0] - p) < 32000 and abs(r[0] + blen - end) < 32000), None)
        if reg:
            at = reg[0]; reg[0] += blen; inreg += blen
            back = end - (at + blen)
            c[at:at + blen] = body + b'\x38' + struct.pack('<h', back)
        else:
            at = tail + len(blob)
            blob += body
            back = end - (tail + len(blob) + 3); assert -32768 <= back < 32768, 'far'
            blob += b'\x38' + struct.pack('<h', back)
        go = at - (p + used + 3); assert -32768 <= go < 32768, 'far'
        new = b''.join(fb[:k]) + b'\x38' + struct.pack('<h', go)
        c[p:p + len(new)] = new
        c[p + len(new):end] = bytes(end - p - len(new))
        log.append(f'inplace{k}+block{len(fb) - k}' + ('R' if reg else ''))
    while len(blob) % 2: blob += b'\x1e'
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert len(blob) < nxt - code['va'] - len(c), 'CODE room'
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blob)) if blob else bytes(d[:code['ro']] + c + d[code['ro'] + code['vs']:])
    return out, len(blob), inreg, log


def plan_drop(f, P, T):
    """full files, last resort: drop the thinnest corner until the face is a triangle or no longer thin (sliver < T lost)"""
    q = list(range(f['n'])); P = np.array(P, float)
    while len(q) > 3:
        Q = P[q]; n = len(q); dist = []
        for i in range(n):
            a_, b_, c_ = Q[i-1], Q[i], Q[(i+1) % n]; L = np.linalg.norm(c_ - a_)
            dist.append(np.linalg.norm(np.cross(b_ - a_, c_ - a_)) / L if L else 0)
        i = min(range(n), key=dist.__getitem__)
        if dist[i] >= T: break
        del q[i]
    return q


def part_end(c, p):
    """plain faces / F6 from p to the part's 00 00; None if anything else is in the way"""
    while p < len(c) - 1:
        if c[p] == 0 and c[p + 1] == 0: return p
        if c[p] == 0xF6: p += 7; continue
        f = parse_face(c, p)
        if not f: return None
        p = f['end']
    return None


def build_drop(d, items):
    """items: [(face, corners)]: rewrite each face shorter in place and move the rest of its part up (the freed bytes
    end up after the part's 00 00 terminator, never executed). Only for parts that are plain faces up to 00 00."""
    d = bytearray(d); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    for f, q in sorted(items, key=lambda t: -t[0]['o']):
        p = f['o']; g = parse_face(c, p); assert g['end'] == f['end']
        end = part_end(c, g['end']); assert end is not None, f'part at {p:#x} is not plain faces'
        new = face_bytes(g, q); body = bytes(c[g['end']:end + 2])
        L = end + 2 - p; blob = new + body
        c[p:end + 2] = blob + bytes(L - len(blob))
    d[code['ro']:code['ro'] + code['vs']] = c
    return bytes(d)

def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    T = float(sys.argv[sys.argv.index('--T') + 1]) if '--T' in sys.argv else 0.6
    if '--T' in sys.argv: a.remove(str(T)) if str(T) in a else None
    src, dst, js = a[0], a[1], a[2]
    d = open(src, 'rb').read(); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = d[code['ro']:code['ro'] + code['vs']]
    scan = json.load(open(js)); thin = scan[os.path.basename(src)]['thin'] if os.path.basename(src) in scan else scan[list(scan)[0]]['thin']
    items = []
    for r in thin:
        if r['wr']: print('  skip x86-written face', hex(r['o'])); continue
        f = parse_face(c, r['o']); assert f and f['end'] == r['end'] and f['n'] == r['n']
        items.append((f, plan_face(f, r['pts'], T)))
    import falltab, re
    sys.path[:0] = [HERE, os.path.join(SG, '..', '..', 'remove_dead', 'tools')]; import shreach
    w = shreach.analyse(src)[0]; dead = w.spans()
    isdead = lambda a, b: any(x <= a and b <= y for x, y in dead)
    runs = [(m.start() + 1, m.end() - 1) for m in re.finditer(rb'\x1e{40,}', c) if isdead(m.start(), m.end())]
    tabs = falltab.tables(c)
    levels = [((), ()), (runs, ())]
    fm = int(sys.argv[sys.argv.index('--fallmask') + 1], 0) if '--fallmask' in sys.argv else None
    if tabs and fm is not None:          # table that overlaps live bytes (F18M): smaller mask, its free zero tail
        pats = [(t['mask_at'], bytes([fm])) for t in tabs]
        regs = list(runs) + [(t['st'] + (fm + 1) * t['nk'] * 16, t['st'] + t['zero'] - 1) for t in tabs]
        assert all(t['st'] + (fm + 1) * t['nk'] * 16 <= t['st'] + t['zero'] for t in tabs)
        levels = [((), pats), (runs, pats), (regs, pats)]
    elif tabs:
        regs, pats = list(runs), []
        for t in tabs:
            assert t['zero'] >= t['used'], ('fall table overlaps live bytes', t)
            m2 = t['mask'] >> 1; half = (m2 + 1) * t['nk'] * 16
            regs.append((t['st'] + half, t['st'] + t['used'])); pats.append((t['mask_at'], bytes([m2])))
        levels.append((regs, pats))
    for lv, (regs, pats) in enumerate(levels):
        out, nb, inreg, log = build(d, items, regs, pats)
        if len(out) <= MAX_FILE: break
    if len(out) > MAX_FILE and '--drop' in sys.argv:     # last resort (asked for full files): sliver drop, part moves up
        dl = [(f, plan_drop(f, r['pts'], T)) for (f, _), r in zip(items, [r for r in thin if not r['wr']])]
        out = build_drop(d, dl); lv = 'drop'; nb = inreg = 0; regs, pats = [], []
        log = [f'drop{f["n"]}->{len(q)}' for f, q in dl]
    print(f'{os.path.basename(src)}: {len(items)} faces, level {lv}, block {nb} B + {inreg} B in dead regions {[(hex(a), b - a) for a, b in regs]}'
          f'{" patches " + str([(hex(o), b.hex()) for o, b in pats]) if pats else ""}, {len(d)} -> {len(out)} B',
          '' if len(out) <= MAX_FILE else 'TOO BIG', dict((x, log.count(x)) for x in set(log)))
    if len(out) <= MAX_FILE or '--force' in sys.argv: open(dst, 'wb').write(out)
    else: sys.exit(2)

if __name__ == '__main__': main()
