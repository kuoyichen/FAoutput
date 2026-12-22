#!/usr/bin/env python3
"""TCLAW.PT (Tiger's Claw CV-07 flying carrier) from the factory KC135.PT flight model (runway take-off, flies like a
heavy jet): python3 tc_pt.py KC135.PT TCLAW.PT
- names: "TCS Tiger's Claw" / "TCS Tiger's Claw CV-07" / TCLAW.PT; shape tclaw.SH, shadow tclaw_s.SH
- object flags $2bf3 -> $cebf3: + 0x4000 flyable (player can pick it), + 0x8000 landable (planes land on it; FA_FC1
  makes a PT with this bit a flying carrier), + 0x40000 catapult, + 0x80000 arresting wires (as NIMZ/KITT $c8331)
- PLANE[32] low-speed alpha 15 -> 0: FA pitches the nose up to 15 deg above the flight path when V - Vs1G < PLANE[31]
  (0x476DAF); a carrier should stay deck-level in level flight (Kuoyi 2026-12-22: "平飛但有翹頭角度")
- envelopes: low-speed edge (points before the top point) x VS_K: FA lift L = V/(Vs+min(Vs,146)) < 1 below ~260 kt with
  the KC-135 Vs 287 fps; the sink 64(1-L) fps is held off by a climbing flight path = nose up while flying level
- v7 guns only, WWII-carrier style (Kuoyi 2026-12-22), on the turrets the model draws: 3x KS19 (5in twin) on the
  stern block, 4x M1939 (40 mm) flank turrets, 4x 20MM_4 under the leg pods; hardpoint 0 (VIS300.SEE) kept.
  One PRIMARY gun (M1939, hits planes + ground; the pilot fires it), all others Secondary $80a (MT8 gunners
  auto-fire them).  12 hardpoints = B-17's count, OBJ size words 468/490 + 11 x (24/17) = 732/677 (= B17.PT)
- cockpit eye on the bridge: words (x, up, fwd) = vertex units x 4 (WASP container) = tc_geom.EYE"""
import sys, os, re
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import tc_geom as G

VS_K = 0.42          # 1G Vs 287 -> 120 fps at sea level: full lift from ~240 fps (142 kt)
# (JT, flags, x, f, z vu, heading, pitch, h arc, p arc): position words = vu x 4 (x, up, fwd)
# v9 (Kuoyi 2026-12-23: turrets only fired forward): MT8 gunners (0x4C2F20 -> 0x4C2860 with arg 1) check the target
# against the JT's TRACK FOV (PROJ 19/20, 8190 = +-45 deg around the hardpoint heading/pitch); our copies
# TC_KS19 / TC_M1939 / TC_20MM set both FOV pairs (PROJ 13/14 and 19/20) to 32767 = no limit (0x4C2961 shortcut).
GUNS = [('TC_M1939.JT', 0x808, 87 + 4, 40, 4, 16380, 0, 16380, 10920)]            # primary: stbd flank fwd-mid
GUNS += [('TC_KS19.JT', 0x80a, 95, -383, 45, 0, 5460, 32760, 8190), ('TC_KS19.JT', 0x80a, -88, -323, 45, 0, 5460, 32760, 8190),
         ('TC_KS19.JT', 0x80a, -88, -383, 45, 0, 5460, 32760, 8190)]
GUNS += [('TC_M1939.JT', 0x80a, s * 91, f, 4, s * 16380, 0, 16380, 10920) for s, f in ((1, 230), (-1, 40), (-1, 230))]
GUNS += [('TC_20MM.JT', 0x80a, s * 184, f, -53, 0, -8190, 32760, 8190) for s in (1, -1) for f in (-300, -340)]
FLAGS = 0x2bf3 | 0x4000 | 0x8000 | 0x40000 | 0x80000


def make(src):
    t = open(src, newline='').read()
    nl = '\r\n' if '\r\n' in t else '\n'
    def sub(pat, rep, n=1):
        nonlocal t
        t2, k = re.subn(pat, rep, t, count=n, flags=re.M)
        assert k == n, (pat, k)
        t = t2
    sub(r'(ptr ot_names\s*\n\s*dword )\$2bf3', r'\g<1>$%x' % FLAGS)
    ex, ef, ez = G.EYE
    sub(r'word 0(\s*\n\s*)word -20(\s*\n\s*)word -108(\s*\n\s*ptr hudName)',
        r'word %d\g<1>word %d\g<2>word %d\g<3>' % (ex * 4, ez * 4, ef * 4))
    sub(r'(word 20\s*\n\s*word 84\s*\n\s*word )15(\s*\n\s*word 140)', r'\g<1>0\g<2>')   # PLANE[31] 84, [32] alpha 0
    sub(r'string "KC-135"', 'string "Tiger\'s Claw"')
    sub(r'string "KC-135 Stratotanker"', 'string "TCS Tiger\'s Claw CV-07"')
    sub(r'string "KC135.PT"', 'string "TCLAW.PT"')
    sub(r'string "kc135.SH"', 'string "tclaw.SH"')
    sub(r'string "kc135_s.SH"', 'string "tclaw_s.SH"')
    sub(r'^;-+ KC-135(?=\r?$)', ';-------------------------------- TCS Tiger\'s Claw CV-07 (flying carrier, needs FA_FC1.EXE)')
    sub(r'^; 0 = rating for KC-135(?=\r?$)', '; 0 = rating for TCLAW')
    t = slow_env(t)
    t = add_guns(t, nl)
    return t


def add_guns(t, nl):
    n0 = 1
    sub1 = lambda pat, rep: re.subn(pat, rep, t, count=1, flags=re.M)
    t, k = sub1(r'(word )468(\s*\n\s*word )490(\s*\n\s*ptr ot_names)', r'\g<1>%d\g<2>%d\g<3>' % (468 + 24 * len(GUNS), 490 + 17 * len(GUNS)))
    assert k == 1
    t, k = sub1(r'(byte )1(\s*\n\s*ptr hards)', r'\g<1>%d\g<2>' % (n0 + len(GUNS)))
    assert k == 1
    hp, names = [], []
    for j, (jt, fl, x, f, z, h, pch, ha, pa) in enumerate(GUNS):
        i = n0 + j
        hp.append(nl.join([';-------- hardpoint %d' % i, '    word $%x' % fl] +
                          ['    word %d' % v for v in (round(x * 4), round(z * 4), round(f * 4), h, pch, ha, pa)] +
                          ['\tptr defaultTypeName%d' % i, '    byte 1', '    word 32767', '    byte 2']))
        names.append(nl.join([':defaultTypeName%d' % i, '\tstring "%s"' % jt]))
    i = t.index(':env'); t = t[:i] + nl.join(hp) + nl + t[i:]
    m = re.search(r':defaultTypeName0\r?\n\tstring "[^"]*"', t)
    assert m
    t = t[:m.end()] + nl + nl.join(names) + t[m.end():]
    return t


def slow_env(t):
    i = t.index(':env')
    head, body = t[:i], t[i:]
    out, pos = [], 0
    for m in re.finditer(r';--- envelope for G = -?\d+', body):
        out.append(body[pos:m.start()])
        j = body.find(';---', m.end()); j = len(body) if j < 0 else j
        blk = body[m.start():j]
        w = [int(x) for x in re.findall(r'word (-?\d+)', blk)[:4]]
        top = w[2]
        k = [0]
        def rep(mm):
            n = k[0]; k[0] += 1
            v = int(mm.group(2))
            return mm.group(1) + str(max(60, round(v * VS_K)) if n < top else v)
        # points: word speed / dword alt pairs after the 4 header words
        hdr = re.match(r'(.*?word -?\d+\s*\n\s*word -?\d+\s*\n\s*word -?\d+\s*\n\s*word -?\d+)', blk, re.S)
        rest = re.sub(r'(word )(-?\d+)(?=\s*\n\s*dword)', rep, blk[hdr.end():])
        out.append(blk[:hdr.end()] + rest)
        pos = j
    out.append(body[pos:])
    return head + ''.join(out)


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    open(sys.argv[2], 'w', newline='').write(make(sys.argv[1]))
    print('ok', sys.argv[2], 'flags $%x' % FLAGS)
