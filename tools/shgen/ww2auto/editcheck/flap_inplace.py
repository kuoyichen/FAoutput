#!/usr/bin/env python3
"""Add landing flaps to a FINISHED (hand-edited) SH in place, without rebuilding it: every existing vertex keeps
its exact coordinates and the model at rest is byte-for-byte the same drawing.

Kuoyi 2026-12-17 ("在第一批裡面找一架來改 Flaps 要完全符合現在的每一個點的座標"): batch-1 WWII planes come from an older
generator, so the FLAP rebuild + port_edits route cannot reproduce his files.  Instead:

  * the wing's trailing-edge faces between the flap stations (upper U-T and lower T-L strips; ring points U = upper
    hinge, T = trailing edge, L = lower hinge, all existing body vertices) are found in the drawn faces;
  * each of those face records gets its first 7 bytes replaced by `F0 00 E8 rel32 -> gate`.  The gate reads the
    side's flap variable (_PLleftFlap / _PLrightFlap): 0 -> a verbatim copy of the face record, then back (at rest the
    aircraft draws exactly as before); != 0 -> the face is skipped;
  * on the side's designated face (the lower root strip) the flaps-down path instead draws the bay floor (U-L faces
    between the stations, body vertices) and a C4 part = the flap wedge (copies of the hidden faces with their UVs +
    hinge face + end caps) pitched `deg` about the lower hinge line, then goes back.

Usage: python3 flap_inplace.py IN.SH OUT.SH CONF.json FACES.json
  CONF  = {"deg": 40, "sides": {"R": [[U,T,L], ...], "L": [[U,T,L], ...]}}  body vertex slots per station, root->tip
  FACES = dumpall.cjs output (drawn faces with o / idx / P), flight state
"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'stable_part'))
import stable_part as SP
from sh_subdivide import pe_sections, insert_blocks
from shuttle.sh_inspect import thunks

PART_SLOT = int(os.environ.get('FI_SLOT', '403'))       # scratch vertex slots used by the file's own C4 parts
HDR = bytes.fromhex(os.environ.get('FI_HDR', '840034009b00'))


def face_rec(fl, col, n, pp, idx, uv):
    b = struct.pack('<BHBB', 0xFC, fl, col, 0) + struct.pack('<3h', *n) + struct.pack('<3b', *pp)
    b += bytes([len(idx)]) + b''.join(struct.pack('<H', i) for i in idx)
    b += b''.join(struct.pack('<HH', *t) for t in uv)
    return b


def unit16(v):
    L = math.sqrt(sum(a * a for a in v)) or 1
    return tuple(max(-32767, min(32767, int(round(a * 32767 / L)))) for a in v)


def parse_face(c, o):
    fl = SP.H16(c, o + 1); q = o + 5
    assert fl & 0x60 and fl & 0x200 and fl & 0x400 and fl & 4 and not fl & 0x100, hex(fl)
    n = struct.unpack_from('<3h', c, q); pp = struct.unpack_from('<3b', c, q + 6); k = c[q + 9]
    idx = list(struct.unpack_from('<%dH' % k, c, q + 10))
    uv = [struct.unpack_from('<HH', c, q + 10 + 2 * k + 4 * j) for j in range(k)]
    return dict(fl=fl, col=c[o + 3], n=n, pp=pp, idx=idx, uv=uv)


def run(src, dst, conf, faces_json, log=print):
    conf = json.load(open(conf)); FJ = json.load(open(faces_json))
    d = bytearray(open(src, 'rb').read())
    pe, secs, code, c = SP.load(d)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if code['va'] + code['vs'] + 0x1000 > nxt:
        from f18g_growler import grow_vas
        g = (code['va'] + code['vs'] + 0x1000 - nxt + 0xFFF) & ~0xFFF
        d = bytearray(grow_vas(d, g)); pe, secs, code, c = SP.load(d); log(f'  VA grown {g:#x}')
    CB = code['va']; tail = bytes(c).rfind(SP.SIG)
    th = thunks(d, secs, code, c)
    names = {v: k for k, v in th.items()}
    rl = SP.relocs(d, pe, secs)
    # slot -> (x, fwd, up) from the drawn faces
    pos = {}
    for f in FJ['faces']:
        for i, p in zip(f['idx'], f['P']):
            if p: pos[i] = tuple(p)
    deg = conf['deg']; pitch = int(round(deg * 65536 / 360))
    sides = []
    for sd, rings in conf['sides'].items():
        sx = 1 if sd == 'R' else -1
        st = {s: k for k, r in enumerate(rings) for s in r}
        hid = []
        for f in FJ['faces']:
            ids = set(f['idx'])
            if ids <= set(st) and len({st[s] for s in ids}) > 1: hid.append(f['o'])
        hid = sorted(set(hid))
        # designated face: the lower strip at the root (T0 + L0 in it)
        dz = [o for o in hid if {rings[0][1], rings[0][2]} <= set(parse_face(c, o)['idx'])]
        assert len(dz) == 1, (sd, dz)
        sides.append(dict(sd=sd, sx=sx, rings=rings, hid=hid, des=dz[0],
                          var=names['_PLrightFlap' if sx > 0 else '_PLleftFlap']))
        log(f'  side {sd}: {len(rings)} stations, faces hidden when down {[hex(o) for o in hid]}, flap drawn at {dz[0]:#x}')
    tk_name = names['do_start_interp']

    def build(L):
        blk = bytearray(); rel = []; lab = {}; fix = []
        VA = lambda off: CB + tail + off
        TK = CB + tk_name + L
        def far_back(to):          # continue the bytecode at CODE offset `to` (before the block: offsets unchanged)
            nonlocal blk
            r16 = to - (tail + len(blk) + 3)
            if -32768 <= r16 <= 32767: blk += struct.pack('<Bh', 0x38, r16); return
            blk += b'\xF0\x00\x68'; rel.append(len(blk)); blk += struct.pack('<I', CB + to)
            blk += b'\x68'; rel.append(len(blk)); blk += struct.pack('<I', TK) + b'\xC3'
        for S in sides:
            var = CB + S['var'] + L
            U = [pos[r[0]] for r in S['rings']]; Tp = [pos[r[1]] for r in S['rings']]; Lw = [pos[r[2]] for r in S['rings']]
            for o in S['hid']:
                n = SP.facelen(c, o)
                # gate: entered by `call` from the overwritten face (one dword on the stack)
                g0 = len(blk); lab[o] = g0
                src_ = ['add esp, 4', f'cmp word ptr [{var:#x}], 0', 'jne dn', 'push 0x7e7e0001', 'jmp out',
                        'dn:', 'push 0x7e7e0002', 'out:', f'push {TK:#x}', 'ret']
                gb = bytearray(SP.asm('\n'.join(src_), VA(g0)))
                blk += gb
                ka = g0 + gb.find(struct.pack('<I', 0x7e7e0001)); kb = g0 + gb.find(struct.pack('<I', 0x7e7e0002))
                kv = g0 + gb.find(struct.pack('<I', var)); kt = g0 + gb.rfind(struct.pack('<I', TK))
                rel += [ka, kb, kv, kt]
                # copy (at rest)
                cp = len(blk); blk += c[o:o + n]; far_back(o + n)
                fix.append((ka, cp))
                if o != S['des']:
                    struct.pack_into('<I', blk, kb, CB + o + n)
                    continue
                # flaps down: bay floor + C4 flap part
                dn = len(blk); fix.append((kb, dn))
                tmpl = parse_face(c, o)
                uvq = tmpl['uv'] + tmpl['uv'][:4 - len(tmpl['uv'])]
                for i in range(len(U) - 1):
                    ids = [S['rings'][i][0], S['rings'][i + 1][0], S['rings'][i + 1][2], S['rings'][i][2]]
                    P = [U[i], U[i + 1], Lw[i + 1], Lw[i]]
                    blk += new_face(tmpl, ids, P, (0, -1, 0), uvq)          # faces aft (into the open bay)
                # C4 part: pivot = middle of the lower hinge line, heading along it, pitch = deg
                h0, h1 = Lw[0], Lw[-1]
                piv = tuple(int(round((a + b) / 2)) for a, b in zip(h0, h1))
                dd = [(b - a) * S['sx'] for a, b in zip(h0, h1)]
                hdg = int(round(math.atan2(-dd[1], dd[0]) * 65536 / (2 * math.pi)))
                Fr = SP.Frame((piv[0], piv[2], piv[1]), (hdg, 0, 0))
                def loc(p):                     # body (x, fwd, up) -> part (x, fwd, up), rounded
                    v = Fr.inv_vec((p[0] - piv[0], p[2] - piv[2], p[1] - piv[1]))
                    return (int(round(v[0])), int(round(v[2])), int(round(v[1])))
                allv = [s for r in S['rings'] for s in r]
                slot = {s: PART_SLOT + k for k, s in enumerate(allv)}
                part = bytearray(HDR); pstart = len(part)
                part += struct.pack('<BBHH', 0x82, 0, len(allv), PART_SLOT << 3)
                LP = {s: loc(pos[s]) for s in allv}
                for s in allv: part += struct.pack('<3h', *LP[s])
                for oh in S['hid']:
                    f = parse_face(c, oh)
                    P = [LP[s] for s in f['idx']]
                    nl = Fr.inv_vec(f['n']); nl = unit16(nl)
                    cen = [sum(p[k] for p in P) / len(P) for k in range(3)]
                    part += face_rec(f['fl'], f['col'], nl, (int(round(cen[0])), int(round(cen[2])), int(round(cen[1]))),
                                     [slot[s] for s in f['idx']], f['uv'])
                Ul = [LP[r[0]] for r in S['rings']]; Tl = [LP[r[1]] for r in S['rings']]; Ll = [LP[r[2]] for r in S['rings']]
                for i in range(len(U) - 1):                     # hinge face (front of the flap)
                    ids = [slot[S['rings'][i][2]], slot[S['rings'][i + 1][2]], slot[S['rings'][i + 1][0]], slot[S['rings'][i][0]]]
                    part += new_face(tmpl, ids, [Ll[i], Ll[i + 1], Ul[i + 1], Ul[i]], (0, 1, 0), uvq)
                for i, sg in ((0, -1), (len(U) - 1, 1)):        # end caps
                    ids = [slot[S['rings'][i][k]] for k in range(3)]
                    part += new_face(tmpl, ids, [Ul[i], Tl[i], Ll[i]], (S['sx'] * sg, 0, 0), uvq[:3])
                part += b'\0\0'
                c4 = len(blk)
                blk += struct.pack('<BB3h3hh', 0xC4, 0, piv[0], piv[2], piv[1], hdg, pitch, 0, 0)
                far_back(o + n)
                if len(blk) % 2: blk += b'\0'
                pp_ = len(blk); blk += part
                struct.pack_into('<h', blk, c4 + 14, (pp_ + pstart) - (c4 + 16))
                log(f'  side {S["sd"]}: C4 pos {piv} hdg {hdg} pitch {pitch} ({deg} deg), part {len(allv)} verts')
        for k, t in fix: struct.pack_into('<I', blk, k, VA(t))
        if len(blk) % 2: blk += b'\0'
        return bytes(blk), rel, lab

    blk, rel, lab = build(0)
    for _ in range(4):
        L = len(blk); blk, rel, lab = build(L)
        if len(blk) == L: break
    assert len(blk) == L
    for S in sides:
        for o in S['hid']:
            if any(CB + o + k in rl for k in range(-3, 8)): raise SystemExit('reloc in face %x' % o)
            c[o:o + 7] = b'\xF0\x00\xE8' + struct.pack('<i', (tail + lab[o]) - (o + 7))
    d2 = bytes(d[:code['ro']]) + bytes(c) + bytes(d[code['ro'] + code['vs']:])
    pe2, _, secs2 = pe_sections(d2)
    code2 = next(s for s in secs2 if s['name'] == 'CODE')
    c2 = bytearray(d2[code2['ro']:code2['ro'] + code2['vs']])
    out = bytearray(insert_blocks(d2, pe2, secs2, code2, c2, tail, blk, rel))
    if len(out) > 65024: raise SystemExit(f'{len(out)} bytes > 65,024')
    open(dst, 'wb').write(out)
    log(f'{os.path.basename(dst)}: {len(d)} -> {len(out)} bytes, block {len(blk)} B')


def new_face(tmpl, ids, P, want, uv):
    """FC record like `tmpl` (flags / colour / texture) on body or part slots `ids` at points P (x, fwd, up);
    normal = polygon normal turned to the `want` side (x, fwd, up)"""
    a = [P[1][k] - P[0][k] for k in range(3)]; b = [P[-1][k] - P[0][k] for k in range(3)]
    n = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    if sum(n[k] * want[k] for k in range(3)) < 0: n = [-v for v in n]
    if not any(n): n = list(want)
    cen = [sum(p[k] for p in P) / len(P) for k in range(3)]
    return face_rec(tmpl['fl'], tmpl['col'], unit16((n[0], n[2], n[1])),
                    (int(round(cen[0])), int(round(cen[2])), int(round(cen[1]))), ids, uv[:len(ids)])


if __name__ == '__main__':
    run(*sys.argv[1:5])
