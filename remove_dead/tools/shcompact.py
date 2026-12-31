#!/usr/bin/env python3
"""Remove dead bytes from an SH by closing the holes (everything after a hole moves down), fixing every reference:
bytecode rel16 fields (06/0C/0E/10/6C/12/38/48/C4/C8/A6/F2/40 tables, loadout stub tables), x86 rel8/rel32 branches,
x86 call/pop-relative data offsets (disp32 / add imm32), absolute .reloc'd CODE addresses and the .reloc table
itself, the thunk/variable area after the signature (moves down by the total removed).
Holes = shreach dead spans >= MIN bytes, not state tables (protect()), not touched by the unicorn runs, not next to x86.
Usage: python3 shcompact.py IN.SH OUT.SH
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shreach as S, shdyn as D
from sh_subdivide import pe_sections

MIN = int(os.environ.get('RD_MIN', '8'))
VA = 0x1000


def plan(path, trials=40):
    d, secs, code, c = S.load(path)
    full, rel, stray, _, _ = S.analyse(path)            # conservative liveness (pointer walks on)
    full.protect()
    # RD_FORCE="a-b,a-b" (hex CODE offsets): spans the caller knows are dead (e.g. f18_ctlsurf --reuse-tail old panel
    # faces) that protect() kept only because they sit next to an x86 state table
    forced = []
    for r in filter(None, os.environ.get('RD_FORCE', '').split(',')):
        a, b = (int(x, 16) for x in r.split('-')); forced.append((a, b))
        assert not any(a <= p < b for p in full.ptrs), r     # nothing points inside
        assert all(full.live[i] in (0, 4) for i in range(a, b)), r
        for i in range(a, b): full.live[i] = 0
    f0s = sorted(p for p, n in full.ops.items() if n == 'F0')
    touched, succ, errs = D.run_blocks(full.c, full.sig, f0s, trials=trials)
    # genuine walk: no speculative pointer walks; x86 returns seen in the emulator are roots too
    S.RELOC_ROOTS = False
    g = S.Walk(c); g.PTRWALK = False
    roots = sorted({r for v in succ.values() for r in v if 0 <= r < g.sig})
    g.run(roots)
    S.RELOC_ROOTS = True
    bad = [i for i in range(g.sig) if g.live[i] and not full.live[i]]
    if bad:     # x86 returns into code the static walk did not reach (f16_stores shape starts): walk them as roots too
        full, rel, stray, _, _ = S.analyse(path, extra=roots); full.protect()
        for a, b in forced:
            for i in range(a, b): full.live[i] = 0
        bad = [i for i in range(g.sig) if g.live[i] and not full.live[i]]
    assert not bad, ('genuine walk outside full liveness', [hex(x) for x in bad[:5]])
    holes = []
    for a, b in full.spans():
        if b - a < MIN: continue
        if any(a <= t < b for t in touched) and not any(fa <= a and b <= fb for fa, fb in forced): continue   # forced: random-pointer reads only
        # x86 ending in `push imm32; push imm32; ret` never falls through into the hole (zero runs excluded: state)
        tramp = c[a - 11] == 0x68 and c[a - 6] == 0x68 and c[a - 1] == 0xC3 and any(c[a:b])
        isf = any(fa <= a and b <= fb for fa, fb in forced) and c[a - 1] == 0xC3     # forced span after a `ret`
        if (full.live[a - 1] == 3 and not tramp and not isf) or (b < full.sig and full.live[b] == 3): continue   # after `push; push; ret` nothing falls through
        holes.append((a, b))
    return dict(d=d, secs=secs, code=code, c=c, full=full, g=g, rel=rel, holes=holes, succ=succ, f0s=f0s, touched=touched)


def compact(P):
    d, secs, code, c, g, rel, holes = P['d'], P['secs'], P['code'], P['c'], P['g'], P['rel'], P['holes']
    sig = g.sig; L = sum(b - a for a, b in holes)
    import bisect
    starts = [a for a, b in holes]; cum = [0]
    for a, b in holes: cum.append(cum[-1] + b - a)

    def m(x):
        """new offset of old offset x (x >= sig: the tail moves down by L)"""
        if x >= sig: return x - L
        k = bisect.bisect_right(starts, x)
        if k and x < holes[k - 1][1]:
            raise ValueError(f'address {x:#x} inside removed hole {holes[k-1][0]:#x}..{holes[k-1][1]:#x}')
        return x - cum[k]
    def mb(x):
        """a field's base is the end of its instruction: it may sit on a hole's first byte"""
        try: return m(x)
        except ValueError: return m(x - 1) + 1
    nc = bytearray()
    prev = 0
    for a, b in holes: nc += c[prev:a]; prev = b
    nc += c[prev:]
    assert len(nc) == len(c) - L
    # references
    byf = {}
    for f, size, base, tgt, kind in g.edges: byf.setdefault(f, set()).add((kind, size, base, tgt))
    nfix = 0
    for f, es in byf.items():
        vals = set()
        for kind, size, base, tgt in es:
            if kind == 'x86br' and not (0 <= tgt < len(c)):
                raise ValueError(f'x86 branch at {f:#x} leaves CODE ({tgt:#x})')
            try: new = m(tgt) - mb(base)
            except ValueError as e: raise ValueError(f'{e} (edge {kind} field {f:#x} base {base:#x} target {tgt:#x})')
            old = tgt - base
            if kind == 'x86immsub': new, old = -new, -old
            vals.add((size, old, new))
        assert len(vals) == 1, ('conflicting edge', hex(f), es, vals)
        size, old, new = vals.pop()
        fmt = {1: '<b', 2: '<h', 4: '<i'}[size]
        cur = struct.unpack_from(fmt, c, f)[0]
        assert cur == old, ('field value', hex(f), es, cur, old)
        if new == old: continue
        lim = 1 << (8 * size - 1)
        assert -lim <= new < lim, ('field overflow', hex(f), es, new)
        struct.pack_into(fmt, nc, m(f), new); nfix += 1
    # absolute relocations
    newrel = []
    for r in rel:
        if r < sig:
            try: nr = m(r)
            except ValueError:
                continue                                 # a reloc inside a removed hole (dead x86): dropped
        else: nr = r - L
        v = struct.unpack_from('<I', c, r)[0]
        if VA <= v < VA + len(c):
            nv = VA + m(v - VA)
            struct.pack_into('<I', nc, nr, nv)
        newrel.append(nr)
    dropped = len(rel) - len(newrel)
    out = rebuild(d, secs, code, bytes(nc), newrel)
    return out, dict(removed=L, holes=len(holes), fixes=nfix, relocs=len(newrel), dropped_relocs=dropped), m


def rebuild(d, secs, code, nc, rel_offs):
    """new file: CODE replaced by nc (shorter), .reloc table rebuilt from rel_offs (CODE offsets), later sections moved."""
    pe = struct.unpack_from('<I', d, 0x3C)[0]
    rel = next(s for s in secs if s['name'] == '.reloc')
    rdir = pe + 24 + 96 + 8 * 5; rva, rsz = struct.unpack_from('<II', d, rdir)
    falign = struct.unpack_from('<I', d, pe + 24 + 36)[0]
    # entries outside CODE are kept as they are
    other = [r for r in S.relocs(d, secs) if not code['va'] <= r < code['va'] + code['vs']]
    ents = sorted(set([code['va'] + o for o in rel_offs] + other))
    tbl = bytearray(); pages = {}
    for r in ents: pages.setdefault(r & ~0xFFF, []).append((3 << 12) | (r & 0xFFF))
    for pg, es in sorted(pages.items()):
        if len(es) % 2: es.append(0)
        tbl += struct.pack('<II', pg, 8 + 2 * len(es)) + b''.join(struct.pack('<H', e) for e in es)
    assert (rva - rel['va']) + len(tbl) <= rel['rs'], 'reloc table grew'
    new_rs = (len(nc) + falign - 1) // falign * falign
    shift = new_rs - code['rs']
    out = bytearray(d[:code['ro']]) + nc + b'\x00' * (new_rs - len(nc))
    newro = {}
    for s in sorted(secs, key=lambda s: s['ro']):
        if s['ro'] > code['ro']:
            newro[s['name']] = len(out); out += d[s['ro']:s['ro'] + s['rs']]
    out += d[max(s['ro'] + s['rs'] for s in secs):]
    struct.pack_into('<I', out, code['hdr'] + 8, len(nc)); struct.pack_into('<I', out, code['hdr'] + 16, new_rs)
    for s in secs:
        if s['ro'] > code['ro']: struct.pack_into('<I', out, s['hdr'] + 20, newro[s['name']])
    soc = struct.unpack_from('<I', out, pe + 24 + 4)[0]; struct.pack_into('<I', out, pe + 24 + 4, soc + shift)
    ro = newro[rel['name']] + (rva - rel['va'])
    out[ro:ro + max(rsz, len(tbl))] = b'\x00' * max(rsz, len(tbl))
    out[ro:ro + len(tbl)] = tbl
    struct.pack_into('<I', out, rdir + 4, len(tbl))
    return bytes(out)


if __name__ == '__main__':
    P = plan(sys.argv[1])
    out, st, m = compact(P)
    open(sys.argv[2], 'wb').write(out)
    print(os.path.basename(sys.argv[1]), len(P['d']), '->', len(out), st)
