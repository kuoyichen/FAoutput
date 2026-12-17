#!/usr/bin/env python3
"""Split-flap plates on a FINISHED SH, B-17 style (Kuoyi 2026-12-17, after SPIT_13 (flap_inplace.py) showed see-through
and ragged edges: "還是用 B17 放下一塊 flap 的方式即可 主翼完全不變").

The wing is not touched at all.  While _PLrightFlap / _PLleftFlap != 0 a thin two-sided flat plate per side is drawn
under the wing: its hinge edge = the wing's existing lower-hinge vertices (exact body coordinates), its trailing edge
= the hinge dropped DEG over the local chord (hinge -> trailing edge).

Draw order: the plates are drawn right after one HOOK face record, chosen (cand search over 96 eyes) so that from
below every lower-wing face of the flap span is already drawn, and from above no upper-wing face is drawn yet.  The
hook's first 7 bytes become `F0 00 E8 rel32 -> gate`; the gate runs a verbatim copy of the hook face, then per side
an F0 that jumps over that side's plate while its flap var is 0, then goes back.

Usage: python3 flap_plate.py IN.SH OUT.SH CONF.json FACES.json
  CONF = {"deg": 85, "hook": 16182, "col": 151, "sides": {"R": [[T,L], ...], "L": [[T,L], ...]}}
         or "hooks": [[o, "above"], [o, "below"]] + "level": eye-up threshold (units): the plates are drawn at the
         first hook only while the eye (FA global 0x51cdac, model frame) is at/above the level, at the second only
         below it -> correct painter order from above AND below (2026-12-17 DO335 / FW200).
         (body vertex slots or [x, fwd, up] points: trailing edge T + lower hinge L per station, root -> tip)
  FACES = editcheck/dumpall.cjs output (flight)
"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'stable_part'))
import stable_part as SP
from sh_subdivide import pe_sections, insert_blocks
from shuttle.sh_inspect import thunks
from f14_nose import face_bytes

SLOT0 = int(os.environ.get('FP_SLOT', '700'))      # free vertex slots (file uses < 420)
FL = 0x261                                         # flat colour face with normal (B-17 plates)


def run(src, dst, conf, faces_json, log=print):
    conf = json.load(open(conf)); FJ = json.load(open(faces_json))
    d = bytearray(open(src, 'rb').read())
    pe, secs, code, c = SP.load(d)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if code['va'] + code['vs'] + 0x800 > nxt:
        from f18g_growler import grow_vas
        g = (code['va'] + code['vs'] + 0x800 - nxt + 0xFFF) & ~0xFFF
        d = bytearray(grow_vas(d, g)); pe, secs, code, c = SP.load(d); log(f'  VA grown {g:#x}')
    CB = code['va']; tail = bytes(c).rfind(SP.SIG)
    names = {v: k for k, v in thunks(d, secs, code, c).items()}
    rl = SP.relocs(d, pe, secs)
    used = max(i for f in FJ['faces'] for i in f['idx'])
    assert SLOT0 > used + 1, (SLOT0, used)
    pos = {}
    for f in FJ['faces']:
        for i, p in zip(f['idx'], f['P']):
            if p: pos[i] = tuple(p)
    a = math.radians(conf['deg']); col = conf.get('col', 151)
    hooks = conf.get('hooks') or [[conf['hook'], 'always']]
    level = int(round(conf.get('level', 0)))
    hooks = [h + [None] * (3 - len(h)) for h in hooks]          # [o, cond, side or None]
    for hook, _, _ in hooks: assert c[hook] == 0xFC and SP.facelen(c, hook) >= 7, hook
    plates = []
    for k, (sd, st) in enumerate(conf['sides'].items()):
        H, T = [], []
        for t, l in st:
            Lp, Tp = (tuple(l) if isinstance(l, list) else pos[l]), (tuple(t) if isinstance(t, list) else pos[t])
            ch = math.hypot(Lp[1] - Tp[1], Lp[2] - Tp[2])
            H.append(Lp)
            T.append((Lp[0], int(round(Lp[1] - ch * math.cos(a))), int(round(Lp[2] - ch * math.sin(a)))))
        V = H + T; n = len(H); slot = SLOT0 + 20 * k
        b = bytearray(b'\x82\x00' + struct.pack('<HH', len(V), slot * 8) + b''.join(struct.pack('<3h', *v) for v in V))
        for i in range(n - 1):
            q = [i, i + 1, n + i + 1, n + i]
            for qq in (q, q[::-1]):
                b += face_bytes(FL, col, [slot + j for j in qq], [V[j] for j in qq])
        plates.append((names['_PLrightFlap' if sd == 'R' else '_PLleftFlap'], bytes(b), sd))
        log(f'  side {sd}: hinge {H}  te {T}')
    tk_off = names['do_start_interp']

    def build(L):
        blk = bytearray(); rel = []; gates = []
        VA = lambda off: CB + tail + off
        TK = CB + tk_off + L
        for hook, cond, hs in hooks:
            hn = SP.facelen(c, hook)
            gates.append(len(blk))
            g = SP.asm(f'add esp, 4\npush {VA(0x7777):#x}\npush {TK:#x}\nret', VA(len(blk)))   # placeholder COPY address
            k1 = len(blk) + g.find(struct.pack('<I', VA(0x7777))); rel += [k1, len(blk) + g.rfind(struct.pack('<I', TK))]
            blk += g
            struct.pack_into('<I', blk, k1, VA(len(blk)))
            blk += c[hook:hook + hn]
            for var, pl, sd in plates:
                if hs and sd != hs: continue
                f0 = len(blk)
                eye = [] if cond == 'always' else ['movsx eax, word ptr [0x51cdac]', f'cmp eax, {level}',
                                                   'jl skip' if cond == 'above' else 'jge skip']   # eye up (model units)
                src = [f'cmp word ptr [{CB + var + L:#x}], 0', 'je skip'] + eye + ['push 0x7e7e0001', 'jmp out',
                       'skip:', 'push 0x7e7e0002', 'out:', f'push {TK:#x}', 'ret']
                x = bytearray(SP.asm('\n'.join(src), VA(f0 + 2)))
                ka = x.find(struct.pack('<I', 0x7e7e0001)); kb = x.find(struct.pack('<I', 0x7e7e0002))
                kv = x.find(struct.pack('<I', CB + var + L)); kt = x.rfind(struct.pack('<I', TK))
                blk += b'\xF0\x00' + x
                rel += [f0 + 2 + ka, f0 + 2 + kb, f0 + 2 + kv, f0 + 2 + kt]
                ps = len(blk); blk += pl
                struct.pack_into('<I', blk, f0 + 2 + ka, VA(ps)); struct.pack_into('<I', blk, f0 + 2 + kb, VA(len(blk)))
            r16 = (hook + hn) - (tail + len(blk) + 3)
            if -32768 <= r16 <= 32767: blk += struct.pack('<Bh', 0x38, r16)
            else:
                blk += b'\xF0\x00\x68'; rel.append(len(blk)); blk += struct.pack('<I', CB + hook + hn)
                blk += b'\x68'; rel.append(len(blk)); blk += struct.pack('<I', TK) + b'\xC3'
            if len(blk) % 2: blk += b'\0'
        return bytes(blk), rel, gates

    blk, rel, gates = build(0)
    for _ in range(4):
        L = len(blk); blk, rel, gates = build(L)
        if len(blk) == L: break
    assert len(blk) == L
    for (hook, cond, _), g in zip(hooks, gates):
        if any(CB + hook + k in rl for k in range(-3, 8)): raise SystemExit('reloc in hook face')
        c[hook:hook + 7] = b'\xF0\x00\xE8' + struct.pack('<i', (tail + g) - (hook + 7))
    log(f'  hooks {hooks} eye-up level {level}')
    d2 = bytes(d[:code['ro']]) + bytes(c) + bytes(d[code['ro'] + code['vs']:])
    pe2, _, secs2 = pe_sections(d2)
    code2 = next(s for s in secs2 if s['name'] == 'CODE')
    c2 = bytearray(d2[code2['ro']:code2['ro'] + code2['vs']])
    out = bytearray(insert_blocks(d2, pe2, secs2, code2, c2, tail, blk, rel))
    if len(out) > 65024: raise SystemExit(f'{len(out)} bytes > 65,024')
    open(dst, 'wb').write(out)
    log(f'{os.path.basename(dst)}: {len(d)} -> {len(out)} bytes, block {len(blk)} B')


if __name__ == '__main__':
    run(*sys.argv[1:5])
