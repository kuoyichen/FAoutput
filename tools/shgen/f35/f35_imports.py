#!/usr/bin/env python3
"""Add main.dll imports (control variables such as _PLafterBurner, _PLbayOpen, _PLbayDoorPos) to an SH.

The SH imports FA variables by name: .idata holds one descriptor for main.dll, the ILT/IAT and hint/name
entries; CODE after the signature holds one `ff 25 [IAT entry]` thunk per import, and x86 in the SH refers
to a variable by the thunk's address (reloc'd; FA's loader resolves relocs that point at a thunk to the real
variable).  This rebuilds .idata with the names sorted (as stock SHs have them), points every existing thunk
at its name's new IAT entry, and appends new thunks at the end of CODE (with a reloc each).
Returns (new file bytes, {name: thunk offset in CODE}).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])


def relocs(d, pe, secs):
    rel = next(s for s in secs if s['name'] == '.reloc')
    rdir = pe + 24 + 96 + 8 * 5; rva, rsz = struct.unpack_from('<II', d, rdir)
    p = rel['ro'] + (rva - rel['va']); out = []
    while p < rel['ro'] + (rva - rel['va']) + rsz:
        pg, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e >> 12: out.append((e >> 12, pg + (e & 0xFFF)))
        p += sz
    return out


def write_relocs(d, pe, secs, ents):
    rel = next(s for s in secs if s['name'] == '.reloc')
    rdir = pe + 24 + 96 + 8 * 5; rva, rsz = struct.unpack_from('<II', d, rdir)
    tbl = bytearray(); pages = {}
    for t, r in sorted(set(ents), key=lambda x: x[1]): pages.setdefault(r & ~0xFFF, []).append((t << 12) | (r & 0xFFF))
    for pg, es in sorted(pages.items()):
        if len(es) % 2: es.append(0)
        tbl += struct.pack('<II', pg, 8 + 2 * len(es)) + b''.join(struct.pack('<H', e) for e in es)
    ro = rel['ro'] + (rva - rel['va'])
    assert len(tbl) <= rel['rs'] - (rva - rel['va']), 'reloc table full'
    d[ro:ro + max(rsz, len(tbl))] = b'\x00' * max(rsz, len(tbl))
    d[ro:ro + len(tbl)] = tbl
    struct.pack_into('<I', d, rdir + 4, len(tbl))


def thunks(d):
    """{name: CODE offset of its ff25 thunk}"""
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); idata = next(s for s in secs if s['name'] == '.idata')
    c = d[code['ro']:code['ro'] + code['vs']]
    sig = c.find(SIG); out = {}
    p = sig + 9
    while p < len(c) - 5:
        if c[p] == 0xFF and c[p + 1] == 0x25:
            iat = struct.unpack_from('<I', c, p + 2)[0]
            nr = struct.unpack_from('<I', d, idata['ro'] + iat - idata['va'])[0]
            q = idata['ro'] + nr - idata['va'] + 2
            out[bytes(d[q:d.index(b'\0', q)]).decode()] = p; p += 6
        else: p += 1
    return out


def add_imports(d, names):
    d = bytearray(d)
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); idata = next(s for s in secs if s['name'] == '.idata')
    old = thunks(d)
    allnames = sorted(set(old) | set(names))
    n = len(allnames)
    va = idata['va']
    ilt = 0x28; iat = ilt + 4 * (n + 1); dll = iat + 4 * (n + 1)
    hn = dll + 10; hint = {}
    blob = bytearray()
    for nm in allnames:
        hint[nm] = hn + len(blob)
        e = b'\x00\x00' + nm.encode() + b'\x00'
        if len(e) % 2: e += b'\x00'
        blob += e
    I = bytearray(struct.pack('<IIIII', va + ilt, 0, 0, va + dll, va + iat)) + bytes(20)
    I += b''.join(struct.pack('<I', va + hint[nm]) for nm in allnames) + bytes(4)
    I += b''.join(struct.pack('<I', va + hint[nm]) for nm in allnames) + bytes(4)
    I += b'main.dll\x00\x00' + blob
    assert len(I) <= idata['rs'], len(I)
    d[idata['ro']:idata['ro'] + idata['rs']] = I + bytes(idata['rs'] - len(I))
    struct.pack_into('<I', d, idata['hdr'] + 8, len(I))                     # VirtualSize
    struct.pack_into('<II', d, pe + 24 + 96 + 8, va, 0x28)                   # import directory
    # existing thunks -> new IAT slots; new thunks appended to CODE
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    for nm, p in old.items(): struct.pack_into('<I', c, p + 2, va + iat + 4 * allnames.index(nm))
    new = {}
    ents = relocs(d, pe, secs)
    for nm in names:
        if nm in old: continue
        p = len(c); c += b'\xff\x25' + struct.pack('<I', va + iat + 4 * allnames.index(nm)); new[nm] = p
        ents.append((3, code['va'] + p + 2))
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert code['va'] + len(c) <= nxt and len(c) <= code['rs']
    d[code['ro']:code['ro'] + len(c)] = c
    struct.pack_into('<I', d, code['hdr'] + 8, len(c))
    write_relocs(d, pe, secs, ents)
    res = dict(old); res.update(new)
    return bytes(d), res


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    out, t = add_imports(d, sys.argv[3:])
    open(sys.argv[2], 'wb').write(out)
    print({k: hex(v + 0x1000) for k, v in t.items()})
    print(thunks(out))
